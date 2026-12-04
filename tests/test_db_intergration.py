
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.database import get_session
from app.db_models import Base, MachineDB
from app.main import app


@pytest.fixture
def db_client():
    test_url = os.getenv("TEST_DATABASE_URL")

    if not test_url:
        pytest.fail("Brak TEST_DATABASE_URL")

    if make_url(test_url).database != "mes_test":
        pytest.fail("Testy muszą używać bazy mes_test")

    test_engine = create_engine(test_url)
    Base.metadata.create_all(bind=test_engine)

    with Session(test_engine) as session:
        session.execute(delete(MachineDB))

        session.add_all([
            MachineDB(
                id=1,
                name="CNC-01",
                status="running"
            ),
            MachineDB(
                id=2,
                name="CNC-02",
                status="stopped"
            ),
            MachineDB(
                id=3,
                name="PRESS-01",
                status="maintenance"
            )
        ])

        session.commit()

    def get_test_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session

    try:
        with TestClient(app) as client:
            yield client

    finally:
        app.dependency_overrides.pop(get_session, None)

        with Session(test_engine) as session:
            session.execute(delete(MachineDB))
            session.commit()

        test_engine.dispose()


def test_get_db_machines(db_client):
    response = db_client.get("/db/machines")

    assert response.status_code == 200

    machines = response.json()

    assert len(machines) == 3
    assert machines[0]["name"] == "CNC-01"
    assert machines[1]["status"] == "stopped"
