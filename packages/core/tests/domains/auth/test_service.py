import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import Column, ForeignKey, Integer, MetaData, Table, insert, select
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.models import FarmUser, User
from avonitor_core.domains.auth.schemas import (
    AdminCreate,
    PasswordChange,
    UserCreate,
    UserFarmsUpdate,
    UserUpdate,
)
from avonitor_core.domains.auth.service import (
    AdminFarmsError,
    AmbiguousFarmError,
    AuthService,
    DuplicateUserError,
    FarmsRequiredError,
    LastAdminError,
    PasswordChangeError,
    UserNotFoundError,
)
from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmNotFoundError, FarmService

PASSWORD = "una frase larga de prueba"


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    # El costo real tarda unas décimas por hash; las reglas no dependen de él.
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)


def admin(service: AuthService, email: str = "Ana@Finca.co"):
    return service.create_admin(AdminCreate(name="Ana Pérez", email=email, password=PASSWORD))


def farm(session, mqtt_farm_id: str = "finca-uts"):
    return FarmService(session).create_farm(
        FarmCreate(
            mqtt_farm_id=mqtt_farm_id,
            name="Finca",
            municipality="Piedecuesta, Santander",
            latitude=Decimal("7.0"),
            longitude=Decimal("-73.0"),
        )
    )


def farmer(session) -> User:
    service = AuthService(session)
    user = User(
        role_id=service._role("farmer").id,
        name="Luis",
        email="luis@finca.co",
        status="active",
        password_hash=passwords.hash_password(PASSWORD),
    )
    session.add(user)
    session.commit()
    return user


def test_admin_is_active_with_normalized_email_and_hashed_password(session):
    created = admin(AuthService(session))
    assert (created.role, created.status, created.email) == ("admin", "active", "ana@finca.co")
    stored = session.scalar(select(User.password_hash))
    assert PASSWORD not in stored and stored.startswith("scrypt$1024$8$5$")


def test_email_is_unique_ignoring_case(session):
    service = AuthService(session)
    admin(service)
    with pytest.raises(DuplicateUserError):
        admin(service, "ANA@finca.co")


