from fastapi import APIRouter

from avonitor_api import __version__
from avonitor_api.config import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", summary="Estado de la API")
def health() -> dict[str, str]:
    """Responde mientras el proceso está vivo. No consulta la base de datos.

    `build` es el commit de la imagen (`API_BUILD`; `dev` fuera de los servidores).
    """
    return {"status": "ok", "version": __version__, "build": settings.api_build}
