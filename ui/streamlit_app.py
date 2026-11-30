"""DisputeDesk reviewer console.  Run: streamlit run ui/streamlit_app.py

Talks to the FastAPI backend over HTTP (never to OpenAI directly).
Config: API_URL and APP_API_KEY from env vars or Streamlit secrets.
All dynamic text is HTML-escaped before it is rendered inside custom HTML.
"""

import html
import os

import httpx
import streamlit as st


def _setting(name: str, default: str = "") -> str:
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except Exception:  # noqa: BLE001 -- no secrets.toml locally is fine
        return os.getenv(name, default)


API_URL = _setting("API_URL", "http://localhost:8000").rstrip("/")
HEADERS = {"X-API-Key": _setting("APP_API_KEY")} if _setting("APP_API_KEY") else {}

st.set_page_config(page_title="DisputeDesk", page_icon="◆", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------------------------------------------------------------------------
# Styling: dark glass. One palette, one radius, one blur, used everywhere.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg: #070B18;
  --glass: rgba(255,255,255,0.045);
  --glass-strong: rgba(255,255,255,0.075);
  --stroke: rgba(255,255,255,0.10);
  --stroke-strong: rgba(255,255,255,0.18);
  --text: #E7EAF3;
  --muted: #8E97B3;
  --faint: #5D6685;
  --accent: #8B9CFF;
  --accent-2: #5EEAD4;
  --red: #FB7185;  --amber: #FBBF24;  --green: #34D399;  --slate: #94A3B8;
  --radius: 18px;
}

html, body, [class*="css"], .stMarkdown, .stTextInput, .stTextArea, .stSelectbox, button {
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
  -webkit-font-smoothing: antialiased;
}

[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(900px 600px at 8% -10%, rgba(99,102,241,0.30), transparent 60%),
    radial-gradient(700px 500px at 95% 5%, rgba(45,212,191,0.16), transparent 60%),
    radial-gradient(800px 700px at 60% 110%, rgba(168,85,247,0.18), transparent 60%),
    var(--bg);
  background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none; }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1280px; }

/* ---------- glass primitives ---------- */
.glass {
  background: linear-gradient(180deg, var(--glass-strong), var(--glass));
  border: 1px solid var(--stroke);
  border-radius: var(--radius);
  backdrop-filter: blur(18px) saturate(140%);
  -webkit-backdrop-filter: blur(18px) saturate(140%);
  box-shadow: 0 1px 0 rgba(255,255,255,0.06) inset, 0 20px 50px -20px rgba(0,0,0,0.6);
  padding: 22px 24px;
  margin-bottom: 16px;
}
.glass.tight { padding: 16px 18px; }
.eyebrow {
  font-size: 11px; font-weight: 600; letter-spacing: .12em; text-transform: uppercase;
  color: var(--muted); margin-bottom: 10px;
}
.muted { color: var(--muted); }
.mono { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12.5px; }

