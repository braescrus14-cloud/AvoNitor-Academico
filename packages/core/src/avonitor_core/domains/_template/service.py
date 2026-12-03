from sqlalchemy.orm import Session

from .models import Example
from .repository import ExampleRepository
from .schemas import ExampleCreate, ExampleRead


class ExampleService:
    """Casos de uso del dominio. Lo llaman la API, el ingestor o una tarea programada."""

    def __init__(self, session: Session) -> None:
        self.repository = ExampleRepository(session)

    def list(self) -> list[ExampleRead]:
        return [ExampleRead.model_validate(e) for e in self.repository.list()]

    def create(self, data: ExampleCreate) -> ExampleRead:
        return ExampleRead.model_validate(self.repository.add(Example(name=data.name)))
