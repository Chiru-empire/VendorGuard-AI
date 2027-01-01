import re
from demo_data import gstin,FIELDS

def norm(v): return ' '.join(str(v or '').upper().split())
def mask(v): return '\u2022'*4+str(v)[-4:] if v else 'Missing'
FAILURE_TITLES = {
    "SUB-01": "Required submission fields are missing",
    "DOC-01": "Required documents could not be fully extracted",
    "TAX-01": "Invalid PAN format",
    "TAX-02": "Invalid GSTIN format or checksum",
    "TAX-03": "PAN embedded in GSTIN does not match submitted PAN",
    "TAX-04": "GST registration state or country mismatch",
    "TAX-05": "PAN type does not match business constitution",
    "BNK-01": "Bank beneficiary differs from legal identity",
    "BNK-02": "Invalid bank account or IFSC format",
    "RSK-01": "Previous application identity could not be confirmed",
    "RSK-02": "Bank account shared across unrelated vendors",
    "CHG-01": "Bank details changed since previous submission",
}

ACTIONS = {
    "TAX-01": (
        "Check the PAN against the PAN document and correct "
        "the submitted identifier."
    ),
    "TAX-02": (
        "Check the GSTIN against the GST registration certificate."
    ),
    "TAX-03": (
        "Provide a PAN document and GST registration certificate "
        "belonging to the same legal entity, then resubmit."
    ),
    "BNK-01": (
        "Provide bank-issued account ownership evidence identifying "
        "the registered legal entity or proprietor."
    ),
    "RSK-02": (
        "Provide a recent bank-issued account ownership letter. "
        "Procurement must independently confirm ownership and "
        "resolve the existing vendor account association before approval."
    ),
    "CHG-01": (
        "Provide updated bank ownership proof and written authorisation "
        "for the banking change. Procurement must independently "
        "verify the change using a previously trusted contact."
    ),
    "RSK-01": (
        "Confirm the original application reference and provide "
        "matching legal identity documents."
    ),
}


def finding(rule,stage,title,ok,severity,observed,expected,source,action):
    if not ok:
        title = FAILURE_TITLES.get(rule, title)
        action = ACTIONS.get(rule, action)

        if rule.startswith("DOC-") and rule != "DOC-01":
            document = rule.removeprefix("DOC-").replace("_", " ")
            title = f"Could not verify {document}"
            action = (
                f"Upload a readable and complete {document} PDF "
                "with all required fields."
            )

        if rule.startswith("MATCH-"):
            action = (
                "Compare the submitted value with the supporting "
                "document, correct the inconsistent information "
                "and resubmit."
            )

    if isinstance(observed, dict):
        if rule == "RSK-02":
            observed = {
                **observed,
                "_labels": [
                    "This application",
                    "Existing approved vendor"
                ]
            }
        elif rule == "CHG-01":
            observed = {
                **observed,
                "_labels": [
                    "Current submission",
                    "Previous submission"
                ]
            }
    return dict(rule_id=rule,stage=stage,title=title,status='PASS' if ok else 'FAIL',severity='INFO' if ok else severity,observed=observed,expected=expected,source=source,explanation='Check satisfied.' if ok else title+'. '+action,recommended_action='None' if ok else action)

