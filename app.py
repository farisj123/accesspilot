"""AccessPilot — Joiner, Mover, Leaver automation. Copyright (c) 2026 Faris Ali Javed."""
import hashlib,hmac,json,os,re,secrets,sqlite3,time,urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from access_engine import recommend,tasks_for
ROOT=Path(__file__).parent; DB=os.environ.get("DATABASE_PATH",str(ROOT/"accesspilot.db"))
ADMIN={e.strip().lower() for e in os.environ.get("ADMIN_EMAILS","").split(",") if e.strip()}
def db():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
def init():
 c=db();c.executescript("""
 CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,pass TEXT,role TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER,expires REAL);
 CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,owner INTEGER,employee TEXT,kind TEXT,dept TEXT,role TEXT,start TEXT,status TEXT,risk INTEGER,risk_level TEXT,access TEXT,reasons TEXT,approvals TEXT,tasks TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor TEXT,action TEXT,detail TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,user_id INTEGER,title TEXT,body TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS resets(email TEXT,code TEXT,expires REAL);
 """)
 for name,email,pw,role in [("Demo Manager","demo@accesspilot.app","DemoUser2026!","user"),("Demo IT Admin","admin@accesspilot.app","DemoAdmin2026!","agent")]:
  if not c.execute("SELECT 1 FROM users WHERE email=?",(email,)).fetchone():
   c.execute("INSERT INTO users(name,email,pass,role,created) VALUES(?,?,?,?,?)",(name,email,hashpw(pw),role,time.time()))
 c.commit();c.close()
def hashpw(p):
 s=secrets.token_hex(16);return s+"$"+hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(s),200000).hex()
def checkpw(p,h):
 try:s,x=h.split("$");return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(s),200000).hex(),x)
 except:return False
