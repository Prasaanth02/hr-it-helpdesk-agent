"""Helpdesk agent: guardrails -> intent routing -> MCP tools / RAG -> answer.

Default mode needs NO API key: RAG answers are extractive (quoted from the
retrieved policy chunks, with sources). If GEMINI_API_KEY or OPENAI_API_KEY
is set in .env, the retrieved context is sent to that LLM to phrase the
answer instead — guardrails and sources stay identical either way.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

from .db import EmployeeDB
from .guardrails import guard_input, redact_pii
from .tools import call_tool
from .vector_store import load_policies

POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"
MIN_RAG_SCORE = 0.25  # below this, say "I don't know" instead of guessing

TICKET_HINTS = ("create a ticket", "raise a ticket", "open a ticket", "log a ticket",
                "my laptop is broken", "laptop not working", "screen is broken",
                "keyboard not working", "need a new", "request a new")


class HelpdeskAgent:
    def __init__(self, db: EmployeeDB | None = None):
        self.db = db or EmployeeDB()
        self.store = load_policies(POLICY_DIR)

    # ---- optional LLM phrasing -------------------------------------------
    def _llm_phrase(self, question: str, context: str):
        gemini_key = os.getenv("GEMINI_API_KEY")
        openai_key = os.getenv("OPENAI_API_KEY")
        prompt = ("Answer the employee's HR/IT question using ONLY the policy "
                  f"context below. Be concise.\n\nContext:\n{context}\n\nQuestion: {question}")
        try:
            if gemini_key:
                url = ("https://generativelanguage.googleapis.com/v1beta/models/"
                       f"gemini-2.0-flash:generateContent?key={gemini_key}")
                body = {"contents": [{"parts": [{"text": prompt}]}]}
                req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.load(r)
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if openai_key:
                body = {"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                        "messages": [{"role": "user", "content": prompt}]}
                req = urllib.request.Request(
                    "https://api.openai.com/v1/chat/completions",
                    data=json.dumps(body).encode(),
                    headers={"Content-Type": "application/json",
                             "Authorization": f"Bearer {openai_key}"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.load(r)
                return data["choices"][0]["message"]["content"].strip()
        except Exception:
            return None  # fall back to extractive answer, never fail the chat
        return None

    # ---- main entry -------------------------------------------------------
    def answer(self, question: str) -> dict:
        question = (question or "").strip()
        allowed, refusal = guard_input(question)
        if not allowed:
            return {"answer": refusal, "sources": [], "tool": None, "blocked": True}

        emp_match = re.search(r"\bE\d{3}\b", question, re.I)
        emp_id = emp_match.group(0).upper() if emp_match else None
        q = question.lower()

        # 1) Employee-specific leave question -> MCP tool over Postgres
        if emp_id and any(w in q for w in ("leave", "days", "balance", "sick")):
            result = call_tool(self.db, "get_leave_balance", {"employee_id": emp_id})
            if "error" in result:
                text = result["error"] + ". Please check the employee ID."
            else:
                text = (f"{result['name']} ({result['employee_id']}) has "
                        f"{result['leave_remaining']} leave days remaining "
                        f"({result['leave_used']} of {result['leave_total']} used, "
                        f"including {result['sick_used']} sick day(s)).")
            return {"answer": redact_pii(text), "sources": ["employee database (via MCP tool)"],
                    "tool": "get_leave_balance", "blocked": False}

        # 2) Ticket request -> mock create_ticket tool
        if any(h in q for h in TICKET_HINTS):
            category = "hardware" if any(w in q for w in ("laptop", "screen", "keyboard", "monitor")) else "general"
            result = call_tool(self.db, "create_ticket", {
                "employee_id": emp_id or "unknown", "category": category,
                "description": question})
            text = (f"Ticket created: {result['ticket_id']} (category: {category}, "
                    f"status: open). IT support will respond within 1 business day.")
            return {"answer": redact_pii(text), "sources": ["create_ticket tool"],
                    "tool": "create_ticket", "blocked": False}

        # 3) Policy question -> RAG over HR/IT docs
        hits = self.store.search(question, top_k=3)
        if not hits or hits[0][0] < MIN_RAG_SCORE:
            return {"answer": ("I don't have information about that in the HR/IT policy "
                               "documents, so I can't answer it reliably. Please contact "
                               "HR (hr@company.example) or raise a support ticket."),
                    "sources": [], "tool": None, "blocked": False}
        sources = []
        for _, source, _ in hits:
            if source not in sources:
                sources.append(source)
        context = "\n\n".join(f"[{s}] {t}" for _, s, t in hits)
        text = self._llm_phrase(question, context)
        if not text:  # extractive fallback: quote the best-matching chunk
            text = hits[0][2]
        return {"answer": redact_pii(text), "sources": sources,
                "tool": None, "blocked": False}
