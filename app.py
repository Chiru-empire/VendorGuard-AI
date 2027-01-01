from pathlib import Path
import streamlit as st
import backend_adapter as api
from ui_components import *

st.set_page_config("VendorGuard AI", "🛡️", layout="wide")
html(f"<style>{(Path(__file__).parent / 'assets/style.css').read_text()}</style>")
S = st.session_state
KEYS = "legal_name trade_name business_type country state address contact_name email pan gstin bank_name account_holder account_number ifsc".split()
DOCS = {"gst_certificate": "GST registration certificate", "pan_document": "PAN document", "bank_proof": "Bank proof"}
TYPES = ["", "Private Limited", "Public Limited", "LLP", "Partnership", "Sole Proprietorship"]
for k, v in dict(page="Overview", form={**dict.fromkeys(KEYS, ""), "country": "India"}, docs={}, step=0,
                 prev=None, run=None, nonce=0, selected=None).items():
    S.setdefault(k, v)

def go(page, **kw):
    S.page = page; S.update(kw)
def reset_widgets():
    for k in KEYS: S.pop("w_" + k, None)
    S.nonce += 1
def new_form(sub=None, docs=None, prev=None):
    S.form = {**dict.fromkeys(KEYS, ""), "country": "India", **(sub or {})}
    S.docs, S.prev, S.run, S.step, S.page = docs or {}, prev, None, 0, "New Onboarding"
    reset_widgets()
def load_demo():
    if S.scenario:
        d = api.get_demo_scenario(S.scenario)
        new_form(d["submission"], {k: (f"demo_{k}.pdf", v) for k, v in d["documents"].items()}, d.get("previous_application_id"))

with st.sidebar:
    st.markdown("### 🛡️ VendorGuard AI\nVerify before you pay.")
    for group, pages in {"Workspace": ["Overview", "New Onboarding", "Review Queue"], "Management": ["Vendor Registry", "Audit Trail"]}.items():
        st.markdown(f"**{group}**")
        for p in pages:
            st.button(p, on_click=go, args=(p,), width="stretch", type="primary" if S.page == p else "secondary")
    st.divider(); st.markdown("Demo Environment  \nProcurement Operations")

def overview():
    header("Workspace", "Overview", "Onboarding decisions and unresolved findings")
    st.button("New Vendor Submission", type="primary", on_click=new_form)
    apps = api.list_applications()
    if not apps: return st.info("No applications yet. Start a new vendor submission.")
    counts = {s: sum(a["status"] == s for a in apps) for s in ("APPROVED", "PENDING", "REJECTED")}
    for c, (label, n) in zip(st.columns(4), [("Total Submissions", len(apps)), *((s.title(), n) for s, n in counts.items())]):
        with c: card(f'<span class="muted">{label}</span><b>{n}</b>', "kpi")
    html('<div class="bar">' + "".join(f'<i class="{TONE[s]}" style="flex:{n}"></i>' for s, n in counts.items() if n) + "</div>")
    st.caption("  |  ".join(f"{s.title()}: {n}" for s, n in counts.items()))
    st.subheader("Requires attention")
    replaced = {a.get("previous_application_id") for a in apps}
    urgent = [(a, f) for a in apps if a["status"] != "APPROVED" and a["application_id"] not in replaced
              for f in a["findings"] if f["status"] in ("FAIL", "WARN") and f["severity"] in ("HIGH", "CRITICAL")]
    for a, f in urgent: card(f'{badge(f["severity"])} <b>{esc(a["vendor_name"])}</b>: {esc(f["title"])}')
    if not urgent: st.info("No unresolved high-priority findings.")
    st.subheader("Recent applications")
    q, s = st.columns([3, 1])
    term = q.text_input("Search vendor or ID", key="ov_q").lower()
    status = s.selectbox("Status", ["All", *counts], key="ov_s")
    table(sorted((a for a in apps if term in (a["vendor_name"] + a["application_id"]).lower()
                  and status in ("All", a["status"])), key=lambda a: a["created_at"], reverse=True))

def table(apps):
    if not apps: return st.info("No applications match these filters. Clear the search or filter.")
    widths = [2, 3, 2, 2, 2, 2, 1.5]
    for c, t in zip(st.columns(widths), ["ID", "Vendor", "Business type", "Date", "Decision", "Severity", "Action"]):
        c.markdown(f"**{t}**")
    for a in apps:
        c = st.columns(widths, vertical_alignment="center")
        for col, v in zip(c, [a["application_id"], a["vendor_name"], a["business_type"], a["created_at"][:10]]):
            col.text(v)
        with c[4]: html(badge(a["status"]))
        with c[5]: html(badge(a["severity"]))
        c[6].button("Inspect", key="in_" + a["application_id"], on_click=go, args=("Review Queue",), kwargs={"selected": a["application_id"]})

