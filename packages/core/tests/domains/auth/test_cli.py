import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from avonitor_core.domains.auth import cli, passwords
from avonitor_core.domains.auth.models import User


@pytest.fixture(autouse=True)
def isolated(monkeypatch, session):
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    monkeypatch.setattr(cli, "SessionLocal", sessionmaker(bind=session.get_bind()))


def typed(monkeypatch, *answers: str) -> None:
    replies = iter(answers)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: next(replies))


def test_creates_the_admin(monkeypatch, session, capsys):
    typed(monkeypatch, "frase de prueba larga", "frase de prueba larga")
    assert cli.main(["--name", "Ana", "--email", "Ana@Finca.co"]) == 0
    assert session.scalar(select(User.email)) == "ana@finca.co"
    assert "frase de prueba" not in capsys.readouterr().out


def test_mismatched_passwords_create_nothing(monkeypatch, session):
    typed(monkeypatch, "frase de prueba larga", "otra frase distinta")
    assert cli.main(["--name", "Ana", "--email", "ana@finca.co"]) == 1
    assert session.scalar(select(User.id)) is None


def test_short_password_is_not_printed(monkeypatch, capsys):
    typed(monkeypatch, "corta", "corta")
    assert cli.main(["--name", "Ana", "--email", "ana@finca.co"]) == 1
    assert "corta" not in capsys.readouterr().err


def test_repeated_email_fails(monkeypatch):
    typed(monkeypatch, *["frase de prueba larga"] * 4)
    assert cli.main(["--name", "Ana", "--email", "ana@finca.co"]) == 0
    assert cli.main(["--name", "Ana", "--email", "ANA@finca.co"]) == 1
