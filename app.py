from pathlib import Path
import pymupdf as fitz
import streamlit as st
import plotly.graph_objects as go_
import backend_adapter as api
from ui_components import *

st.set_page_config("VendorGuard AI", ":material/verified_user:", layout="wide")
html(f"<style>{(Path(__file__).parent / 'assets/style.css').read_text()}</style>")
S = st.session_state
def md(v): return "".join("\\" + c if c in "\\`*_[]<>#:$~|" else c for c in str(v))
KEYS = "legal_name trade_name business_type country state address contact_name email pan gstin bank_name account_holder account_number ifsc".split()
DOCS = {"gst_certificate": "GST registration certificate", "pan_document": "PAN document", "bank_proof": "Bank proof"}
TYPES = ["", "Private Limited", "Public Limited", "LLP", "Partnership", "Sole Proprietorship"]
for k, v in dict(page="Overview", form={**dict.fromkeys(KEYS, ""), "country": "India"}, docs={}, step=0,
                 prev=None, run=None, nonce=0, selected=None, demo=0).items():
    S.setdefault(k, v)

def sync():
    for k in KEYS:
        if "w_" + k in S: S.form[k] = str(S["w_" + k]).strip()
def go(page, **kw):
    sync()
    S.page = page; S.update(kw)
def reset_widgets():
    for k in KEYS: S.pop("w_" + k, None)
    S.nonce += 1
def new_form(sub=None, docs=None, prev=None):
    S.demo = 0; S.pop("demo_pick", None)
    S.form = {**dict.fromkeys(KEYS, ""), "country": "India", **(sub or {})}
    S.docs, S.prev, S.run, S.step, S.page = docs or {}, prev, None, 0, "New Onboarding"
    reset_widgets()
def load_demo(n):
    d = api.get_demo_scenario(n)
    docs = {k: (d.get("filenames", {}).get(k, f"demo_{k}.pdf"), v) for k, v in d["documents"].items() if v}
    new_form(dict(d["submission"]), docs, d.get("previous_application_id"))
    S.demo = n
def pick_demo():
    # Choosing manual entry discards a loaded demo; typed manual data is left alone.
    if not S.demo_pick and S.demo: new_form()
def remove_doc(k):
    S.docs.pop(k, None); S.run = None; S.nonce += 1
MAX_MB = 10

NAV = {"Workspace": ["Overview", "New Onboarding", "Demo Scenarios", "Review Queue"], "Management": ["Vendor Registry", "Audit Trail"]}
with st.sidebar:
    html('<div class="brand"><i></i><div><b>VendorGuard AI</b><br><small>Verify before you pay</small></div></div>')
    for group, pages in NAV.items():
        html(f'<div class="group">{group}</div>')
        for p in pages:
            st.button(p, key="nav_" + p.split()[-1].lower(), on_click=go, args=(p,), width="stretch", type="primary" if S.page == p else "secondary")
    html('<div class="foot">Demo Environment<br>Procurement Operations</div>')

def unresolved(apps):
    replaced = {x.get("previous_application_id") for x in apps}
    return [(x, f) for x in apps if x["status"] != "APPROVED" and x["application_id"] not in replaced
            for f in x["findings"] if f["status"] in ("FAIL", "WARN")]

