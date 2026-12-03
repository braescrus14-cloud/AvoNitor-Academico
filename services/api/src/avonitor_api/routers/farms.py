"""Fincas que ve el usuario y su alta con lotes (solo `admin`). Quién ve qué lo decide el core
(`AuthService.visible_farms`); el alta la hace `avonitor_core.farm_setup`, como el comando
`avonitor-farm`."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from avonitor_api.deps import AdminUser, CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.farms.schemas import (
    PUBLIC_ID_PATTERN,
    FarmCreate,
    FarmRead,
    FarmUpdate,
    PlotCreate,
    PlotUpdate,
)
from avonitor_core.domains.farms.service import DuplicateFarmError, FarmNotFoundError, FarmService
from avonitor_core.farm_setup import PlotInUseError, edit_plot, new_farm, new_plot, remove_plot

router = APIRouter(prefix="/farms", tags=["farms"])


class FarmResponse(BaseModel):
    """Finca como la usa la web (`datos-api.md`): `id` es el identificador del tópico."""

    id: str
    name: str
    municipality: str
    latitude: float
    longitude: float

    @classmethod
    def from_core(cls, farm: FarmRead) -> "FarmResponse":
        return cls(
            id=farm.mqtt_farm_id,
            name=farm.name,
            municipality=farm.municipality,
            latitude=float(farm.latitude),
            longitude=float(farm.longitude),
        )


@router.get(
    "",
    response_model=list[FarmResponse],
    summary="Fincas del usuario",
    responses=errors(401, 403),
)
def list_farms(user: CurrentUser, session: SessionDep) -> list[FarmResponse]:
    """Todas las fincas para un `admin`; las asignadas para un `farmer`."""
    return [FarmResponse.from_core(farm) for farm in AuthService(session).visible_farms(user)]


class NewFarm(BaseModel):
    """Alta de una finca. `id` es el identificador de los tópicos MQTT (`finca-uts`): tiene que
    ser el mismo que se configura en el portal de sus nodos."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(max_length=40, pattern=PUBLIC_ID_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    municipality: str = Field(min_length=1, max_length=120)
    latitude: Decimal = Field(ge=-90, le=90, decimal_places=6)
    longitude: Decimal = Field(ge=-180, le=180, decimal_places=6)


@router.patch(
    "/{farm_id}",
    response_model=FarmResponse,
    summary="Editar una finca",
    responses=errors(401, 403, 404),
)
def update_farm(farm_id: str, body: FarmUpdate, _: AdminUser, session: SessionDep) -> FarmResponse:
    """Cambia el nombre, el municipio o la ubicación; lo que no venga queda igual. El
    identificador de los tópicos no se cambia (422 si viene). 404 si la finca no existe."""
    try:
        farm = FarmService(session).update_farm(farm_id, body)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return FarmResponse.from_core(farm)


class PlotResponse(BaseModel):
    """Un lote con la variedad de su cultivo más reciente (`null` si no tiene)."""

    name: str
    area_ha: float | None
    variety: str | None


class NewPlot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    area_ha: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    variety: str | None = Field(default=None, min_length=1, max_length=50)


@router.post(
    "",
    response_model=FarmResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Dar de alta una finca",
    responses=errors(401, 403, 409),
)
def create_farm(body: NewFarm, _: AdminUser, session: SessionDep) -> FarmResponse:
    """Crea la finca con las reglas de alerta por defecto. 409 si el identificador ya existe."""
    data = FarmCreate(mqtt_farm_id=body.id, **body.model_dump(exclude={"id"}))
    try:
        farm, _rules = new_farm(session, data)
    except DuplicateFarmError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return FarmResponse.from_core(farm)


@router.get(
    "/{farm_id}/plots",
    response_model=list[PlotResponse],
    summary="Lotes de una finca",
    responses=errors(401, 403, 404),
)
def list_plots(farm_id: str, user: CurrentUser, session: SessionDep) -> list[PlotResponse]:
    """Lotes con su variedad. 404 si la finca no existe o el usuario no la ve."""
    try:
        [farm] = AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    farms = FarmService(session)
    return [
        PlotResponse(
            name=plot.name,
            area_ha=None if plot.area_ha is None else float(plot.area_ha),
            variety=farms.plot_variety(plot.id),
        )
        for plot in farms.list_plots(farm.mqtt_farm_id)
    ]


@router.post(
    "/{farm_id}/plots",
    response_model=PlotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar un lote a una finca",
    responses=errors(401, 403, 404, 409),
)
def create_plot(farm_id: str, body: NewPlot, _: AdminUser, session: SessionDep) -> PlotResponse:
    """Agrega el lote y, si se da, su variedad. 404 si la finca no existe; 409 si ya tiene un
    lote con ese nombre."""
    data = PlotCreate(name=body.name, area_ha=body.area_ha)
    try:
        plot = new_plot(session, farm_id, data, body.variety)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except DuplicateFarmError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return PlotResponse(name=plot.name, area_ha=body.area_ha, variety=body.variety)


class PlotChanges(BaseModel):
    """Cambios a un lote; lo que no venga queda igual. Una variedad distinta de la actual se
    registra como resiembra (el cultivo anterior queda en el historial)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    area_ha: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    variety: str | None = Field(default=None, min_length=1, max_length=50)


PlotName = Annotated[str, Path(min_length=1, max_length=100)]


@router.patch(
    "/{farm_id}/plots/{plot_name}",
    response_model=PlotResponse,
    summary="Editar un lote",
    responses=errors(401, 403, 404, 409),
)
def update_plot(
    farm_id: str, plot_name: PlotName, body: PlotChanges, _: AdminUser, session: SessionDep
) -> PlotResponse:
    """Cambia el nombre, el área o la variedad del lote. 404 si la finca o el lote no
    existen; 409 si la finca ya tiene un lote con el nombre nuevo."""
    data = PlotUpdate(**body.model_dump(exclude={"variety"}, exclude_unset=True))
    try:
        plot, variety = edit_plot(
            session, farm_id, plot_name, data, datetime.now(UTC), body.variety
        )
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except DuplicateFarmError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return PlotResponse(
        name=plot.name,
        area_ha=None if plot.area_ha is None else float(plot.area_ha),
        variety=variety,
    )


@router.delete(
    "/{farm_id}/plots/{plot_name}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Borrar un lote vacío",
    responses=errors(401, 403, 404, 409),
)
def delete_plot(farm_id: str, plot_name: PlotName, _: AdminUser, session: SessionDep) -> None:
    """Borra el lote con sus cultivos. 404 si la finca o el lote no existen; 409 si tiene
    nodos (también retirados) o lecturas de pH: hay que mover los nodos antes."""
    try:
        remove_plot(session, farm_id, plot_name)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except PlotInUseError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
