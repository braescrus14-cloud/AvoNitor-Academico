import pytest

from avonitor_api.errors import reason, spanish_message


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            {"type": "missing", "loc": ("body", "name"), "msg": "Field required"},
            "Nombre: es obligatorio",
        ),
        (
            {
                "type": "less_than_equal",
                "loc": ("body", "duration_s"),
                "msg": "",
                "ctx": {"le": 3600},
            },
            "Duración: debe ser menor o igual a 3600",
        ),
        (
            {
                "type": "datetime_parsing",
                "loc": ("query", "from"),
                "msg": "",
                "ctx": {"error": "x"},
            },
            "Desde: debe ser una fecha y hora válida",
        ),
        # Un campo sin nombre en pantalla se nombra como en la API.
        (
            {"type": "int_parsing", "loc": ("body", "read_interval_s"), "msg": ""},
            "read_interval_s: debe ser un número entero",
        ),
        # El cuerpo entero no tiene campo: solo el motivo.
        (
            {"type": "json_invalid", "loc": ("body", 1), "msg": "", "ctx": {"error": "x"}},
            "el cuerpo no es un JSON válido",
        ),
    ],
)
def test_message_names_the_field_and_the_reason_in_spanish(error, expected):
    assert spanish_message(error) == expected


def test_own_validator_messages_are_kept_without_the_pydantic_prefix():
    # Los validadores del core ya escriben en español; con o sin `ctx` (reports relanza sin él).
    with_context = {
        "type": "value_error",
        "msg": "Value error, Hay features repetidas",
        "ctx": {"error": ValueError("Hay features repetidas")},
    }
    without_context = {
        "type": "value_error",
        "msg": "Value error, La fecha inicial debe ser anterior a la final",
    }
    assert reason(with_context) == "Hay features repetidas"
    assert reason(without_context) == "La fecha inicial debe ser anterior a la final"


def test_an_unknown_error_type_keeps_the_original_message():
    assert (
        reason({"type": "url_parsing", "msg": "Input should be a valid URL"})
        == "Input should be a valid URL"
    )


def test_without_the_limit_in_ctx_the_original_message_is_kept():
    error = {"type": "string_too_short", "msg": "String should have at least 1 character"}
    assert reason(error) == "String should have at least 1 character"


@pytest.mark.parametrize(
    ("field_type", "expected"),
    [("Value", "debe tener al menos 8 caracteres"), ("List", "debe tener al menos 8 elementos")],
)
def test_too_short_counts_characters_unless_it_is_a_collection(field_type, expected):
    # La contraseña es un SecretStr: Pydantic da `too_short`, como a una lista.
    error = {"type": "too_short", "msg": "", "ctx": {"field_type": field_type, "min_length": 8}}
    assert reason(error) == expected