def overview():
    header("Workspace", "Overview", "Onboarding decisions and unresolved risk", ("New Vendor", new_form))
    apps = api.list_applications()
    if not apps: return st.info("No applications yet. Select New Vendor to start.")
    counts = {s: sum(x["status"] == s for x in apps) for s in ("APPROVED", "PENDING", "REJECTED")}
    kpis = [("Total submissions", len(apps), "info", "file"), ("Approved", counts["APPROVED"], "ok", "check"),
            ("Pending", counts["PENDING"], "warn", "clock"), ("Rejected", counts["REJECTED"], "bad", "x")]
    for col, (name, n, tone, icon) in zip(st.columns(4), kpis):
        with col: card(f'<i class="ico i-{icon} {tone}"></i><span class="muted">{name}</span><b>{n}</b>', "kpi")
    open_items = unresolved(apps)
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown("#### Onboarding outcomes")
        fig = go_.Figure(go_.Pie(labels=[s.title() for s in counts], values=list(counts.values()), hole=.72, sort=False,
                                 marker_colors=["#059669", "#D97706", "#DC2626"], textinfo="none"))
        fig.update_layout(height=200, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                          annotations=[dict(text=f'<b>{counts["APPROVED"] / len(apps):.0%}</b><br>approval rate', showarrow=False, font_size=16)])
        st.plotly_chart(fig, config={"displayModeBar": False}, key="donut")
        st.caption("  |  ".join(f"{s.title()}: {n}" for s, n in counts.items()))
    with right.container(border=True):
        st.markdown("#### Unresolved findings by severity")
        sev = {s: sum(f["severity"] == s for _, f in open_items) for s in RANK}
        html("".join(f'<div class="sev">{badge(s)}<span class="track {TONE[s]}"><i style="width:{n / max(*sev.values(), 1):.0%}"></i></span><b>{n}</b></div>' for s, n in sev.items()))
    st.markdown("#### Priority review")
    urgent = sorted((p for p in open_items if p[1]["severity"] in ("CRITICAL", "HIGH")), key=lambda p: RANK.index(p[1]["severity"]))
    with st.container(border=True):
        for n, (x, f) in enumerate(urgent):
            c = st.columns([2, 3, 5, 1.5], vertical_alignment="center")
            with c[0]: html(badge(f["severity"]))
            c[1].markdown(f"**{md(x['vendor_name'])}**"); c[2].text(ftitle(f))
            c[3].button("Inspect", key=f"pr_{n}", on_click=go, args=("Review Queue",), kwargs={"selected": x["application_id"]})
        if not urgent: st.info("No unresolved high-priority findings.")
    st.markdown("#### Recent applications")
    q, s, v = st.columns([3, 1, 1])
    level = v.selectbox("Severity", ["All", *RANK], key="ov_v", format_func=str.title)
    term = q.text_input("Search vendor or ID", key="ov_q").lower()
    status = s.selectbox("Status", ["All", *counts], key="ov_s", format_func=str.title)
    with st.container(border=True):
        table(sorted((x for x in apps if term in (x["vendor_name"] + x["application_id"]).lower()
                      and status in ("All", x["status"]) and level in ("All", x["severity"])), key=lambda x: x["created_at"], reverse=True))

def table(apps):
    if not apps: return st.info("No applications match these filters. Clear the search or filter.")
    widths = [2, 3, 2, 1.6, 1.8, 1.8, 1.4]
    for c, t in zip(st.columns(widths), ["ID", "Vendor", "Business type", "Date", "Decision", "Severity", "Action"]):
        c.caption(t)
    for x in apps:
        with st.container(key="row_" + x["application_id"]):
            c = st.columns(widths, vertical_alignment="center")
            with c[0]: html(f'<span class="mono">{esc(x["application_id"])}</span>')
            for col, v in zip(c[1:4], [x["vendor_name"], x["business_type"], when(x["created_at"])]): col.text(v)
            with c[4]: html(badge(x["status"]))
            with c[5]: html(badge(x["severity"]))
            c[6].button("Inspect", key="in_" + x["application_id"], on_click=go, args=("Review Queue",), kwargs={"selected": x["application_id"]})

HINT = {"legal_name": "As on the GST certificate", "state": "e.g. Telangana", "email": "accounts@company.com", "pan": "AAAAA9999A",
        "gstin": "15-character GSTIN", "account_number": "6 to 18 digits", "ifsc": "AAAA0XXXXXX"}
GROUPS = [[("Company", KEYS[:3]), ("Location", KEYS[3:6]), ("Contact", KEYS[6:8]), ("Tax identity", KEYS[8:10])], [("Bank account", KEYS[10:])]]

TC = [
    ("TC01", "Standard Vendor", "APPROVED", "Consistent form and documents."),
    ("TC02", "Shared Bank Account", "PENDING", "Run TC01 first to establish the shared account history."),
    ("TC03", "Sole Proprietor", "APPROVED", "Legitimate legal and trade name difference; scanned evidence may require review."),
    ("TC04", "PAN-GSTIN Mismatch", "REJECTED", "GSTIN embeds a different PAN."),
    ("TC05", "Changed Bank Details", "PENDING", "Resubmission with changed payment details."),
    ("TC06", "Wrong Document Type", "PENDING", "Delivery note uploaded instead of PAN."),
    ("TC07", "Missing PAN Document", "PENDING", "Required tax evidence is missing."),
    ("TC08", "Bank Beneficiary Mismatch", "PENDING", "Account holder differs from the legal entity."),
    ("TC09", "Degraded Scanned Document", "PENDING", "Bank proof is unreadable."),
    ("TC10", "Unfamiliar Document Layout", "APPROVED", "Consistent information in unfamiliar layouts."),
]


