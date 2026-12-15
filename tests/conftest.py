"""Gemeinsame Fixtures für die Tests der Evently API.

Die Integrationstests brauchen einen laufenden Server (python app.py).
Basis-URL per Umgebungsvariable überschreibbar: EVENTS_API_BASE_URL.
"""

import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("EVENTS_API_BASE_URL", "http://localhost:5000").rstrip("/")
TIMEOUT = 5  # Sekunden pro Request
TEST_PASSWORD = "test-password-123"


@pytest.fixture(scope="session")
def base_url():
    """Basis-URL der API. Überspringt Integrationstests, wenn kein Server läuft."""
    try:
        requests.get(f"{BASE_URL}/api/health", timeout=TIMEOUT)
    except requests.exceptions.ConnectionError:
        pytest.skip(
            f"Events-API nicht erreichbar unter {BASE_URL} - "
            "starte zuerst den Server mit 'python app.py'."
        )
    return BASE_URL


@pytest.fixture
def unique_username():
    """Eindeutiger Benutzername pro Test (vermeidet Konflikte mit 'Username already exists')."""
    return f"testuser_{uuid.uuid4().hex[:12]}"


@pytest.fixture
def registered_user(base_url, unique_username):
    """Registriert einen neuen Benutzer und gibt Zugangsdaten + Antwort zurück."""
    payload = {"username": unique_username, "password": TEST_PASSWORD}
    response = requests.post(f"{base_url}/api/auth/register", json=payload, timeout=TIMEOUT)
    assert response.status_code == 201, response.text
    return {**payload, "user": response.json()["user"]}


@pytest.fixture
def auth_token(base_url, registered_user):
    """Registriert einen Benutzer, meldet ihn an und gibt das JWT zurück."""
    response = requests.post(
        f"{base_url}/api/auth/login",
        json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        },
        timeout=TIMEOUT,
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def create_event(base_url, auth_headers):
    """Factory-Fixture: legt ein Event an (authentifiziert) und gibt das JSON zurück."""

    def _create(**overrides):
        payload = {
            "title": f"Test Event {uuid.uuid4().hex[:6]}",
            "description": "Created by pytest",
            "date": "2027-03-15T18:00:00",
            "location": "Test Room",
            "is_public": True,
            "requires_admin": False,
        }
        payload.update(overrides)
        response = requests.post(
            f"{base_url}/api/events", json=payload, headers=auth_headers, timeout=TIMEOUT
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create
