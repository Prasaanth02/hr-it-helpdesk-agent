"""MCP tool definitions + implementations, shared by the MCP server and agent."""
from .db import EmployeeDB
from .guardrails import redact_pii

TOOLS = [
    {
        "name": "get_leave_balance",
        "description": "Get remaining/used leave days for an employee by ID (e.g. E102).",
        "inputSchema": {"type": "object",
                        "properties": {"employee_id": {"type": "string"}},
                        "required": ["employee_id"]},
    },
    {
        "name": "get_employee_profile",
        "description": "Get non-sensitive profile (name, department, manager) for an employee ID. No PII such as email/phone is stored or returned.",
        "inputSchema": {"type": "object",
                        "properties": {"employee_id": {"type": "string"}},
                        "required": ["employee_id"]},
    },
    {
        "name": "create_ticket",
        "description": "Create a mock IT/HR support ticket and return its ticket ID.",
        "inputSchema": {"type": "object",
                        "properties": {
                            "employee_id": {"type": "string"},
                            "category": {"type": "string"},
                            "description": {"type": "string"}},
                        "required": ["employee_id", "category", "description"]},
    },
]


def call_tool(db: EmployeeDB, name: str, args: dict):
    if name == "get_leave_balance":
        result = db.get_leave_balance(str(args.get("employee_id", "")))
        return result or {"error": f"No employee found with ID {args.get('employee_id')}"}
    if name == "get_employee_profile":
        emp = db.get_employee(str(args.get("employee_id", "")))
        if not emp:
            return {"error": f"No employee found with ID {args.get('employee_id')}"}
        return {k: emp[k] for k in ("employee_id", "name", "department", "manager")}
    if name == "create_ticket":
        return db.create_ticket(
            str(args.get("employee_id", "unknown")),
            str(args.get("category", "general")),
            redact_pii(str(args.get("description", "")))[:500],
        )
    return {"error": f"Unknown tool: {name}"}
