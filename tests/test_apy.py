from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app import main
from app.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def restore_machines():
    original_machines = deepcopy(main.MACHINES)

    yield

    main.MACHINES[:] = original_machines


def test_list_machines():
    response = client.get("/machines")

    assert response.status_code == 200
    assert len(response.json()) == 3

def test_get_machine():
    response = client.get("/machines/1")

    assert response.status_code == 200
    assert response.json()["id"] == 1

def test_machine_not_found():
    response = client.get("/machines/999")

    assert response.status_code == 404

def test_invalid_machine_id():
    response = client.get("/machines/abc")

    assert response.status_code == 422

def test_alarms_found():
    response = client.get("/machines/1/alarms")

    assert response.status_code == 200
    
    alarms = response.json()

    assert len(alarms) > 0
    assert alarms[0]["machine_id"] == 1

def test_get_stopped_machines():
    response = client.get("/machines/stopped")

    assert response.status_code == 200

    stopped_machines = response.json()

    assert type(stopped_machines) == list
    assert "CNC-02" in stopped_machines

def test_get_machine_summary():
    response = client.get("/machines/1/summary")

    assert response.status_code == 200

    summary = response.json()

    assert isinstance(summary, dict)
    assert summary["machine_id"] == 1
    assert "alarm_count" in summary

def test_get_non_existable_machine_summary():
    response = client.get("/machines/999/summary")

    assert response.status_code == 404

def test_get_machines_without_alarms():
    response = client.get("/machines/3/summary")

    assert response.status_code == 200
    
    summary = response.json()

    assert summary["alarm_count"] == 0

@pytest.mark.parametrize(
    "machine_id, expected_count",
    [
        (1, 2),
        (2, 1),
        (3, 0),
    ]
)
def test_machine_alarm_count(machine_id, expected_count):
    response = client.get(f"/machines/{machine_id}/summary")

    assert response.status_code == 200
    assert response.json()["alarm_count"] == expected_count

@pytest.mark.parametrize(
    "machine_id, expected_count",
    [
        (1, 2),
        (2, 1),
        (3, 0),
    ]
)
def test_machine_alarms(machine_id, expected_count):
    response = client.get(f"/machines/{machine_id}/alarms")

    assert response.status_code == 200

    alarms = response.json()

    assert len(alarms) == expected_count
    assert all(
        alarm["machine_id"] == machine_id
        for alarm in alarms
    )

def test_alarms_for_non_existing_machine():
    response = client.get("/machines/999/alarms")

    assert response.status_code == 404

def test_created_machine_is_retrieved():
    new_machine = {
        "id": 5,
        "name": "CNC-04",
        "status": "stopped"
    }
    create_response = client.post("/machines", json=new_machine)
    assert create_response.status_code == 201

    get_response = client.get("/machines/5")

    assert get_response.status_code == 200
    assert get_response.json() == new_machine

@pytest.mark.parametrize(
    "machine_data, expected_status",
    [
        ({"id": -1, "name": "CNC-06", "status": "stopped"}, 422),
        ({"id": 1, "name": "CNC-06", "status": "stopped"}, 409),
        ({"id": 5, "name": "CNC-06", "status": "invalid_status"}, 422),
        ({"id": 5, "name": "", "status": "stopped"}, 422),
        ({"id": 5, "name": "CNC-06", "status": "stopped"}, 201),
    ]
)
def test_create_machine_scenarios(machine_data, expected_status):
    response = client.post("/machines", json=machine_data)

    assert response.status_code == expected_status

@pytest.mark.parametrize(
    "machine_id, new_status, expected_result",
    [
        (-1,"stopped", 404),
        (1,"invalid_status", 422),
        (1, "stopped", 200),
        (2, "running", 200),
        (999, "maintenance", 404),
    ]
)
def test_update_status(machine_id, new_status, expected_result):
    response = client.patch(f"/machines/{machine_id}/status", json={"status": new_status})

    assert response.status_code == expected_result

    if expected_result == 200:
        assert response.json()["status"] == new_status

        get_response = client.get(f"/machines/{machine_id}")

        assert get_response.status_code == 200
        assert get_response.json()["status"] == new_status

def test_invalid_status_does_not_change_machine():
    response = client.patch(
        "/machines/1/status",
        json={"status": "invalid_status"}
    )

    assert response.status_code == 422

    get_response = client.get("/machines/1")

    assert get_response.status_code == 200
    assert get_response.json()["status"] == "running"
