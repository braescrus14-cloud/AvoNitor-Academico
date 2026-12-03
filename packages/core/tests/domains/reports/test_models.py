"""Restricciones de las tablas de reportes: la base es la segunda barrera tras el servicio."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.reports.models import Report, ReportNode

START = datetime(2026, 11, 10, tzinfo=UTC)


@pytest.fixture
def author(session, monkeypatch):
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    data = AdminCreate(name="Ana", email="ana@finca.co", password="una frase larga")
    return AuthService(session).create_admin(data)


def report(author, **fields) -> Report:
    values = {
        "title": "Semana 46",
        "from_at": START,
        "to_at": START + timedelta(days=7),
        "status": "ready",
    }
    return Report(created_by=author.id, **{**values, **fields})


@pytest.mark.parametrize("fields", [{"to_at": START}, {"status": "listo"}])
def test_a_report_needs_a_forward_period_and_a_known_status(session, author, fields):
    session.add(report(author, **fields))
    with pytest.raises(IntegrityError):
        session.commit()


def test_a_report_node_must_exist(session, author):
    saved = report(author)
    session.add(saved)
    session.commit()
    session.add(ReportNode(report_id=saved.id, node_id=uuid.uuid4()))
    with pytest.raises(IntegrityError):
        session.commit()
