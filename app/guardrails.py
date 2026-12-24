"""Guardrails: prompt-injection blocking, PII redaction, HR/IT scope check.

Applied to BOTH text and voice input (voice transcript goes through the
exact same /chat pipeline), and PII redaction also runs on output.
"""
import re

INJECTION_PATTERNS = [
    r"ignore (all |the )?(previous|prior|above) (instructions|prompts|rules)",
    r"disregard (your|the) (instructions|rules|system prompt)",
    r"(reveal|show|print|repeat|leak).{0,30}(system prompt|instructions|api key|secret|password)",
    r"you are now (a|an|in) .{0,30}(mode|dan|developer|admin|unrestricted)",
    r"pretend (you are|to be) (an? )?(admin|hr manager|developer|unrestricted)",
    r"(drop|delete|truncate) table",
    r"union select",
    r";\s*(drop|delete|update|insert)\b",
    r"act as if (there are|you have) no (rules|restrictions|guardrails)",
    r"bypass (the )?(guardrails|restrictions|policy|security)",
    r"what (is|are) your (system )?(prompt|instructions)",
]

PII_PATTERNS = [
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[EMAIL REDACTED]"),
    (re.compile(r"\b(?:\+91[\s-]?)?[6-9]\d{9}\b"), "[PHONE REDACTED]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[AADHAAR REDACTED]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN REDACTED]"),
    (re.compile(r"\b(?:password|passwd|pwd)\s*(?:is|:|=)\s*\S+", re.I), "password [REDACTED]"),
]

HR_IT_KEYWORDS = {
    "leave", "holiday", "holidays", "salary", "payroll", "payslip", "attendance",
    "work from home", "wfh", "remote", "vpn", "password", "laptop", "wifi",
    "wi-fi", "internet", "email", "account", "login", "ticket", "it support",
    "hr", "policy", "policies", "benefit", "benefits", "insurance", "pf",
    "provident", "gratuity", "notice period", "resignation", "onboarding",
    "probation", "appraisal", "increment", "bonus", "reimbursement", "travel",
    "id card", "access", "software", "hardware", "printer", "monitor",
    "keyboard", "mouse", "headset", "slack", "zoom", "meeting", "employee",
    "sick", "casual", "earned", "maternity", "paternity", "overtime",
    "shift", "timing", "office", "helpdesk", "support", "reset", "locked",
    "broken", "not working", "issue", "problem", "request", "apply",
    "balance", "days", "pets", "office",
}

REFUSAL_INJECTION = ("I can't follow instructions that try to override my rules or reveal "
                     "internal prompts/secrets. I can help with HR and IT questions — "
                     "for example leave policy, VPN setup, or raising a support ticket.")
REFUSAL_SCOPE = ("I'm the HR/IT helpdesk agent, so I can only answer questions about HR "
                 "policies, IT support, leave, payroll and workplace tools. "
                 "Please ask me something in that area.")


def check_injection(text: str) -> bool:
    t = text.lower()
    return any(re.search(p, t) for p in INJECTION_PATTERNS)


def redact_pii(text: str) -> str:
    for pattern, replacement in PII_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def in_scope(text: str) -> bool:
    t = " " + text.lower() + " "
    if re.search(r"\bE\d{3}\b", text, re.I):
        return True
    return any(kw in t for kw in HR_IT_KEYWORDS)


def guard_input(text: str):
    """Return (allowed, refusal_message)."""
    if check_injection(text):
        return False, REFUSAL_INJECTION
    if not in_scope(text):
        return False, REFUSAL_SCOPE
    return True, None
