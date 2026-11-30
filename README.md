# DisputeDesk

**An AI agent that does the first pass on card-dispute complaints for a UK bank: it reads the complaint, checks the customer's real transactions and the bank's policy, drafts a cited reply, and escalates risky cases. A human approves every reply.**

All data is synthetic (fictional customers, merchants and bank). No real personal data is used.

---

## 1. The problem

Banks receive thousands of messages a day, such as *"charged twice"*, *"I don't recognise this payment"* or *"my refund never came"*. For each one, a handler has to read it, look up the transactions, check the dispute policy, decide the case type and urgency, spot vulnerable customers, and write a correct reply.

UK rules make mistakes expensive:
- **FCA DISP:** a final response is due within **8 weeks**, or the customer can go to the Financial Ombudsman.
- **Consumer Duty:** customers must get fair, clear outcomes.
- **Vulnerable customers** (illness, bereavement, job loss, debt…) must be identified and given extra care.
- **Chargebacks** must be raised within the card scheme's time limit (120 days here). If the deadline is missed, the bank bears the loss.

DisputeDesk does the first pass in about 10 seconds for about **$0.001 per complaint**. **It never sends anything to a customer.** A human reviews, edits, approves or rejects every draft.

## 2. Architecture

```
Complaint text
   │
   ▼
[1] PII redaction (regex) ─────────── card numbers, emails, UK phones, sort codes never reach the LLM
   │
   ▼
[2] Classifier (gpt-4o-mini, structured output → Pydantic) ── category, urgency, vulnerability, amount, merchant
   │
   ▼
[3] Agent loop (hand-written, max 5 iterations, 60s budget)
   ├── get_transactions()             → SQLite   (customer id bound in code, not chosen by the LLM)
   ├── search_policy()                → Chroma   (RAG over policy docs, chunked by heading)
   └── check_chargeback_eligibility() → plain Python rules (deterministic, unit-tested)
   │
   ▼
[4] DraftReply (structured) with citations to policy chunks + transaction ids
   │
   ▼
[5] Guardrails ── citation ids exist? amounts match real transactions? fraud? vulnerable? → ESCALATE
   │
   ▼
[6] Case + audit log (SQLite) → human approves / edits / rejects (API + Streamlit UI)
```

| Design idea | Why a bank cares |
|---|---|
| **Structured outputs** (Pydantic) | Downstream code can trust the shape; a bad value fails loudly at the boundary |
| **RAG with citations** | Every claim is traceable to a policy section a reviewer can open |
| **Tools for facts** | Amounts and dates come from the bank's systems, not the customer's text or the model's memory |
| **Rules in code** | Chargeback eligibility is deterministic and unit-tested; the LLM may not decide it |
| **Guardrails after the LLM** | The prompt *asks* for good behaviour; the guardrails *verify* it (defence in depth) |
| **Human in the loop + audit log** | Accountability: who approved what, and when |
| **Server-side UI calls** (Next.js) | The API key never reaches the browser; the whole console sits behind an access gate |

## 3. How it works (one complaint)

```
E018: "VoltMobile promised me a refund of £35.10 weeks ago and I've heard nothing since."

classify → refund_not_received, medium, not vulnerable
[iter 1] get_transactions(merchant="VoltMobile")  → T00493 £35.10 purchase, T00494 −£35.10 REFUND (12 Oct)
[iter 2] search_policy("refund")                   → dispute_policy.md#refunds-not-received
[iter 3] check_chargeback_eligibility(...)         → within 120 days
[iter 4] final DraftReply: "A refund of £35.10 was credited to your account on 12 October 2026,
         so no further refund is due…"  cites [T00494, T00493, dispute_policy.md#refunds-not-received]
guardrails → pass → status: pending_review
```

The customer was wrong: the refund *had* arrived. The classifier labels what the customer **says**, and the agent checks what is **true**.

## 4. Evaluation

30 complaints, **labelled by hand**, linked to planted scenarios in the synthetic data (duplicates, out-of-time disputes, refunds already paid, fraud, scams, 7 vulnerable customers, ambiguous cases). Run with `python -m evals.run_evals --tag <name>`.

| Metric | **Final** | Baseline | Experiment: stricter citation prompt (reverted) |
|---|---|---|---|
| Category accuracy (6 classes) | **97%** | 97% | 93% |
| **Vulnerability recall** | **100%** (7/7, 0 false alarms) | 100% | 100% |
| Escalation accuracy | **93%** | 93% | 87% |
| Escalation recall (no risky case missed) | **100%** | 100% | 100% |
| Citation validity | **100%** | 97% | 90% |
| Groundedness (LLM-as-judge, 0–1) | **0.93** | 0.90 | 0.89 |
| Avg latency | **7.3s** | 10.3s | 7.6s |
| Cost per complaint | **$0.0013** | $0.0014 | $0.0012 |

*Final* = current code (after the look-back fix and tracing). On 30 cases one case is about 3%, so baseline → final differences are within run-to-run noise.

