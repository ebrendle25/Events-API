"""Unit-Tests: reine Modell-Logik, kein HTTP, keine Datenbank.

Ein User-Objekt wird nur im Speicher erzeugt (nie zu db.session hinzugefügt),
daher wird weder App-Kontext noch Datenbank benötigt.
"""

from models import User


def test_user_password_hashing_behaves_correctly():
    user = User(username="alice")
    user.set_password("correct-horse")

    # Passwort wird nicht im Klartext gespeichert
    assert user.password_hash is not None
    assert user.password_hash != "correct-horse"

    # Richtiges Passwort wird akzeptiert, falsches abgelehnt
    assert user.check_password("correct-horse") is True
    assert user.check_password("wrong-password") is False


def test_same_password_produces_different_hashes():
    """Salting: gleiche Passwörter ergeben unterschiedliche Hashes."""
    user_a = User(username="a")
    user_b = User(username="b")
    user_a.set_password("same-password")
    user_b.set_password("same-password")

    assert user_a.password_hash != user_b.password_hash
