
import os
import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, abort

app = Flask(__name__)
app.config["DB_PATH"] = os.getenv("DB_PATH", "data/hr.db")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "local-development")


def get_db():
    path = Path(app.config["DB_PATH"])
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    with closing(get_db()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                hire_date TEXT NOT NULL,
                department_id INTEGER NOT NULL,
                position_id INTEGER NOT NULL,
                FOREIGN KEY (department_id) REFERENCES departments(id),
                FOREIGN KEY (position_id) REFERENCES positions(id)
            );
        """)


@app.route("/")
def index():
    with closing(get_db()) as db:
        employees = db.execute("""
            SELECT e.*, d.name AS department, p.name AS position
            FROM employees e
            JOIN departments d ON e.department_id = d.id
            JOIN positions p ON e.position_id = p.id
            ORDER BY e.id DESC
        """).fetchall()

        departments = db.execute(
            "SELECT * FROM departments ORDER BY name"
        ).fetchall()

        positions = db.execute(
            "SELECT * FROM positions ORDER BY name"
        ).fetchall()

    return render_template(
        "index.html",
        employees=employees,
        departments=departments,
        positions=positions,
        editing=None,
        error=request.args.get("error")
    )


@app.post("/departments")
def add_department():
    name = request.form.get("name", "").strip()

    if not name:
        return redirect(url_for("index", error="Введите название подразделения"))

    try:
        with closing(get_db()) as db, db:
            db.execute(
                "INSERT INTO departments (name) VALUES (?)",
                (name,)
            )
        app.logger.info("Department added")
    except sqlite3.IntegrityError:
        return redirect(url_for("index", error="Подразделение уже существует"))

    return redirect(url_for("index"))


@app.post("/positions")
def add_position():
    name = request.form.get("name", "").strip()

    if not name:
        return redirect(url_for("index", error="Введите название должности"))

    try:
        with closing(get_db()) as db, db:
            db.execute(
                "INSERT INTO positions (name) VALUES (?)",
                (name,)
            )
        app.logger.info("Position added")
    except sqlite3.IntegrityError:
        return redirect(url_for("index", error="Должность уже существует"))

    return redirect(url_for("index"))


def employee_data():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    hire_date = request.form.get("hire_date", "").strip()
    department_id = request.form.get("department_id", "")
    position_id = request.form.get("position_id", "")

    if not all([full_name, email, hire_date, department_id, position_id]):
        raise ValueError("Заполните все поля")

    if "@" not in email:
        raise ValueError("Некорректная электронная почта")

    date.fromisoformat(hire_date)

    return (
        full_name,
        email,
        hire_date,
        int(department_id),
        int(position_id)
    )


@app.post("/employees")
def add_employee():
    try:
        values = employee_data()

        with closing(get_db()) as db, db:
            db.execute("""
                INSERT INTO employees
                (full_name, email, hire_date, department_id, position_id)
                VALUES (?, ?, ?, ?, ?)
            """, values)

        app.logger.info("Employee added")

    except ValueError:
        return redirect(url_for("index", error="Проверьте введенные данные"))

    except sqlite3.IntegrityError:
        return redirect(url_for("index", error="Ошибка сохранения сотрудника"))

    return redirect(url_for("index"))


@app.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
def edit_employee(employee_id):
    with closing(get_db()) as db:
        employee = db.execute(
            "SELECT * FROM employees WHERE id = ?",
            (employee_id,)
        ).fetchone()

        if employee is None:
            abort(404)

        if request.method == "POST":
            try:
                values = employee_data()

                with db:
                    db.execute("""
                        UPDATE employees
                        SET full_name = ?, email = ?, hire_date = ?,
                            department_id = ?, position_id = ?
                        WHERE id = ?
                    """, values + (employee_id,))

                app.logger.info("Employee updated")
                return redirect(url_for("index"))

            except (ValueError, sqlite3.IntegrityError):
                return redirect(url_for("index", error="Ошибка изменения данных"))

        departments = db.execute(
            "SELECT * FROM departments ORDER BY name"
        ).fetchall()

        positions = db.execute(
            "SELECT * FROM positions ORDER BY name"
        ).fetchall()

        return render_template(
            "index.html",
            employees=[],
            departments=departments,
            positions=positions,
            editing=employee,
            error=None
        )


@app.post("/employees/<int:employee_id>/delete")
def delete_employee(employee_id):
    with closing(get_db()) as db, db:
        result = db.execute(
            "DELETE FROM employees WHERE id = ?",
            (employee_id,)
        )

        if result.rowcount == 0:
            abort(404)

    app.logger.info("Employee deleted")
    return redirect(url_for("index"))


@app.route("/health")
def health():
    try:
        with closing(get_db()) as db:
            db.execute("SELECT 1").fetchone()

        return {"status": "ok"}, 200

    except sqlite3.Error:
        return {"status": "error"}, 503


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
