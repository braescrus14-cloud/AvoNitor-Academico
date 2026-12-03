import pytest
from pydantic import ValidationError

from avonitor_core.domains._template.schemas import ExampleCreate


def test_rejects_empty_name():
    with pytest.raises(ValidationError):
        ExampleCreate(name="")
