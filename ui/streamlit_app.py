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
# Styling: light, calm, one soft glow behind a centered composer.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg: #F8F9FB;
  --card: rgba(255,255,255,0.78);
  --stroke: rgba(31,35,41,0.08);
  --text: #1F2329;
  --muted: #5F6672;
  --faint: #8A919C;
  --accent: #3B6EF5;
  --accent-soft: rgba(59,110,245,0.10);
  --red: #D93A3A;   --red-bg: #FDF0F0;   --red-line: #F4CACA;
  --amber: #B7791F; --amber-bg: #FFF7E8; --amber-line: #F6DDB0;
  --green: #1E8E5A; --green-bg: #ECF8F2; --green-line: #BFE6D2;
  --slate: #66707F; --slate-bg: #F1F3F6; --slate-line: #DCE0E6;
  --radius: 20px;
  --shadow: 0 1px 2px rgba(31,35,41,.05), 0 10px 30px -12px rgba(31,35,41,.14);
}

[data-testid="stAppViewContainer"] *:not([data-testid="stIconMaterial"]):not(.mono):not(.chip) {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(ellipse 55% 45% at 52% 38%, rgba(160,196,255,0.55), rgba(160,196,255,0) 70%),
    radial-gradient(ellipse 40% 35% at 70% 30%, rgba(186,226,255,0.45), rgba(186,226,255,0) 70%),
    var(--bg);
  background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer,
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
.block-container { padding-top: 1.6rem; padding-bottom: 5rem; max-width: 1240px; }

/* ---------- top bar ---------- */
.topbar { display:flex; align-items:center; justify-content:space-between; }
.brand { display:flex; align-items:center; gap:10px; font-weight:600; font-size:16px; color:var(--text); }
.mark { width:28px; height:28px; border-radius:9px; display:grid; place-items:center; color:#fff;
  font-size:14px; font-weight:700; background: linear-gradient(135deg, #3B6EF5, #22B8CF); }
.status { display:flex; align-items:center; gap:8px; font-size:14px; font-weight:500; color:var(--text);
  padding: 9px 16px; border-radius:999px; background:#F0F2F5; }
.dot { width:8px; height:8px; border-radius:50%; background: var(--green); }
.dot.off { background: var(--red); }

/* ---------- hero ---------- */
.hero { text-align:center; margin: 13vh 0 28px; }
.hero h1 { font-size: 44px; font-weight: 400; letter-spacing: -0.02em; color: var(--text); margin:0; }
.hero p { font-size: 15px; color: var(--muted); margin: 12px 0 0; }
.hero.small { margin: 4vh 0 22px; }
.hero.small h1 { font-size: 32px; }

/* ---------- composer pill ---------- */
.st-key-composer {
  background: #fff; border-radius: 32px; border: 1px solid rgba(31,35,41,.06);
  box-shadow: 0 1px 2px rgba(31,35,41,.06), 0 12px 32px -10px rgba(59,110,245,.25);
  padding: 6px 10px 6px 18px;
}
/* text box: no inner border, sits flat inside the pill */
.st-key-complaint [data-testid="stTextAreaRootElement"] {
  border: none !important; background: transparent !important; box-shadow: none !important;
}
.st-key-complaint textarea {
  border: none !important; background: transparent !important; box-shadow: none !important;
  font-size: 17px !important; color: var(--text) !important; padding: 14px 4px !important;
  resize: none !important; min-height: 56px !important; outline: none !important;
}
.st-key-complaint textarea::placeholder { color: var(--faint) !important; }

/* customer picker: reads like a quiet inline menu */
.st-key-cid [role="group"] {
  border: none !important; background: transparent !important; box-shadow: none !important;
  display: flex; align-items: center; border-radius: 999px !important; padding-left: 8px;
}
.st-key-cid [role="group"]:hover { background: #F2F4F7 !important; }
.st-key-cid [role="group"]::before {
  content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--accent);
  margin-right: 6px; flex-shrink: 0;
}
.st-key-cid input { min-width: 52px; font-size: 15px !important; font-weight: 500 !important; color: var(--text) !important;
  background: transparent !important; cursor: pointer; }

/* round send button */
.st-key-send { display: flex; justify-content: flex-end; }
.st-key-send button { flex-shrink: 0;
  width: 46px !important; height: 46px !important; min-height: 46px !important; padding: 0 !important;
  border-radius: 50% !important; background: var(--accent) !important; border: none !important;
  color: #fff !important; box-shadow: 0 6px 16px -6px rgba(59,110,245,.7) !important;
}
.st-key-send button:hover { background: #2F5DDB !important; }

/* ---------- mode toggle ---------- */
.st-key-mode { width: 100% !important; display: flex; justify-content: center; margin-top: 6px; }
.st-key-mode [role="radiogroup"] { gap: 4px; justify-content: center; }
.st-key-mode button {
  border: none !important; background: transparent !important; box-shadow: none !important;
  border-radius: 999px !important; padding: 7px 18px !important; min-height: 0 !important;
}
.st-key-mode button p { color: var(--muted); font-size: 15px; font-weight: 500; }
.st-key-mode button[aria-checked="true"] {
  background: #fff !important;
  box-shadow: 0 1px 2px rgba(31,35,41,.08), 0 2px 10px rgba(31,35,41,.07) !important;
}
.st-key-mode button[aria-checked="true"] p { color: var(--text); }

/* ---------- suggestions ---------- */
.st-key-sugg { margin-top: 26px; }
.st-key-sugg .stButton > button {
  justify-content: flex-start; background: transparent; border: none; box-shadow: none;
  color: var(--text); font-weight: 400; padding: 10px 14px; border-radius: 14px; min-height: 0;
}
.st-key-sugg .stButton > button > div { justify-content: flex-start; }
.st-key-sugg .stButton > button p { font-size: 16px; }
.st-key-sugg .stButton > button:hover { background: rgba(255,255,255,.7); color: var(--text); }
.st-key-sugg [data-testid="stIconMaterial"] { color: var(--muted); font-size: 20px; margin-right: 6px; }

/* ---------- cards ---------- */
.card { background: var(--card); border: 1px solid var(--stroke); border-radius: var(--radius);
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); box-shadow: var(--shadow);
  padding: 22px 24px; margin-bottom: 16px; }
.card.tight { padding: 16px 20px; }
.eyebrow { font-size: 11.5px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase;
  color: var(--faint); margin-bottom: 10px; }
.muted { color: var(--muted); }
.mono { font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 12.5px; }

.stats { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; margin-bottom: 16px; }
.stat { padding: 16px 18px; margin: 0; }
.stat .label { font-size: 12px; color: var(--faint); font-weight: 500; }
.stat .value { font-size: 20px; font-weight: 600; margin-top: 4px; color: var(--text); letter-spacing:-.01em; }
.stat .sub { font-size: 12.5px; color: var(--muted); margin-top: 3px; }

.badge { display:inline-flex; align-items:center; gap:7px; font-size:12.5px; font-weight:600;
  padding: 5px 12px; border-radius: 999px; border:1px solid; }
.badge::before { content:""; width:6px; height:6px; border-radius:50%; background: currentColor; }
.b-escalated { color: var(--red); background: var(--red-bg); border-color: var(--red-line); }
.b-pending_review { color: var(--amber); background: var(--amber-bg); border-color: var(--amber-line); }
.b-approved { color: var(--green); background: var(--green-bg); border-color: var(--green-line); }
.b-rejected { color: var(--slate); background: var(--slate-bg); border-color: var(--slate-line); }
.chip { display:inline-block; font-family:'JetBrains Mono', monospace; font-size:11.5px; color:#2F55C7;
  padding: 4px 9px; margin: 6px 6px 0 0; border-radius: 8px; background: var(--accent-soft);
  border: 1px solid rgba(59,110,245,.18); }
.chip.txn { color:#0F7A6B; background: rgba(20,160,140,.08); border-color: rgba(20,160,140,.2); }
.tag { display:inline-block; font-size:11.5px; font-weight:500; color: var(--red); background: var(--red-bg);
  padding:2px 8px; border-radius:7px; margin-left:8px; }

.case-head { display:flex; align-items:center; justify-content:space-between; margin: 8px 0 16px; }
.case-head h2 { font-size: 22px; font-weight: 600; margin:0; color: var(--text); letter-spacing:-.01em; }
.case-head .meta { font-size: 13.5px; color: var(--muted); margin-top: 4px; }
.case-head a { color: var(--accent); text-decoration: none; font-weight: 500; }

.alert { border-radius: 16px; padding: 14px 18px; margin-bottom: 16px; border:1px solid;
  font-size: 14px; color: #7A2121; background: var(--red-bg); border-color: var(--red-line); }
.alert b { color: var(--red); font-weight: 600; }
.alert ul { margin: 8px 0 0; padding-left: 18px; }
.alert li { margin: 3px 0; }

.reply { font-size: 15.5px; line-height: 1.7; color: var(--text); white-space: pre-wrap; }

.tl { position: relative; padding-left: 22px; }
.tl::before { content:""; position:absolute; left:6px; top:6px; bottom:6px; width:1.5px;
  background: linear-gradient(180deg, rgba(59,110,245,.5), rgba(34,184,207,.35)); }
.tl-item { position: relative; margin-bottom: 14px; }
.tl-item:last-child { margin-bottom: 0; }
.tl-item::before { content:""; position:absolute; left:-20px; top:5px; width:9px; height:9px;
  border-radius:50%; background:#fff; border: 2px solid var(--accent); }
.tl-item.final::before { background: var(--accent); }
.tl-title { font-size: 14px; font-weight: 600; color: var(--text); }
.tl-title .iter { color: var(--faint); font-weight: 500; margin-right: 6px; }
.tl-sub { font-size: 13px; color: var(--muted); margin-top: 3px; line-height: 1.5; }

.qrow { display:grid; grid-template-columns: 70px 80px 1.4fr 1fr 120px 150px; align-items:center;
  gap: 10px; padding: 13px 6px; border-bottom: 1px solid var(--stroke); font-size: 14px; color: var(--text); }
.qrow.head { color: var(--faint); font-size: 11.5px; font-weight: 600; letter-spacing:.08em;
  text-transform: uppercase; padding-top: 2px; }
.qrow:last-child { border-bottom: none; }

/* ---------- native widgets outside the composer ---------- */
.stTextArea textarea, .stTextInput input { background: #fff !important; border-radius: 12px !important; }
label p { color: var(--muted) !important; font-size: 13px !important; font-weight: 500 !important; }
.stButton > button { border-radius: 12px; font-weight: 600; transition: all .15s ease; }
hr { border-color: var(--stroke); margin: 28px 0; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def esc(x) -> str:
    return html.escape(str(x)) if x is not None else ""


def card(inner: str, cls: str = "") -> None:
    st.markdown(f'<div class="card {cls}">{inner}</div>', unsafe_allow_html=True)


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


def safe_url(url: str | None) -> str | None:
    """Only render links we trust the shape of (no javascript: or data: URLs)."""
    return url if isinstance(url, str) and url.startswith("https://") else None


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

# (button label, material icon, customer, complaint text)
SAMPLES = [
    ("Charged twice by my gym", ":material/content_copy:", "C025",
     "Hi, I've been charged twice for my FitZone Gym membership, £46.82 taken two times on the "
     "same day about 5 weeks ago. Please refund the extra one."),
    ("My refund never arrived", ":material/undo:", "C002",
     "VoltMobile promised me a refund of £35.10 weeks ago when I cancelled my add-on and I've "
     "heard nothing since. This is poor."),
    ("A customer going through a hard time", ":material/favorite:", "C033",
     "SkyWay Airlines charged me £448.29 twice for one flight last week. I'm in the middle of "
     "chemotherapy at the moment and money is very tight. Please help."),
    ("A payment I don't recognise", ":material/gpp_maybe:", "C003",
     "Someone has used my card 4111 1111 1111 1111 to pay £374.46 to PAYZ*GLOBALSHOP last week. "
     "I still have the card. Call me on 07700 900003."),
]


def use_sample(i: int) -> None:
    _, _, cid, text = SAMPLES[i]
    st.session_state["cid"] = cid
    st.session_state["complaint"] = text


# ---------------------------------------------------------------------------
# Case view
# ---------------------------------------------------------------------------
def show_case(case: dict, scope: str) -> None:
    """scope keeps widget keys unique when the same case is shown in two places."""
    c, d, g = case["classification"], case["draft"], case["guardrails"]
    amount = f"£{c['amount_gbp']:,.2f}" if c["amount_gbp"] is not None else "—"
    trace = safe_url(g.get("trace_url"))
    trace_link = f' · <a href="{esc(trace)}" target="_blank">Open trace ↗</a>' if trace else ""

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
      <div class="card stat"><div class="label">Category</div><div class="value">{esc(pretty(c['category']))}</div></div>
      <div class="card stat"><div class="label">Urgency</div><div class="value">{esc(pretty(c['urgency']))}</div></div>
      <div class="card stat"><div class="label">Vulnerable</div><div class="value">{'Yes' if c['is_vulnerable'] else 'No'}</div>
        <div class="sub">{esc(c.get('vulnerability_reason') or 'No signals found')}</div></div>
      <div class="card stat"><div class="label">Amount</div><div class="value">{esc(amount)}</div>
        <div class="sub">{esc(c.get('merchant') or '')}</div></div>
    </div>
    """, unsafe_allow_html=True)

    if g["reasons"]:
        items = "".join(f"<li>{esc(r)}</li>" for r in g["reasons"])
        st.markdown(f'<div class="alert"><b>Escalated to a specialist</b><ul>{items}</ul></div>',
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
             f'<div style="margin-top:18px"><div class="eyebrow" style="margin-bottom:0">Sources</div>'
             f'{policy}{txns}{"" if (policy or txns) else "<span class=muted>None</span>"}</div>')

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
             f'<div class="reply" style="font-size:14px;color:var(--muted)">'
             f'{esc(case["redacted_text"])}</div>', "tight")

    if case["status"] in ("pending_review", "escalated"):
        st.markdown('<div class="eyebrow" style="margin-top:8px">Human review</div>',
                    unsafe_allow_html=True)
        r1, r2 = st.columns([1, 2], gap="large")
        reviewer = r1.text_input("Reviewer name", key=f"{scope}-rev{case['id']}",
                                 placeholder="e.g. Kartik")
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
<div class="topbar">
  <div class="brand"><div class="mark">D</div>DisputeDesk</div>
  <div class="status"><span class="dot {'' if online else 'off'}"></span>
    {'API connected' if online else 'API offline'}</div>
</div>
""", unsafe_allow_html=True)

st.session_state.setdefault("mode", "New complaint")
if st.session_state["mode"] is None:  # clicking the active segment clears it; keep a value
    st.session_state["mode"] = "New complaint"
mode = st.session_state["mode"]
has_case = "last_case" in st.session_state

if mode == "New complaint":
    title, sub = ("What's the customer saying?",
                  "Paste a complaint. DisputeDesk checks the account and policy, drafts a reply, "
                  "and a person approves it.")
else:
    title, sub = "Review queue", "Every case waits here until a person approves or rejects it."
small = has_case or mode != "New complaint"
st.markdown(f'<div class="hero {"small" if small else ""}"><h1>{esc(title)}</h1>'
            f'<p>{esc(sub)}</p></div>', unsafe_allow_html=True)

go, text, customer_id = False, "", "C025"
_, mid, _ = st.columns([1, 2.6, 1])
with mid:
    if mode == "New complaint":
        with st.container(key="composer"):
            c1, c2, c3 = st.columns([5.4, 1.9, 0.75], vertical_alignment="center", gap="small")
            text = c1.text_area("Complaint", key="complaint", height=68, label_visibility="collapsed",
                                placeholder="Paste the customer's complaint…")
            st.session_state.setdefault("cid", "C025")
            customer_id = c2.selectbox("Customer", [f"C{i:03d}" for i in range(1, 51)], key="cid",
                                       label_visibility="collapsed")
            go = c3.button("", icon=":material/arrow_upward:", type="primary", key="send",
                           help="Run triage")

    st.segmented_control("Mode", ["New complaint", "Review queue"], key="mode",
                         label_visibility="collapsed")

    if mode == "New complaint" and not has_case:
        with st.container(key="sugg"):
            for i, (label, icon, _, _) in enumerate(SAMPLES):
                st.button(label, icon=icon, key=f"s{i}", on_click=use_sample, args=(i,))

if mode == "New complaint":
    if go:
        if len((text or "").strip()) < 10:
            st.warning("Please enter at least 10 characters.")
        else:
            with st.spinner("Redacting, classifying, checking transactions and policy…"):
                st.session_state["last_case"] = api(
                    "POST", "/triage", json={"customer_id": customer_id, "text": text})["id"]
            st.rerun()
    if "last_case" in st.session_state:
        st.markdown("<hr>", unsafe_allow_html=True)
        show_case(api("GET", f"/cases/{st.session_state['last_case']}"), scope="new")
else:
    all_cases = api("GET", "/cases")
    counts = {s: sum(c["status"] == s for c in all_cases) for s in STATUS_LABEL}
    st.markdown(f"""
    <div class="stats" style="margin-top:8px">
      <div class="card stat"><div class="label">All cases</div><div class="value">{len(all_cases)}</div></div>
      <div class="card stat"><div class="label">Escalated</div><div class="value" style="color:var(--red)">{counts['escalated']}</div></div>
      <div class="card stat"><div class="label">Pending review</div><div class="value" style="color:var(--amber)">{counts['pending_review']}</div></div>
      <div class="card stat"><div class="label">Approved</div><div class="value" style="color:var(--green)">{counts['approved']}</div></div>
    </div>""", unsafe_allow_html=True)

    f1, f2, _ = st.columns([1, 1, 2])
    status = f1.selectbox("Show", ["All", "Escalated", "Pending review", "Approved", "Rejected"])
    wanted = {v: k for k, v in STATUS_LABEL.items()}.get(status)
    cases = [c for c in all_cases if wanted is None or c["status"] == wanted]

    if not cases:
        card('<div class="muted">No cases here yet.</div>')
    else:
        picked = f2.selectbox("Open case", [c["id"] for c in cases],
                              format_func=lambda i: f"Case #{i}")
        rows = "".join(
            f'<div class="qrow"><div class="mono">#{esc(c["id"])}</div><div class="mono muted">'
            f'{esc(c["customer_id"])}</div><div>{esc(pretty(c["category"]))}'
            f'{"<span class=tag>vulnerable</span>" if c["is_vulnerable"] else ""}</div>'
            f'<div class="muted">{esc(pretty(c["urgency"]))} urgency</div>'
            f'<div class="muted mono">{esc(c["created_at"][5:16].replace("T", " "))}</div>'
            f'<div>{badge(c["status"])}</div></div>'
            for c in cases
        )
        head = ('<div class="qrow head"><div>Case</div><div>Customer</div><div>Category</div>'
                '<div>Urgency</div><div>Created</div><div>Status</div></div>')
        card(head + rows, "tight")
        st.markdown("<hr>", unsafe_allow_html=True)
        show_case(api("GET", f"/cases/{picked}"), scope="queue")
