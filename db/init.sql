-- Seed schema/data for Postgres (docker-compose). Fictional sample employees only.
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
INSERT INTO employees VALUES
    ('E101','Ananya Rao','Engineering','Vikram Shah',24,9,2),
    ('E102','Rahul Mehta','Data','Priya Nair',24,7,1),
    ('E103','Sneha Iyer','Design','Priya Nair',24,12,3),
    ('E104','Arjun Patel','Engineering','Vikram Shah',24,4,0),
    ('E105','Kavya Reddy','HR','Meera Joshi',24,15,4)
ON CONFLICT (employee_id) DO NOTHING;
