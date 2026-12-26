import sqlite3, hashlib, secrets, time, json, base64, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse
import os
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('GALLERY_DB', str(ROOT/'gallery.db')))
DB.parent.mkdir(parents=True, exist_ok=True)
def db():
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row
 c.execute("PRAGMA foreign_keys=ON")
 return c
with db() as c:
 c.executescript("""
 CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, salt BLOB NOT NULL, hash BLOB NOT NULL);
 CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, uid INTEGER REFERENCES users(id), expires INTEGER);
 CREATE TABLE IF NOT EXISTS photos(id INTEGER PRIMARY KEY, uid INTEGER REFERENCES users(id), src TEXT NOT NULL, caption TEXT NOT NULL, favorite INTEGER DEFAULT 0);
 """)
def digest(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
class Handler(BaseHTTPRequestHandler):
 def reply(self,status,data,cookie=None):
  b=json.dumps(data,ensure_ascii=False).encode()
  self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
  if cookie: self.send_header('Set-Cookie',cookie)
  self.end_headers(); self.wfile.write(b)
 def token(self):
  try:
   k=SimpleCookie(); k.load(self.headers.get('Cookie','')); return k['session'].value
  except: return ''
 def uid(self,c):
  r=c.execute('SELECT uid FROM sessions WHERE token=? AND expires>?',(self.token(),int(time.time()))).fetchone()
  return r['uid'] if r else None
 def do_GET(self):
  path=urlparse(self.path).path
  if path=='/':
   b=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b); return
  with db() as c:
   uid=self.uid(c)
   if not uid: return self.reply(401,{'error':'লগইন করুন'})
   if path=='/api/gallery':
    u=c.execute('SELECT name FROM users WHERE id=?',(uid,)).fetchone()
    rows=c.execute('SELECT id,src,caption,favorite FROM photos WHERE uid=? ORDER BY id DESC',(uid,)).fetchall()
    return self.reply(200,{'name':u['name'],'photos':[dict(r) for r in rows]})
  self.reply(404,{'error':'Not found'})
 def do_POST(self):
  path=urlparse(self.path).path
  # Reject cross-origin browser requests.
  origin=self.headers.get('Origin')
  if origin and urlparse(origin).netloc != self.headers.get('Host'): return self.reply(403,{'error':'Forbidden'})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n<0 or n>8_000_000: return self.reply(413,{'error':'ফাইল অনেক বড়'})
   data=json.loads(self.rfile.read(n) or b'{}')
   if not isinstance(data,dict): raise ValueError()
  except: return self.reply(400,{'error':'Invalid request'})
  with db() as c:
   if path in ('/api/signup','/api/login'):
    name=str(data.get('name','')).strip().lower(); password=data.get('password','')
    if not re.fullmatch(r'[\w]{3,32}',name) or not isinstance(password,str) or not 8<=len(password)<=128:
     return self.reply(400,{'error':'নাম ৩-৩২ অক্ষরের অক্ষর/সংখ্যা/আন্ডারস্কোর এবং পাসওয়ার্ড ৮-১২৮ অক্ষর দিন'})
    if path=='/api/signup':
     salt=secrets.token_bytes(16)
     try: c.execute('INSERT INTO users(name,salt,hash) VALUES(?,?,?)',(name,salt,digest(password,salt)))
     except sqlite3.IntegrityError: return self.reply(409,{'error':'এই নামটি ইতিমধ্যে ব্যবহৃত'})
     u=c.execute('SELECT * FROM users WHERE name=?',(name,)).fetchone()
    else:
     u=c.execute('SELECT * FROM users WHERE name=?',(name,)).fetchone()
     if not u or not secrets.compare_digest(digest(password,u['salt']),u['hash']): return self.reply(401,{'error':'নাম বা পাসওয়ার্ড ভুল'})
    token=secrets.token_urlsafe(32)
    c.execute('INSERT INTO sessions VALUES(?,?,?)',(token,u['id'],int(time.time())+86400*7))
    secure='; Secure' if os.environ.get('COOKIE_SECURE')=='1' else ''
    c.commit()
    return self.reply(200,{'ok':True},'session='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800'+secure)
   uid=self.uid(c)
   if not uid: return self.reply(401,{'error':'লগইন করুন'})
   if path=='/api/logout':
    c.execute('DELETE FROM sessions WHERE token=?',(self.token(),))
    c.commit()
    return self.reply(200,{'ok':True},'session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
   if path=='/api/photo':
    src=data.get('src',''); caption=str(data.get('caption','ছবি'))[:200]
    if not isinstance(src,str) or not re.fullmatch(r'data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+',src): return self.reply(400,{'error':'ছবির ফরম্যাট সঠিক নয়'})
    try: base64.b64decode(src.split(',',1)[1],validate=True)
    except: return self.reply(400,{'error':'ছবি সঠিক নয়'})
    c.execute('INSERT INTO photos(uid,src,caption) VALUES(?,?,?)',(uid,src,caption))
   elif path in ('/api/delete','/api/favorite'):
    pid=data.get('id')
    if path=='/api/delete': c.execute('DELETE FROM photos WHERE id=? AND uid=?',(pid,uid))
    else: c.execute('UPDATE photos SET favorite=1-favorite WHERE id=? AND uid=?',(pid,uid))
   else: return self.reply(404,{'error':'Not found'})
   c.commit()
   return self.reply(200,{'ok':True})
if __name__=='__main__':
 print('Gallery running on http://localhost:'+os.environ.get('PORT','8000'))
 ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8000'))),Handler).serve_forever()
