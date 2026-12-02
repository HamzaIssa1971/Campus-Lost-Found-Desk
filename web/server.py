import argparse, csv, hashlib, hmac, io, json, os, secrets, sqlite3, time, threading
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
ROOT=Path(__file__).parent
DB=Path(os.environ.get('CAMPUS_DB', ROOT/'data/campus_lost_found.db'))
LOCK=threading.RLock()
SLOTS=[f'{m//60:02}:{m%60:02}' for m in range(540, 1000, 30)]
SERVICES=['Item Pickup (Approved Claim)','Claim Verification','Drop Off Found Item','Lost Item Inquiry']
def digest(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),310000).hex()
def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,name TEXT, campus_id TEXT, salt TEXT, password TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),expires INTEGER);
CREATE TABLE IF NOT EXISTS found_items(id INTEGER PRIMARY KEY,name TEXT,category TEXT,location TEXT,description TEXT,status TEXT DEFAULT 'AVAILABLE');
CREATE TABLE IF NOT EXISTS lost_items(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),name TEXT,category TEXT,location TEXT,description TEXT);
CREATE TABLE IF NOT EXISTS claims(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),item_id INTEGER REFERENCES found_items(id),proof TEXT,status TEXT DEFAULT 'PENDING');
CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),service TEXT,day TEXT,slot TEXT,item_id INTEGER REFERENCES found_items(id),notes TEXT,status TEXT DEFAULT 'SCHEDULED',checked_in_at TEXT,called_at TEXT);
CREATE TABLE IF NOT EXISTS walk_ins(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),service TEXT,item_id INTEGER REFERENCES found_items(id),notes TEXT,status TEXT DEFAULT 'WAITING',created TEXT DEFAULT CURRENT_TIMESTAMP,called_at TEXT);
CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY);''')
        if os.environ.get('CAMPUS_SEED_SAMPLE_DATA', '1') == '1' and not c.execute("SELECT 1 FROM config WHERE key='seed'").fetchone():
            c.executemany('INSERT INTO found_items(name,category,location,description) VALUES(?,?,?,?)',[('Blue Water Bottle','Personal','Library','Blue reusable bottle'),('Black Backpack','Bags','Student Center','Black backpack'),('Silver Keys','Keys','Parking lot','Silver key ring')]); c.execute("INSERT INTO config VALUES('seed')")
        email=os.environ.get('CAMPUS_STAFF_EMAIL','staff@campus.local').lower(); pw=os.environ.get('CAMPUS_STAFF_PASSWORD')
        if not c.execute('SELECT 1 FROM users WHERE role=\'staff\'').fetchone():
            if not pw: pw=secrets.token_urlsafe(15); print('Initial staff login:',email,'Password:',pw,flush=True)
            if len(pw)<10: raise ValueError('Staff password must be at least 10 characters')
            s=secrets.token_hex(16); c.execute('INSERT INTO users(email,name,campus_id,salt,password,role) VALUES(?,?,?,?,?,?)',(email,'Desk Staff','',s,digest(pw,s),'staff'))
class Error(Exception):
    def __init__(self,msg,status=400): self.msg=msg; self.status=status

def need(d,k):
    v=d.get(k,'');
    if not isinstance(v,str) or not v.strip(): raise Error(k+' is required')
    return v.strip()[:2000]
def rows(c,q,args=()): return [dict(r) for r in c.execute(q,args)]
def one(c,q,args=()):
    r=c.execute(q,args).fetchone()
    if not r: raise Error('Record not found',404)
    return dict(r)
def insert(c,table,fields):
    return c.execute(f'INSERT INTO {table} ({",".join(fields)}) VALUES ({",".join("?" for _ in fields)})',tuple(fields.values())).lastrowid
def stamp(): return datetime.now().isoformat(timespec='microseconds')
def code(table,r): return ('APT-'+str(1000+r['id'])) if table=='appointments' else ('W-'+str(100+r['id']))
def visits(c,table,u=None):
    out=rows(c,f'SELECT v.*,u.name,u.campus_id FROM {table} v JOIN users u ON u.id=v.user_id'+(' WHERE v.user_id=?' if u else '')+' ORDER BY v.id', (u,) if u else ())
    for r in out: r['code']=code(table,r)
    return out
def slots(c,day,exclude=0):
    return [{'slot':s,'remaining':2-c.execute("SELECT count(*) FROM appointments WHERE day=? AND slot=? AND id!=? AND status IN ('SCHEDULED','CHECKED_IN','IN_SERVICE','COMPLETED')",(day,s,exclude)).fetchone()[0]} for s in SLOTS]
def schedule(c,d,exclude=0):
    day=need(d,'day'); slot=need(d,'slot')
    try: parsed=date.fromisoformat(day)
    except ValueError: raise Error('Invalid date')
    if parsed<date.today() or slot not in SLOTS: raise Error('Choose a valid date and slot')
    if parsed==date.today() and slot<datetime.now().strftime('%H:%M'): raise Error('Choose a future time')
    if not any(s['slot']==slot and s['remaining']>0 for s in slots(c,day,exclude)): raise Error('Slot is full',409)
    return day,slot
def service(d):
    v=need(d,'service')
    if v not in SERVICES: raise Error('Invalid service')
    return v
def item(c,d):
    v=d.get('item_id')
    if v in ('',None): return None
    try: v=int(v)
    except (ValueError,TypeError): raise Error('Invalid item ID')
    r=one(c,'SELECT * FROM found_items WHERE id=?',(v,))
    if r['status']!='AVAILABLE': raise Error('Item is not available')
    return v
def pickup(c,u,svc,i):
    if svc==SERVICES[0] and (not i or not c.execute("SELECT 1 FROM claims WHERE user_id=? AND item_id=? AND status='APPROVED'",(u,i)).fetchone()): raise Error('An approved claim is required for pickup')
def board(c):
    a=visits(c,'appointments'); w=visits(c,'walk_ins'); waiting_a=sorted([r for r in a if r['status']=='CHECKED_IN' and not r['called_at']],key=lambda r:r['checked_in_at']); waiting_w=[r for r in w if r['status']=='WAITING' and not r['called_at']]; serving=[r for r in a+w if r['status']=='IN_SERVICE' or (r['status'] in ('CHECKED_IN','WAITING') and r['called_at'])]
    safe=lambda rs:[{k:r[k] for k in ('code','status','service')} for r in rs]
    return dict(wait_minutes=10*(len(waiting_a)+len(waiting_w)),appointments=safe(waiting_a),walk_ins=safe(waiting_w),serving=safe(serving),available=c.execute("SELECT count(*) FROM found_items WHERE status='AVAILABLE'").fetchone()[0])
class Handler(BaseHTTPRequestHandler):
    def send_data(self,data,status=200,cookie=None,ctype='application/json; charset=utf-8'):
        b=json.dumps(data).encode() if ctype.startswith('application/json') else data
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        if cookie: self.send_header('Set-Cookie',cookie)
        self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.handle_request(False)
    def do_POST(self): self.handle_request(True)
    def handle_request(self,post):
        p=urlparse(self.path); path=p.path; q={k:v[0] for k,v in parse_qs(p.query).items()}
        if not path.startswith('/api/'):
            files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/styles.css':('styles.css','text/css; charset=utf-8')}
            if post or path not in files: return self.send_data({'error':'Not found'},404)
            f,t=files[path]; return self.send_data((ROOT/'public'/f).read_bytes(),ctype=t)
        try:
            d={}
            if post:
                if self.headers.get('Origin') and self.headers['Origin']!='http://'+self.headers.get('Host','') and self.headers['Origin']!='https://'+self.headers.get('Host',''): raise Error('Invalid origin',403)
                if self.headers.get('Content-Type','').split(';')[0]!='application/json': raise Error('JSON required',415)
                n=int(self.headers.get('Content-Length','0')); 
                if n<0 or n>65536: raise Error('Request too large',413)
                d=json.loads(self.rfile.read(n));
                if not isinstance(d,dict): raise Error('Invalid request')
            with LOCK, connect() as c:
                token=next((x.strip()[8:] for x in self.headers.get('Cookie','').split(';') if x.strip().startswith('session=')), '')
                u=c.execute('SELECT u.* FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token=? AND s.expires>?',(hashlib.sha256(token.encode()).hexdigest(),time.time())).fetchone() if token else None
                result,cookie,ctype=self.route(c,path,q,d,post,u,token)
            self.send_data(result,cookie=cookie,ctype=ctype)
        except Error as e: self.send_data({'error':e.msg},e.status)
        except (ValueError,TypeError,sqlite3.IntegrityError): self.send_data({'error':'Invalid or duplicate input'},400)
        except Exception as e: print(repr(e),flush=True); self.send_data({'error':'Internal server error'},500)
    def route(self,c,p,q,d,post,u,token):
        result=self.api(c,p,q,d,post,u,token)
        if isinstance(result,tuple): return result
        return result,None,'application/json; charset=utf-8'
    def api(self,c,p,q,d,post,u,token):
        public=lambda r:{k:r[k] for k in ('id','email','name','campus_id','role')}
        if p=='/api/health' and not post: return {'ok':True,'date':date.today().isoformat()}
        if p=='/api/me' and not post: return {'user':public(u) if u else None}
        if p in ('/api/register','/api/login') and post:
            email=need(d,'email').lower(); pw=need(d,'password')
            if p.endswith('register'):
                if '@' not in email or len(pw)<10: raise Error('Valid email and password of at least 10 characters required')
                s=secrets.token_hex(16); insert(c,'users',dict(email=email,name=need(d,'name'),campus_id=str(d.get('campus_id',''))[:100],salt=s,password=digest(pw,s),role='student'))
            r=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if not r or not hmac.compare_digest(r['password'],digest(pw,r['salt'])): raise Error('Invalid email or password',401)
            t=secrets.token_urlsafe(32); c.execute('DELETE FROM sessions WHERE expires<? OR token=?',(time.time(),hashlib.sha256(token.encode()).hexdigest())); insert(c,'sessions',dict(token=hashlib.sha256(t.encode()).hexdigest(),user_id=r['id'],expires=int(time.time())+86400)); return {'user':public(r)},f'session={t}; Path=/; HttpOnly; SameSite=Strict; Max-Age=86400'+('; Secure' if os.environ.get('CAMPUS_SECURE_COOKIE')=='1' else ''),'application/json'
        if not u: raise Error('Sign in required',401)
        uid=u['id']; staff=u['role']=='staff'
        def require_staff():
            if not staff: raise Error('Staff access required',403)
        if p=='/api/logout' and post:
            c.execute('DELETE FROM sessions WHERE token=?',(hashlib.sha256(token.encode()).hexdigest(),)); return {'ok':True},'session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0','application/json'
        if p=='/api/password' and post:
            if not hmac.compare_digest(u['password'],digest(need(d,'old_password'),u['salt'])): raise Error('Incorrect current password',403)
            pw=need(d,'password');
            if len(pw)<10: raise Error('Use at least 10 characters')
            s=secrets.token_hex(16); c.execute('UPDATE users SET salt=?,password=? WHERE id=?',(s,digest(pw,s),uid)); c.execute('DELETE FROM sessions WHERE user_id=? AND token!=?',(uid,hashlib.sha256(token.encode()).hexdigest())); return {'ok':True}
        if p=='/api/overview' and not post: return board(c)
        if p=='/api/found-items':
            if post:
                require_staff(); return {'id':insert(c,'found_items',{k:need(d,k) for k in ('name','category','location','description')})}
            rs=rows(c,'SELECT * FROM found_items'); term=q.get('q','').lower(); rs=[r for r in rs if term in ' '.join(map(str,r.values())).lower() and q.get('status','ALL') in ('ALL',r['status'])]; return sorted(rs,key=lambda r:r['name'].lower() if q.get('sort')=='name' else r['id'])
        if p=='/api/lost-items':
            if post: return {'id':insert(c,'lost_items',dict(user_id=uid,**{k:need(d,k) for k in ('name','category','location','description')}))}
            return rows(c,'SELECT * FROM lost_items'+('' if staff else ' WHERE user_id=?'),() if staff else (uid,))
        if p=='/api/claims':
            if post:
                i=item(c,d)
                if not i: raise Error('Choose an item')
                if c.execute("SELECT 1 FROM claims WHERE user_id=? AND item_id=? AND status IN ('PENDING','APPROVED')",(uid,i)).fetchone(): raise Error('Claim already exists',409)
                return {'id':insert(c,'claims',dict(user_id=uid,item_id=i,proof=need(d,'proof')))}
            return rows(c,'SELECT c.*, f.name item_name,u.name claimant FROM claims c JOIN found_items f ON f.id=c.item_id JOIN users u ON u.id=c.user_id'+('' if staff else ' WHERE c.user_id=?'),() if staff else (uid,))
        if p=='/api/appointments/slots' and not post: return slots(c,q.get('day',date.today().isoformat()))
        if p in ('/api/appointments','/api/walk-ins'):
            table='appointments' if p.endswith('appointments') else 'walk_ins'
            if post:
                svc=service(d); i=item(c,d); pickup(c,uid,svc,i); fields=dict(user_id=uid,service=svc,item_id=i,notes=str(d.get('notes',''))[:2000])
                if table=='appointments': fields['day'],fields['slot']=schedule(c,d)
                elif c.execute("SELECT 1 FROM walk_ins WHERE user_id=? AND status IN ('WAITING','IN_SERVICE')",(uid,)).fetchone(): raise Error('You already have an active walk-in',409)
                id=insert(c,table,fields); return {'id':id,'code':code(table,{'id':id})}
            rs=visits(c,table,None if staff else uid); return [r for r in rs if all(not q.get(k) or r.get(k)==q[k] for k in ('day','status')) and q.get('q','').lower() in ' '.join(str(r.get(k,'')) for k in ('code','name','campus_id')).lower()]
        if p=='/api/matches' and not post:
            lost=rows(c,'SELECT * FROM lost_items'+('' if staff else ' WHERE user_id=?'),() if staff else (uid,)); found=rows(c,"SELECT * FROM found_items WHERE status='AVAILABLE'"); out=[]
            for l in lost:
                for f in found:
                    a=set((l['name']+' '+l['description']).lower().split()); b=set((f['name']+' '+f['description']).lower().split()); score=2*len(a&b)+int(l['category'].lower()==f['category'].lower())+int(l['location'].lower()==f['location'].lower());
                    if score: out.append(dict(lost=l['name'],found=f['name'],item_id=f['id'],score=score))
            return sorted(out,key=lambda x:-x['score'])
        if p=='/api/queue/call-next' and post:
            require_staff(); kind=d.get('kind','all');
            if kind not in ('all','appointments','walk_ins'): raise Error('Invalid queue')
            for t in ('appointments','walk_ins'):
                if kind not in ('all',t): continue
                status='CHECKED_IN' if t=='appointments' else 'WAITING'; order='checked_in_at' if t=='appointments' else 'id'; r=c.execute(f'SELECT * FROM {t} WHERE status=? AND called_at IS NULL ORDER BY {order},id LIMIT 1',(status,)).fetchone()
                if r: c.execute(f'UPDATE {t} SET called_at=? WHERE id=?',(stamp(),r['id'])); return {'code':code(t,r)}
            raise Error('No visitors waiting',409)
        if p in ('/api/analytics','/api/export/desk-report.csv') and not post:
            require_staff(); a=visits(c,'appointments'); w=visits(c,'walk_ins'); counts=lambda rs,k:{v:sum(r[k]==v for r in rs) for v in sorted({r[k] for r in rs})};
            if p.endswith('.csv'):
                f=io.StringIO(); wr=csv.writer(f); wr.writerow(['type','code','service','status','date']); wr.writerows([[t,r['code'],r['service'],r['status'],r.get('day',r.get('created',''))] for t,rs in [('appointment',a),('walk-in',w)] for r in rs]); return f.getvalue().encode(),None,'text/csv; charset=utf-8'
            return dict(appointments=counts(a,'status'),walk_ins=counts(w,'status'),services=counts(a+w,'service'),returned=c.execute("SELECT count(*) FROM found_items WHERE status='RETURNED'").fetchone()[0])
        parts=p.split('/')
        if post and len(parts)==5 and parts[3].isdigit():
            t,id,action=parts[2],int(parts[3]),parts[4]
            if t=='claims' and action=='review':
                require_staff(); r=one(c,'SELECT * FROM claims WHERE id=?',(id,)); status=d.get('status');
                if r['status']!='PENDING' or status not in ('APPROVED','REJECTED'): raise Error('Invalid claim transition')
                if status=='APPROVED' and (c.execute("SELECT 1 FROM claims WHERE item_id=? AND status='APPROVED'",(r['item_id'],)).fetchone() or one(c,'SELECT * FROM found_items WHERE id=?',(r['item_id'],))['status']!='AVAILABLE'): raise Error('Item already approved or returned',409)
                c.execute('UPDATE claims SET status=? WHERE id=?',(status,id)); return {'ok':True}
            if t=='found-items' and action=='return':
                require_staff(); r=one(c,'SELECT * FROM found_items WHERE id=?',(id,));
                if r['status']!='AVAILABLE' or not c.execute("SELECT 1 FROM claims WHERE item_id=? AND status='APPROVED'",(id,)).fetchone(): raise Error('Approved claim required')
                c.execute("UPDATE found_items SET status='RETURNED' WHERE id=?",(id,)); c.execute("UPDATE claims SET status='REJECTED' WHERE item_id=? AND status='PENDING'",(id,)); return {'ok':True}
            if t in ('appointments','walk-ins'):
                table=t.replace('-','_'); r=one(c,f'SELECT * FROM {table} WHERE id=?',(id,));
                if not staff and r['user_id']!=uid: raise Error('Not your record',403)
                if action=='reschedule' and t=='appointments':
                    if r['status']!='SCHEDULED': raise Error('Only scheduled appointments can be changed')
                    day,slot=schedule(c,d,id); c.execute('UPDATE appointments SET day=?,slot=? WHERE id=?',(day,slot,id)); return {'ok':True}
                status='CHECKED_IN' if action=='check-in' and t=='appointments' else d.get('status') if action=='status' else None
                old=r['status']; allowed={'SCHEDULED':['CHECKED_IN','CANCELLED','NO_SHOW'],'CHECKED_IN':['IN_SERVICE','NO_SHOW','CANCELLED'],'WAITING':['IN_SERVICE','LEFT','NO_SHOW'],'IN_SERVICE':['COMPLETED','LEFT']} 
                if status=='CALL':
                    require_staff();
                    if old not in ('WAITING','CHECKED_IN') or r['called_at']: raise Error('Cannot call this visitor')
                    c.execute(f'UPDATE {table} SET called_at=? WHERE id=?',(stamp(),id)); return {'ok':True}
                if status not in allowed.get(old,[]): raise Error('Invalid status transition')
                if not staff and not ((old=='SCHEDULED' and status in ('CHECKED_IN','CANCELLED')) or (old=='WAITING' and status=='LEFT')): raise Error('Staff access required',403)
                if status=='CHECKED_IN':
                    if r['day']!=date.today().isoformat(): raise Error('Check in on appointment date')
                    c.execute('UPDATE appointments SET checked_in_at=? WHERE id=?',(stamp(),id))
                c.execute(f'UPDATE {table} SET status=? WHERE id=?',(status,id)); return {'ok':True,'position':len(board(c)['appointments']) if status=='CHECKED_IN' else None}
        raise Error('Not found',404)
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--port',type=int,default=8080); ap.add_argument('--host',default='127.0.0.1'); args=ap.parse_args(); init(); print(f'Campus desk: http://{args.host}:{args.port}',flush=True); ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