def scenarios():
    header("Workspace", "Demo Scenarios", "Synthetic inputs. Loading fills the form; you run verification.")
    if not api.connected(): return st.warning("Backend not connected.")
    for n, (code, name, expected, why) in enumerate(TC, 1):
        with st.container(border=True):
            c = st.columns([5, 1.5, 1.5], vertical_alignment="center")
            with c[0]: html(f'<span class="mono muted">{code}</span> <b>{name}</b><br><span class="muted">{why}</span>')
            with c[1]: html('<span class="muted">Expected</span><br>' + badge(expected))
            c[2].button("Load scenario", key=f"load_{n}", on_click=load_demo, args=(n,), width="stretch")
            with st.expander(f"Sample PDFs for {code}"):
                docs = api.get_demo_scenario(n)["documents"]
                for col, (k, title) in zip(st.columns(3), DOCS.items()):
                    if docs.get(k):
                        col.download_button(title, docs[k], f"{code}_{k}.pdf", "application/pdf", key=f"s_{n}_{k}")
                    else:
                        col.caption(f"{title}: intentionally missing")

def onboarding():
    header("Workspace", "New Onboarding", "Incomplete submissions are allowed so missing evidence can be detected")
    names = ["Business Identity", "Banking & Documents", "Review & Verify"]
    html('<div class="steps">' + "".join(f'<div class="{"on" if i == S.step else "done" if i < S.step else ""}"><i>{"✓" if i < S.step else i + 1}</i>{n}</div>' for i, n in enumerate(names)) + "</div>")
    pick, load = st.columns([4, 1], vertical_alignment="bottom")
    S.setdefault("demo_pick", S.demo)
    pick.selectbox("Demo scenario", range(len(TC) + 1), key="demo_pick", on_change=pick_demo,
                   format_func=lambda n: f"{TC[n - 1][0]} \u00b7 {TC[n - 1][1]}" if n else "Manual onboarding")
    load.button("Load Demo", key="load_demo_btn", on_click=lambda: load_demo(S.demo_pick),
                disabled=not S.demo_pick or not api.connected(), width="stretch")
    if S.prev: st.info(f"Resubmission of {S.prev}")
    f = S.form
    main, side = st.columns([3, 1])
    with main:
        if S.step < 2:
            for title, keys in GROUPS[S.step]:
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    cols = st.columns(2)
                    for i, k in enumerate(keys):
                        S.setdefault("w_" + k, f[k])
                        with cols[i % 2]:
                            if k == "business_type":
                                current = f.get(k, "")
                                if current not in TYPES:
                                    current = ""
                                if S.get("w_" + k) not in TYPES:
                                    S["w_" + k] = current
                                f[k] = st.selectbox(
                                    label(k),
                                    TYPES,
                                    key="w_" + k,
                                    format_func=lambda v: v or "Select constitution"
                                )
                            else: f[k] = st.text_input(label(k), key="w_" + k, placeholder=HINT.get(k), type="password" if k == "account_number" else "default").strip()
        if S.step == 1:
            for col, (k, name) in zip(st.columns(3), DOCS.items()):
                with col.container(border=True):
                    st.markdown(f"**{name}**")
                    st.caption(f"{'Replace' if k in S.docs else 'Upload'} PDF \u00b7 Maximum {MAX_MB} MB")
                    up = st.file_uploader(name, "pdf", key=f"u_{k}_{S.nonce}", label_visibility="collapsed")
                    if up:
                        data = up.getvalue()
                        if len(data) > MAX_MB * 1024 * 1024:
                            st.error(f"{md(up.name)} is over {MAX_MB} MB and was not accepted.")
                        elif S.docs.get(k) != (up.name, data):
                            S.docs[k] = (up.name, data); S.run = None
                    if k in S.docs:
                        fname, data = S.docs[k]
                        html('<span class="badge ok">✓ Available</span>'); st.caption(f"{md(fname)} ({len(data) / 1024:.1f} KB)")
                        with st.expander("Preview"):
                            try:
                                with fitz.open(stream=data, filetype="pdf") as pdf:
                                    st.image(pdf[0].get_pixmap(dpi=80).tobytes("png"))
                            except Exception: st.warning("This file cannot be previewed.")
                        st.download_button("Download", data, fname, "application/pdf", key="dd_" + k)
                        st.button("Remove", key="rm_" + k, on_click=remove_doc, args=(k,))
                    else: html('<span class="badge idle">○ Not uploaded</span>')
        if S.step == 2:
            card(fields({label(k): mask(f[k]) if k in SECRET else f[k] for k in KEYS}))
            card(fields({name: S.docs[k][0] if k in S.docs else "Missing" for k, name in DOCS.items()}))
            if not api.connected(): st.warning("Backend not connected. Verification is disabled; add vendor_backend.py.")
    with side:
        items = [(t, all(f[k] for k in keys)) for g in GROUPS for t, keys in g] + [(n, k in S.docs) for k, n in DOCS.items()]
        card(f'<b>Submission checklist</b><br><span class="muted">{sum(ok for _, ok in items)} of {len(items)} provided</span>'
             + "".join(f'<div class="check {"ok" if ok else "idle"}">{"✓" if ok else "○"} <span>{n}</span></div>' for n, ok in items))
        st.button("Browse demo scenarios", on_click=go, args=("Demo Scenarios",))
    import re
    rules = {"pan": r"[A-Z]{5}\d{4}[A-Z]", "gstin": r"\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]{3}", "ifsc": r"[A-Z]{4}0[A-Z0-9]{6}",
             "email": r"[^@\s]+@[^@\s]+\.[^@\s]+", "account_number": r"\d{6,18}"}
    hints = {"pan": "PAN: use 5 capitals, 4 digits, 1 capital.", "gstin": "GSTIN: enter all 15 characters in capitals.",
             "ifsc": "IFSC: 4 capitals, a zero, then 6 characters.", "email": "Email: use name@domain.com.",
             "account_number": "Account number: enter 6 to 18 digits."}
    errors = [hints[k] for k, p in rules.items() if f[k] and not re.fullmatch(p, f[k])]
    if not f["legal_name"]: errors.append("Legal name: enter it so the application can be identified.")
    a, b, _ = st.columns([1, 2, 5])
    if S.step: a.button("Back", on_click=lambda: (sync(), reset_widgets(), S.update(step=S.step - 1)))
    if S.step < 2:
        if b.button("Continue", type="primary"):
            if errors: st.error("\n\n".join(errors))
            else: reset_widgets(); S.step += 1; S.run = None; st.rerun()
    else:
        if errors: st.error("\n\n".join(errors))
        b.button("Run verification", type="primary", disabled=bool(errors) or not api.connected(),
                 on_click=go, args=("Verification",), kwargs={"run": None, "execute_requested": True})
        st.button("Open verification workspace", on_click=go, args=("Verification",))

