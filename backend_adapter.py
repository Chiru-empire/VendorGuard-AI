"""Integration boundary. Provide vendor_backend.py with the same six functions to go live."""
import importlib.util

BACKEND = None
if importlib.util.find_spec("vendor_backend"):
    import vendor_backend as BACKEND

class BackendNotConnected(RuntimeError): pass

def connected(): return BACKEND is not None

# ---------- PREVIEW FIXTURES: synthetic, static, no verification is executed ----------
def _f(rule, stage, title, status, sev, observed, expected, source, why, action):
    return dict(rule_id=rule, stage=stage, title=title, status=status, severity=sev, observed=observed,
                expected=expected, source=source, explanation=why, recommended_action=action)

def _app(i, name, btype, date, status, sev, summary, findings, previous=None):
    actions = [f["recommended_action"] for f in findings if f["status"] in ("FAIL", "WARN")]
    note = None if status == "APPROVED" else dict(recipient="accounts@example.com",
        subject=f"{i}: information required" if status == "PENDING" else f"{i}: onboarding not approved",
        body=f"Hello,\n\n{summary}\n\nRequired:\n" + "\n".join("- " + a for a in actions) + "\n\nProcurement Operations")
    sub = dict(legal_name=name, trade_name=name, business_type=btype, country="India", state="Telangana",
               address="Synthetic address", contact_name="Demo Contact", email="accounts@example.com",
               pan="AAAPZ1234C", gstin="36AAAPZ1234C1Z5", bank_name="Demo Bank", account_holder=name,
               account_number="000011112222", ifsc="DEMO0000001")
    return dict(application_id=i, vendor_name=name, business_type=btype, created_at=date, status=status,
                severity=sev, summary=summary, findings=findings, recommended_actions=actions,
                notification=note, submission=sub, documents=["gst_certificate", "pan_document", "bank_proof"],
                previous_application_id=previous)

_APPS = [
 _app("PREVIEW-001", "Asha Components Pvt Ltd", "Private Limited", "2026-12-28", "APPROVED", "INFO", "Illustrative approved record.",
      [_f("BNK-01", "Cross-document verification", "Account holder matches legal name", "PASS", "INFO", "Names match", "Names match", "Bank proof", "Illustrative pass.", "None")]),
 _app("PREVIEW-002", "Meera Iyer Design Studio", "Sole Proprietorship", "2026-12-29", "APPROVED", "LOW", "Proprietor name differs from trade name, as permitted.",
      [_f("ID-04", "Tax identity validation", "Proprietor identity exception", "PASS", "LOW", "PAN holder: Meera Iyer", "Proprietor's personal PAN", "PAN document", "A sole proprietorship trades under the proprietor's personal PAN, so this name difference is acceptable.", "None")]),
 _app("PREVIEW-003", "Northline Traders", "Partnership", "2026-12-30", "PENDING", "HIGH", "A bank account is shared with another vendor record and needs review.",
      [_f("RSK-02", "Historical risk screening", "Bank account shared across vendors", "FAIL", "HIGH",
          {"_labels": ["This vendor", "Existing vendor"], "Legal name": "Northline Traders", "PAN": "AAAFN1111A", "account_number": "000099998888"},
          {"Legal name": "Southgate Supplies", "PAN": "AAAFS2222B", "account_number": "000099998888"},
          "Vendor registry", "A shared account needs an explanation. It does not by itself indicate wrongdoing.", "Provide a bank letter confirming account ownership.")]),
 _app("PREVIEW-004", "Kiran Logistics LLP", "LLP", "2026-12-31", "REJECTED", "CRITICAL", "Tax identifiers conflict with each other.",
      [_f("TAX-01", "Tax identity validation", "PAN embedded in GSTIN differs", "FAIL", "CRITICAL", "GSTIN contains a different PAN", "GSTIN characters 3-12 equal PAN", "GST certificate and PAN document", "The two documents identify different tax entities.", "Submit matching PAN and GST documents.")]),
 _app("PREVIEW-005", "Deccan Office Supply", "Private Limited", "2027-01-01", "PENDING", "HIGH", "Bank details changed on resubmission.",
      [_f("CHG-01", "Historical risk screening", "Bank account changed", "WARN", "HIGH",
          {"_labels": ["Current", "Previous"], "account_number": "000055556666", "ifsc": "DEMO0000002"},
          {"account_number": "000033334444", "ifsc": "DEMO0000001"},
          "Submission history", "Changes to payment details require independent confirmation.", "Confirm the change through a known contact and attach new bank proof.")], "PREVIEW-000"),
]

