"""Presentation helpers. All dynamic text is escaped here."""
from html import escape
import streamlit as st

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
def fields(d): return "".join(f'<div><span class="muted">{esc(k)}</span><br><span class="mono">{esc(v)}</span></div>' for k, v in d.items())
def header(crumb, title, sub):
    html(f'<div class="muted">{esc(crumb)} / {esc(title)}</div>'); st.title(title); st.caption(sub)

def value(v):
    if isinstance(v, dict):
        return "<br>".join(f"{esc(k)}: {esc(mask(x) if k.lower() in SECRET and x else x)}" for k, x in v.items() if k != "_labels")
    return esc(v)

def finding(f):
    o, e = f.get("observed"), f.get("expected")
    body = f'{badge(f["status"])} {badge(f["severity"])} <span class="mono">{esc(f["rule_id"])}</span><p><b>{esc(f["title"])}</b></p>'
    if isinstance(o, dict) and isinstance(e, dict):  # side-by-side: collision or changed field
        a, b = o.get("_labels", ["Observed", "Expected"])
        rows = "".join(f"<tr><th>{esc(k)}</th><td>{value({k: o.get(k)}).split(': ',1)[1]}</td><td>{value({k: e.get(k)}).split(': ',1)[1]}</td></tr>" for k in o if k != "_labels")
        body += f'<table class="cmp"><tr><th>Field</th><th>{esc(a)}</th><th>{esc(b)}</th></tr>{rows}</table>'
    else:
        body += fields_raw({"Observed": value(o), "Expected": value(e)})
    body += fields({"Source": f.get("source"), "Explanation": f.get("explanation"), "Corrective action": f.get("recommended_action")})
    card(body)

def fields_raw(d): return "".join(f'<div><span class="muted">{k}</span><br>{v}</div>' for k, v in d.items())

def notification(n, key):
    if not n: return
    st.markdown("**Vendor communication: generated draft, not sent**")
    text = f'To: {n["recipient"]}\nSubject: {n["subject"]}\n\n{n["body"]}'
    st.code(text, language=None, wrap_lines=True)
    st.download_button("Download draft", text, f"{key}_draft.txt", key=f"dl_{key}")