def audit(c,actor,action,detail):c.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",(actor,action,detail,time.time()))
def notify(c,uid,title,body):c.execute("INSERT INTO notes(user_id,title,body,created) VALUES(?,?,?,?)",(uid,title,body,time.time()))
def email(to,subject,body):
 key=os.environ.get("BREVO_API_KEY");sender=os.environ.get("BREVO_SENDER_EMAIL")
 if not key or not sender:return "logged"
 try:
  req=urllib.request.Request("https://api.brevo.com/v3/smtp/email",data=json.dumps({"sender":{"email":sender,"name":"AccessPilot"},"to":[{"email":to}],"subject":subject,"textContent":body}).encode(),headers={"api-key":key,"Content-Type":"application/json"})
  urllib.request.urlopen(req,timeout=10);return "sent"
 except Exception:return "failed"
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def sendj(self,obj,code=200,cookie=None):
  b=json.dumps(obj).encode();self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)))
  if cookie:self.send_header("Set-Cookie",cookie)
  self.end_headers();self.wfile.write(b)
 def body(self):
  try:return json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
  except:return {}
 def user(self):
  ck=SimpleCookie(self.headers.get("Cookie",""));t=ck.get("session")
  if not t:return None
  c=db();r=c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND s.expires>?",(t.value,time.time())).fetchone();c.close();return dict(r) if r else None
 def cookie(self,uid):
  t=secrets.token_urlsafe(32);c=db();c.execute("INSERT INTO sessions VALUES(?,?,?)",(t,uid,time.time()+30*86400));c.commit();c.close()
  return f"session={t}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"+("; Secure" if os.environ.get("SECURE_COOKIES") else "")
 def do_GET(self):
  p=urlparse(self.path).path
  if p=="/api/me":
   u=self.user();return self.sendj({"user":{k:u[k] for k in ("id","name","email","role")} if u else None})
  if p=="/api/stats":
   c=db();q=lambda s:c.execute(s).fetchone()[0]
   return self.sendj({"requests":q("SELECT COUNT(*) FROM requests"),"pending":q("SELECT COUNT(*) FROM requests WHERE status NOT IN ('Completed','Rejected')"),"completed":q("SELECT COUNT(*) FROM requests WHERE status='Completed'"),"high_risk":q("SELECT COUNT(*) FROM requests WHERE risk>=65 AND status!='Completed'"),"users":q("SELECT COUNT(*) FROM users")})
  if p=="/api/requests":
   u=self.user()
   if not u:return self.sendj({"error":"Please sign in."},401)
   c=db();order="CASE status WHEN 'Pending approval' THEN 0 WHEN 'Approved — provisioning' THEN 1 WHEN 'Completed' THEN 2 ELSE 3 END,risk DESC,id DESC";rows=c.execute(f"SELECT * FROM requests ORDER BY {order}").fetchall() if u["role"] in("agent","admin") else c.execute(f"SELECT * FROM requests WHERE owner=? ORDER BY {order}",(u["id"],)).fetchall()
   out=[]
   for r in rows:
    d=dict(r);[d.update({k:json.loads(d[k])}) for k in("access","reasons","approvals","tasks")];out.append(d)
   return self.sendj({"requests":out})
  if p=="/api/audit":
   u=self.user()
   if not u:return self.sendj({"error":"Please sign in to view the audit trail."},401)
   if u["role"] not in("agent","admin"):return self.sendj({"error":"Audit trail is available to IT admin/agent users only."},403)
   c=db();return self.sendj({"audit":[dict(r) for r in c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 30")]})
  if p=="/api/notes":
   u=self.user()
   if not u:return self.sendj({"notes":[]})
   c=db();return self.sendj({"notes":[dict(r) for r in c.execute("SELECT * FROM notes WHERE user_id=? ORDER BY id DESC LIMIT 20",(u["id"],))]})
  if p in("/","/signup","/signin","/forgot"):p="/index.html"
  f=ROOT/"static"/p.lstrip("/")
  if f.is_file() and ROOT in f.resolve().parents:
   b=f.read_bytes();ct={".html":"text/html",".css":"text/css",".js":"application/javascript",".svg":"image/svg+xml",".webmanifest":"application/manifest+json"}.get(f.suffix,"text/plain")
   self.send_response(200);self.send_header("Content-Type",ct);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b);return
  self.sendj({"error":"Not found"},404)
 def do_POST(self):
  p=urlparse(self.path).path;d=self.body();c=db()
  if p=="/api/signup":
   name,emailv,pw=(d.get("name") or "").strip(),(d.get("email") or "").strip().lower(),d.get("password") or ""
   if not name or not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+",emailv) or len(pw)<8:return self.sendj({"error":"Enter name, valid email and password (8+ characters)."},400)
   if c.execute("SELECT 1 FROM users WHERE email=?",(emailv,)).fetchone():return self.sendj({"error":"Already registered. Please sign in."},409)
   role="admin" if emailv in ADMIN else "user";cur=c.execute("INSERT INTO users(name,email,pass,role,created) VALUES(?,?,?,?,?)",(name,emailv,hashpw(pw),role,time.time()));c.commit()
   return self.sendj({"message":"Welcome to AccessPilot."},201,self.cookie(cur.lastrowid))
  if p=="/api/signin":
   emailv,pw=(d.get("email") or "").strip().lower(),d.get("password") or ""
   if not emailv or not pw:return self.sendj({"error":"Email and password are required."},400)
   r=c.execute("SELECT * FROM users WHERE email=?",(emailv,)).fetchone()
   if not r or not checkpw(pw,r["pass"]):return self.sendj({"error":"Invalid email or password."},401)
   return self.sendj({"message":f"Welcome back, {r['name']}"},200,self.cookie(r["id"]))
  if p=="/api/signout":return self.sendj({"message":"Signed out."},200,"session=; Path=/; Max-Age=0")
  if p=="/api/forgot":
   emailv=(d.get("email") or "").strip().lower()
   if not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+",emailv):return self.sendj({"error":"Please enter your registered email."},400)
   if c.execute("SELECT 1 FROM users WHERE email=?",(emailv,)).fetchone():
    code=f"{secrets.randbelow(900000)+100000}";c.execute("INSERT INTO resets VALUES(?,?,?)",(emailv,hashlib.sha256(code.encode()).hexdigest(),time.time()+900));c.commit();email(emailv,"AccessPilot reset code",f"Your AccessPilot reset code is {code}. It expires in 15 minutes.")
   return self.sendj({"message":"If that email is registered, a reset code has been sent."})
  if p=="/api/reset":
   emailv,code,pw=(d.get("email") or "").strip().lower(),d.get("code") or "",d.get("password") or ""
   if not emailv or not code or len(pw)<8:return self.sendj({"error":"Enter email, code and new password (8+ characters)."},400)
   r=c.execute("SELECT * FROM resets WHERE email=? AND code=? AND expires>? ORDER BY expires DESC",(emailv,hashlib.sha256(code.encode()).hexdigest(),time.time())).fetchone()
   if not r:return self.sendj({"error":"Invalid or expired code."},400)
   c.execute("UPDATE users SET pass=? WHERE email=?",(hashpw(pw),emailv));c.execute("DELETE FROM resets WHERE email=?",(emailv,));c.commit();return self.sendj({"message":"Password reset. Please sign in."})
  if p=="/api/recommend":
   return self.sendj(recommend(d.get("kind","joiner"),d.get("dept",""),d.get("role",""),d.get("access","")))
  u=self.user()
  if not u:return self.sendj({"error":"Please sign in."},401)
  if p=="/api/requests":
   emp,kind,dept,role=(d.get("employee") or "").strip(),d.get("kind","joiner"),(d.get("dept") or "").strip(),(d.get("role") or "").strip()
   if not emp or kind not in("joiner","mover","leaver") or not dept or not role:return self.sendj({"error":"Employee, type, department and role are required."},400)
   if c.execute("SELECT 1 FROM requests WHERE lower(employee)=lower(?) AND kind=? AND status!='Completed'",(emp,kind)).fetchone():return self.sendj({"error":"Similar open request already exists for this employee."},409)
   rec=recommend(kind,dept,role,d.get("access",""));tasks=tasks_for(kind,rec["access"])
   cur=c.execute("INSERT INTO requests(owner,employee,kind,dept,role,start,status,risk,risk_level,access,reasons,approvals,tasks,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(u["id"],emp,kind,dept,role,d.get("start",""),"Pending approval",rec["risk"],rec["risk_level"],json.dumps(rec["access"]),json.dumps(rec["reasons"]),json.dumps(rec["approvals"]),json.dumps(tasks),time.time()))
   audit(c,u["email"],"request_created",f"#{cur.lastrowid} {kind} {emp}");notify(c,u["id"],f"Request #{cur.lastrowid} created",rec["explanation"]);c.commit()
   return self.sendj({"id":cur.lastrowid,"recommendation":rec,"message":"Request created. Email update: "+email(u["email"],"AccessPilot request created",f"Request #{cur.lastrowid} for {emp}: {rec['explanation']}")},201)
  m=re.match(r"/api/requests/(\d+)/(approve|complete|reject)$",p)
  if m:
   if u["role"] not in("agent","admin"):return self.sendj({"error":"Only IT admin/agent can approve or complete access requests."},403)
   rid,act=int(m.group(1)),m.group(2);r=c.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone()
   if not r:return self.sendj({"error":"Not found"},404)
   allowed={"approve":{"Pending approval"},"complete":{"Approved — provisioning"},"reject":{"Pending approval","Approved — provisioning"}}[act]
   if r["status"] not in allowed:return self.sendj({"error":f"Cannot {act} a request that is {r['status']}."},409)
   status={"approve":"Approved — provisioning","complete":"Completed","reject":"Rejected"}[act]
   c.execute("UPDATE requests SET status=? WHERE id=?",(status,rid));audit(c,u["email"],act,f"#{rid} {r['employee']}");notify(c,r["owner"],f"Request #{rid} {status}",r["employee"]);c.commit()
   owner=c.execute("SELECT email FROM users WHERE id=?",(r["owner"],)).fetchone()
   if owner:email(owner["email"],f"AccessPilot request #{rid} {status}",f"{r['employee']} — {status}")
   return self.sendj({"message":status})
  self.sendj({"error":"Not found"},404)
if __name__=="__main__":
 init();port=int(os.environ.get("PORT","8000"));print(f"AccessPilot on {port}");ThreadingHTTPServer(("0.0.0.0",port),H).serve_forever()
