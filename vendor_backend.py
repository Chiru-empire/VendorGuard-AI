from datetime import datetime,timezone
from uuid import uuid4
import database as db
from demo_data import scenario,DOCS,pdf
from extractor import extract
from validator import checks

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
STAGES=['Submission received','Document extraction','Completeness validation','Tax identity validation','Cross-document verification','Historical risk screening','Decision evaluation','Communication and audit recording']
RANK=['INFO','LOW','MEDIUM','HIGH','CRITICAL']

def _run(s,docs,prev=None,id=None):
    s={k:str(v or '').strip() for k,v in s.items()}; id=id or 'VG-'+uuid4().hex[:12].upper(); events=[]; findings=[]; extracted={}; errors={}; provenance={}
    for i,stage in enumerate(STAGES,1):
        yield dict(type='stage',data=dict(stage=i,status='RUNNING',message='Processing '+stage,findings=[]))
        if i==2:
            for k in DOCS:
                meta = {}
                extracted[k], errors[k] = extract(
                    k, docs.get(k), meta
                )
                meta["outcome"] = (
                    "Manual review required"
                    if errors[k] else "Extracted"
                )
                provenance[k] = meta
            findings=checks(s,extracted,errors,db.applications(),db.get(prev) if prev else None,prev)
            for f in findings:
                if f["stage"] != "Document extraction":
                    continue

                key = f["rule_id"].removeprefix("DOC-")
                meta = provenance.get(key, {})
                method = meta.get("method", "Not recorded")
                model = meta.get("model")

                label = method + (
                    f" ({model})" if model else ""
                )

                f["source"] = f"{f['source']} | {label}"
                f["extraction_method"] = method
                f["extraction_model"] = model

                if meta.get("evidence_checked"):
                    f["explanation"] += (
                        " Extracted values were checked against "
                        "supporting document text."
                    )

        fs=[f for f in findings if f['stage']==stage]
        if i==1: fs=[]
        if i==3: fs += [f for f in findings if f['stage']==STAGES[0]]
        bad=[f for f in fs if f['status'] in ('FAIL','WARN')]
        status = (
            'FAILED' if any(f['status']=='FAIL' for f in fs)
            else 'WARNING' if bad
            else 'PASSED'
        )
        if i==7:
            unresolved=[f for f in findings if f['status'] in ('FAIL','WARN')]; severity=max((f['severity'] for f in unresolved),key=RANK.index,default='INFO'); decision='REJECTED' if severity=='CRITICAL' else 'PENDING' if unresolved else 'APPROVED'; actions=list(dict.fromkeys(f['recommended_action'] for f in unresolved)); summary='All supported checks passed under demo policy.' if not unresolved else f'{len(unresolved)} unresolved check(s). '+max(unresolved,key=lambda f:RANK.index(f['severity']))['title']+'.'; notification=None if not unresolved else dict(recipient=s.get('email',''),subject=f'{id}: onboarding {decision.lower()}',body='Hello,\n\n'+summary+'\n\nRequired actions:\n'+'\n'.join('- '+a for a in actions)+'\n\nProcurement Operations (draft)')
            record=dict(application_id=id,vendor_name=s.get('legal_name') or 'Unnamed vendor',business_type=s.get('business_type',''),created_at=now(),status=decision,severity=severity,summary=summary,findings=findings,recommended_actions=actions,notification=notification,submission=s,documents=[k for k in DOCS if docs.get(k)],previous_application_id=prev,extraction_provenance=provenance)
        for f in fs:
            e=dict(timestamp=now(),application_id=id,stage=stage,rule=f['rule_id'],outcome=f['status'],details=f['title'],type='Validation')
            if f['rule_id']=='CHG-01': e.update(before=f['expected'],after=f['observed'])
            if f.get("extraction_method"):
                e["details"] += " | " + f["source"]
                e["extraction_method"] = f["extraction_method"]
                e["extraction_model"] = f["extraction_model"]
            events.append(e)
        events.append(dict(timestamp=now(),application_id=id,stage=stage,rule='STAGE',outcome=status,details=stage,type='Execution'))
        if i==8: db.save(record,events)
        yield dict(type='stage',data=dict(stage=i,status=status,message=f'{len(fs)} checks; {len(bad)} unresolved' if fs else 'Completed',findings=fs))
    yield dict(type='result',data=record)

def seed():
    if not db.get('SEED-VENDOR'):
        d=scenario(6); list(_run(d['submission'],d['documents'],id='SEED-VENDOR'))
    if not db.get('SEED-PRIOR'):
        d=scenario(5); d['submission']['account_number']='000033334444'; d['documents']['bank_proof']=None; list(_run(d['submission'],d['documents'],id='SEED-PRIOR'))

def list_applications(): seed(); return db.applications()
def get_application(application_id): seed(); return db.get(application_id)
def list_audit_events(application_id=None): seed(); return db.audit(application_id)
def get_demo_scenario(scenario_id): seed(); return scenario(scenario_id)
def run_verification(submission,documents,previous_application_id=None): seed(); yield from _run(submission,documents,previous_application_id)
def list_vendors():
    result={}
    for a in list_applications():
        if a['status']!='APPROVED': continue
        s=a['submission']; p=s['pan']; result.setdefault(p,dict(vendor_id=a['application_id'],legal_name=s['legal_name'],trade_name=s['trade_name'],business_type=s['business_type'],pan=p,gstin=s['gstin'],account_number=s['account_number'],status=a['status'],updated_at=a['created_at']))
    return list(result.values())

# Independent interactive scenarios.
from independent_scenarios import independent_scenario

def get_demo_scenario(scenario_id):
    seed()
    return independent_scenario(scenario_id)



_original_seed = seed

def seed():
    _original_seed()

    if not db.get("SEED-INDEPENDENT-PRIOR"):
        s = dict(independent_scenario(5)["submission"])
        s["account_number"] = "000781100245"
        s["ifsc"] = "VGSB0000456"
        docs = {k: pdf(k, s) for k in DOCS}
        docs["pan_document"] = None
        list(_run(s, docs, id="SEED-INDEPENDENT-PRIOR"))

