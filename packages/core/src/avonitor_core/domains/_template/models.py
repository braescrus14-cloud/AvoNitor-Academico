from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base, TimestampMixin


class Example(TimestampMixin, Base):
    __tablename__ = "examples"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
