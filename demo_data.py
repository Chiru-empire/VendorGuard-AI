from io import BytesIO
from reportlab.pdfgen import canvas

DOCS = {'gst_certificate':'GST CERTIFICATE','pan_document':'PAN DOCUMENT','bank_proof':'BANK PROOF'}
FIELDS = {'gst_certificate':('legal_name','trade_name','business_type','gstin','state'), 'pan_document':('legal_name','pan'), 'bank_proof':('account_holder','account_number','ifsc','bank_name')}

def gstin(pan, state='36'):
    base=state+pan+'1Z'; alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'; total=0
    for i,c in enumerate(base):
        n=alphabet.index(c)*(1 if i%2==0 else 2); total+=n//36+n%36
    return base+alphabet[(-total)%36]

def pdf(kind, values):
    buf=BytesIO(); c=canvas.Canvas(buf); c.setFont('Helvetica-Bold',18); c.drawString(45,790,DOCS[kind]); c.setFont('Helvetica',11); c.drawString(45,765,'SYNTHETIC DEMO - NOT AN OFFICIAL DOCUMENT')
    for i,k in enumerate(FIELDS[kind]): c.drawString(45,730-i*24,f'{k}: {values.get(k, "")}')
    c.save(); return buf.getvalue()

def scenario(n):
    name,trade,typ,pan,acct={1:('Lotus Packaging Pvt Ltd','Lotus Packaging','Private Limited','AABCL1234D','100020003001'),2:('Harbor Traders','Harbor Traders','Partnership','AAAFH2345E','000099998888'),3:('Ravi Kumar','Ravi Print Works','Sole Proprietorship','ABCPR3456F','100020003003'),4:('Orbit Freight LLP','Orbit Freight','LLP','AAAFO4567G','100020003004'),5:('Deccan Office Supply','Deccan Office Supply','Private Limited','AABCD5678H','000055556666'),6:('Southgate Supplies','Southgate Supplies','Partnership','AAAFS2222B','000099998888')}[n]
    s=dict(legal_name=name,trade_name=trade,business_type=typ,country='India',state='Telangana',address='12 Demo Road, Hyderabad',contact_name='Demo Contact',email='accounts@example.com',pan=pan,gstin=gstin('AAAFX9999Z' if n==4 else pan),bank_name='Demo Bank',account_holder=name,account_number=acct,ifsc='DEMO0000001')
    return dict(submission=s,documents={k:pdf(k,s) for k in DOCS},previous_application_id='SEED-PRIOR' if n==5 else None)