def list_applications():
    return BACKEND.list_applications() if BACKEND else _APPS

def get_application(application_id):
    if BACKEND: return BACKEND.get_application(application_id)
    return next((a for a in _APPS if a["application_id"] == application_id), None)

def list_vendors():
    if BACKEND: return BACKEND.list_vendors()
    return [dict(vendor_id=f"V-{n:03}", legal_name=a["vendor_name"], trade_name=a["vendor_name"],
                 business_type=a["business_type"], pan=a["submission"]["pan"], gstin=a["submission"]["gstin"],
                 account_number=a["submission"]["account_number"], status=a["status"], updated_at=a["created_at"])
            for n, a in enumerate(_APPS, 1)]

def list_audit_events(application_id=None):
    if BACKEND: return BACKEND.list_audit_events(application_id)
    ev = [dict(timestamp=a["created_at"], application_id=a["application_id"], stage=f["stage"], rule=f["rule_id"],
               outcome=f["status"], details=f["title"], type="Preview finding",
               **({"before": f["expected"], "after": f["observed"]} if f["rule_id"] == "CHG-01" else {}))
          for a in _APPS for f in a["findings"]]
    return [e for e in ev if application_id in (None, e["application_id"])]

def _pdf(text):
    """Minimal one-page synthetic PDF with extractable text."""
    s = f"BT /F1 12 Tf 40 780 Td (SYNTHETIC DEMO: {text}) Tj ET"
    objs = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>",
            "<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            f"<</Length {len(s)}>>stream\n{s}\nendstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, off = "%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        off.append(len(out)); out += f"{n} 0 obj{o}endobj\n"
    x = len(out)
    out += "xref\n0 6\n0000000000 65535 f \n" + "".join(f"{p:010} 00000 n \n" for p in off)
    return (out + f"trailer<</Size 6/Root 1 0 R>>\nstartxref\n{x}\n%%EOF").encode()

def get_demo_scenario(scenario_id):
    """Inputs and documents only; never a decision."""
    if BACKEND: return BACKEND.get_demo_scenario(scenario_id)
    name, btype, pan, gst_pan, acct = {
        1: ("Lotus Packaging Pvt Ltd", "Private Limited", "AABCL1234D", "AABCL1234D", "100020003001"),
        2: ("Harbor Traders", "Partnership", "AAAFH2345E", "AAAFH2345E", "000099998888"),
        3: ("Ravi Print Works", "Sole Proprietorship", "ABCPR3456F", "ABCPR3456F", "100020003003"),
        4: ("Orbit Freight LLP", "LLP", "AAAFO4567G", "AAAFX9999Z", "100020003004"),
        5: ("Deccan Office Supply", "Private Limited", "AABCD5678H", "AABCD5678H", "000055556666")}[scenario_id]
    holder = "Ravi Kumar" if scenario_id == 3 else name
    sub = dict(legal_name=name, trade_name=name, business_type=btype, country="India", state="Telangana",
               address="12 Demo Road, Hyderabad", contact_name="Ravi Kumar" if scenario_id == 3 else "Demo Contact",
               email="accounts@example.com", pan=pan, gstin=f"36{gst_pan}1Z5", bank_name="Demo Bank",
               account_holder=holder, account_number=acct, ifsc="DEMO0000001")
    docs = {"gst_certificate": _pdf(f"GSTIN {sub['gstin']} Legal name {name}"),
            "pan_document": _pdf(f"PAN {pan} Name {holder}"),
            "bank_proof": _pdf(f"Account {acct} IFSC DEMO0000001 Holder {holder}")}
    return dict(submission=sub, documents=docs, previous_application_id="PREVIEW-005" if scenario_id == 5 else None)

def run_verification(submission, documents, previous_application_id=None):
    """Yields {"type": "stage"|"result", "data": ...}. Never fabricates results."""
    if not BACKEND:
        raise BackendNotConnected("Verification backend is not connected. Add vendor_backend.py to run checks.")
    yield from BACKEND.run_verification(submission, documents, previous_application_id)
