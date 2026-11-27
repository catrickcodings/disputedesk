# DisputeDesk: Build & Learn Plan

**An AI agent that triages card disputes and complaints for a bank, with grounded replies, safe escalation and human approval.**

- **Target role:** Barclays, Software Engineer AI (Pune)
- **Time:** 2 days (build, deploy, test)
- **Way of working:** Claude Code builds with you *and* teaches you each step. You should be able to explain every line in an interview.

> Teaching rules live in `CLAUDE.md`.

### Who writes what
| You write 🧑‍💻 (core logic) | Claude writes 🤖 (boilerplate) |
|---|---|
| PII redaction regexes | Project setup, requirements, config |
| Pydantic schemas | Synthetic data generator |
| Classifier prompt | Chroma ingestion plumbing |
| Policy chunking function | OpenAI client wrapper |
| `search_policy` | DB table setup |
| `get_transactions` SQL query | Dockerfile, CI yaml |
| Chargeback eligibility rules | Langfuse setup |
| **The agent loop** (most important) | Streamlit UI |
| Guardrail checks | Deployment config |
| Eval metric calculations | |
| API route logic | |
| Some of your own tests | |

### The learning loop for every "I write" task
1. **Understand.** Claude explains the concept and shows a tiny example (not the solution).
2. **Skeleton.** Claude gives the function signature, the TODOs and the tests.
3. **Attempt.** You write the code (10–20 min real try).
4. **Run the tests.** Red means keep going; green means done.
5. **Hint ladder** (only if stuck): idea → pseudocode → one key line → full solution.
6. **Review.** Claude reviews; you fix it yourself.
7. **Explain back.** 3 sentences on what your code does.

### Start-of-step prompt
> "Start Step N from PLAN.md. Explain the logic and concepts first, then give me Task 1 only. I'll write the code."

**Time rule:** stuck > ~30 min on one task → take the next hint.

### Tips
- Ask "why?" a lot. Break things on purpose.
- Commit to Git after every step with a clear message.
- Keep `LEARNINGS.md`: 3 bullets per step, in your own words.

---

## 1. The problem

Banks get thousands of messages a day: *"charged twice"*, *"I don't recognise this payment"*, *"refund never came."* A colleague has to:
1. read it,
2. look up the customer's transactions,
3. check the bank's dispute policy,
4. decide the case type and urgency,
5. spot vulnerable customers (job loss, illness, money trouble),
6. write a clear, correct reply.

UK regulation:
- **FCA DISP:** final response within **8 weeks**.
- **Consumer Duty:** fair, clear outcomes.
- **Vulnerable customers:** identified and treated with extra care.
- **Chargebacks:** Visa/Mastercard let banks reverse a payment for valid disputes, within time limits (~120 days in many cases).

**DisputeDesk** does the first pass in seconds. A **human always approves** before anything goes to the customer.

---

## 2. Architecture

```
Customer complaint (text)
        │
        ▼
[1] PII Redactor  ── hides card numbers, emails, phones
        │
        ▼
[2] Classifier (LLM + Pydantic) ── category, urgency, vulnerability, amount, date
        │
        ▼
[3] Agent loop (max 5 steps) ── decides which tools to call
        ├── get_transactions(customer_id)      → SQLite
        ├── search_policy(query)               → Chroma (RAG)
        └── check_chargeback_eligibility(...)  → plain Python rules
        │
        ▼
[4] Draft reply + citations
        │
        ▼
[5] Guardrail: every claim has a source? amount matches a transaction?
        │  no → ESCALATE to human
        ▼
[6] Case saved (SQLite) + audit log → Human approves/edits in UI
        │
   Langfuse traces every step (cost, latency, tool calls)
```

| Idea | Meaning | Why the bank cares |
|---|---|---|
| Structured outputs | LLM returns JSON matching a Pydantic schema | Downstream can trust the shape |
| RAG + grounding | Answers from retrieved policy text, with citations | Fewer hallucinations, auditable |
| Tools | LLM calls functions to get real data | Facts from systems, not model memory |
| Rules in code | Eligibility decided by Python | Predictable, testable |
| Human-in-the-loop | A person approves every reply | Regulatory control |
| Evals | Labelled test set with scored metrics | Proves quality with numbers |
| Observability | Traces of every LLM and tool call | Debugging, cost, audit |

---

## 3. Tech stack
FastAPI + Uvicorn · Pydantic v2 · OpenAI `gpt-4o-mini` · `text-embedding-3-small` · ChromaDB · SQLite · own tool-calling loop · Langfuse · pytest · GitHub Actions · Docker · Cloud Run or Render · Streamlit.

**Cost safety:** OpenAI usage limit ~$5, cap agent iterations, rate-limit the public API.

---

## 4. Folder structure
```
disputedesk/
├── CLAUDE.md, PLAN.md, LEARNINGS.md, README.md
├── .env.example, .gitignore, requirements.txt, Dockerfile
├── .github/workflows/ci.yml
├── data/  (policies/, complaints_eval.jsonl, disputedesk.db)
├── scripts/  (generate_data.py, load_cfpb.py, ingest_policies.py)
├── app/  (main, config, schemas, redact, llm, classifier, rag, tools, agent, guardrails, db)
├── evals/run_evals.py
├── tests/  (test_redact, test_tools, test_guardrails, test_api)
└── ui/streamlit_app.py
```

---

## 5. DAY 1: Core build