def checks(s, extracted, errors, history, previous, previous_id):
    f=[]
    def add(*a): f.append(finding(*a))
    required=('legal_name','trade_name','business_type','country','state','address','contact_name','email','pan','gstin','bank_name','account_holder','account_number','ifsc')
    missing=[k for k in required if not s.get(k)]
    add('SUB-01','Submission received','Required submission fields',not missing,'MEDIUM',', '.join(missing) or 'Complete','All required fields','Submission','Complete missing fields')
    for k in FIELDS:
        add('DOC-'+k, 'Document extraction','Document readability and type',not errors[k],'MEDIUM',errors[k] or 'Extracted','Readable matching document',k,'Upload a readable matching PDF')
    add('DOC-01','Completeness validation','All required documents extracted',not any(errors.values()),'MEDIUM',str(sum(not x for x in errors.values())),'3','Documents','Supply all required documents')
    p=norm(s.get('pan')); g=norm(s.get('gstin')); validp=bool(re.fullmatch(r'[A-Z]{5}\d{4}[A-Z]',p)); validg=bool(re.fullmatch(r'\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]',g))
    add('TAX-01','Tax identity validation','PAN format',validp,'MEDIUM',mask(p),'Valid PAN format','Submission','Correct PAN')
    add('TAX-02','Tax identity validation','GSTIN format and checksum',validg and gstin(g[2:12],g[:2])==g,'MEDIUM',mask(g),'Valid GSTIN checksum','Submission','Correct GSTIN')
    if validp and validg: add('TAX-03','Tax identity validation','PAN embedded in GSTIN matches',p==g[2:12],'CRITICAL',mask(g[2:12]),mask(p),'Submission tax identifiers','Provide consistent tax identifiers')
    states={'TELANGANA':'36','KARNATAKA':'29','MAHARASHTRA':'27','TAMIL NADU':'33','ANDHRA PRADESH':'37','DELHI':'07','GUJARAT':'24','KERALA':'32'}
    add('TAX-04','Tax identity validation','Supported country and state code',norm(s.get('country'))=='INDIA' and states.get(norm(s.get('state')))==g[:2] and bool(g),'MEDIUM',g[:2] or 'Missing',states.get(norm(s.get('state')),'Supported Indian state'),'Submission','Confirm state and GST registration')
    typ={'Private Limited':'C','Public Limited':'C','LLP':'F','Partnership':'F','Sole Proprietorship':'P'}.get(s.get('business_type'))
    add('TAX-05','Tax identity validation','PAN constitution matches',validp and p[3]==typ,'MEDIUM',p[3:4],typ or 'Supported constitution','Submission','Confirm business constitution')
    for kind, vals in extracted.items():
        if errors[kind]:
            manual_review = (
                "source evidence requires manual verification"
                in str(errors[kind]).lower()
            )

            f.append(dict(
                rule_id="REVIEW-" + kind,
                stage="Cross-document verification",
                title="Document comparisons require manual review",
                status="WARN",
                severity="MEDIUM",
                observed="Evidence not independently verified",
                expected="Verified supporting evidence",
                source=kind,
                explanation="Dependent checks cannot be confirmed.",
                recommended_action="Review the original document."
            ))

            if manual_review:
                for key, val in vals.items():
                    if key not in FIELDS[kind]:
                        continue

                    if norm(val) != norm(s.get(key)):
                        f.append(dict(
                            rule_id="POTENTIAL-" + kind + "-" + key,
                            stage="Cross-document verification",
                            title="Potential " + key.replace("_", " ") + " mismatch",
                            status="WARN",
                            severity="HIGH",
                            observed="AI-extracted value differs",
                            expected="Value consistent with submission",
                            source=kind,
                            explanation="AI detected a possible inconsistency, but the source evidence requires independent verification.",
                            recommended_action="Manually verify the document against the submitted information."
                        ))

            continue
        for key,val in vals.items():
            secret=key in ('pan','gstin','account_number','ifsc'); obs=mask(val) if secret else val; exp=mask(s.get(key)) if secret else s.get(key,'')
            add('MATCH-'+kind+'-'+key,'Cross-document verification',key.replace('_',' ').title()+(
        ' matches submission'
        if norm(val)==norm(s.get(key))
        else ' differs from submission'
    ),norm(val)==norm(s.get(key)),'CRITICAL' if key in ('pan','gstin') else 'HIGH',obs,exp,kind,'Provide consistent supporting evidence')
    add('BNK-01','Cross-document verification','Bank beneficiary matches legal identity',norm(s.get('account_holder'))==norm(s.get('legal_name')) and bool(s.get('legal_name')),'HIGH',s.get('account_holder'),s.get('legal_name'),'Submission and bank proof','Confirm beneficiary ownership')
    add('BNK-02','Cross-document verification','Bank account and IFSC format',bool(re.fullmatch(r'\d{6,18}',s.get('account_number',''))) and bool(re.fullmatch(r'[A-Z]{4}0[A-Z0-9]{6}',norm(s.get('ifsc')))),'MEDIUM',mask(s.get('account_number')),'Valid account and IFSC','Submission','Correct banking details')
    collision=next((a['submission'] for a in history if a['status']=='APPROVED' and norm(a['submission'].get('pan'))!=p and s.get('account_number') and a['submission'].get('account_number')==s.get('account_number') and norm(a['submission'].get('ifsc'))==norm(s.get('ifsc'))),None)
    add('RSK-02','Historical risk screening','Bank account unique across legal entities',not collision,'HIGH',{'Legal name':s.get('legal_name'),'account_number':mask(s.get('account_number'))}, {'Legal name':collision['legal_name'],'account_number':mask(collision['account_number'])} if collision else 'No unrelated approved vendor match','Vendor registry','Independently confirm account ownership')
    if previous_id:
        same=bool(previous and norm(previous['submission'].get('pan'))==p and p)
        add('RSK-01','Historical risk screening','Resubmission identity matches',same,'HIGH','Matched' if same else 'Unmatched','Same PAN','Submission history','Confirm prior application identity')
        if same:
            old=previous['submission']; changed=any(norm(old.get(k))!=norm(s.get(k)) for k in ('account_number','ifsc','account_holder'))
            add('CHG-01','Historical risk screening','Bank details unchanged',not changed,'HIGH',{'account_number':mask(s.get('account_number')),'ifsc':mask(s.get('ifsc'))},{'account_number':mask(old.get('account_number')),'ifsc':mask(old.get('ifsc'))},'Submission history','Independently confirm changed banking details')
    return f

    
def fail_title(rule, title):
    return FAILURE_TITLES.get(rule, title)