def verification():
    header("Workspace", "Verification", "Execution events from the verification backend")
    f = S.form
    banner = st.empty()
    left, right = st.columns([1, 2.4])
    with left:
        st.markdown("#### Decision summary"); panel = st.empty()
        st.markdown("#### Submission context")
        context_panel = st.empty()

        def render_context():
            with context_panel.container():
                card(fields({"Vendor": f["legal_name"], "Application": (S.run or {}).get("id", "Not assigned"),
                             "Constitution": f["business_type"], "PAN": mask(f["pan"]), "GSTIN": mask(f["gstin"]),
                             "Account": mask(f["account_number"])}), "stack")

        render_context()
        card(fields({l: S.docs[k][0] if k in S.docs else "Missing" for k, l in DOCS.items()}), "stack")
    with right:
        attention = st.empty()
        st.markdown("#### Verification pipeline"); slots = [st.empty() for _ in STAGES]

    def stage(i, e):
        status = e.get("status", "WAITING"); tone = TONE.get(status, "idle")
        found = sorted(e.get("findings") or [], key=lambda x: x["status"] == "PASS")
        with slots[i].container():
            if found:
                with st.expander(f'{ICON[tone]} {i + 1}. {STAGES[i]}: {e.get("message", "")}'):
                    for x in found: finding(x)
            else:
                html(f'<div class="step {tone}">{ICON[tone]} <b>{i + 1}. {STAGES[i]}</b> <span class="muted">{esc(e.get("message", "Waiting"))}</span></div>')
    for i in range(8): stage(i, {})

    if S.run is None and api.connected() and f["legal_name"] and S.get("execute_requested", False):
        S.execute_requested = False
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
                    render_context()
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
    with banner.container():
        if r:
            card(f'{badge(r["status"])} Highest severity: {badge(r["severity"])}<h3>{esc(r["summary"])}</h3><b>Next action:</b> '
                 f'{esc((r["recommended_actions"] or ["No further action"])[0])}', "banner edge-" + TONE.get(r["status"], "idle"))
    if r:
        bad = sorted((x for x in r["findings"] if x["status"] in ("FAIL", "WARN")), key=lambda x: RANK.index(x["severity"]))
        if bad:
            with attention.container():
                card("<b>Needs attention</b>" + "".join(f'<div class="check">{badge(x["severity"])} <span>{esc(ftitle(x))}</span></div>' for x in bad))
    with panel.container():
        if run["error"]:
            st.error(f"Verification did not complete, so no decision was made. {run['error']} Return to onboarding and run again.")
        elif not r:
            card(f'{badge("WAITING")}<p>Awaiting decision</p>' + ("" if api.connected() else "<p>Backend not connected.</p>"))
        else:
            n = {s: sum(x["status"] == s for x in r["findings"]) for s in ("PASS", "WARN", "FAIL")}
            card("".join(f'<div class="check {TONE[s]}">{ICON[TONE[s]]} <span>{t}</span><b>{n[s]}</b></div>' for s, t in (("PASS", "Passed"), ("WARN", "Warnings"), ("FAIL", "Failed"))))
    if r: report(r)
    st.button("Back to onboarding", on_click=go, args=("New Onboarding",))