### Step 1: Project setup (30 min)
🧑‍💻 `config.py` Settings class · 🤖 requirements, .gitignore, .env.example, folder skeleton.
Learn: venvs, env vars, why secrets never go in code.
Check: Why `.env.example` *and* `.env`? What happens if an API key is pushed to GitHub?

### Step 2: Data (1.5 hrs)
🧑‍💻 30 hand-labelled eval complaints + dispute policy markdown · 🤖 `generate_data.py`, `load_cfpb.py`.
- 50 customers, ~500 transactions, planted cases (duplicates, missing refunds, unknown merchants).
- ~200 CFPB credit-card complaints.
- `complaints_eval.jsonl`: expected category, vulnerability, should_escalate, linked customer.
- `data/policies/`: 5–8 docs (dispute policy, chargeback limits, refunds, vulnerability, DISP timelines, fees).
Check: Why label the eval set by hand?

### Step 3: Schemas + PII redaction (1 hr)
🧑‍💻 all Pydantic models + all regexes and `redact()` · 🤖 redaction tests (you add 2 tricky ones).
Models: `Complaint`, `Classification`, `Citation`, `DraftReply`, `Case`. Redact cards (spaced/dashed too), emails, UK phones, sort codes.
Check: What does Pydantic do with `"urgency": "very high"` if the enum is low/medium/high?

### Step 4: Classifier (1 hr)
🧑‍💻 system prompt + `classify()` · 🤖 `llm.py` wrapper. Structured outputs, temperature 0. Test on 5, improve once.
Check: Why temperature 0?

### Step 5: RAG (1.5 hrs)
🧑‍💻 `chunk_by_heading()` + `search_policy()` · 🤖 Chroma setup, embedding batches. Chunks keep doc name + section metadata.
Check: Chunks too big? Too small?

### Step 6: Tools (1 hr)
🧑‍💻 `get_transactions` SQL, `check_chargeback_eligibility` rules, their tests · 🤖 JSON tool schemas, SQLite helper. Edge cases: future dates, unknown category, exactly day 120.
Check: Why isn't eligibility left to the LLM?

### Step 7: Agent loop (2 hrs)
🧑‍💻 THE WHOLE LOOP · 🤖 tool registry dict, debug printer.
```python
def run_agent(complaint: Complaint) -> DraftReply:
    # TODO 1: redact text, classify it
    # TODO 2: build messages = [system, user]
    # TODO 3: for i in range(MAX_ITERS):
    #     call LLM with tools
    #     if no tool_calls -> parse final DraftReply, return
    #     for each tool_call -> look up function in TOOLS dict, run it, append result message
    # TODO 4: if loop ends without answer -> return escalation DraftReply
```
Check: What happens with no iteration cap? Where would you add a timeout?

### Step 8: Guardrails + FastAPI (1.5 hrs)
🧑‍💻 `guardrails.py` + `/triage` and `/approve` logic · 🤖 app setup, DB tables, audit helper.
Escalate if: citation id doesn't exist, amount doesn't match a real transaction, customer vulnerable, category fraud.
Endpoints: `POST /triage`, `GET /cases`, `GET /cases/{id}`, `POST /cases/{id}/approve`, `POST /cases/{id}/reject`, `GET /health`.
Check: Why always escalate fraud and vulnerable customers?

**End of Day 1:** commit, run 5 complaints end-to-end.

---

## 6. DAY 2: Production quality

### Step 9: Evals (2 hrs)
🧑‍💻 metric functions (no sklearn) + experiment choice · 🤖 runner, LLM-as-judge draft, markdown table.
Metrics: category accuracy, vulnerability recall, escalation accuracy, citation validity, groundedness (0–1), latency, cost. Change ONE thing, rerun, record before/after in `evals/results.md`.
Check: Why is missing a vulnerable customer worse than a false alarm?

### Step 10: Tests (1 hr)
🧑‍💻 ≥5 tests incl. one with a mocked LLM · 🤖 `conftest.py` + the rest.

### Step 11: Observability (45 min)
🤖 most · 🧑‍💻 add tracing to the agent loop, read and explain one trace.

### Step 12: Docker + CI (1.5 hrs)
🤖 drafts · 🧑‍💻 comment every line, fix one CI failure. Slim image, non-root; ruff + pytest on push.

### Step 13: Deploy + UI (2 hrs)
🤖 Streamlit layout · 🧑‍💻 API-key dependency, run deploy yourself. API key header + `slowapi` rate limit. UI: paste complaint, see steps/draft/citations, approve/reject, cases list.

### Step 14: README + demo (1.5 hrs)
Problem · demo · architecture · how it works · eval table · risk & controls · trade-offs · limitations · production at a bank · run locally. 2-min video.

---

## 7. Interview prep
1. Walk me through your architecture.
2. How do you stop hallucinations?
3. How did you measure quality? What next?
4. Why not let the LLM decide chargeback eligibility?
5. How would this scale to 100k complaints a day?
6. Risks of LLMs in a bank, and your controls?
7. Why build the agent loop yourself?
8. What changes before real customers?

## 8. Daily checklist
**Day 1:** ☐ Setup ☐ Data ☐ Schemas + redaction ☐ Classifier ☐ RAG ☐ Tools ☐ Agent ☐ Guardrails + API ☐ E2E ☐ Commit
**Day 2:** ☐ Evals + experiment ☐ Tests ☐ Tracing ☐ Docker + CI ☐ Deploy API ☐ Deploy UI ☐ README ☐ Demo ☐ Interview practice

Cut order if short on time: Streamlit polish → LLM-as-judge → Langfuse. **Never cut** evals, tests or guardrails.
