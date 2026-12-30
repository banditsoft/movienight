"""Tests for the Movie Night Picker group poll, auto-spin, and history."""
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import PickerRound, User, utcnow
from tests.conftest import login_headers


def _create_online_member(client: TestClient, session: Session, admin_headers: dict, email: str, name: str) -> tuple[dict, dict]:
    inv = client.post("/api/invites", json={"display_name": name, "email": email}, headers=admin_headers)
    assert inv.status_code == 201
    token = inv.json()["token"]
    reg = client.post(
        "/api/auth/register",
        json={"token": token, "display_name": name, "password": "memberpassword123"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    # Ensure member counts as online
    hb = client.post("/api/auth/heartbeat", headers=headers)
    assert hb.status_code == 200
    return reg.json()["user"], headers


def test_picker_full_group_flow_and_history(client: TestClient, session: Session, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    client.post("/api/auth/heartbeat", headers=alex)

    # Single online user cannot start a group poll
    blocked = client.post("/api/picker/start", headers=alex)
    assert blocked.status_code == 400

    # Add second online member
    _sam_user, sam = _create_online_member(client, session, alex, "sam@example.com", "Sam")

    # Add two movies
    m1 = client.post("/api/movies", json={"title": "Dune", "release_year": 2021}, headers=alex).json()["id"]
    m2 = client.post("/api/movies", json={"title": "Arrival", "release_year": 2016}, headers=sam).json()["id"]

    # Non-admin cannot change max nominations
    assert client.put("/api/picker/settings", json={"max_nominations": 2}, headers=sam).status_code == 403
    assert client.put("/api/picker/settings", json={"max_nominations": 2}, headers=alex).status_code == 200
    assert client.get("/api/picker/settings", headers=sam).json()["max_nominations"] == 2
    # Reset back to 1
    assert client.put("/api/picker/settings", json={"max_nominations": 1}, headers=alex).status_code == 200

    # Start poll (starter auto-joined)
    started = client.post("/api/picker/start", headers=alex)
    assert started.status_code == 201
    state = started.json()
    assert state["active_round"]["status"] == "open"
    assert len(state["active_round"]["participants"]) == 1

    # Non-joined user cannot nominate yet
    assert client.post("/api/picker/nominate", json={"movie_id": m2}, headers=sam).status_code == 403

    # Sam joins explicitly
    joined = client.post("/api/picker/join", headers=sam)
    assert joined.status_code == 200
    assert len(joined.json()["active_round"]["participants"]) == 2

    # Cannot mark ready with 0 nominations
    assert client.post("/api/picker/ready", json={"ready": True}, headers=alex).status_code == 400

    # Alex nominates Dune, cannot exceed limit of 1
    nom_a = client.post("/api/picker/nominate", json={"movie_id": m1}, headers=alex)
    assert nom_a.status_code == 200
    assert client.post("/api/picker/nominate", json={"movie_id": m2}, headers=alex).status_code == 400

    # Alex marks ready; poll stays open until Sam is ready
    r1 = client.post("/api/picker/ready", json={"ready": True}, headers=alex)
    assert r1.status_code == 200
    assert r1.json()["active_round"]["status"] == "open"

    # Sam nominates Arrival and marks ready -> triggers synchronized auto-spin
    assert client.post("/api/picker/nominate", json={"movie_id": m2}, headers=sam).status_code == 200
    r2 = client.post("/api/picker/ready", json={"ready": True}, headers=sam)
    assert r2.status_code == 200
    spinning = r2.json()["active_round"]
    assert spinning["status"] == "spinning"
    assert spinning["winner_index"] in (0, 1)
    assert spinning["winner_movie"]["id"] in (m1, m2)
    round_id = spinning["id"]

    # Fast-forward spin_started_at so state finalizes to completed
    db_round = session.get(PickerRound, round_id)
    assert db_round is not None
    db_round.spin_started_at = utcnow() - timedelta(seconds=10)
    session.add(db_round)
    session.commit()

    done = client.get("/api/picker/state", headers=alex).json()
    assert done["active_round"] is None
    assert done["last_completed_round"]["id"] == round_id
    assert len(done["history"]) == 1
    assert done["history"][0]["movie"]["id"] in (m1, m2)

    # Non-admin cannot delete or clear history
    assert client.delete(f"/api/picker/history/{round_id}", headers=sam).status_code == 403
    assert client.delete("/api/picker/history", headers=sam).status_code == 403

    # Admin deletes individual history entry
    after_del = client.delete(f"/api/picker/history/{round_id}", headers=alex)
    assert after_del.status_code == 200
    assert after_del.json()["history"] == []
    assert after_del.json()["last_completed_round"] is None


def test_picker_leave_and_nomination_removal_resets_ready(client: TestClient, session: Session, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    client.post("/api/auth/heartbeat", headers=alex)
    _sam_user, sam = _create_online_member(client, session, alex, "sam2@example.com", "Sam")
    m1 = client.post("/api/movies", json={"title": "Alien", "release_year": 1979}, headers=alex).json()["id"]

    assert client.post("/api/picker/start", headers=alex).status_code == 201
    assert client.post("/api/picker/join", headers=sam).status_code == 200
    nom_resp = client.post("/api/picker/nominate", json={"movie_id": m1}, headers=alex)
    nom_id = nom_resp.json()["active_round"]["nominations"][0]["id"]
    assert client.post("/api/picker/ready", json={"ready": True}, headers=alex).status_code == 200

    # Removing last nomination automatically resets ready -> False
    removed = client.delete(f"/api/picker/nominations/{nom_id}", headers=alex).json()
    alex_p = next(p for p in removed["active_round"]["participants"] if p["user"]["display_name"] == "Alex")
    assert alex_p["ready"] is False
    assert alex_p["nomination_count"] == 0

    # Leaving cancels empty open round once both leave
    assert client.post("/api/picker/leave", headers=sam).status_code == 200
    after_all_left = client.post("/api/picker/leave", headers=alex).json()
    assert after_all_left["active_round"] is None