def report(x, extra=None):
    st.markdown("#### Evidence and decision report")
    unresolved = [
        f for f in x["findings"]
        if f["status"] in ("FAIL", "WARN")
    ]
    passed = [
        f for f in x["findings"]
        if f["status"] == "PASS"
    ]
    other = [
        f for f in x["findings"]
        if f["status"] not in ("PASS", "FAIL", "WARN")
    ]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total checks", len(x["findings"]))
    c2.metric("Passed", len(passed))
    c3.metric("Warnings", sum(f["status"] == "WARN" for f in unresolved))
    c4.metric("Failed", sum(f["status"] == "FAIL" for f in unresolved))

    if unresolved:
        st.markdown("##### Findings requiring attention")
        for item in sorted(
            unresolved,
            key=lambda f: RANK.index(f["severity"])
        ):
            finding(item)
    else:
        st.success("All supported verification checks satisfied.")

    if passed:
        with st.expander(f"Successful checks ({len(passed)})"):
            for item in passed:
                finding(item)

    if other:
        with st.expander(f"Other checks ({len(other)})"):
            for item in other:
                finding(item)
    notification(x.get("notification"), x["application_id"], extra)

def queue():
    header("Workspace", "Review Queue", "Applications needing evidence or correction")
    inbox, detail = st.columns([1, 2.2])
    with inbox:
        reset = dict(on_change=S.update, kwargs={"selected": None})
        apps = api.list_applications()
        term = st.text_input("Search cases", key="rq_q", **reset).lower()
        state = st.selectbox("Status", ["All", "APPROVED", "PENDING", "REJECTED"], index=2, key="rq_t", format_func=str.title, **reset)
        sev = st.selectbox("Severity", ["All", *RANK], key="rq_s", format_func=str.title, **reset)
        only = st.selectbox("Application ID", ["All", *[x["application_id"] for x in apps]], key="rq_i", **reset)
        items = sorted((x for x in apps if term in (x["vendor_name"] + x["application_id"]).lower() and state in ("All", x["status"])
                        and sev in ("All", x["severity"]) and only in ("All", x["application_id"])), key=lambda x: RANK.index(x["severity"]))
        chosen = S.selected or (items[0]["application_id"] if items else None)
        for x in items:
            bad = [f for f in x["findings"] if f["status"] in ("FAIL", "WARN")]
            st.button(f'**{md(x["vendor_name"])}**  \n{x["severity"].title()} severity, {len(bad)} unresolved  \n{md(ftitle(bad[0]) if bad else x["summary"])}',
                      key="q_" + x["application_id"], on_click=S.update, kwargs={"selected": x["application_id"]},
                      width="stretch", type="primary" if x["application_id"] == chosen else "secondary")
        if not items: st.info("No applications match these filters.")
    with detail:
        x = api.get_application(chosen) if chosen else None
        if not x: return st.info("Select a case to see its evidence.")
        card(f'<h3>{esc(x["vendor_name"])}</h3><span class="mono muted">{esc(x["application_id"])}</span> {badge(x["status"])} {badge(x["severity"])}<p>{esc(x["summary"])}</p>')
        card("<b>Corrective actions</b><br>" + ("<br>".join(map(esc, x["recommended_actions"])) or "None"))
        card(fields({"Submitted": when(x["created_at"]), "Previous application": x.get("previous_application_id") or "None"}))
        def resubmit():
            if x["status"] != "APPROVED":
                st.button("Resubmit with corrections", type="primary", on_click=new_form, args=(x.get("submission"),), kwargs={"prev": x["application_id"]})
        report(x, resubmit)

