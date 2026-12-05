
import pytest
from contextlib import closing
from app import app, init_db, get_db


@pytest.fixture
def client(tmp_path):
    old_path = app.config["DB_PATH"]
    app.config["TESTING"] = True
    app.config["DB_PATH"] = str(tmp_path / "test.db")

    init_db()

    with app.test_client() as client:
        yield client

    app.config["DB_PATH"] = old_path
    app.config["TESTING"] = False


def create_employee(client):
    client.post("/departments", data={"name": "IT"})
    client.post("/positions", data={"name": "Developer"})

    return client.post("/employees", data={
        "full_name": "Test Employee",
        "email": "test@example.com",
        "hire_date": "2026-09-01",
        "department_id": 1,
        "position_id": 1
    })


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200


def test_add_department(client):
    client.post("/departments", data={"name": "Finance"})

    with closing(get_db()) as db:
        row = db.execute(
            "SELECT name FROM departments"
        ).fetchone()

    assert row["name"] == "Finance"


def test_add_position(client):
    client.post("/positions", data={"name": "Analyst"})

    with closing(get_db()) as db:
        row = db.execute(
            "SELECT name FROM positions"
        ).fetchone()

    assert row["name"] == "Analyst"


def test_add_employee(client):
    response = create_employee(client)

    assert response.status_code == 302

    with closing(get_db()) as db:
        row = db.execute(
            "SELECT full_name FROM employees"
        ).fetchone()

    assert row["full_name"] == "Test Employee"


def test_view_employees(client):
    create_employee(client)

    response = client.get("/")

    assert b"Test Employee" in response.data


def test_edit_employee(client):
    create_employee(client)

    client.post("/employees/1/edit", data={
        "full_name": "Updated Employee",
        "email": "updated@example.com",
        "hire_date": "2026-09-01",
        "department_id": 1,
        "position_id": 1
    })

    with closing(get_db()) as db:
        row = db.execute(
            "SELECT full_name FROM employees WHERE id = 1"
        ).fetchone()

    assert row["full_name"] == "Updated Employee"


def test_delete_employee(client):
    create_employee(client)

    client.post("/employees/1/delete")

    with closing(get_db()) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM employees"
        ).fetchone()[0]

    assert count == 0


def test_empty_employee(client):
    response = client.post("/employees", data={})

    assert response.status_code == 302
    assert "error=" in response.location

    with closing(get_db()) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM employees"
        ).fetchone()[0]

    assert count == 0


def test_invalid_reference(client):
    response = client.post("/employees", data={
        "full_name": "Invalid Employee",
        "email": "invalid@example.com",
        "hire_date": "2026-09-01",
        "department_id": 999,
        "position_id": 999
    })

    assert response.status_code == 302
    assert "error=" in response.location

    with closing(get_db()) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM employees"
        ).fetchone()[0]

    assert count == 0


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"
