
import os
from collections.abc import Generator

from sqlalchemy import create_engine, select
from sqlalchemy.orm import (
    Session,
)

from app.db_models import Base, MachineDB

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "Brak zmiennej środowiskowej DATABASE_URL"
    )

engine = create_engine(DATABASE_URL)

def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session

def main():
    Base.metadata.create_all(engine)

    machines_data = [
        (1, "CNC-01", "running"),
        (2, "CNC-02", "stopped"),
        (3, "PRESS-01", "maintenance"),
    ]

    session = get_session
    for machine_id, name, status in machines_data:

        existing = session.get(MachineDB, machine_id)

        if existing is None:
            machine = MachineDB(
                id=machine_id,
                name=name,
                status=status
            )

            session.add(machine)

    session.commit()

    print("Zapis danych zakończony.")

    with Session(engine) as session:
        statement = select(MachineDB).order_by(MachineDB.id)

        machines = session.scalars(statement).all()

        print("Maszyny odczytane z bazy:")

        for machine in machines:
            print(
                machine.id,
                machine.name,
                machine.status
            )


if __name__ == "__main__":
    main()