def registry():
    header("Management", "Vendor Registry", "Vendor records with masked identifiers")
    term = st.text_input("Search name or ID", key="vr_q").lower()
    rows = [{**v, **{k: mask(v.get(k)) for k in SECRET}} for v in api.list_vendors()
            if term in f'{v["vendor_id"]} {v["legal_name"]} {v["trade_name"]}'.lower()]
    if not rows: return st.info("No vendor records found.")
    cols = {"vendor_id": "Vendor ID", "legal_name": "Legal name", "trade_name": "Trade name", "business_type": "Constitution",
            "pan": "PAN", "gstin": "GSTIN", "account_number": "Account", "status": "Status", "updated_at": "Last updated"}
    html('<div class="scroll"><table class="cmp reg"><tr>' + "".join(f"<th>{t}</th>" for t in cols.values()) + "</tr>"
         + "".join("<tr>" + "".join(f'<td>{badge(r["status"]) if k == "status" else esc(when(r.get(k)) if k == "updated_at" else r.get(k))}</td>' for k in cols) + "</tr>" for r in rows) + "</table></div>")

def audit():
    header("Management", "Audit Trail", "Verification events, newest first. Select a row for details.")
    events = api.list_audit_events()
    apps = {a["application_id"]: a for a in api.list_applications()}
    sevs = {(i, x["rule_id"]): x["severity"] for i, a in apps.items() for x in a["findings"]}
    q, a, k, s, v = st.columns([2, 1.6, 1.2, 1.1, 1.1])
    term = q.text_input("Search events", key="au_q").lower()
    app_id = a.selectbox("Application ID", ["All", *sorted({e["application_id"] for e in events})])
    kind = k.selectbox("Event type", ["All", *sorted({e.get("type", e["outcome"]) for e in events})])
    state = s.selectbox("Decision", ["All", "APPROVED", "PENDING", "REJECTED"], format_func=str.title)
    level = v.selectbox("Severity", ["All", *RANK], format_func=str.title)
    def text(e): return ftitle(dict(rule_id=e["rule"], status=e["outcome"], title=e["details"]))
    rows = sorted((e for e in events if term in f'{e["application_id"]} {text(e)} {e["rule"]}'.lower()
                   and app_id in ("All", e["application_id"]) and kind in ("All", e.get("type", e["outcome"]))
                   and state in ("All", apps.get(e["application_id"], {}).get("status"))
                   and level in ("All", sevs.get((e["application_id"], e["rule"])))), key=lambda e: e["timestamp"], reverse=True)
    if not rows: return st.info("No audit events match these filters.")
    st.caption(f"{len(rows)} events")
    picked = st.dataframe([{"Time": when(e["timestamp"]), "Application": e["application_id"], "Event": text(e),
                            "Outcome": e["outcome"].title(), "Severity": sevs.get((e["application_id"], e["rule"]), "").title()} for e in rows],
                          hide_index=True, width="stretch", height=480, on_select="rerun", selection_mode="single-row",
                          key=f"au_{hash((term, app_id, kind, state, level))}").selection.rows
    if picked and picked[0] < len(rows):
        e = rows[picked[0]]
        with st.expander(f"Event details: {md(text(e))}", expanded=True):
            html(fields({"Stage": e["stage"], "Rule": e["rule"], "Type": e.get("type"), "Time": when(e["timestamp"])}))
            if e.get("before") and e.get("after"):
                html('<div class="grid action">' + fields_raw({"Previous Submission": value(e["before"]), "Current Submission": value(e["after"])}) + "</div>")

if not api.connected():
    html('<div class="notice">Synthetic data. Records are static previews, not verification results.</div>')
{"Demo Scenarios": scenarios, "Overview": overview, "New Onboarding": onboarding, "Verification": verification, "Review Queue": queue,
 "Vendor Registry": registry, "Audit Trail": audit}[S.page]()