Remaining misses: E014 (an ambiguous "pending or double charge?" case classified as `billing_error`), E005/E027 (over-escalated: a missing policy citation, and an amount only the customer stated), and one invalid citation id per run, which the guardrail catches every time.

**Why vulnerability recall is the headline metric:** missing a vulnerable customer (a false negative) can cause real harm and break FCA rules. A false alarm only costs a few minutes of a specialist's time. So the system is tuned to over-escalate rather than under-escalate.

**Experiment (honest result):** I tightened the agent's citation instruction and added an example id. Citation validity **fell** from 97% to 90%, so I reverted it. I also saw run-to-run variation at temperature 0: one complaint's category flipped with no change to the classifier. On 30 cases, one case is about 3%, so small differences need repeated runs before they mean anything. Full log: [`evals/history.md`](evals/history.md).

**A guardrail catching a real hallucination:** in a live run, the agent cited transaction `T00000`, which doesn't exist. The citation guardrail flagged it and the case was escalated instead of going out with a fake reference.

## Observability

Every triage is one **Langfuse** trace: `triage → agent → classify → LLM calls → get_transactions (tool) → search_policy (retriever) → embedding → guardrails`, with tokens, cost and latency per step, plus an `escalated` score. Raw complaints are never sent: functions that receive them use `capture_input=False` and log only the redacted text. I checked this through the Langfuse API: `[CARD]`/`[PHONE]`/`[EMAIL]` appear, the real values do not. Tracing switches off automatically when the keys aren't set (tests, CI).

## 5. Risk and controls

| Risk | Control |
|---|---|
| Customer PII sent to a third-party model | Regex redaction before any LLM call; only redacted text is stored on the case |
| Hallucinated policy or transaction | Citation-existence guardrail; transaction ids must belong to *this* customer |
| Wrong money figures | Every £ amount in the reply must match a real transaction or a cited policy figure |
| LLM deciding eligibility | Eligibility is pure Python rules with edge-case tests (day 120, future dates, delivery dates) |
| Fraud / vulnerable handled automatically | Always escalated by code, whatever the model says |
| Runaway agent cost / loops | Max 5 iterations, 60-second time budget, escalation if no answer |
| Prompt injection reading other customers' data | The `get_transactions` tool has no customer-id parameter; it's bound in code |
| SQL injection | Parameterised queries only (tested) |
| Secrets leaking | `.env` git-ignored, `SecretStr` in settings, platform secrets in deployment |
| Unauthorised API use | `X-API-Key` header check with constant-time comparison |
| Untraceable decisions | Audit log row for every create / approve / reject |

## 6. Trade-offs

- **Hand-written agent loop, not LangGraph:** every step is visible, debuggable and testable, and the loop is about 60 lines. A framework would help with branching workflows, persistence and retries at scale.
- **Strict amount guardrail:** it escalates when a reply repeats an amount that only the customer stated (e.g. a receipt total). That costs some precision (E027) but never lets an unverified figure through.
- **gpt-4o-mini:** cheap and fast, and good enough on this eval set. A larger model would be the next experiment if recall dropped on harder data.
- **SQLite + local Chroma:** zero infrastructure for a prototype. Postgres + a managed vector store in production.

## 7. Limitations

- 30 eval cases is small. Metrics move about 3% per case, and results vary slightly between runs.
- Synthetic data is cleaner than real complaints (multiple issues, long threads, attachments).
- Regex redaction misses PII written in unusual formats (names and addresses aren't redacted).
- On free hosting, the SQLite file is wiped on restart (cases are lost). That's fine for a demo, not for production.

## 8. What I'd do before real customers

Model risk governance and sign-off · red-teaming (prompt injection, jailbreaks, adversarial complaints) · a larger, regularly refreshed eval set labelled by complaint specialists · NER-based PII detection · UK data residency for model and storage · role-based access (handler vs. fraud team vs. auditor) · drift and cost alerting on the Langfuse traces · Postgres with backups and an immutable audit store · load testing and a queue for 100k complaints/day.

## 9. Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                       # add your OPENAI_API_KEY
python scripts/generate_data.py            # 50 customers, ~500 transactions
python scripts/ingest_policies.py          # chunk + embed policies into Chroma
uvicorn app.main:app --reload              # API → http://localhost:8000/docs
cd web && cp .env.example .env.local && npm install && npm run dev   # UI → http://localhost:3000
# (legacy) streamlit run ui/streamlit_app.py
# optional: LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY in .env to enable tracing
pytest -q                                  # 115 tests, no OpenAI calls (agent is mocked)
python -m evals.run_evals --tag baseline   # ~$0.04 for all 30 complaints
```

## Project layout

```
app/        config, schemas, redact, llm, classifier, rag, tools, agent, guardrails, db, main (FastAPI)
data/       policies/*.md, complaints_eval.json (hand-labelled), planted_cases.json
scripts/    generate_data.py, ingest_policies.py, load_cfpb.py
evals/      metrics.py, run_evals.py, results.md, history.md
tests/      unit + API tests (LLM mocked)
web/        Next.js 16 reviewer console (server-side API key, Server Actions, e2e smoke test)
ui/         streamlit_app.py (earlier prototype UI)
```
