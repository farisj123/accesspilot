import os,sys,tempfile,threading,time,json,urllib.request,urllib.error
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
os.environ['DATABASE_PATH']=tempfile.mktemp(suffix='.db');os.environ['PORT']='18765'
import app
from access_engine import recommend
def req(path,data=None,cookie=None):
 r=urllib.request.Request('http://127.0.0.1:18765'+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json',**( {'Cookie':cookie} if cookie else {})},method='POST' if data is not None else 'GET')
 try:
  with urllib.request.urlopen(r) as x:return x.status,json.loads(x.read()),x.headers.get('Set-Cookie','')
 except urllib.error.HTTPError as e:return e.code,json.loads(e.read()),''
def test_engine():
 assert recommend('joiner','IT','IT Support')['risk_level']=='Low'
 assert recommend('joiner','Finance','Payroll Admin','global admin')['risk']>=65
 assert 'Disable AD account' in recommend('leaver','IT','Engineer')['access']
def test_flow():
 app.init();t=threading.Thread(target=lambda:app.ThreadingHTTPServer(('127.0.0.1',18765),app.H).serve_forever(),daemon=True);t.start();time.sleep(.3)
 assert req('/api/signin',{'email':'','password':''})[0]==400
 assert req('/api/forgot',{'email':''})[0]==400
 s,d,c=req('/api/signup',{'name':'Test','email':'demo@accesspilot.app','password':'Password123'});assert s==409
 s,d,c=req('/api/signin',{'email':'demo@accesspilot.app','password':'DemoUser2026!'});assert s==200;cookie=c.split(';')[0]
 s,d,_=req('/api/requests',{'employee':'Aisha Khan','kind':'joiner','dept':'IT','role':'IT Support Engineer'},cookie);assert s==201;rid=d['id']
 assert req('/api/requests',{'employee':'Aisha Khan','kind':'joiner','dept':'IT','role':'IT Support Engineer'},cookie)[0]==409
 assert req(f'/api/requests/{rid}/complete',{},cookie)[0]==403
 s,d,c=req('/api/signin',{'email':'admin@accesspilot.app','password':'DemoAdmin2026!'});admin=c.split(';')[0]
 assert req(f'/api/requests/{rid}/approve',{},admin)[0]==200
 assert req(f'/api/requests/{rid}/complete',{},admin)[0]==200
 assert req('/api/stats')[1]['completed']==1
