import pytest
import vendor_backend as v
from demo_data import pdf
@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch): monkeypatch.setenv('VENDORGUARD_DB',str(tmp_path/'test.sqlite'))
def run(d): return list(v.run_verification(d['submission'],d['documents'],d['previous_application_id']))[-1]['data']
@pytest.mark.parametrize('n,expected',[(1,'APPROVED'),(2,'PENDING'),(3,'APPROVED'),(4,'REJECTED'),(5,'PENDING')])
def test_scenarios(n,expected): assert run(v.get_demo_scenario(n))['status']==expected
@pytest.mark.parametrize('content',[None,b'bad pdf'])
def test_missing_or_bad(content):
    d=v.get_demo_scenario(1); d['documents']['bank_proof']=content; assert run(d)['status']=='PENDING'
def test_wrong_type():
    d=v.get_demo_scenario(1); d['documents']['bank_proof']=d['documents']['pan_document']; assert run(d)['status']=='PENDING'
def test_collision_removed():
    d=v.get_demo_scenario(2); d['submission']['account_number']='123456789012'; d['documents']['bank_proof']=pdf('bank_proof',d['submission']); assert run(d)['status']=='APPROVED'
def test_persistence():
    r=run(v.get_demo_scenario(1)); assert v.get_application(r['application_id'])==r; assert v.list_audit_events(r['application_id'])
def test_rename():
    d=v.get_demo_scenario(1); d['submission'].update(legal_name='New Company',account_holder='New Company'); d['documents']={k:pdf(k,d['submission']) for k in d['documents']}; assert run(d)['status']=='APPROVED'
