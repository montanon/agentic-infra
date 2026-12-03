"""Acceptance tests for ICK-11: marking an item as done (backend).

Written first, before the implementation, as the swarm's definition of done for the
backend layer. They exercise the service, the model default and the HTTP surface.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services import items


def _create(client: TestClient, name: str = "thing") -> int:
    response = client.post("/api/items", json={"name": name})
    assert response.status_code == 201
    return int(response.json()["id"])


def test_new_item_defaults_to_not_done(client: TestClient) -> None:
    created = client.post("/api/items", json={"name": "thing"})
    assert created.status_code == 201
    assert created.json()["done"] is False


def test_list_includes_done_field_for_every_item(client: TestClient) -> None:
    _create(client, "a")
    _create(client, "b")
    listed = client.get("/api/items").json()
    assert len(listed) == 2
    assert all(isinstance(i["done"], bool) for i in listed)


def test_patch_marks_item_done_and_persists(client: TestClient) -> None:
    item_id = _create(client)
    patched = client.patch(f"/api/items/{item_id}", json={"done": True})
    assert patched.status_code == 200
    assert patched.json()["done"] is True
    # Survives a reload: a fresh GET still shows it done.
    reloaded = next(i for i in client.get("/api/items").json() if i["id"] == item_id)
    assert reloaded["done"] is True


def test_patch_can_mark_item_not_done(client: TestClient) -> None:
    item_id = _create(client)
    client.patch(f"/api/items/{item_id}", json={"done": True})
    patched = client.patch(f"/api/items/{item_id}", json={"done": False})
    assert patched.status_code == 200
    assert patched.json()["done"] is False


def test_patch_unknown_id_returns_404(client: TestClient) -> None:
    assert client.patch("/api/items/999999", json={"done": True}).status_code == 404


def test_patch_without_boolean_done_returns_422(client: TestClient) -> None:
    item_id = _create(client)
    assert client.patch(f"/api/items/{item_id}", json={}).status_code == 422
    assert client.patch(f"/api/items/{item_id}", json={"done": "yes"}).status_code == 422


def test_service_set_item_done_updates_and_returns(session: Session) -> None:
    item = items.create_item(session, "thing")
    updated = items.set_item_done(session, item.id, True)
    assert updated.done is True


def test_service_set_item_done_unknown_id_raises(session: Session) -> None:
    with pytest.raises(items.ItemNotFoundError):
        items.set_item_done(session, 999999, True)