def test_database_rejects_same_email_in_other_case(session):
    service = AuthService(session)
    admin(service)
    role_id = service._role("admin").id
    session.add(User(role_id=role_id, name="Otra", email="ANA@FINCA.CO"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_active_user_without_password_is_rejected_by_the_database(session):
    role_id = AuthService(session)._role("farmer").id
    session.add(User(role_id=role_id, name="Sin clave", email="x@finca.co", status="active"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_short_password_is_rejected_without_echoing_it():
    with pytest.raises(ValidationError) as error:
        AdminCreate(name="Ana", email="ana@finca.co", password="corta")
    assert "corta" not in str(error.value)


def test_login_with_right_password_updates_last_login(session):
    service = AuthService(session)
    admin(service)
    user = service.authenticate(" ana@finca.co", PASSWORD)
    assert user is not None and user.last_login_at is not None


@pytest.mark.parametrize(
    ("email", "password"),
    [("ana@finca.co", "otra contraseña"), ("nadie@finca.co", PASSWORD), ("ana@finca.co", "")],
)
def test_login_fails_without_saying_why(session, email, password):
    service = AuthService(session)
    admin(service)
    assert service.authenticate(email, password) is None


def invited_eva(service: AuthService):
    farm(service.session)
    return service.create_user(
        UserCreate(
            name="Eva",
            email="eva@finca.co",
            role="farmer",
            password=PASSWORD,
            farm_ids=["finca-uts"],
        )
    )


def test_invited_user_logs_in_with_the_temporary_password_only(session):
    service = AuthService(session)
    invited = invited_eva(service)
    without_password = User(role_id=service._role("farmer").id, name="Sin", email="sin@finca.co")
    session.add(without_password)
    session.commit()
    signed_in = service.authenticate("eva@finca.co", PASSWORD)
    assert signed_in is not None and signed_in.status == "invited"
    assert service.get_signed_in_user(invited.id).status == "invited"
    assert service.authenticate("eva@finca.co", "otra contraseña") is None
    assert service.authenticate("sin@finca.co", PASSWORD) is None


def test_changing_the_temporary_password_activates_the_user(session):
    service = AuthService(session)
    eva = invited_eva(service)
    change = PasswordChange(current_password=PASSWORD, new_password="mi propia frase larga")
    assert service.change_password(eva.id, change).status == "active"
    assert service.authenticate("eva@finca.co", PASSWORD) is None
    assert service.authenticate("eva@finca.co", "mi propia frase larga") is not None


@pytest.mark.parametrize(
    ("current", "new", "reason"),
    [("otra contraseña", "mi propia frase larga", "no coincide"), (PASSWORD, PASSWORD, "distinta")],
)
def test_password_change_needs_the_current_one_and_a_new_one(session, current, new, reason):
    service = AuthService(session)
    eva = invited_eva(service)
    with pytest.raises(PasswordChangeError, match=reason):
        service.change_password(eva.id, PasswordChange(current_password=current, new_password=new))
    assert service.get_signed_in_user(eva.id).status == "invited"


def test_disabled_user_cannot_change_its_password(session):
    service = AuthService(session)
    eva = invited_eva(service)
    session.get(User, eva.id).status = "disabled"
    session.commit()
    with pytest.raises(UserNotFoundError):
        service.change_password(
            eva.id, PasswordChange(current_password=PASSWORD, new_password="mi propia frase larga")
        )


def test_short_new_password_is_rejected_without_echoing_it():
    with pytest.raises(ValidationError) as error:
        PasswordChange(current_password=PASSWORD, new_password="corta")
    assert "corta" not in str(error.value)


def test_hash_from_another_scheme_never_matches():
    assert passwords.verify_password(PASSWORD, "bcrypt$2b$12$x") is False
    assert passwords.verify_password(PASSWORD, "scrypt$no$es$valido$x$y") is False


def test_hash_keeps_its_own_parameters(monkeypatch):
    stored = passwords.hash_password(PASSWORD)
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**11)
    assert passwords.verify_password(PASSWORD, stored)


def test_farmer_sees_only_assigned_farms_and_admin_sees_all(session):
    service = AuthService(session)
    own, other = farm(session, "finca-uts"), farm(session, "finca-dos")
    luis = farmer(session)
    service.assign_farm(luis.id, "finca-uts")
    service.assign_farm(luis.id, "finca-uts")
    luis_read = service.get_signed_in_user(luis.id)
    assert service.can_access_farm(luis_read, own.id)
    assert not service.can_access_farm(luis_read, other.id)
    assert service.can_access_farm(admin(service), other.id)
    assert [f.mqtt_farm_id for f in service.visible_farms(luis_read)] == ["finca-uts"]
    everything = service.visible_farms(
        service.get_signed_in_user(admin(service, "eva@finca.co").id)
    )
    assert {f.mqtt_farm_id for f in everything} == {"finca-uts", "finca-dos"}


def test_one_farm_is_chosen_only_among_visible_ones(session):
    service = AuthService(session)
    for mqtt_farm_id in ("finca-uts", "finca-dos"):
        farm(session, mqtt_farm_id)
    luis = farmer(session)
    service.assign_farm(luis.id, "finca-uts")
    luis_read = service.get_signed_in_user(luis.id)
    [own] = service.visible_farms(luis_read, "finca-uts")
    assert own.mqtt_farm_id == "finca-uts"
    for hidden in ("finca-dos", "no-existe"):
        with pytest.raises(FarmNotFoundError):
            service.visible_farms(luis_read, hidden)


def test_the_only_visible_farm_is_chosen_when_none_is_given(session):
    service = AuthService(session)
    farm(session)
    farm(session, "finca-dos")
    luis = farmer(session)
    service.assign_farm(luis.id, "finca-uts")
    luis_read = service.get_signed_in_user(luis.id)
    assert service.visible_farm(luis_read, None).mqtt_farm_id == "finca-uts"
    with pytest.raises(FarmNotFoundError):
        service.visible_farm(luis_read, "finca-dos")
    ana = service.get_signed_in_user(admin(service).id)
    with pytest.raises(AmbiguousFarmError):
        service.visible_farm(ana, None)
    assert service.visible_farm(ana, "finca-dos").mqtt_farm_id == "finca-dos"


def test_farmer_without_farms_has_no_farm_to_choose(session):
    service = AuthService(session)
    with pytest.raises(FarmNotFoundError):
        service.visible_farm(service.get_signed_in_user(farmer(session).id), None)


def test_farmer_without_farms_sees_none(session):
    farm(session)
    service = AuthService(session)
    assert service.visible_farms(service.get_signed_in_user(farmer(session).id)) == []


def test_assign_unknown_farm_or_user_fails(session):
    service = AuthService(session)
    luis = farmer(session)
    with pytest.raises(FarmNotFoundError):
        service.assign_farm(luis.id, "no-existe")
    farm(session)
    with pytest.raises(UserNotFoundError):
        service.assign_farm(uuid.UUID(int=0), "finca-uts")


def new_user(email: str = "luis@finca.co", role: str = "farmer", name: str = "Luis") -> UserCreate:
    """Un agricultor con `finca-uts` (créela antes con `farm`) o un admin sin fincas."""
    farm_ids = ["finca-uts"] if role == "farmer" else []
    return UserCreate(name=name, email=email, role=role, password=PASSWORD, farm_ids=farm_ids)


# Tabla de prueba que cita a `users` como lo harán los riegos, los reportes y las lecturas
# manuales: una fila aquí es «historial». Va en su propio MetaData para no tocar el esquema.
history_probe = Table(
    "user_history_probe",
    MetaData(),
    Column("id", Integer, primary_key=True),
    Column("user_id", ForeignKey(User.id, ondelete="RESTRICT"), nullable=False),
)


def test_user_create_normalizes_email_and_checks_role():
    assert new_user(" Luis@Finca.CO ").email == "luis@finca.co"
    with pytest.raises(ValidationError):
        new_user(role="tecnico")
    with pytest.raises(ValidationError):
        new_user("sin-arroba")
    with pytest.raises(ValidationError) as error:
        UserCreate(name="Luis", email="luis@finca.co", role="farmer", password="corta")
    assert "corta" not in str(error.value)


def test_created_user_is_invited_with_a_hashed_temporary_password(session):
    farm(session)
    created = AuthService(session).create_user(new_user())
    assert (created.role, created.status) == ("farmer", "invited")
    stored = session.scalar(select(User.password_hash).where(User.id == created.id))
    assert passwords.verify_password(PASSWORD, stored)


def test_a_farmer_needs_farms_and_an_admin_takes_none():
    # P-29: sin finca, un agricultor no ve nada; un admin ya las ve todas.
    with pytest.raises(ValidationError, match="al menos una finca"):
        UserCreate(name="Luis", email="luis@finca.co", role="farmer", password=PASSWORD)
    with pytest.raises(ValidationError, match="no se le asignan"):
        UserCreate(
            name="Ana",
            email="ana@finca.co",
            role="admin",
            password=PASSWORD,
            farm_ids=["finca-uts"],
        )
    repeated = UserCreate(
        name="Luis",
        email="luis@finca.co",
        role="farmer",
        password=PASSWORD,
        farm_ids=["finca-uts", "finca-dos", "finca-uts"],
    )
    assert repeated.farm_ids == ["finca-uts", "finca-dos"]


def test_created_farmer_sees_its_farms_from_the_start(session):
    service = AuthService(session)
    farm(session)
    farm(session, "finca-dos")
    farm(session, "finca-tres")
    data = new_user().model_copy(update={"farm_ids": ["finca-dos", "finca-uts"]})
    luis = service.create_user(data)
    visible = [item.mqtt_farm_id for item in service.visible_farms(luis)]
    assert sorted(visible) == ["finca-dos", "finca-uts"]
    assert service.assigned_farms([luis.id]) == {luis.id: ["finca-dos", "finca-uts"]}


def test_an_unknown_farm_creates_nothing(session):
    service = AuthService(session)
    farm(session)
    data = new_user().model_copy(update={"farm_ids": ["finca-uts", "no-existe"]})
    with pytest.raises(FarmNotFoundError):
        service.create_user(data)
    assert session.scalar(select(User)) is None
    assert session.scalar(select(FarmUser)) is None


def test_farms_of_a_farmer_are_replaced_and_the_old_ones_stop_being_visible(session):
    service = AuthService(session)
    for public_id in ("finca-uts", "finca-dos", "finca-tres"):
        farm(session, public_id)
    luis = service.create_user(new_user())
    update = UserFarmsUpdate(farm_ids=["finca-tres", "finca-dos", "finca-tres"])
    assert service.set_farms(luis.id, update) == ["finca-dos", "finca-tres"]
    visible = sorted(item.mqtt_farm_id for item in service.visible_farms(luis))
    assert visible == ["finca-dos", "finca-tres"]


def test_farms_cannot_be_left_empty():
    with pytest.raises(ValidationError):
        UserFarmsUpdate(farm_ids=[])


def test_setting_farms_fails_without_changing_anything(session):
    service = AuthService(session)
    ana = admin(service)
    farm(session)
    luis = service.create_user(new_user())
    with pytest.raises(FarmNotFoundError):
        service.set_farms(luis.id, UserFarmsUpdate(farm_ids=["finca-uts", "no-existe"]))
    assert service.assigned_farms([luis.id]) == {luis.id: ["finca-uts"]}
    with pytest.raises(AdminFarmsError):
        service.set_farms(ana.id, UserFarmsUpdate(farm_ids=["finca-uts"]))
    assert service.assigned_farms([ana.id]) == {ana.id: []}
    with pytest.raises(UserNotFoundError):
        service.set_farms(uuid.UUID(int=0), UserFarmsUpdate(farm_ids=["finca-uts"]))


def test_a_disabled_user_gets_no_farms_back(session):
    service = AuthService(session)
    farm(session)
    luis = service.create_user(new_user())
    session.get(User, luis.id).status = "disabled"
    session.commit()
    with pytest.raises(UserNotFoundError):
        service.set_farms(luis.id, UserFarmsUpdate(farm_ids=["finca-uts"]))


def test_created_user_email_must_be_new(session):
    service = AuthService(session)
    admin(service)
    with pytest.raises(DuplicateUserError):
        service.create_user(new_user("ANA@finca.co"))


def test_list_hides_disabled_users_and_sorts_by_name(session):
    service = AuthService(session)
    admin(service)
    farm(session)
    zoe = service.create_user(new_user("zoe@finca.co", name="Zoe"))
    service.create_user(new_user("beto@finca.co", name="Beto"))
    session.get(User, zoe.id).status = "disabled"
    session.commit()
    assert [user.name for user in service.list_users()] == ["Ana Pérez", "Beto"]


def test_names_of_authors_include_disabled_users(session):
    # Una orden de riego manual conserva a su autor aunque la cuenta se desactive (P-27).
    service = AuthService(session)
    farm(session)
    zoe = service.create_user(new_user("zoe@finca.co", name="Zoe"))
    session.get(User, zoe.id).status = "disabled"
    session.commit()
    unknown = uuid.uuid4()
    assert service.user_names([zoe.id, zoe.id, unknown]) == {zoe.id: "Zoe"}


def test_removing_a_user_without_history_deletes_it_and_its_farm_access(session):
    service = AuthService(session)
    admin(service)
    farm(session)
    luis = service.create_user(new_user())
    assert service.remove_user(luis.id) == "deleted"
    assert session.get(User, luis.id) is None
    assert session.scalar(select(FarmUser)) is None


def test_removing_a_user_with_history_disables_it_and_keeps_the_history(session):
    history_probe.create(session.connection())
    service = AuthService(session)
    admin(service)
    farm(session)
    luis = service.create_user(new_user())
    session.execute(insert(history_probe).values(user_id=luis.id))
    session.commit()
    assert service.remove_user(luis.id) == "disabled"
    stored = session.get(User, luis.id)
    assert (stored.status, stored.password_hash) == ("disabled", None)
    assert session.scalar(select(FarmUser)) is None
    assert session.scalar(select(history_probe.c.user_id)) == luis.id
    assert service.authenticate("luis@finca.co", PASSWORD) is None
    with pytest.raises(UserNotFoundError):
        service.remove_user(luis.id)
    with pytest.raises(DuplicateUserError):
        service.create_user(new_user())


def test_the_last_active_admin_cannot_be_removed(session):
    service = AuthService(session)
    ana = admin(service)
    invited_admin = service.create_user(new_user("eva@finca.co", role="admin"))
    with pytest.raises(LastAdminError):
        service.remove_user(ana.id)
    assert service.remove_user(invited_admin.id) == "deleted"
    second = admin(service, "otro@finca.co")
    assert service.remove_user(ana.id) == "deleted"
    with pytest.raises(LastAdminError):
        service.remove_user(second.id)


def test_removing_an_unknown_user_fails(session):
    with pytest.raises(UserNotFoundError):
        AuthService(session).remove_user(uuid.UUID(int=0))


def test_an_admin_edits_name_and_email_and_the_rest_stays(session):
    farm(session)
    service = AuthService(session)
    created = service.create_user(new_user())
    edited = service.update_user(
        created.id, UserUpdate(name="Persona editada", email=" Nuevo@Finca.CO ")
    )
    assert (edited.name, edited.email, edited.role) == (
        "Persona editada",
        "nuevo@finca.co",
        "farmer",
    )
    assert service.assigned_farms([created.id])[created.id] == ["finca-uts"]


def test_an_update_needs_something_to_change():
    with pytest.raises(ValidationError, match="nada que cambiar"):
        UserUpdate()


def test_the_new_email_cannot_belong_to_another_user(session):
    farm(session)
    service = AuthService(session)
    admin(service)
    created = service.create_user(new_user())
    with pytest.raises(DuplicateUserError):
        service.update_user(created.id, UserUpdate(email="ANA@finca.co"))
    # El suyo propio, aunque cambie de mayúsculas, no es un duplicado.
    assert (
        service.update_user(created.id, UserUpdate(email="LUIS@finca.co")).email == "luis@finca.co"
    )


def test_promoting_a_farmer_to_admin_drops_its_farms(session):
    farm(session)
    service = AuthService(session)
    created = service.create_user(new_user())
    promoted = service.update_user(created.id, UserUpdate(role="admin"))
    assert promoted.role == "admin"
    assert service.assigned_farms([created.id])[created.id] == []
    with pytest.raises(AdminFarmsError):
        service.update_user(created.id, UserUpdate(farm_ids=["finca-uts"]))


def test_demoting_an_admin_needs_farms_and_another_active_admin(session):
    farm(session)
    service = AuthService(session)
    only = admin(service)
    with pytest.raises(LastAdminError):
        service.update_user(only.id, UserUpdate(role="farmer", farm_ids=["finca-uts"]))
    other = admin(service, "otro@finca.co")
    with pytest.raises(FarmsRequiredError):
        service.update_user(other.id, UserUpdate(role="farmer"))
    demoted = service.update_user(other.id, UserUpdate(role="farmer", farm_ids=["finca-uts"]))
    assert demoted.role == "farmer"
    assert service.assigned_farms([other.id])[other.id] == ["finca-uts"]


def test_a_failed_update_changes_nothing(session):
    farm(session)
    service = AuthService(session)
    created = service.create_user(new_user())
    with pytest.raises(FarmNotFoundError):
        service.update_user(created.id, UserUpdate(name="Otro nombre", farm_ids=["finca-x"]))
    session.expire_all()
    assert service.get_user_by_email("luis@finca.co").name == "Luis"


def test_a_disabled_or_unknown_user_cannot_be_edited(session):
    service = AuthService(session)
    admin(service)
    with pytest.raises(UserNotFoundError):
        service.update_user(uuid.UUID(int=0), UserUpdate(name="Nadie"))


# Técnico de mantenimiento [PROVISIONAL]: ve todas las fincas como un admin, pero no es admin.


def test_a_technician_sees_every_farm_without_assignment(session):
    service = AuthService(session)
    for public_id in ("finca-uts", "finca-dos"):
        farm(session, public_id)
    tecnico = service.create_user(new_user("tec@finca.co", role="technician"))
    assert (tecnico.role, tecnico.status) == ("technician", "invited")
    visible = service.visible_farms(tecnico)
    assert {item.mqtt_farm_id for item in visible} == {"finca-uts", "finca-dos"}
    assert all(service.can_access_farm(tecnico, item.id) for item in visible)
    assert service.assigned_farms([tecnico.id]) == {tecnico.id: []}
    with pytest.raises(AmbiguousFarmError):
        service.visible_farm(tecnico, None)


def test_a_technician_takes_no_farms(session):
    with pytest.raises(ValidationError, match="técnico de mantenimiento ve todas"):
        UserCreate(
            name="Tec",
            email="tec@finca.co",
            role="technician",
            password=PASSWORD,
            farm_ids=["finca-uts"],
        )
    service = AuthService(session)
    farm(session)
    tecnico = service.create_user(new_user("tec@finca.co", role="technician"))
    with pytest.raises(AdminFarmsError, match="técnico"):
        service.set_farms(tecnico.id, UserFarmsUpdate(farm_ids=["finca-uts"]))
    with pytest.raises(AdminFarmsError, match="técnico"):
        service.update_user(tecnico.id, UserUpdate(farm_ids=["finca-uts"]))
    assert service.assigned_farms([tecnico.id]) == {tecnico.id: []}


def test_a_farmer_turned_technician_drops_its_farms_and_back_needs_them(session):
    farm(session)
    service = AuthService(session)
    luis = service.create_user(new_user())
    tecnico = service.update_user(luis.id, UserUpdate(role="technician"))
    assert tecnico.role == "technician"
    assert service.assigned_farms([luis.id])[luis.id] == []
    with pytest.raises(FarmsRequiredError):
        service.update_user(luis.id, UserUpdate(role="farmer"))
    again = service.update_user(luis.id, UserUpdate(role="farmer", farm_ids=["finca-uts"]))
    assert again.role == "farmer"
    assert service.assigned_farms([luis.id])[luis.id] == ["finca-uts"]


def test_a_technician_does_not_count_as_an_admin(session):
    service = AuthService(session)
    only = admin(service)
    tecnico = service.create_user(new_user("tec@finca.co", role="technician"))
    session.get(User, tecnico.id).status = "active"
    session.commit()
    # Un técnico activo no reemplaza al último admin: ni bajarlo a técnico ni quitarlo.
    with pytest.raises(LastAdminError):
        service.update_user(only.id, UserUpdate(role="technician"))
    with pytest.raises(LastAdminError):
        service.remove_user(only.id)
    other = admin(service, "otro@finca.co")
    assert service.update_user(other.id, UserUpdate(role="technician")).role == "technician"
    assert service.update_user(tecnico.id, UserUpdate(role="admin")).role == "admin"