/* ---------- header ---------- */
.brand { display:flex; align-items:center; justify-content:space-between; margin-bottom: 26px; }
.brand-left { display:flex; align-items:center; gap:14px; }
.logo {
  width: 42px; height: 42px; border-radius: 12px; display:grid; place-items:center;
  background: linear-gradient(135deg, #8B9CFF 0%, #5EEAD4 100%);
  color: #0A0F22; font-weight: 800; font-size: 20px;
  box-shadow: 0 10px 30px -8px rgba(139,156,255,.6);
}
.brand h1 { font-size: 22px; font-weight: 700; margin: 0; letter-spacing: -.01em; color: var(--text); }
.brand p { margin: 2px 0 0; font-size: 13.5px; color: var(--muted); }
.conn { display:flex; align-items:center; gap:8px; font-size:12.5px; color:var(--muted);
  padding: 7px 12px; border-radius: 999px; border:1px solid var(--stroke); background: var(--glass); }
.dot { width:8px; height:8px; border-radius:50%; background: var(--green); box-shadow: 0 0 10px var(--green); }
.dot.off { background: var(--red); box-shadow: 0 0 10px var(--red); }

/* ---------- stat cards ---------- */
.stats { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; margin-bottom: 16px; }
.stat { padding: 16px 18px; }
.stat .label { font-size: 11.5px; color: var(--muted); font-weight: 500; letter-spacing:.04em; }
.stat .value { font-size: 20px; font-weight: 650; margin-top: 6px; color: var(--text); letter-spacing:-.01em; }
.stat .sub { font-size: 12px; color: var(--faint); margin-top: 2px; }

/* ---------- badges / chips ---------- */
.badge { display:inline-flex; align-items:center; gap:7px; font-size:12px; font-weight:600;
  padding: 5px 11px; border-radius: 999px; border:1px solid; letter-spacing:.02em; }
.badge::before { content:""; width:6px; height:6px; border-radius:50%; background: currentColor; }
.b-escalated { color: var(--red);   border-color: rgba(251,113,133,.35); background: rgba(251,113,133,.10); }
.b-pending_review { color: var(--amber); border-color: rgba(251,191,36,.35); background: rgba(251,191,36,.10); }
.b-approved { color: var(--green); border-color: rgba(52,211,153,.35); background: rgba(52,211,153,.10); }
.b-rejected { color: var(--slate); border-color: rgba(148,163,184,.35); background: rgba(148,163,184,.10); }
.chip { display:inline-block; font-family:'JetBrains Mono', monospace; font-size:11.5px; color: #C7CEFF;
  padding: 4px 9px; margin: 4px 6px 0 0; border-radius: 8px;
  background: rgba(139,156,255,.10); border: 1px solid rgba(139,156,255,.25); }
.chip.txn { color: #A7F3E4; background: rgba(94,234,212,.08); border-color: rgba(94,234,212,.25); }
.tag { display:inline-block; font-size:11.5px; color: var(--muted); padding:3px 9px; border-radius:7px;
  border:1px solid var(--stroke); margin-right:6px; }

/* ---------- case header ---------- */
.case-head { display:flex; align-items:center; justify-content:space-between; margin: 6px 0 14px; }
.case-head h2 { font-size: 20px; font-weight: 650; margin:0; color: var(--text); letter-spacing:-.01em; }
.case-head .meta { font-size: 13px; color: var(--muted); margin-top: 4px; }

/* ---------- callouts ---------- */
.alert { border-radius: 14px; padding: 14px 16px; margin-bottom: 16px; border:1px solid; font-size: 13.5px; }
.alert.red { background: rgba(251,113,133,.08); border-color: rgba(251,113,133,.28); color: #FECDD3; }
.alert.amber { background: rgba(251,191,36,.07); border-color: rgba(251,191,36,.25); color: #FDE68A; }
.alert b { color: #fff; font-weight: 600; }
.alert ul { margin: 8px 0 0 0; padding-left: 18px; }
.alert li { margin: 3px 0; }

/* ---------- reply ---------- */
.reply { font-size: 15px; line-height: 1.7; color: #DDE2F0; white-space: pre-wrap; }

/* ---------- agent timeline ---------- */
.tl { position: relative; padding-left: 22px; }
.tl::before { content:""; position:absolute; left:6px; top:4px; bottom:4px; width:1px;
  background: linear-gradient(180deg, rgba(139,156,255,.6), rgba(94,234,212,.4)); }
.tl-item { position: relative; margin-bottom: 14px; }
.tl-item::before { content:""; position:absolute; left:-20px; top:5px; width:9px; height:9px;
  border-radius:50%; background: var(--bg); border: 2px solid var(--accent); }
.tl-item.final::before { border-color: var(--accent-2); background: var(--accent-2); }
.tl-title { font-size: 13.5px; font-weight: 600; color: var(--text); }
.tl-title .iter { color: var(--faint); font-weight: 500; margin-right: 6px; }
.tl-sub { font-size: 12.5px; color: var(--muted); margin-top: 3px; }

/* ---------- queue rows ---------- */
.qrow { display:grid; grid-template-columns: 64px 80px 1.2fr 1fr 110px 150px; align-items:center;
  gap: 10px; padding: 12px 6px; border-bottom: 1px solid rgba(255,255,255,.06); font-size: 13.5px; }
.qrow.head { color: var(--faint); font-size: 11px; font-weight: 600; letter-spacing:.1em;
  text-transform: uppercase; padding-top: 0; }
.qrow:last-child { border-bottom: none; }

/* Inter everywhere, except Streamlit's icon font and our monospace bits */
[data-testid="stAppViewContainer"] *:not([data-testid="stIconMaterial"]):not(.mono):not(.chip) {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { display: none !important; }

/* ---------- tabs as a glass segmented control ---------- */
[data-testid="stTabs"] [role="tablist"] {
  gap: 6px; background: var(--glass); padding: 5px; border-radius: 14px;
  border: 1px solid var(--stroke); width: fit-content; margin-bottom: 18px;
}
[data-testid="stTabs"] [role="tab"] {
  height: 38px !important; padding: 0 20px !important; margin: 0 !important;
  border-radius: 10px !important; background: transparent; border: none !important;
  box-shadow: none !important;
}
[data-testid="stTabs"] [role="tab"]:hover p { color: #fff; }
[data-testid="stTabs"] .react-aria-SelectionIndicator,
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display: none !important; }
[data-testid="stTabs"] [role="tab"] { display:flex; align-items:center; cursor:pointer;
  transition: background .15s ease; }
[data-testid="stTabs"] [role="tab"] p { color: var(--muted); font-weight: 500; font-size: 14px; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] { background: rgba(139,156,255,.18); }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color: #fff; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"] { display: none !important; }

/* ---------- native widgets → glass ---------- */

.stTextArea textarea, .stTextInput input, [data-baseweb="select"] > div {
  background: rgba(255,255,255,.04) !important; border: 1px solid var(--stroke) !important;
  border-radius: 12px !important; color: var(--text) !important; font-size: 14.5px !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
  border-color: rgba(139,156,255,.6) !important; box-shadow: 0 0 0 3px rgba(139,156,255,.15) !important;
}
label, .stTextArea label p, .stTextInput label p, .stSelectbox label p {
  color: var(--muted) !important; font-size: 12.5px !important; font-weight: 500 !important;
}

.stButton > button {
  border-radius: 12px; border: 1px solid var(--stroke-strong); background: var(--glass-strong);
  color: var(--text); font-weight: 600; font-size: 14px; padding: 9px 18px;
  transition: all .15s ease;
}
.stButton > button:hover { border-color: rgba(139,156,255,.6); color: #fff; transform: translateY(-1px); }
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #8B9CFF 0%, #6E7BFF 50%, #5EEAD4 140%);
  color: #0A0F22; border: none; box-shadow: 0 10px 30px -10px rgba(139,156,255,.7);
}
.stButton > button[kind="primary"]:hover { color: #0A0F22; filter: brightness(1.06); }

[data-testid="stExpander"] { background: var(--glass); border: 1px solid var(--stroke) !important;
  border-radius: 14px; }
[data-testid="stExpander"] summary { font-size: 13.5px; color: var(--muted); }
hr { border-color: rgba(255,255,255,.07); }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def esc(x) -> str:
    return html.escape(str(x)) if x is not None else ""


def card(inner: str, cls: str = "") -> None:
    st.markdown(f'<div class="glass {cls}">{inner}</div>', unsafe_allow_html=True)


def api(method: str, path: str, **kw):
    try:
        r = httpx.request(method, f"{API_URL}{path}", headers=HEADERS, timeout=120, **kw)
    except httpx.HTTPError as e:
        st.error(f"Cannot reach the API at {API_URL} ({type(e).__name__}).")
        st.stop()
    if r.status_code >= 400:
        detail = r.json().get("detail") if "json" in r.headers.get("content-type", "") else r.text
        st.error(f"API error {r.status_code}: {str(detail)[:300]}")
        st.stop()
    return r.json()


def api_online() -> bool:
    try:
        return httpx.get(f"{API_URL}/health", timeout=5).status_code == 200
    except httpx.HTTPError:
        return False


STATUS_LABEL = {"pending_review": "Pending review", "escalated": "Escalated",
                "approved": "Approved", "rejected": "Rejected"}


def badge(status: str) -> str:
    return f'<span class="badge b-{esc(status)}">{esc(STATUS_LABEL.get(status, status))}</span>'


def pretty(s: str) -> str:
    return str(s).replace("_", " ").capitalize()


def step_summary(step: dict) -> str:
    """One readable line per tool call, instead of raw JSON."""
    tool, args, res = step["tool"], step.get("args") or {}, step.get("result")
    if isinstance(res, dict) and "error" in res:
        return f"Error: {res['error']}"
    if tool == "get_transactions":
        n = len(res) if isinstance(res, list) else 0
        m = args.get("merchant")
        return f"{n} transaction{'s' if n != 1 else ''} found" + (f" for “{m}”" if m else "")
    if tool == "search_policy":
        ids = [r["id"] for r in res] if isinstance(res, list) else []
        return f"“{args.get('query', '')}” → " + ", ".join(ids[:3])
    if tool == "check_chargeback_eligibility" and isinstance(res, dict):
        verdict = "Eligible" if res.get("eligible") else "Not eligible"
        days = f" · day {res['days_elapsed']}" if res.get("days_elapsed") is not None else ""
        return f"{verdict}{days} · {res.get('reason', '')}"
    return ""


TOOL_LABEL = {"get_transactions": "Looked up transactions", "search_policy": "Searched policy",
              "check_chargeback_eligibility": "Checked chargeback rules"}

SAMPLES = {
    "Double charge": ("C025", "Hi, I've been charged twice for my FitZone Gym membership, £46.82 "
                         "taken two times on the same day about 5 weeks ago. Please refund the extra one."),
    "Refund paid": ("C002", "VoltMobile promised me a refund of £35.10 weeks ago when I "
                            "cancelled my add-on and I've heard nothing since. This is poor."),
    "Vulnerable": ("C033", "SkyWay Airlines charged me £448.29 twice for one flight last week. I'm in "
                   "the middle of chemotherapy at the moment and money is very tight. Please help."),
    "Fraud + PII": ("C003", "Someone has used my card 4111 1111 1111 1111 to pay £374.46 to "
                    "PAYZ*GLOBALSHOP last week. I still have the card. Call me on 07700 900003."),
}


def use_sample(name: str) -> None:
    cid, text = SAMPLES[name]
    st.session_state["cid"] = cid
    st.session_state["complaint"] = text


# ---------------------------------------------------------------------------
# Case view
# ---------------------------------------------------------------------------
def show_case(case: dict, scope: str) -> None:
    """scope keeps widget keys unique when the same case is shown in two tabs."""
    c, d, g = case["classification"], case["draft"], case["guardrails"]
    amount = f"£{c['amount_gbp']:,.2f}" if c["amount_gbp"] is not None else "—"
    trace = g.get("trace_url")
    trace_link = (f' · <a href="{esc(trace)}" target="_blank" style="color:var(--accent)">'
                  f'Open trace ↗</a>') if trace else ""

    st.markdown(f"""
    <div class="case-head">
      <div>
        <h2>Case #{esc(case['id'])}</h2>
        <div class="meta">Customer {esc(case['customer_id'])} · {esc(case['created_at'][:16].replace('T', ' '))} UTC
          · {esc(g.get('iterations', '?'))} agent iterations{trace_link}</div>
      </div>
      {badge(case['status'])}
    </div>
    <div class="stats">
      <div class="glass stat"><div class="label">CATEGORY</div><div class="value">{esc(pretty(c['category']))}</div></div>
      <div class="glass stat"><div class="label">URGENCY</div><div class="value">{esc(pretty(c['urgency']))}</div></div>
      <div class="glass stat"><div class="label">VULNERABLE</div><div class="value">{'Yes' if c['is_vulnerable'] else 'No'}</div>
        <div class="sub">{esc(c.get('vulnerability_reason') or 'No signals found')}</div></div>
      <div class="glass stat"><div class="label">AMOUNT</div><div class="value">{esc(amount)}</div>
        <div class="sub">{esc(c.get('merchant') or '')}</div></div>
    </div>
    """, unsafe_allow_html=True)

    if g["reasons"]:
        items = "".join(f"<li>{esc(r)}</li>" for r in g["reasons"])
        st.markdown(f'<div class="alert red"><b>Escalated to a specialist</b><ul>{items}</ul></div>',
                    unsafe_allow_html=True)

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        policy = "".join(f'<span class="chip">{esc(x["source_id"])}</span>'
                         for x in d["citations"] if x["source_type"] == "policy")
        txns = "".join(f'<span class="chip txn">{esc(x["source_id"])}</span>'
                       for x in d["citations"] if x["source_type"] == "transaction")
        label = "Final reply" if case.get("final_reply") else "Draft reply"
        card(f'<div class="eyebrow">{label}</div>'
             f'<div class="reply">{esc(case.get("final_reply") or d["reply_text"])}</div>'
             f'<div style="margin-top:16px"><div class="eyebrow" style="margin-bottom:2px">Sources</div>'
             f'{policy}{txns or ""}{"" if (policy or txns) else "<span class=muted>None</span>"}</div>')

    with right:
        items = "".join(
            f'<div class="tl-item"><div class="tl-title"><span class="iter">#{esc(s["iteration"])}</span>'
            f'{esc(TOOL_LABEL.get(s["tool"], s["tool"]))}</div>'
            f'<div class="tl-sub">{esc(step_summary(s))}</div></div>'
            for s in case["steps"]
        )
        items += ('<div class="tl-item final"><div class="tl-title">Drafted reply</div>'
                  '<div class="tl-sub">Checked by guardrails</div></div>')
        card(f'<div class="eyebrow">How the agent worked</div><div class="tl">{items}</div>')
        card(f'<div class="eyebrow">Complaint · redacted before AI</div>'
             f'<div class="reply" style="font-size:13.5px;color:var(--muted)">'
             f'{esc(case["redacted_text"])}</div>', "tight")

    if case["status"] in ("pending_review", "escalated"):
        st.markdown('<div class="eyebrow" style="margin-top:8px">Human review</div>', unsafe_allow_html=True)
        r1, r2 = st.columns([1, 2], gap="large")
        reviewer = r1.text_input("Reviewer name", key=f"{scope}-rev{case['id']}", placeholder="e.g. Kartik")
        reason = r1.text_input("Reason (required to reject)", key=f"{scope}-reason{case['id']}")
        edited = r2.text_area("Edit the reply before approving (optional)", value=d["reply_text"],
                              height=150, key=f"{scope}-edit{case['id']}")
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button("Approve & send", key=f"{scope}-ap{case['id']}", type="primary",
                     disabled=not reviewer, width="stretch"):
            body = {"reviewer": reviewer}
            if edited.strip() != d["reply_text"].strip():
                body["edited_reply"] = edited
            api("POST", f"/cases/{case['id']}/approve", json=body)
            st.toast("Case approved")
            st.rerun()
        if b2.button("Reject", key=f"{scope}-rj{case['id']}", disabled=not (reviewer and reason),
                     width="stretch"):
            api("POST", f"/cases/{case['id']}/reject", json={"reviewer": reviewer, "reason": reason})
            st.toast("Case rejected")
            st.rerun()

    if case.get("audit"):
        rows = "".join(
            f'<div class="tl-item"><div class="tl-title">{esc(pretty(a["action"]))} · '
            f'<span class="muted" style="font-weight:500">{esc(a["actor"])}</span></div>'
            f'<div class="tl-sub">{esc(a["at"][:19].replace("T", " "))} UTC'
            f'{" · " + esc(a["detail"]) if a.get("detail") else ""}</div></div>'
            for a in case["audit"]
        )
        card(f'<div class="eyebrow">Audit trail</div><div class="tl">{rows}</div>', "tight")


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
online = api_online()
st.markdown(f"""
<div class="brand">
  <div class="brand-left">
    <div class="logo">D</div>
    <div><h1>DisputeDesk</h1>
      <p>AI first pass for card disputes · every reply is approved by a person</p></div>
  </div>
  <div class="conn"><span class="dot {'' if online else 'off'}"></span>
    {'API connected' if online else 'API offline'}</div>
</div>
""", unsafe_allow_html=True)

tab_new, tab_queue = st.tabs(["New complaint", "Review queue"])

with tab_new:
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        st.markdown('<div class="eyebrow">Try an example</div>', unsafe_allow_html=True)
        cols = st.columns(len(SAMPLES))
        for col, name in zip(cols, SAMPLES, strict=True):
            col.button(name, on_click=use_sample, args=(name,), width="stretch")
        st.session_state.setdefault("cid", "C025")
        customer_id = st.selectbox("Customer", [f"C{i:03d}" for i in range(1, 51)], key="cid")
        text = st.text_area("Complaint", key="complaint", height=170,
                            placeholder="Paste the customer's message exactly as they wrote it…")
        go = st.button("Run triage", type="primary", width="stretch")
    with right:
        steps = [("Redact", "Card numbers, emails and phone numbers are removed before the AI sees anything."),
                 ("Classify", "Category, urgency and vulnerability signals, as structured output."),
                 ("Investigate", "The agent checks real transactions, searches policy and applies the chargeback rules."),
                 ("Verify", "Guardrails check every citation and £ amount. Fraud and vulnerable customers always escalate."),
                 ("Review", "Nothing is sent until a person approves.")]
        items = "".join(f'<div class="tl-item"><div class="tl-title">{esc(t)}</div>'
                        f'<div class="tl-sub">{esc(s)}</div></div>' for t, s in steps)
        card(f'<div class="eyebrow">What happens</div><div class="tl">{items}</div>')

    if go:
        if len((text or "").strip()) < 10:
            st.warning("Please enter at least 10 characters.")
        else:
            with st.spinner("Redacting, classifying, checking transactions and policy…"):
                st.session_state["last_case"] = api(
                    "POST", "/triage", json={"customer_id": customer_id, "text": text})["id"]
    if "last_case" in st.session_state:
        st.markdown("<hr>", unsafe_allow_html=True)
        show_case(api("GET", f"/cases/{st.session_state['last_case']}"), scope="new")

with tab_queue:
    all_cases = api("GET", "/cases")
    counts = {s: sum(c["status"] == s for c in all_cases) for s in STATUS_LABEL}
    st.markdown(f"""
    <div class="stats">
      <div class="glass stat"><div class="label">ALL CASES</div><div class="value">{len(all_cases)}</div></div>
      <div class="glass stat"><div class="label">ESCALATED</div><div class="value" style="color:var(--red)">{counts['escalated']}</div></div>
      <div class="glass stat"><div class="label">PENDING REVIEW</div><div class="value" style="color:var(--amber)">{counts['pending_review']}</div></div>
      <div class="glass stat"><div class="label">APPROVED</div><div class="value" style="color:var(--green)">{counts['approved']}</div></div>
    </div>""", unsafe_allow_html=True)

    f1, f2 = st.columns([1, 3])
    status = f1.selectbox("Show", ["All", "Escalated", "Pending review", "Approved", "Rejected"])
    wanted = {v: k for k, v in STATUS_LABEL.items()}.get(status)
    cases = [c for c in all_cases if wanted is None or c["status"] == wanted]

    if not cases:
        card('<div class="muted">No cases here yet.</div>')
    else:
        rows = "".join(
            f'<div class="qrow"><div class="mono">#{esc(c["id"])}</div><div class="mono muted">'
            f'{esc(c["customer_id"])}</div><div>{esc(pretty(c["category"]))}'
            f'{" <span class=tag>vulnerable</span>" if c["is_vulnerable"] else ""}</div>'
            f'<div class="muted">{esc(pretty(c["urgency"]))} urgency</div>'
            f'<div class="muted mono">{esc(c["created_at"][5:16].replace("T", " "))}</div>'
            f'<div>{badge(c["status"])}</div></div>'
            for c in cases
        )
        head = ('<div class="qrow head"><div>Case</div><div>Customer</div><div>Category</div>'
                '<div>Urgency</div><div>Created</div><div>Status</div></div>')
        card(head + rows, "tight")
        picked = f2.selectbox("Open case", [c["id"] for c in cases],
                              format_func=lambda i: f"Case #{i}")
        st.markdown("<hr>", unsafe_allow_html=True)
        show_case(api("GET", f"/cases/{picked}"), scope="queue")
