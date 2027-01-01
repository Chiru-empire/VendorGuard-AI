"""Presentation helpers. All dynamic text is escaped here."""
from html import escape
import streamlit as st
from datetime import datetime, timezone, timedelta
from validator import fail_title

IST = timezone(timedelta(hours=5, minutes=30))
def when(ts):
    try:
        d = datetime.fromisoformat(str(ts))
    except ValueError:
        return str(ts)
    if len(str(ts)) == 10: return d.strftime("%d %b %Y")
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(IST).strftime("%d %b %Y, %H:%M:%S IST")
def ftitle(f): return fail_title(f["rule_id"], f["title"]) if f["status"] in ("FAIL", "WARN") else f["title"]

TONE = {"APPROVED": "ok", "PASS": "ok", "PASSED": "ok", "PENDING": "warn", "WARN": "warn", "WARNING": "warn",
        "REJECTED": "bad", "FAIL": "bad", "FAILED": "bad", "CRITICAL": "bad", "HIGH": "bad", "MEDIUM": "warn",
        "RUNNING": "info", "LOW": "info", "INFO": "info"}
ICON = {"ok": "✓", "warn": "!", "bad": "✕", "info": "i", "idle": "○"}
STAGES = ["Submission received", "Document extraction", "Completeness validation", "Tax identity validation",
          "Cross-document verification", "Historical risk screening", "Decision evaluation",
          "Communication and audit recording"]
SECRET = {"pan", "gstin", "account_number"}

def html(s): st.markdown(s, unsafe_allow_html=True)
def esc(v): return escape(str(v if v not in (None, "") else "Not provided"))
def badge(s):
    t = TONE.get(s, "idle")
    return f'<span class="badge {t}">{ICON[t]} {esc(s.title())}</span>'
def mask(v): return "•••• " + str(v)[-4:] if v else "Not provided"
def card(body, cls=""): html(f'<div class="card {cls}">{body}</div>')
LABEL = {"pan": "PAN", "gstin": "GSTIN", "ifsc": "IFSC", "business_type": "Business constitution", "account_number": "Account number",
         "account_holder": "Account holder", "legal_name": "Legal name", "trade_name": "Trade name", "contact_name": "Contact name", "bank_name": "Bank name"}
MONO = {"PAN", "GSTIN", "IFSC", "Account", "Account number", "Application", "Previous application"}
RANK = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
def label(k): return LABEL.get(k.lower(), k if k != k.lower() else k.replace("_", " ").capitalize())
def fields(d): return '<div class="grid">' + "".join(f'<div><span class="muted">{esc(k)}</span><br><span class="{"mono" if k in MONO else ""}">{esc(v)}</span></div>' for k, v in d.items()) + "</div>"
def header(crumb, title, sub, action=None):
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    with left: html(f'<div class="muted">{esc(crumb)} / {esc(title)}</div><h1>{esc(title)}</h1><div class="muted">{esc(sub)}</div>')
    if action: right.button(action[0], type="primary", on_click=action[1], key="head_action", width="stretch")

def shown(k, x): return esc(mask(x) if k.lower() in SECRET and x else x)
def value(v):
    if isinstance(v, dict):
        return "<br>".join(f"{esc(label(k))}: {shown(k, x)}" for k, x in v.items() if k != "_labels")
    return esc(v)

def finding(f):
    o, e = f.get("observed"), f.get("expected")
    body = f'{badge(f["status"])} {badge(f["severity"])} <span class="mono muted">{esc(f["rule_id"])}</span><h4>{esc(ftitle(f))}</h4>'
    if isinstance(o, dict) and isinstance(e, dict):  # side-by-side: collision or changed field
        a, b = {"RSK-02": ("This Application", "Existing Approved Vendor"), "CHG-01": ("Current Submission", "Previous Submission")}.get(f["rule_id"], o.get("_labels", ["Observed", "Expected"]))
        rows = ""
        for k in (k for k in o if k != "_labels"):
            same = o.get(k) == e.get(k)
            rows += (f'<tr class="{"same" if same else "diff"}"><th>{esc(label(k))}<br><small>{"= Match" if same else "≠ Differs"}</small></th>'
                     f'<td>{shown(k, o.get(k))}</td><td>{shown(k, e.get(k))}</td></tr>')
        body += f'<table class="cmp"><tr><th>Field</th><th>{esc(a)}</th><th>{esc(b)}</th></tr>{rows}</table>'
    else:
        body += '<div class="grid">' + fields_raw({"Observed": value(o), "Expected": value(e)}) + "</div>"
    body += fields_raw({"Source": esc(f.get("source")), "Explanation": esc(f.get("explanation"))})
    body += f'<div class="action"><b>Corrective action</b><br>{esc(f.get("recommended_action"))}</div>'
    card(body, "edge-" + TONE.get(f["status"], "idle"))

def fields_raw(d): return "".join(f'<div><span class="muted">{k}</span><br>{v}</div>' for k, v in d.items())

def notification(n, key, extra=None):
    text = None
    if n:
        st.markdown("#### Vendor communication")
        text = f'To: {n["recipient"]}\nSubject: {n["subject"]}\n\n{n["body"]}'
        card(f'<span class="badge warn">! Draft, not sent</span><p><span class="muted">To</span> {esc(n["recipient"])}<br>'
             f'<span class="muted">Subject</span> <b>{esc(n["subject"])}</b></p><hr><div class="mail">{esc(n["body"])}</div>')
        with st.expander("Copy message text"): st.code(text, language=None, wrap_lines=True)
    a, b, _ = st.columns([1, 1.4, 1])
    if text: a.download_button("Download draft", text, f"{key}_draft.txt", key=f"dl_{key}")
    if extra:
        with b: extra()
