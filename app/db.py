"""Employee data layer.

Production path (docker-compose): Postgres via DATABASE_URL.
Zero-setup local path: SQLite seeded with the same schema/data, so the demo
and tests run anywhere with no Docker and no credentials. All employees are
fictional sample data.
"""
import os
import sqlite3

EMPLOYEES = [
    # id, name, department, manager, leave_total, leave_used, sick_used
    ("E101", "Ananya Rao", "Engineering", "Vikram Shah", 24, 9, 2),
    ("E102", "Rahul Mehta", "Data", "Priya Nair", 24, 7, 1),
    ("E103", "Sneha Iyer", "Design", "Priya Nair", 24, 12, 3),
    ("E104", "Arjun Patel", "Engineering", "Vikram Shah", 24, 4, 0),
    ("E105", "Kavya Reddy", "HR", "Meera Joshi", 24, 15, 4),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS employees (
    employee_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    manager TEXT NOT NULL,
    leave_total INTEGER NOT NULL,
    leave_used INTEGER NOT NULL,
    sick_used INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    employee_id TEXT,
    category TEXT,
    description TEXT,
    status TEXT DEFAULT 'open'
);
"""


class EmployeeDB:
    """Same query interface over Postgres (if DATABASE_URL set) or SQLite."""

    def __init__(self, database_url: str | None = None):
        self.database_url = database_url or os.getenv("DATABASE_URL")
        self.pg = None
        if self.database_url:
            import psycopg2  # only needed in Docker/Postgres mode
            self.pg = psycopg2.connect(self.database_url)
            self._init_pg()
        else:
            self.conn = sqlite3.connect(":memory:", check_same_thread=False)
            self.conn.executescript(SCHEMA)
            self.conn.executemany("INSERT INTO employees VALUES (?,?,?,?,?,?,?)", EMPLOYEES)
            self.conn.commit()
        self._ticket_seq = 1000

    def _init_pg(self):
        with self.pg.cursor() as cur:
            cur.execute(SCHEMA)
            cur.execute("SELECT COUNT(*) FROM employees")
            if cur.fetchone()[0] == 0:
                cur.executemany("INSERT INTO employees VALUES (%s,%s,%s,%s,%s,%s,%s)", EMPLOYEES)
        self.pg.commit()

    def _query_one(self, sql, params):
        if self.pg:
            with self.pg.cursor() as cur:
                cur.execute(sql.replace("?", "%s"), params)
                return cur.fetchone()
        return self.conn.execute(sql, params).fetchone()

    def get_employee(self, employee_id: str):
        row = self._query_one(
            "SELECT employee_id,name,department,manager,leave_total,leave_used,sick_used "
            "FROM employees WHERE employee_id=?", (employee_id.upper(),))
        if not row:
            return None
        keys = ["employee_id", "name", "department", "manager",
                "leave_total", "leave_used", "sick_used"]
        return dict(zip(keys, row))

    def get_leave_balance(self, employee_id: str):
        emp = self.get_employee(employee_id)
        if not emp:
            return None
        return {
            "employee_id": emp["employee_id"], "name": emp["name"],
            "leave_total": emp["leave_total"], "leave_used": emp["leave_used"],
            "leave_remaining": emp["leave_total"] - emp["leave_used"],
            "sick_used": emp["sick_used"],
        }

    def create_ticket(self, employee_id: str, category: str, description: str):
        self._ticket_seq += 1
        ticket_id = f"TKT-{self._ticket_seq}"
        if self.pg:
            with self.pg.cursor() as cur:
                cur.execute("INSERT INTO tickets VALUES (%s,%s,%s,%s,'open')",
                            (ticket_id, employee_id, category, description))
            self.pg.commit()
        else:
            self.conn.execute("INSERT INTO tickets VALUES (?,?,?,?,'open')",
                              (ticket_id, employee_id, category, description))
            self.conn.commit()
        return {"ticket_id": ticket_id, "employee_id": employee_id,
                "category": category, "description": description, "status": "open"}
