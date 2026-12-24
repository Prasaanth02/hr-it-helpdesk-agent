# Paste-ready submission text (Wellfound / Unstop application box)

GitHub repo: <paste repo link after pushing>
Loom demo (<5 min): <paste Loom link after recording>

Hardest part:
The hardest part was making the agent trustworthy without depending on a
paid LLM API. I had to design guardrails that block prompt injection and
out-of-scope questions before retrieval, redact PII (email, phone, PAN,
Aadhaar) from both input and output, and make the RAG layer say "I don't
know" when retrieval confidence is low instead of guessing — tuning that
confidence threshold so real policy questions pass but unanswerable ones
don't took several iterations. Wiring the MCP server (stdio JSON-RPC:
initialize, tools/list, tools/call) to Postgres so employee-specific
questions like "leave days for E102" come from the database, not the
documents, was the other main challenge.

What I would improve with more time:
1. Replace TF-IDF vectors with Chroma + sentence-transformer embeddings for
   better semantic retrieval on paraphrased questions.
2. Add authentication so employees can only query their own leave balance,
   plus audit logging of tool calls.
3. Stream LLM answers token-by-token and add a proper chat history with
   follow-up question handling.
4. Add evaluation: a labelled Q&A set measuring retrieval accuracy and
   guardrail false-positive/negative rates in CI.
5. Real ticket integration (e.g. Jira/Freshdesk API) instead of the mock
   create_ticket tool, and notifications on ticket updates.
