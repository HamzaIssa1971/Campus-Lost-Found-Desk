import os, tempfile, subprocess, sys, time, json, unittest, urllib.request, urllib.error, http.cookiejar, socket
from datetime import date,timedelta
from pathlib import Path
ROOT=Path(__file__).parent
class Client:
    def __init__(self): self.opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def req(self,path,data=None,status=200):
        req=urllib.request.Request(BASE+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'} if data is not None else {})
        try: r=self.opener.open(req); actual=r.status; body=r.read(); typ=r.headers.get('Content-Type','')
        except urllib.error.HTTPError as r: actual=r.code; body=r.read(); typ=r.headers.get('Content-Type','')
        assert actual==status,(path,actual,status,body)
        return json.loads(body) if 'json' in typ else body
class Tests(unittest.TestCase):
    def test_complete_workflow(self):
        a,b,s,guest=[Client() for _ in range(4)]
        def reg(c,email): return c.req('/api/register',dict(email=email,password='ExamplePass123',name=email,campus_id='123'))
        def get(c,p,status=200): return c.req('/api/'+p,status=status)
        def post(c,p,d={},status=200): return c.req('/api/'+p,d,status)
        self.assertIn(b'Campus Lost',guest.req('/')); guest.req('/app.js'); guest.req('/styles.css'); guest.req('/data/campus_lost_found.db',status=404)
        self.assertTrue(get(guest,'health')['ok']); get(guest,'overview',401); get(guest,'appointments',401)
        reg(a,'a@example.com'); reg(b,'b@example.com'); post(a,'register',dict(email='a@example.com',password='ExamplePass123',name='A'),400)
        post(s,'login',dict(email='staff@campus.local',password='StaffTest123')); post(guest,'login',dict(email='a@example.com',password='wrong'),401)
        self.assertEqual(get(a,'me')['user']['role'],'student'); get(a,'analytics',403); post(a,'found-items',{},403); post(a,'queue/call-next',{},403); get(a,'export/desk-report.csv',403)
        item=post(s,'found-items',dict(name='Green Umbrella',category='Personal',location='Library',description='Green folding umbrella'))['id']; self.assertEqual(get(a,'found-items?q=umbrella')[0]['id'],item)
        post(a,'lost-items',dict(name='Green Umbrella',category='Personal',location='Library',description='Green folding umbrella')); self.assertEqual(get(a,'matches')[0]['item_id'],item); self.assertEqual(get(b,'lost-items'),[])
        claim=post(a,'claims',dict(item_id=item,proof='My initials'))['id']; post(a,'claims',dict(item_id=item,proof='Again'),409); post(b,f'claims/{claim}/review',dict(status='APPROVED'),403); post(s,f'claims/{claim}/review',dict(status='APPROVED')); self.assertEqual(get(b,'claims'),[])
        tomorrow=(date.today()+timedelta(days=1)).isoformat(); other=(date.today()+timedelta(days=2)).isoformat(); svc='Claim Verification'; data=dict(day=tomorrow,slot='09:00',service=svc)
        self.assertEqual(len(get(a,'appointments/slots?day='+tomorrow)),16)
        x=post(a,'appointments',data); y=post(b,'appointments',data); post(a,'appointments',data,409); self.assertEqual(get(a,'appointments')[0]['code'],x['code']); self.assertEqual(len(get(b,'appointments')),1)
        post(b,f'appointments/{x["id"]}/status',dict(status='CANCELLED'),403); post(a,f'appointments/{x["id"]}/check-in',{},400); post(a,f'appointments/{x["id"]}/reschedule',dict(day=other,slot='10:00')); post(a,f'appointments/{x["id"]}/status',dict(status='CANCELLED'))
        post(b,f'appointments/{y["id"]}/status',dict(status='IN_SERVICE'),400); post(s,f'appointments/{y["id"]}/status',dict(status='NO_SHOW'))
        z=post(a,'appointments',dict(day=tomorrow,slot='11:00',service='Item Pickup (Approved Claim)',item_id=item)); post(b,'appointments',dict(day=tomorrow,slot='11:00',service='Item Pickup (Approved Claim)',item_id=item),400)
        # Use database fixture for today's booking, independent of the test execution time.
        import sqlite3
        with sqlite3.connect(DB) as c: c.execute('UPDATE appointments SET day=? WHERE id=?',(date.today().isoformat(),z['id']))
        self.assertEqual(post(a,f'appointments/{z["id"]}/check-in')['position'],1)
        w=post(b,'walk-ins',dict(service=svc)); post(b,'walk-ins',dict(service=svc),409); self.assertEqual(get(a,'walk-ins'),[]); self.assertEqual(post(s,'queue/call-next')['code'],z['code']); self.assertEqual(post(s,'queue/call-next')['code'],w['code']); post(s,'queue/call-next',{},409)
        for t,r in [('appointments',z),('walk-ins',w)]:
            post(s,f'{t}/{r["id"]}/status',dict(status='IN_SERVICE')); post(s,f'{t}/{r["id"]}/status',dict(status='COMPLETED'))
        w=post(b,'walk-ins',dict(service=svc)); post(b,f'walk-ins/{w["id"]}/status',dict(status='LEFT')); self.assertEqual(get(a,'overview')['walk_ins'],[])
        post(s,f'found-items/{item}/return'); self.assertEqual(get(a,'found-items?status=RETURNED')[0]['id'],item); self.assertEqual(get(s,'analytics')['returned'],1); self.assertIn(b'appointment',get(s,'export/desk-report.csv'))
        post(a,'password',dict(old_password='ExamplePass123',password='NewExample123')); post(a,'logout'); get(a,'claims',401); post(a,'login',dict(email='a@example.com',password='ExamplePass123'),401); post(a,'login',dict(email='a@example.com',password='NewExample123')); self.assertEqual(get(a,'claims')[0]['status'],'APPROVED')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        DB=str(Path(tmp)/'test.db'); sock=socket.socket(); sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]; sock.close(); BASE=f'http://127.0.0.1:{port}'
        with open(Path(tmp)/'server.log','w') as log:
            proc=subprocess.Popen([sys.executable,str(ROOT/'web/server.py'),'--port',str(port)],env={**os.environ,'CAMPUS_DB':DB,'CAMPUS_STAFF_PASSWORD':'StaffTest123'},stdout=log,stderr=log)
            try:
                for _ in range(100):
                    try: Client().req('/api/health'); break
                    except OSError: time.sleep(.1)
                result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
            finally: proc.terminate(); proc.wait()
        sys.exit(not result.wasSuccessful())