def onboarding():
    header("Workspace", "New Onboarding", "Incomplete submissions are allowed so missing evidence can be detected")
    st.selectbox("Demo scenario (synthetic inputs)", [0, 1, 2, 3, 4, 5], key="scenario", on_change=load_demo,
                 format_func=["None", "Standard vendor", "Shared bank account", "Sole proprietor identity exception",
                              "Tax identity conflict", "Banking details changed on resubmission"].__getitem__)
    names = ["Business Information", "Banking & Documents", "Review & Submit"]
    st.progress((S.step + 1) / 3, f"Step {S.step + 1} of 3: {names[S.step]}")
    if S.prev: st.info(f"Resubmission of {S.prev}")
    f = S.form
    if S.step < 2:
        cols = st.columns(2)
        for i, k in enumerate(KEYS[:10] if S.step == 0 else KEYS[10:]):
            S.setdefault("w_" + k, f[k])
            label = {"pan": "PAN", "gstin": "GSTIN", "ifsc": "IFSC", "business_type": "Business constitution"}.get(k, k.replace("_", " ").capitalize())
            with cols[i % 2]:
                if k == "business_type": f[k] = st.selectbox(label, TYPES, key="w_" + k)
                else: f[k] = st.text_input(label, key="w_" + k, type="password" if k == "account_number" else "default").strip()
    if S.step == 1:
        for k, label in DOCS.items():
            up = st.file_uploader(label, "pdf", key=f"u_{k}_{S.nonce}")
            if up: S.docs[k] = (up.name, up.getvalue())
            if k in S.docs:
                a, b = st.columns([4, 1])
                a.caption(f"Available: {S.docs[k][0]} ({len(S.docs[k][1]) / 1024:.1f} KB)")
                b.button("Remove", key="rm_" + k, on_click=lambda k=k: (S.docs.pop(k, None), S.update(nonce=S.nonce + 1)))
            else: st.caption("Not uploaded")
    if S.step == 2:
        card(fields({k.replace("_", " ").capitalize(): mask(f[k]) if k in SECRET else f[k] for k in KEYS}))
        card(fields({label: S.docs[k][0] if k in S.docs else "Missing" for k, label in DOCS.items()}))
        if not api.connected(): st.warning("Backend not connected. Verification is disabled; add vendor_backend.py.")
    import re
    rules = {"pan": r"[A-Z]{5}\d{4}[A-Z]", "gstin": r"\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]{3}", "ifsc": r"[A-Z]{4}0[A-Z0-9]{6}",
             "email": r"[^@\s]+@[^@\s]+\.[^@\s]+", "account_number": r"\d{6,18}"}
    hints = {"pan": "PAN: use 5 capitals, 4 digits, 1 capital.", "gstin": "GSTIN: enter all 15 characters in capitals.",
             "ifsc": "IFSC: 4 capitals, a zero, then 6 characters.", "email": "Email: use name@domain.com.",
             "account_number": "Account number: enter 6 to 18 digits."}
    errors = [hints[k] for k, p in rules.items() if f[k] and not re.fullmatch(p, f[k])]
    if not f["legal_name"]: errors.append("Legal name: enter it so the application can be identified.")
    a, b, _ = st.columns([1, 2, 5])
    if S.step: a.button("Back", on_click=lambda: (reset_widgets(), S.update(step=S.step - 1)))
    if S.step < 2:
        if b.button("Continue", type="primary"):
            if errors: st.error("\n\n".join(errors))
            else: reset_widgets(); S.step += 1; S.run = None; st.rerun()
    else:
        if errors: st.error("\n\n".join(errors))
        b.button("Run verification", type="primary", disabled=bool(errors) or not api.connected(),
                 on_click=go, args=("Verification",), kwargs={"run": None})
        st.button("Open verification workspace", on_click=go, args=("Verification",))

