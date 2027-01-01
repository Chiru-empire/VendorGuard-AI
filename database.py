import os, sqlite3, json
from pathlib import Path
from contextlib import contextmanager

@contextmanager
def db():
    p=Path(os.environ.get('VENDORGUARD_DB',str(Path(__file__).parent/'data'/'vendors.sqlite3'))); p.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p,timeout=15)
    try:
        c.execute('CREATE TABLE IF NOT EXISTS applications (id TEXT PRIMARY KEY, payload TEXT NOT NULL)'); c.execute('CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, application_id TEXT, payload TEXT NOT NULL)'); yield c; c.commit()
    finally: c.close()

def applications():
    with db() as c: return [json.loads(x[0]) for x in c.execute('SELECT payload FROM applications ORDER BY rowid DESC')]

def get(id):
    with db() as c: r=c.execute('SELECT payload FROM applications WHERE id=?',(id,)).fetchone(); return json.loads(r[0]) if r else None

def save(record,events):
    with db() as c:
        c.execute('INSERT OR IGNORE INTO applications VALUES (?,?)',(record['application_id'],json.dumps(record)))
        if c.execute('SELECT changes()').fetchone()[0]: c.executemany('INSERT INTO audit(application_id,payload) VALUES (?,?)',[(record['application_id'],json.dumps(e)) for e in events])

def audit(id=None):
    with db() as c: return [json.loads(x[0]) for x in c.execute('SELECT payload FROM audit WHERE (? IS NULL OR application_id=?) ORDER BY id DESC',(id,id))]
