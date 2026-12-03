from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Example


class ExampleRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self) -> list[Example]:
        return list(self.session.scalars(select(Example).order_by(Example.id)))

    def add(self, example: Example) -> Example:
        self.session.add(example)
        self.session.commit()
        self.session.refresh(example)
        return example
