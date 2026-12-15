"""Integrationstests gegen einen laufenden Evently-API-Server.

Voraussetzung: Server läuft (python app.py), Standard: http://localhost:5000
"""

import requests

from tests.conftest import TEST_PASSWORD, TIMEOUT

# ---------------------------------------------------------------------------
# Happy Paths
# ---------------------------------------------------------------------------


def test_health_endpoint_returns_healthy(base_url):
    response = requests.get(f"{base_url}/api/health", timeout=TIMEOUT)

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_register_user_creates_new_user(base_url, unique_username):
    response = requests.post(
        f"{base_url}/api/auth/register",
        json={"username": unique_username, "password": TEST_PASSWORD},
        timeout=TIMEOUT,
    )

    assert response.status_code == 201
    data = response.json()
    assert "user" in data
    assert data["user"]["username"] == unique_username
    assert "id" in data["user"]
    # Passwort/Hash darf nie in der Antwort auftauchen
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]


def test_login_returns_jwt_token(base_url, registered_user):
    response = requests.post(
        f"{base_url}/api/auth/login",
        json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        },
        timeout=TIMEOUT,
    )

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data.get("access_token"), str)
    assert data["access_token"].count(".") == 2  # JWT-Format header.payload.signature
    assert data["user"]["username"] == registered_user["username"]


def test_create_public_event_requires_auth_and_succeeds_with_token(base_url, auth_headers):
    payload = {
        "title": "Python Meetup",
        "description": "Monthly Python developer meetup",
        "date": "2027-01-15T18:00:00",
        "location": "Tech Hub, Room 101",
        "capacity": 50,
        "is_public": True,
    }

    response = requests.post(
        f"{base_url}/api/events", json=payload, headers=auth_headers, timeout=TIMEOUT
    )

    assert response.status_code == 201
    event = response.json()
    assert event["title"] == payload["title"]
    assert event["description"] == payload["description"]
    assert event["date"] == payload["date"]
    assert event["location"] == payload["location"]
    assert event["capacity"] == payload["capacity"]
    assert event["is_public"] is True
    assert event["requires_admin"] is False
    assert isinstance(event["id"], int)


def test_rsvp_to_public_event_without_auth_succeeds(base_url, create_event):
    event = create_event(is_public=True)

    response = requests.post(
        f"{base_url}/api/rsvps/event/{event['id']}",
        json={"attending": True},
        timeout=TIMEOUT,
    )

    assert response.status_code == 201
    rsvp = response.json()
    assert rsvp["event_id"] == event["id"]
    assert rsvp["attending"] is True
    assert rsvp["user_id"] is None  # anonymes RSVP


# ---------------------------------------------------------------------------
# Fehler- / Randfälle
# ---------------------------------------------------------------------------


def test_register_duplicate_username_returns_400(base_url, registered_user):
    response = requests.post(
        f"{base_url}/api/auth/register",
        json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        },
        timeout=TIMEOUT,
    )

    assert response.status_code == 400
    assert response.json()["error"] == "Username already exists"


def test_create_event_without_auth_returns_401(base_url):
    response = requests.post(
        f"{base_url}/api/events",
        json={"title": "No Auth Event", "date": "2027-01-15T18:00:00"},
        timeout=TIMEOUT,
    )

    assert response.status_code == 401
    # Flask-JWT-Extended liefert {"msg": "Missing Authorization Header"}
    assert "msg" in response.json()


def test_rsvp_to_non_public_event_without_auth_returns_401(base_url, create_event):
    event = create_event(is_public=False)

    response = requests.post(
        f"{base_url}/api/rsvps/event/{event['id']}",
        json={"attending": True},
        timeout=TIMEOUT,
    )

    assert response.status_code == 401
    assert response.json()["error"] == "Authentication required for this event"


def test_login_with_wrong_password_returns_401(base_url, registered_user):
    response = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": registered_user["username"], "password": "definitely-wrong"},
        timeout=TIMEOUT,
    )

    assert response.status_code == 401
    assert response.json()["error"] == "Invalid credentials"
    assert "access_token" not in response.json()


def test_create_event_with_invalid_date_returns_400(base_url, auth_headers):
    response = requests.post(
        f"{base_url}/api/events",
        json={"title": "Bad Date", "date": "15.01.2027 18:00"},
        headers=auth_headers,
        timeout=TIMEOUT,
    )

    assert response.status_code == 400
    assert "Invalid date format" in response.json()["error"]