def verification():
    header("Workspace", "Verification", "Execution events from the verification backend")
    f = S.form
    left, mid, right = st.columns([1, 1.6, 1])
    with left:
        st.subheader("Submission context")
        card(fields({"Vendor": f["legal_name"], "Application": (S.run or {}).get("id", "Not assigned"),
                     "Constitution": f["business_type"], "PAN": mask(f["pan"]), "GSTIN": mask(f["gstin"]),
                     "Account": mask(f["account_number"]), **{l: S.docs[k][0] if k in S.docs else "Missing" for k, l in DOCS.items()}}))
    with mid:
        st.subheader("Verification pipeline"); slots = [st.empty() for _ in STAGES]
    with right:
        st.subheader("Decision"); panel = st.empty()

    def stage(i, e):
        with slots[i].container():
            status = e.get("status", "WAITING")
            html(f'<div class="card">{badge(status)} <b>{i + 1}. {STAGES[i]}</b><br><span class="muted">{esc(e.get("message", "No event yet"))}</span></div>')
            if e.get("findings"):
                with st.expander(f"Findings: {STAGES[i]}"):
                    for x in e["findings"]: finding(x)
    for i in range(8): stage(i, {})

    if S.run is None and api.connected() and f["legal_name"]:
        S.run = {"events": {}, "result": None, "error": None}
        try:
            docs = {k: S.docs[k][1] if k in S.docs else None for k in DOCS}
            for ev in api.run_verification(dict(f), docs, S.prev):
                d = ev["data"]
                if ev["type"] == "result":
                    failed = any(x["status"] == "FAIL" for x in d["findings"]) or any(e["status"] == "FAILED" for e in S.run["events"].values())
                    if d["status"] == "APPROVED" and (failed or None in docs.values()):
                        raise ValueError("Approval conflicts with failed checks or missing documents.")
                    S.run.update(result=d, id=d["application_id"])
                else:
                    # stage accepts the stage name or its 1-based number
                    i = d["stage"] - 1 if isinstance(d["stage"], int) else STAGES.index(d["stage"])
                    S.run["events"][i] = d; stage(i, d)
            if not S.run["result"]: raise ValueError("The pipeline ended without a decision.")
        except Exception as ex:
            S.run.update(result=None, error=str(ex))
    run = S.run or {"events": {}, "result": None, "error": None}
    for i, e in run["events"].items(): stage(i, e)
    r = run["result"]
    with panel.container():
        if run["error"]:
            st.error(f"Verification did not complete, so no decision was made. {run['error']} Return to onboarding and run again.")
        elif not r:
            card(f'{badge("WAITING")}<p>Awaiting decision</p>' + ("" if api.connected() else "<p>Backend not connected.</p>"))
        else:
            n = {s: sum(x["status"] == s for x in r["findings"]) for s in ("PASS", "WARN", "FAIL")}
            card(f'{badge(r["status"])} {badge(r["severity"])}<p>{esc(r["summary"])}</p>Passed {n["PASS"]}, warnings {n["WARN"]}, failed {n["FAIL"]}'
                 f'<p><b>Next:</b> {esc((r["recommended_actions"] or ["No further action"])[0])}</p>')
    if r: report(r)
    st.button("Back to onboarding", on_click=go, args=("New Onboarding",))

def report(a):
    with st.expander("Evidence & Decision Report", expanded=True):
        for x in a["findings"]: finding(x)
    notification(a.get("notification"), a["application_id"])

def queue():
    header("Workspace", "Review Queue", "Applications needing evidence or correction")
    q, s = st.columns([3, 1])
    term = q.text_input("Search", key="rq_q").lower()
    sev = s.selectbox("Severity", ["All", "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"], key="rq_s")
    items = [a for a in api.list_applications() if a["status"] == "PENDING" and term in (a["vendor_name"] + a["application_id"]).lower() and sev in ("All", a["severity"])]
    for a in items:
        st.button(f'{a["application_id"]} | {a["vendor_name"]} | {a["severity"].title()} | {len(a["recommended_actions"])} open',
                  key="q_" + a["application_id"], on_click=S.update, kwargs={"selected": a["application_id"]})
    if not items: st.info("No pending applications match.")
    a = api.get_application(S.selected) if S.selected else None
    if not a: return st.caption("Select an application to see its evidence.")
    st.divider()
    html(f'<b>{esc(a["vendor_name"])}</b> <span class="mono">{esc(a["application_id"])}</span> {badge(a["status"])}')
    card(fields({"Submitted": a["created_at"], "Previous application": a.get("previous_application_id") or "None",
                 "Required actions": "; ".join(a["recommended_actions"]) or "None"}))
    report(a)
    if a["status"] != "APPROVED":
        st.button("Resubmit with corrections", type="primary", on_click=new_form,
                  args=(a.get("submission"),), kwargs={"prev": a["application_id"]})

def registry():
    header("Management", "Vendor Registry", "Vendor records with masked identifiers")
    term = st.text_input("Search name or ID", key="vr_q").lower()
    rows = [{**v, **{k: mask(v.get(k)) for k in SECRET}} for v in api.list_vendors()
            if term in f'{v["vendor_id"]} {v["legal_name"]} {v["trade_name"]}'.lower()]
    if rows: st.dataframe(rows, hide_index=True, width="stretch")
    else: st.info("No vendor records found.")

def audit():
    header("Management", "Audit Trail", "Chronological verification events")
    events = api.list_audit_events()
    a, b = st.columns(2)
    app_id = a.selectbox("Application", ["All", *sorted({e["application_id"] for e in events})])
    kind = b.selectbox("Event type", ["All", *sorted({e.get("type", e["outcome"]) for e in events})])
    rows = sorted((e for e in events if app_id in ("All", e["application_id"]) and kind in ("All", e.get("type", e["outcome"]))), key=lambda e: e["timestamp"])
    if not rows: return st.info("No audit events match.")
    for e in rows:
        body = f'<span class="mono">{esc(e["timestamp"])} {esc(e["application_id"])}</span> {badge(e["outcome"])}<br>{esc(e["stage"])}, {esc(e["rule"])}: {esc(e["details"])}'
        if e.get("before") and e.get("after"):
            body += fields_raw({"Before": value(e["before"]), "After": value(e["after"])})
        card(body)

if not api.connected():
    st.caption("Synthetic-data demonstration. Records shown are static preview fixtures, not verification results.")
{"Overview": overview, "New Onboarding": onboarding, "Verification": verification, "Review Queue": queue,
 "Vendor Registry": registry, "Audit Trail": audit}[S.page]()
