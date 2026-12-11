
from flask import Flask,request,redirect,url_for,session,flash,render_template_string,send_file
from werkzeug.security import generate_password_hash,check_password_hash
import sqlite3,os,csv,io,random,html,shutil
from datetime import datetime
from functools import wraps
D=os.path.dirname(os.path.abspath(__file__)); DB=os.environ.get("DATABASE_PATH", os.path.join(D,"bushra_school.db"))
# On first cloud start, copy the bundled starter database to the persistent disk.
if DB != os.path.join(D, "bushra_school.db") and not os.path.exists(DB):
 os.makedirs(os.path.dirname(DB), exist_ok=True)
 starter_db=os.path.join(D, "bushra_school.db")
 if os.path.exists(starter_db): shutil.copy2(starter_db, DB)
app=Flask(__name__); app.secret_key=os.environ.get("BUSHRA_SECRET_KEY", "dev-only-change-me"); app.config["MAX_CONTENT_LENGTH"]=4*1024*1024
UPLOAD_DIR=os.path.join(D,"static"); LOGO_FILE=os.path.join(UPLOAD_DIR,"bushra-logo.svg")
M={
"students":("🎓 Ardayda",[("name","Magaca","text"),("level","Heerka","select:Dugsiga Hoose:Dugsiga Dhexe:Dugsiga Sare"),("gender","Jinsi","select:Lab:Dhedig"),("class_name","Fasalka","text"),("phone","Telefoon","text"),("parent","Waalidka","text"),("parent_phone","Telefoonka Waalidka","text"),("exam_id","ID-ga Imtixaanka","text"),("status","Xaalad","select:Active:Inactive")]),
"teachers":("👩‍🏫 Macallimiinta",[("name","Magaca","text"),("phone","Telefoon","text"),("email","Email","email"),("subject","Maaddada","text"),("salary","Mushahar","number"),("status","Xaalad","select:Active:Inactive")]),
"subjects":("📚 Maaddooyinka",[("subject_name","Magaca Maaddada","text"),("subject_code","Koodhka","text"),("level","Heerka","select:Dugsiga Hoose:Dugsiga Dhexe:Dugsiga Sare"),("class_name","Fasalka","text"),("teacher","Macallinka","text"),("total_marks","Dhibcaha Guud","number"),("status","Xaalad","select:Active:Inactive")]),
"classes":("🏫 Fasallada",[("class_name","Magaca Fasalka","text"),("section","Qaybta","text"),("teacher","Macallinka","text"),("room","Qolka","text"),("capacity","Awoodda","number")]),
"parents":("👨‍👩‍👧 Waalidiinta",[("name","Magaca","text"),("phone","Telefoon","text"),("email","Email","email"),("student","Ardayga","text"),("relationship","Xiriirka","text")]),
"attendance":("📋 Xaadirinta",[("record_date","Taariikh","date"),("student","Ardayga","text"),("class_name","Fasalka","text"),("session","Waqtiga","select:Subax:Galab"),("status","Xaaladda","select:Joogay:Maqnaa:Daahay"),("notes","Faallo","text")]),
"exams":("📝 Imtixaannada & Natiijooyinka",[("exam","Imtixaanka","text"),("student","Ardayga","text"),("class_name","Fasalka","text"),("subject","Maaddada","text"),("score","Dhibcaha","number"),("grade","Darajada","text"),("exam_date","Taariikh","date")]),
"teacher_fees":("💵 Mushaharka Macallimiinta", [("teacher","Macallinka","text"),("amount","Mushaharka","number"),("paid","La bixiyey","number"),("pay_date","Taariikhda","date"),("note","Faallo","text")]),
"fees":("💳 Lacagaha Dugsiga",[("student","Ardayga","text"),("class_name","Fasalka","text"),("amount","Lacagta la rabo","number"),("discount","Dhimis","number"),("paid","Lacagta la bixiyey","number"),("due_date","Waqtiga kama dambaysta","date"),("note","Faallo","text")]),
"expenses":("💰 Kharashaadka",[("expense","Magaca Kharashka","text"),("category","Qaybta","text"),("amount","Lacagta","number"),("expense_date","Taariikh","date"),("note","Faallo","text")]),
"seating":("🪑 Fadhiga Imtixaanka",[("exam","Imtixaanka","text"),("class_name","Fasalka","text"),("room","Hoolka","text"),("seat_no","Kursiga","text"),("student","Ardayga","text"),("exam_id","ID-ga Imtixaanka","text")]),
"timetable":("🗓️ Jadwalka",[("day","Maalinta","select:Sabti:Axad:Isniin:Talaado:Arbaco"),("class_name","Fasalka","text"),("subject","Maaddada","text"),("teacher","Macallinka","text"),("start_time","Bilowga","time"),("end_time","Dhammaadka","time")])}
def con():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
def init():
 c=con();c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password TEXT,name TEXT,role TEXT)")
 c.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY CHECK(id=1),school TEXT,phone TEXT,email TEXT,address TEXT,year TEXT,currency TEXT)")
 c.execute("INSERT OR IGNORE INTO settings VALUES(1,?,?,?,?,?,?)",("BUSHRA MANAGEMENT SYSTEM SCHOOLS","61 9841109","","","2026-2027","USD"))
 for k,(_,fs) in M.items():
  c.execute(f'CREATE TABLE IF NOT EXISTS "{k}"(id INTEGER PRIMARY KEY AUTOINCREMENT,'+",".join(f'"{f[0]}" TEXT' for f in fs)+",created TEXT)")
 for k,(_,fs) in M.items():
  existing={r["name"] for r in c.execute(f'PRAGMA table_info("{k}")').fetchall()}
  for field,label,typ in fs:
   if field not in existing: c.execute(f'ALTER TABLE "{k}" ADD COLUMN "{field}" TEXT')
 c.execute("CREATE TABLE IF NOT EXISTS fee_rates(id INTEGER PRIMARY KEY AUTOINCREMENT, level TEXT NOT NULL, class_name TEXT NOT NULL, registration_fee REAL DEFAULT 0, tuition_fee REAL DEFAULT 0, fee_period TEXT DEFAULT 'Monthly', UNIQUE(level,class_name))")
 c.execute("CREATE TABLE IF NOT EXISTS fee_discounts(id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, student_name TEXT, discount_type TEXT DEFAULT 'Amount', discount_value REAL DEFAULT 0, reason TEXT, active TEXT DEFAULT 'Yes', created TEXT)")
 cols=[r["name"] for r in c.execute("PRAGMA table_info(students)").fetchall()]
 if "exam_id" not in cols:c.execute("ALTER TABLE students ADD COLUMN exam_id TEXT")
 c.execute("CREATE TABLE IF NOT EXISTS promotion_history(id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER, student_name TEXT, old_class TEXT, new_class TEXT, exam_name TEXT, average REAL, result TEXT, old_year TEXT, new_year TEXT, promoted_at TEXT, admin_user TEXT)")
 c.execute("CREATE TABLE IF NOT EXISTS exam_catalog(id INTEGER PRIMARY KEY AUTOINCREMENT, exam_name TEXT NOT NULL, exam_type TEXT, term TEXT, class_name TEXT NOT NULL, exam_date TEXT, academic_year TEXT, status TEXT DEFAULT 'Open', UNIQUE(exam_name,class_name))")
 if not c.execute("SELECT id FROM classes").fetchone():
  starter=[("Fasalka 1aad","","","",""),("Fasalka 2aad","","","",""),("Fasalka 3aad","","","",""),("Fasalka 4aad","","","",""),("Fasalka 5aad","","","",""),("Fasalka 6aad","","","",""),("Fasalka 7aad","","","",""),("Fasalka 8aad","","","",""),("Form One","","","",""),("Form Two","","","",""),("Form Three","","","",""),("Form Four","","","","" )]
  c.executemany("INSERT INTO classes(class_name,section,teacher,room,capacity,created) VALUES(?,?,?,?,?,?)",[(a,b,d,e,f,datetime.now().isoformat()) for a,b,d,e,f in starter])
 if not c.execute("SELECT id FROM users").fetchone():c.execute("INSERT INTO users VALUES(NULL,?,?,?,?)",("admin",generate_password_hash("Bushra@123"),"System Admin","Admin"))
 c.commit();c.close()
init()

# Role-based permissions: ACTIVE/ON allow access; OFF denies it.
PERMISSIONS = {
 "dashboard":"Dashboard",
 "students":"Students management",
 "register_students":"Register students management",
 "teachers":"Teachers management",
 "register_teachers":"Teachers register management",
 "parents":"Parents management",
 "classes":"Class management",
 "subjects":"Subject management",
 "promotion":"Student promotion management",
 "attendance":"Attendance management",
 "exams":"Exam management",
 "exam_setup":"Exam setup management",
 "results":"Results management",
 "id_exam":"ID exam management",
 "fees":"Fee management",
 "finance_admin":"Finance rates and discounts",
 "teacher_fees":"Fee teachers management",
 "expenses":"Expenses management",
 "timetable":"Timetable management",
 "seating":"Exam seating management",
 "certificates":"Certificates management",
 "users":"Users management",
 "permissions":"Permissions management",
 "settings":"Settings management",
 "backup":"Backup management",
 "reports":"Reports / CSV management",
}
ROLE_DEFAULTS = {
 "Admin": list(PERMISSIONS),
 "Teacher": ["dashboard","students","attendance","exams","exam_setup","results","timetable","seating","certificates"],
 "Student": ["dashboard"],
 "Parent": ["dashboard"],
 "Finance": ["dashboard","fees","finance_admin","teacher_fees","expenses","reports"],
 "Staff": ["dashboard","attendance","students"],
}
def init_permissions():
 c=con()
 cols=[r["name"] for r in c.execute("PRAGMA table_info(users)").fetchall()]
 if "linked_type" not in cols: c.execute("ALTER TABLE users ADD COLUMN linked_type TEXT DEFAULT ''")
 if "linked_id" not in cols: c.execute("ALTER TABLE users ADD COLUMN linked_id INTEGER")
 if "status" not in cols: c.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'ACTIVE'")
 c.execute("""CREATE TABLE IF NOT EXISTS permissions(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  permission TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'OFF',
  UNIQUE(user_id,permission),
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
 )""")
 for u in c.execute("SELECT id,role FROM users").fetchall():
  defaults=ROLE_DEFAULTS.get(u["role"],["dashboard"])
  for key in PERMISSIONS:
   c.execute("INSERT OR IGNORE INTO permissions(user_id,permission,status) VALUES(?,?,?)",
             (u["id"],key,"ACTIVE" if key in defaults else "OFF"))
 c.commit(); c.close()
init_permissions()

# Mobile REST API (Android Kotlin + Website share the same database)
from api import register_api
register_api(app, DB, M, PERMISSIONS)

def allowed(permission):
 if session.get("role")=="Admin": return True
 c=con()
 row=c.execute("SELECT status FROM permissions WHERE user_id=? AND permission=?",
               (session.get("uid"),permission)).fetchone()
 c.close()
 return bool(row and row["status"] in ("ACTIVE","ON"))

def guard(permission):
 if not allowed(permission):
  return page('<h1>⛔ Ogolaansho ma lihid</h1><div class="card">Maamulka ayaa kuu damiyey rukhsaddan. La xiriir Admin-ka.</div>'),403
 return None

def auth(fn):
 @wraps(fn)
 def w(*a,**kw):
  if not session.get("uid"):return redirect("/login")
  return fn(*a,**kw)
 return w
BASE=r'''<!doctype html><html lang="so"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{s.school}}</title><style>
:root{--navy:#102a56;--blue:#2563eb;--teal:#0f9f91;--ink:#172b4d;--muted:#718096;--line:#e5ebf4;--surface:#fff;--bg:#f4f7fb}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,Segoe UI,Arial,sans-serif}
.top{position:sticky;top:0;z-index:5;background:linear-gradient(110deg,#10264d 0%,#174b83 58%,#087f83 100%);color:#fff;padding:14px 25px;display:flex;justify-content:space-between;align-items:center;gap:16px;box-shadow:0 5px 22px #102a5628}
.brand{font-weight:800;font-size:18px;letter-spacing:.2px;display:flex;align-items:center;gap:12px}.brand img{width:48px;height:48px;object-fit:contain;border-radius:10px;background:#fff;padding:2px;box-shadow:0 3px 12px #00152d40}.brand small{display:block;font-size:10px;font-weight:500;letter-spacing:2px;text-transform:uppercase;opacity:.78}
.top>div:last-child{font-size:13px;color:#eaf4ff}.top .btn{margin-left:8px}
.wrap{display:flex;min-height:calc(100vh - 70px)}aside{width:258px;flex-shrink:0;background:linear-gradient(180deg,#10264d,#0b1d3b);padding:20px 14px;box-shadow:5px 0 20px #102a560c}
aside:before{content:'MAIN MENU';display:block;color:#8fa8ca;font-size:10px;font-weight:800;letter-spacing:2px;padding:3px 12px 12px}
aside a{display:flex;align-items:center;gap:9px;color:#d8e5f7;text-decoration:none;padding:10px 12px;margin:3px 0;border-radius:10px;font-size:13px;transition:.18s;border:1px solid transparent}aside a:hover{background:#ffffff14;border-color:#ffffff12;color:#fff;transform:translateX(2px)}
.main{padding:28px;flex:1;min-width:0;max-width:1600px;margin:0 auto}h1{color:var(--navy);font-size:26px;line-height:1.2;margin:0 0 18px;font-weight:800;letter-spacing:-.4px}h2,h3{color:var(--navy)}h3{font-size:17px;margin:5px 0 13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:16px}.card{background:var(--surface);padding:20px;border:1px solid var(--line);border-radius:16px;box-shadow:0 6px 22px #18365c0a}.card:hover{box-shadow:0 10px 28px #18365c12}.num{font-size:31px;font-weight:800;color:var(--blue);margin:9px 0}.muted{color:var(--muted);font-size:13px}
input,select{width:100%;padding:11px 12px;border:1px solid #d6dfec;border-radius:9px;margin:6px 0 14px;background:#fff;color:var(--ink);font:inherit;outline:none}input:focus,select:focus{border-color:#4c83ed;box-shadow:0 0 0 3px #2563eb18}label{font-size:12px;font-weight:700;color:#405574;display:block}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;background:var(--blue);color:white;padding:10px 15px;border:0;border-radius:9px;text-decoration:none;cursor:pointer;font-weight:700;font-size:13px;transition:.15s}.btn:hover{filter:brightness(.94);transform:translateY(-1px)}.green{background:var(--teal)}.red{background:#d64b59}.light{background:#eaf1ff;color:#214c91}.actions{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 14px}.formgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:5px 16px}
table{width:100%;border-collapse:separate;border-spacing:0;background:white;min-width:650px}td,th{text-align:left;padding:12px 13px;border-bottom:1px solid #edf1f6;font-size:13px}th{background:#f0f5fc;color:#29456f;font-weight:800;white-space:nowrap}tr:last-child td{border-bottom:0}tr:hover td{background:#f9fbfe}.scroll{overflow:auto;border-radius:12px}.flash{background:#e9fbf3;color:#08794f;border:1px solid #bcebd5;padding:12px 15px;border-radius:10px;margin-bottom:14px}
@media(max-width:900px){aside{width:220px}.main{padding:20px}}
@media(max-width:700px){.wrap{display:block}aside{width:100%;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:3px;padding:12px}.main{padding:15px}.top{position:relative;align-items:flex-start;flex-direction:column;padding:14px 17px}.brand{font-size:15px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card{padding:14px}.num{font-size:25px}h1{font-size:22px}aside:before{grid-column:1/-1}aside a{font-size:12px;padding:9px}.actions .btn{flex:1}}
@media(max-width:390px){.grid{grid-template-columns:1fr}aside{grid-template-columns:1fr}}
</style>
<div class="top"><div class="brand"><img src="/static/bushra-logo.svg" alt="BUSHRA Management System Logo"><span>{{s.school}}<small>LEARN • MANAGE • GROW</small></span></div><div>{{u}} · {{role}} &nbsp; <a class="btn light" href="/change-password">🔑 Password</a> <a class="btn light" href="/language/so">SO</a> <a class="btn light" href="/language/en">EN</a> <a class="btn light" href="/logout">Ka bax</a></div></div><div class="wrap"><aside><a href="/">🏠 Dashboard</a>{% for k,v in mods.items() %}{% if access.get(k,False) %}<a href="/m/{{k}}">{{v[0]}}</a>{% endif %}{% endfor %}<a href="/admin-control">🧭 Admin Control Panel</a><a href="/finance-management">💳 Qiimaha & Dhimista Lacagaha</a><a href="/exam-management">📝 Exam Management</a><a href="/marks-entry">✍️ Gelinta Dhibcaha</a><a href="/results-management">📊 Results Management</a><a href="/promotion">🎓 Dalacsiinta Ardayda</a><a href="/mobile">📱 Qaybta Mobile-ka</a><a href="/certificates">🎓 Shahaadooyinka</a><a href="/shuffle">🔀 Isku-shandhaynta Imtixaanka</a>{% if access.get("users") %}<a href="/users">🔐 Isticmaalayaasha</a>{% endif %}{% if access.get("permissions") %}<a href="/permissions">🛡️ Permissions Admin</a>{% endif %}{% if access.get("settings") %}<a href="/settings">⚙️ Dejinta</a>{% endif %}{% if access.get("backup") %}<a href="/backup">⬇️ Backup</a>{% endif %}</aside><main class="main">{% for x in get_flashed_messages() %}<div class="flash">{{x}}</div>{% endfor %}{{body|safe}}</main></div><script>
(function(){
 const lang='{{ session.get("lang", "so") }}'; if(lang!=='en') return;
 const dict={"Dashboard – Dulmar Dugsiga":"Dashboard – School Overview","Ardayda":"Students","Macallimiinta":"Teachers","Fasallada":"Classes","Waalidiinta":"Parents","Xaadirinta":"Attendance","Imtixaannada & Natiijooyinka":"Exams & Results","Lacagaha Dugsiga":"School Fees","Kharashaadka":"Expenses","Jadwalka":"Timetable","Isticmaalayaasha":"Users","Dejinta":"Settings","Ka bax":"Log out","Kaydi":"Save","Magaca":"Name","Fasalka":"Class","Telefoon":"Phone","Xaalad":"Status","Beddel Password":"Change Password","Sanad-dugsiyeedka":"Academic Year","Soo geli Logo-ga":"Upload School Logo","Ku dar xog":"Add record","Raadi...":"Search...","Noqo":"Back","Username":"Username","Magac buuxa":"Full name","Samee User":"Create User","User Type":"User Type"};
 const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=walk.nextNode()){const t=n.nodeValue.trim();if(dict[t])n.nodeValue=n.nodeValue.replace(t,dict[t]);}
})();
</script></html>'''
def page(body):
 c=con();s=c.execute("SELECT * FROM settings WHERE id=1").fetchone();c.close()
 access={k:allowed(k) for k in set(M)|set(PERMISSIONS)}
 return render_template_string(BASE,body=body,s=s,u=session.get("name",""),role=session.get("role",""),mods=M,access=access)
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  c=con();r=c.execute("SELECT * FROM users WHERE username=?",(request.form["username"],)).fetchone();c.close()
  if r and r["status"] not in ("OFF","Inactive") and check_password_hash(r["password"],request.form["password"]):session.update(uid=r["id"],name=r["name"],role=r["role"]);return redirect("/")
  flash("Username ama password waa khalad.")
 return '''<meta name="viewport" content="width=device-width,initial-scale=1"><style>*{box-sizing:border-box}body{font-family:Segoe UI,Arial;background:radial-gradient(circle at 15% 10%,#237e91 0,#174b83 32%,#10264d 75%);padding:20px;margin:0;min-height:100vh;display:grid;place-items:center}.box{width:100%;max-width:420px;background:#fff;margin:5vh auto;padding:34px;border-radius:22px;box-shadow:0 25px 70px #00132d66}.logo{width:110px;height:110px;object-fit:contain;display:block;margin:0 auto 10px}.box h2{color:#102a56;margin:18px 0 5px}.box p{color:#718096;margin:0 0 22px}label{display:block;font-size:12px;font-weight:700;color:#405574}input{width:100%;padding:13px;margin:7px 0 17px;box-sizing:border-box;border:1px solid #d6dfec;border-radius:10px;font-size:15px}button{width:100%;padding:13px;background:linear-gradient(100deg,#2563eb,#0f9f91);color:white;border:0;border-radius:10px;font-weight:800;font-size:14px;cursor:pointer}.hint{display:block;margin-top:18px;color:#718096;font-size:11px;text-align:center}</style><div class="box"><img class="logo" src="/static/bushra-logo.svg" alt="BUSHRA Management System Logo"><h2>BUSHRA MANAGEMENT SYSTEM SCHOOLS</h2><p>Ku soo dhowow maamulka dugsiga.</p><form method="post"><label>USERNAME</label><input name="username" required placeholder="Geli username-ka"><label>PASSWORD</label><input name="password" type="password" required placeholder="Geli password-ka"><button>SOO GAL →</button></form><small class="hint">BUSHRA • SCHOOL MANAGEMENT PLATFORM</small></div>'''
@app.route("/language/<lang>")
@auth
def set_language(lang):
 if lang not in ("so", "en"): lang="so"
 session["lang"]=lang
 return redirect(request.referrer or url_for("home"))

@app.route("/change-password",methods=["GET","POST"])
@auth
def change_password():
 c=con(); user=c.execute("SELECT * FROM users WHERE id=?",(session["uid"],)).fetchone()
 if request.method=="POST":
  old=request.form.get("old_password",""); new=request.form.get("new_password",""); confirm=request.form.get("confirm_password","")
  if not check_password_hash(user["password"],old): flash("Password-kii hore waa khalad.")
  elif len(new)<8: flash("Password cusub ugu yaraan 8 xaraf ha ahaado.")
  elif new!=confirm: flash("Labada password isma laha.")
  else:
   c.execute("UPDATE users SET password=? WHERE id=?",(generate_password_hash(new),session["uid"]));c.commit();flash("Password-kaaga waa la beddelay.")
 c.close()
 b='<h1>🔑 Beddel Password</h1><div class="card"><p class="muted">Waxaad beddeli kartaa password-ka account-kaaga oo keliya.</p><form method="post"><label>Password-kii hore</label><input name="old_password" type="password" required><label>Password cusub (ugu yaraan 8 xaraf)</label><input name="new_password" type="password" minlength="8" required><label>Xaqiiji password-ka cusub</label><input name="confirm_password" type="password" minlength="8" required><button class="btn green">Kaydi Password-ka</button></form></div>'
 return page(b)

@app.route("/promotion",methods=["GET","POST"])
@auth
def promotion():
 if session.get("role")!="Admin": return page('<h1>Admin kaliya</h1>'),403
 order=["Fasalka 1aad","Fasalka 2aad","Fasalka 3aad","Fasalka 4aad","Fasalka 5aad","Fasalka 6aad","Fasalka 7aad","Fasalka 8aad","Form One","Form Two","Form Three","Form Four"]
 c=con(); setting=c.execute("SELECT year FROM settings WHERE id=1").fetchone(); year=setting["year"] if setting else ""
 if request.method=="POST":
  exam=request.form.get("exam","").strip(); cls=request.form.get("class_name","").strip(); threshold=float(request.form.get("threshold",50) or 50)
  if not exam or not cls: flash("Dooro imtixaan iyo fasal.")
  else:
   next_cls="Graduated" if cls=="Form Four" else (order[order.index(cls)+1] if cls in order and order.index(cls)<len(order)-1 else "")
   if not next_cls: flash("Fasalka xiga lama aqoonsan. Hubi magaca fasalka.")
   else:
    students=c.execute("SELECT id,name FROM students WHERE class_name=? AND status='Active'",(cls,)).fetchall(); done=0
    for st in students:
     scores=c.execute("SELECT score FROM exams WHERE exam=? AND class_name=? AND student=?",(exam,cls,st["name"])).fetchall()
     if not scores: continue
     vals=[]
     for r in scores:
      try: vals.append(float(r["score"]))
      except: pass
     if not vals: continue
     avg=sum(vals)/len(vals); passed=avg>=threshold
     new=next_cls if passed else cls; result="PROMOTED" if passed else "REPEATED"
     c.execute("UPDATE students SET class_name=? WHERE id=?",(new,st["id"]))
     c.execute("INSERT INTO promotion_history(student_id,student_name,old_class,new_class,exam_name,average,result,old_year,new_year,promoted_at,admin_user) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(st["id"],st["name"],cls,new,exam,avg,result,year,year,datetime.now().isoformat(timespec="seconds"),session.get("name","Admin")))
     done+=1
    c.commit(); flash(f"Dalacsiinta waa la fuliyey: {done} arday ayaa la qiimeeyey. PASS waa la gudbiyey; FAIL fasalkiisa ayuu joogayaa.")
 exams=c.execute("SELECT DISTINCT exam FROM exams WHERE exam<>'' ORDER BY exam DESC").fetchall()
 classes=c.execute("SELECT DISTINCT class_name FROM students WHERE class_name<>'' ORDER BY class_name").fetchall()
 history=c.execute("SELECT * FROM promotion_history ORDER BY id DESC LIMIT 100").fetchall(); c.close()
 eopts=''.join(f'<option>{html.escape(r["exam"])}</option>' for r in exams); copts=''.join(f'<option>{html.escape(r["class_name"])}</option>' for r in classes)
 b=f'<h1>🎓 Automatic Student Promotion</h1><div class="card"><p>Dooro imtixaanka la dhammeeyey, fasalka iyo passing average. Marka la fuliyo, ardayda celceliskoodu gaaro xadka waa la gudbinayaa; kuwa ka hooseeya fasalkooda ayay joogayaan. Tijaabi backup ka hor fulinta.</p><form method="post"><label>Imtixaanka</label><select name="exam" required>{eopts}</select><label>Fasalka</label><select name="class_name" required>{copts}</select><label>Passing Average (%)</label><input type="number" name="threshold" min="0" max="100" value="50" step="0.01" required><button class="btn green" onclick="return confirm(&quot;Ma hubtaa inaad dalacsiinta fulinayso?&quot;)">Hubi Natiijooyinka oo Dalacsiin</button></form></div><br><div class="card scroll"><h3>Promotion History – Taariikhda Dalacsiinta</h3><table><tr><th>Arday</th><th>Fasalkii hore</th><th>Fasalka cusub</th><th>Imtixaan</th><th>Celcelis</th><th>Natiijo</th><th>Taariikh</th></tr>'
 for r in history: b+=f'<tr><td>{html.escape(r["student_name"] or "")}</td><td>{html.escape(r["old_class"] or "")}</td><td>{html.escape(r["new_class"] or "")}</td><td>{html.escape(r["exam_name"] or "")}</td><td>{r["average"] or 0:.2f}%</td><td>{r["result"]}</td><td>{html.escape(r["promoted_at"] or "")}</td></tr>'
 return page(b+'</table></div>')


@app.route("/exam-management",methods=["GET","POST"])
@auth
def exam_management():
 denied=guard("exam_setup")
 if denied:return denied
 c=con()
 if request.method=="POST":
  name=request.form.get("exam_name","").strip(); cls=request.form.get("class_name","").strip()
  if not name or not cls: flash("Geli magaca imtixaanka iyo fasalka.")
  else:
   try:
    c.execute("INSERT INTO exam_catalog(exam_name,exam_type,term,class_name,exam_date,academic_year,status) VALUES(?,?,?,?,?,?,?)",(name,request.form.get("exam_type"),request.form.get("term"),cls,request.form.get("exam_date"),request.form.get("academic_year"),"Open"));c.commit();flash("Imtixaanka waa la diiwaangeliyey.")
   except sqlite3.IntegrityError: flash("Imtixaan magacan iyo fasalkan hore ayuu u jiray.")
 rows=c.execute("SELECT * FROM exam_catalog ORDER BY id DESC").fetchall(); classes=c.execute("SELECT class_name FROM classes ORDER BY class_name").fetchall(); year=c.execute("SELECT year FROM settings WHERE id=1").fetchone()["year"];c.close()
 opts=''.join(f'<option>{html.escape(x["class_name"] or "")}</option>' for x in classes)
 b=f'<h1>📝 Exam Management – Maamulka Imtixaannada</h1><div class="card"><h3>Abuur Imtixaan Cusub</h3><form method="post" class="formgrid"><div><label>Magaca Imtixaanka</label><input name="exam_name" required placeholder="Tusaale: Final Exam"></div><div><label>Nooca Imtixaanka</label><select name="exam_type"><option>Monthly</option><option>Midterm</option><option>Final Exam</option><option>Quiz</option></select></div><div><label>Term</label><select name="term"><option>Term 1</option><option>Term 2</option><option>Term 3</option></select></div><div><label>Fasalka</label><select name="class_name" required>{opts}</select></div><div><label>Taariikhda</label><input type="date" name="exam_date"></div><div><label>Sanad-dugsiyeedka</label><input name="academic_year" value="{html.escape(year or "")}"></div><button class="btn green">Kaydi Imtixaanka</button></form></div><br><div class="card scroll"><h3>Imtixaannada La Diwaangeliyey</h3><table><tr><th>Imtixaan</th><th>Nooc</th><th>Term</th><th>Fasal</th><th>Taariikh</th><th>Sanad</th><th>Xaalad</th></tr>'
 for r in rows:b+=f'<tr><td>{html.escape(r["exam_name"])}</td><td>{html.escape(r["exam_type"] or "")}</td><td>{html.escape(r["term"] or "")}</td><td>{html.escape(r["class_name"])}</td><td>{html.escape(r["exam_date"] or "")}</td><td>{html.escape(r["academic_year"] or "")}</td><td>{html.escape(r["status"] or "")}</td></tr>'
 return page(b+'</table></div><br><div class="actions"><a class="btn" href="/marks-entry">✍️ Geli Dhibcaha</a><a class="btn light" href="/results-management">📊 Natiijooyinka</a></div>')

@app.route("/marks-entry",methods=["GET","POST"])
@auth
def marks_entry():
 denied=guard("exams")
 if denied:return denied
 c=con(); exams=c.execute("SELECT exam_name,class_name FROM exam_catalog WHERE status='Open' ORDER BY exam_name").fetchall(); classes=c.execute("SELECT class_name FROM classes ORDER BY class_name").fetchall()
 exam=request.values.get("exam",""); cls=request.values.get("class_name",""); subject=request.values.get("subject","")
 if request.method=="POST" and request.form.get("save_marks"):
  exam=request.form.get("exam","");cls=request.form.get("class_name","");subject=request.form.get("subject",""); date=request.form.get("exam_date","")
  for key,val in request.form.items():
   if key.startswith("score_") and val.strip():
    sid=int(key[6:]); student=c.execute("SELECT name FROM students WHERE id=?",(sid,)).fetchone()
    if student:
     c.execute("DELETE FROM exams WHERE exam=? AND class_name=? AND student=? AND subject=?",(exam,cls,student["name"],subject))
     c.execute("INSERT INTO exams(exam,student,class_name,subject,score,grade,exam_date,created) VALUES(?,?,?,?,?,?,?,?)",(exam,student["name"],cls,subject,val,"",date,datetime.now().isoformat()))
  c.commit();flash("Dhibcaha ardayda waa la kaydiyey.")
 students=c.execute("SELECT id,name FROM students WHERE class_name=? AND status='Active' ORDER BY name",(cls,)).fetchall() if cls else []
 old={r["student"]:r["score"] for r in c.execute("SELECT student,score FROM exams WHERE exam=? AND class_name=? AND subject=?",(exam,cls,subject)).fetchall()} if exam and cls and subject else {}
 c.close()
 eopts=''.join(f'<option value="{html.escape(r["exam_name"])}" {"selected" if exam==r["exam_name"] else ""}>{html.escape(r["exam_name"])} — {html.escape(r["class_name"])}</option>' for r in exams)
 copts=''.join(f'<option {"selected" if cls==r["class_name"] else ""}>{html.escape(r["class_name"])}</option>' for r in classes)
 b=f'<h1>✍️ Marks Entry – Gelinta Dhibcaha</h1><div class="card"><form method="get" class="formgrid"><div><label>Imtixaanka</label><select name="exam">{eopts}</select></div><div><label>Fasalka</label><select name="class_name">{copts}</select></div><div><label>Maaddada</label><input name="subject" value="{html.escape(subject)}" required placeholder="English / Xisaab"></div><button class="btn">Soo bandhig Ardayda</button></form></div>'
 if exam and cls and subject:
  b+='<br><div class="card"><form method="post"><input type="hidden" name="save_marks" value="1"><input type="hidden" name="exam" value="'+html.escape(exam)+'"><input type="hidden" name="class_name" value="'+html.escape(cls)+'"><input type="hidden" name="subject" value="'+html.escape(subject)+'"><label>Taariikhda Imtixaanka</label><input type="date" name="exam_date"><div class="scroll"><table><tr><th>#</th><th>Magaca Ardayga</th><th>Dhibcaha (0–100)</th></tr>'
  for i,st in enumerate(students,1):
   val=old.get(st["name"],"");b+=f'<tr><td>{i}</td><td>{html.escape(st["name"])}</td><td><input style="max-width:130px" type="number" name="score_{st["id"]}" min="0" max="100" step="0.01" value="{html.escape(str(val or ""))}"></td></tr>'
  b+='</table></div><br><button class="btn green">Kaydi Dhibcaha</button></form></div>'
 else:b+='<p class="muted">Marka hore dooro imtixaan, fasal iyo maaddo si liiska ardaydu u soo baxo.</p>'
 return page(b)

@app.route("/results-management")
@auth
def results_management():
 denied=guard("results")
 if denied:return denied
 c=con(); exams=c.execute("SELECT DISTINCT exam FROM exams ORDER BY exam DESC").fetchall(); classes=c.execute("SELECT DISTINCT class_name FROM students WHERE class_name<>'' ORDER BY class_name").fetchall(); exam=request.args.get("exam","");cls=request.args.get("class_name","")
 rows=[]
 if exam and cls:
  students=c.execute("SELECT id,name FROM students WHERE class_name=? AND status='Active' ORDER BY name",(cls,)).fetchall()
  for st in students:
   marks=c.execute("SELECT subject,score FROM exams WHERE exam=? AND class_name=? AND student=? ORDER BY subject",(exam,cls,st["name"])).fetchall(); vals=[]
   for m in marks:
    try: vals.append(float(m["score"]))
    except (TypeError,ValueError): pass
   total=sum(vals);avg=total/len(vals) if vals else 0; grade="A" if avg>=80 else "B" if avg>=70 else "C" if avg>=60 else "D" if avg>=50 else "F"; result="PASS" if avg>=50 and vals else "FAIL" if vals else "—"
   rows.append({"name":st["name"],"marks":marks,"total":total,"avg":avg,"grade":grade if vals else "—","result":result,"count":len(vals)})
 rows.sort(key=lambda x:x["avg"],reverse=True)
 c.close();eopts=''.join(f'<option {"selected" if exam==r["exam"] else ""}>{html.escape(r["exam"])}</option>' for r in exams);copts=''.join(f'<option {"selected" if cls==r["class_name"] else ""}>{html.escape(r["class_name"])}</option>' for r in classes)
 b=f'<h1>📊 Results Management – Natiijooyinka</h1><div class="card"><form method="get" class="formgrid"><div><label>Imtixaanka</label><select name="exam">{eopts}</select></div><div><label>Fasalka</label><select name="class_name">{copts}</select></div><button class="btn green">Raadi Natiijada</button></form></div>'
 if rows:
  b+='<br><div class="card scroll"><h3>Natiijada Fasalka: '+html.escape(cls)+' — '+html.escape(exam)+'</h3><table><tr><th>Boos</th><th>Ardayga</th><th>Maaddooyinka & Dhibcaha</th><th>Total</th><th>Average</th><th>Grade</th><th>Natiijo</th></tr>'
  for i,r in enumerate(rows,1):
   subjects='<br>'.join(html.escape(m["subject"] or "")+': '+html.escape(str(m["score"] or "")) for m in r["marks"])
   b+=f'<tr><td>{i}</td><td>{html.escape(r["name"])}</td><td>{subjects}</td><td>{r["total"]:.2f}</td><td>{r["avg"]:.2f}%</td><td>{r["grade"]}</td><td>{r["result"]}</td></tr>'
  b+='</table></div><br><button class="btn" onclick="window.print()">🖨️ Daabac Natiijada</button>'
 else:b+='<p class="muted">Dooro imtixaan iyo fasal leh dhibco la geliyey si natiijadu u muuqato.</p>'
 return page(b)


@app.route("/admin-control")
@auth
def admin_control():
 if session.get("role")!="Admin": return page('<h1>Admin kaliya</h1>'),403
 c=con(); counts={k:c.execute(f'SELECT COUNT(*) n FROM "{k}"').fetchone()["n"] for k in M}
 income=c.execute("SELECT COALESCE(SUM(CAST(paid AS REAL)),0) n FROM fees").fetchone()["n"]
 expenses=c.execute("SELECT COALESCE(SUM(CAST(amount AS REAL)),0) n FROM expenses").fetchone()["n"]
 outstanding=c.execute("SELECT COALESCE(SUM(MAX(CAST(amount AS REAL)-CAST(discount AS REAL)-CAST(paid AS REAL),0)),0) n FROM fees").fetchone()["n"]
 c.close()
 links=[("students","Ardayda"),("teachers","Macallimiinta"),("classes","Fasallada"),("parents","Waalidiinta"),("attendance","Xaadirinta"),("subjects","Maaddooyinka"),("fees","Lacagaha ardayda"),("teacher_fees","Mushaharka macallimiinta"),("expenses","Kharashaadka")]
 b='<h1>🧭 ADMIN CONTROL PANEL – Maamulka Guud</h1><div class="grid">'
 for k,label in links: b+=f'<div class="card"><b>{label}</b><div class="num">{counts[k]}</div><a class="btn light" href="/m/{k}">Maamul →</a></div>'
 b+='</div><br><div class="grid">'
 for url,label,desc in [("/exam-management","Exam Management","Abuur imtixaan iyo jadwal"),("/marks-entry","Marks Entry","Geli dhibcaha fasal kasta"),("/results-management","Results Management","Natiijooyinka iyo kaalmaha"),("/finance-management","Finance Management","Qiimaha heerarka, diiwaangelinta iyo dhimista"),("/users","Users & Roles","Accounts iyo shaqaalaha"),("/permissions","Permissions","Rukhsadaha isticmaalayaasha"),("/settings","Settings","Logo, telefoon iyo sanad-dugsiyeed"),("/backup","Database Backup","Kaydso xogta dugsiga")]: b+=f'<div class="card"><b>{label}</b><p class="muted">{desc}</p><a class="btn" href="{url}">Fur →</a></div>'
 b+='</div><br><div class="card"><h3>Warbixinta Maaliyadda</h3><div class="grid"><div><b>Dakhli la diiwaangeliyey</b><div class="num">'+f'{float(income or 0):,.2f}'+'</div></div><div><b>Kharash</b><div class="num">'+f'{float(expenses or 0):,.2f}'+'</div></div><div><b>Haraaga lacagaha ardayda</b><div class="num">'+f'{float(outstanding or 0):,.2f}'+'</div></div></div><p class="muted">Tirooyinkani waxay ku salaysan yihiin diiwaannada lacagaha iyo kharashaadka ee la geliyey.</p></div>'
 return page(b)

@app.route("/finance-management",methods=["GET","POST"])
@auth
def finance_management():
 denied=guard("finance_admin")
 if denied:return denied
 c=con()
 if request.method=="POST":
  action=request.form.get("action")
  if action=="rate":
   level=request.form.get("level",""); cls=request.form.get("class_name","")
   try:
    c.execute("INSERT INTO fee_rates(level,class_name,registration_fee,tuition_fee,fee_period) VALUES(?,?,?,?,?) ON CONFLICT(level,class_name) DO UPDATE SET registration_fee=excluded.registration_fee,tuition_fee=excluded.tuition_fee,fee_period=excluded.fee_period",(level,cls,float(request.form.get("registration_fee") or 0),float(request.form.get("tuition_fee") or 0),request.form.get("fee_period","Monthly")))
    c.commit();flash("Qiimaha fasalka waa la kaydiyey.")
   except ValueError: flash("Fadlan geli qiime tiro ah.")
  elif action=="discount":
   sid=request.form.get("student_id",""); student=c.execute("SELECT id,name FROM students WHERE id=?",(sid,)).fetchone() if sid.isdigit() else None
   try:
    if not student: flash("Dooro arday sax ah.")
    else:
     c.execute("INSERT INTO fee_discounts(student_id,student_name,discount_type,discount_value,reason,active,created) VALUES(?,?,?,?,?,'Yes',?)",(student["id"],student["name"],request.form.get("discount_type","Amount"),float(request.form.get("discount_value") or 0),request.form.get("reason",""),datetime.now().isoformat(timespec="seconds")))
     c.commit();flash("Dhimista ardayga waa la diiwaangeliyey.")
   except ValueError: flash("Qiimaha dhimistu waa inuu tiro noqdaa.")
 rates=c.execute("SELECT * FROM fee_rates ORDER BY level,class_name").fetchall(); discounts=c.execute("SELECT * FROM fee_discounts ORDER BY id DESC").fetchall(); students=c.execute("SELECT id,name,class_name,level FROM students ORDER BY name").fetchall(); c.close()
 levels=["Dugsiga Hoose","Dugsiga Dhexe","Dugsiga Sare"]
 lopts=''.join(f'<option>{x}</option>' for x in levels); cc=con(); copt=''.join(f'<option>{html.escape(r["class_name"] or "")}</option>' for r in cc.execute("SELECT class_name FROM classes ORDER BY class_name").fetchall()); cc.close()
 sopts=''.join(f'<option value="{r["id"]}">{html.escape(r["name"] or "")} — {html.escape(r["class_name"] or "")}</option>' for r in students)
 b='<h1>💳 Finance Management – Qiimaha iyo Dhimista</h1><div class="card"><h3>Deji qiimaha heerka/fasalka</h3><p class="muted">Admin-ku wuxuu qiime u dejin karaa ardayga cusub (registration) iyo waxbarashada fasal kasta.</p><form method="post" class="formgrid"><input type="hidden" name="action" value="rate"><div><label>Heerka</label><select name="level">'+lopts+'</select></div><div><label>Fasalka</label><select name="class_name" required>'+copt+'</select></div><div><label>Lacagta diiwaangelinta arday cusub</label><input type="number" name="registration_fee" min="0" step="0.01" value="0"></div><div><label>Lacagta waxbarashada</label><input type="number" name="tuition_fee" min="0" step="0.01" value="0"></div><div><label>Waqtiga lacagta</label><select name="fee_period"><option>Monthly</option><option>Term</option><option>Yearly</option></select></div><button class="btn green">Kaydi Qiimaha</button></form></div><br><div class="card scroll"><h3>Qiimaha la dejiyey</h3><table><tr><th>Heerka</th><th>Fasalka</th><th>Diiwaangelin</th><th>Waxbarasho</th><th>Waqtiga</th></tr>'
 for r in rates:b+=f'<tr><td>{html.escape(r["level"])}</td><td>{html.escape(r["class_name"])}</td><td>{r["registration_fee"]:,.2f}</td><td>{r["tuition_fee"]:,.2f}</td><td>{html.escape(r["fee_period"] or "")}</td></tr>'
 b+='</table></div><br><div class="card"><h3>Discount – Dhimis arday gaar ah</h3><form method="post" class="formgrid"><input type="hidden" name="action" value="discount"><div><label>Ardayga</label><select name="student_id" required>'+sopts+'</select></div><div><label>Nooca dhimista</label><select name="discount_type"><option>Amount</option><option>Percent</option></select></div><div><label>Qiimaha dhimista</label><input type="number" name="discount_value" min="0" step="0.01" required></div><div><label>Sababta</label><input name="reason" placeholder="Tusaale: walaalo / kaalmo"></div><button class="btn green">Diiwaangeli Dhimista</button></form></div><br><div class="card scroll"><h3>Liiska dhimista</h3><table><tr><th>Arday</th><th>Nooc</th><th>Dhimis</th><th>Sabab</th><th>Xaalad</th></tr>'
 for r in discounts:b+=f'<tr><td>{html.escape(r["student_name"] or "")}</td><td>{html.escape(r["discount_type"] or "")}</td><td>{r["discount_value"]:,.2f}</td><td>{html.escape(r["reason"] or "")}</td><td>{html.escape(r["active"] or "")}</td></tr>'
 return page(b+'</table></div><br><div class="actions"><a class="btn" href="/m/fees">Fur Diiwaanka Lacagaha</a><a class="btn light" href="/m/expenses">Fur Kharashaadka</a><a class="btn light" href="/admin-control">Admin Control Panel</a></div>')

@app.route("/logout")
def logout():session.clear();return redirect("/login")
@app.route("/")
@auth
def home():
 c=con()
 setting=c.execute('SELECT year FROM settings WHERE id=1').fetchone()
 academic_year=setting['year'] if setting else ''
 b='<h1>Dashboard – Dulmar Dugsiga</h1><div class="card"><b>Academic Year / Sanad-dugsiyeedka:</b> '+html.escape(str(academic_year))+'</div><br><div class="grid">'
 for k,(title,fs) in M.items():
  n=c.execute(f'SELECT COUNT(*) n FROM "{k}"').fetchone()["n"]
  b+=f'<div class="card"><b>{title}</b><div class="num">{n}</div><a class="btn light" href="/m/{k}">Fur qaybta →</a></div>'
 c.close()
 b+='</div><br><div class="actions"><a class="btn green" href="/admin-control">🧭 Admin Control</a><a class="btn green" href="/exam-management">📝 Exam Management</a><a class="btn" href="/marks-entry">✍️ Geli Dhibcaha</a><a class="btn light" href="/results-management">📊 Results Management</a></div><br><div class="card"><h3>Ku soo dhowow Bushra Management System Schools</h3><p class="muted">Hal meel ka maamul xogta dugsigaaga.</p></div>'
 return page(b)
@app.route("/m/<k>")
@auth
def listing(k):
 if k not in M:return "Not found",404
 denied=guard(k)
 if denied:return denied
 title,fs=M[k];c=con();rows=c.execute(f'SELECT * FROM "{k}" ORDER BY id DESC').fetchall();c.close();q=request.args.get("q","")
 if q:rows=[r for r in rows if any(q.lower() in str(r[f[0]] or "").lower() for f in fs)]
 b=f'<h1>{title}</h1><div class="actions"><a class="btn green" href="/m/{k}/add">+ Ku dar xog</a><a class="btn light" href="/m/{k}/csv">Export CSV</a></div><br><form><input name="q" placeholder="Raadi..." value="{q}"></form><div class="card scroll"><table><tr><th>ID</th>'+''.join(f'<th>{f[1]}</th>' for f in fs)+'<th>Hawlgal</th></tr>'
 for r in rows:b+='<tr><td>'+str(r["id"])+'</td>'+''.join(f'<td>{r[f[0]] or ""}</td>' for f in fs)+f'<td><a class="btn light" href="/m/{k}/edit/{r["id"]}">Edit</a> <a class="btn red" onclick="return confirm(&quot;Ma tirtiraysaa?&quot;)" href="/m/{k}/del/{r["id"]}">Delete</a></td></tr>'
 return page(b+'</table></div>')
@app.route("/m/<k>/add",methods=["GET","POST"])
@app.route("/m/<k>/edit/<int:rid>",methods=["GET","POST"])
@auth
def form(k,rid=None):
 if k not in M:return "Not found",404
 denied=guard(k)
 if denied:return denied
 title,fs=M[k];c=con();old=c.execute(f'SELECT * FROM "{k}" WHERE id=?',(rid,)).fetchone() if rid else None
 if request.method=="POST":
  vals=[request.form.get(f[0],"") for f in fs]
  if rid:c.execute(f'UPDATE "{k}" SET '+','.join(f'"{f[0]}"=?' for f in fs)+' WHERE id=?',(*vals,rid))
  else:
   cur=c.execute(f'INSERT INTO "{k}"('+','.join(f'"{f[0]}"' for f in fs)+',created) VALUES('+','.join('?' for _ in vals)+',?)',(*vals,datetime.now().isoformat()))
   if k=="students" and not request.form.get("exam_id","").strip(): c.execute("UPDATE students SET exam_id=? WHERE id=?",(f"BS-{datetime.now().year}-{cur.lastrowid:04d}",cur.lastrowid))
  c.commit();c.close();flash("Xogta waa la kaydiyey.");return redirect(f"/m/{k}")
 c.close();b=f'<h1>{title} – Foomka</h1><div class="card"><form method="post"><div class="formgrid">'
 for key,label,typ in fs:
  val=(old[key] or "") if old else ""
  if typ.startswith("select:"):
   opts=typ.split(":")[1:];control='<select name="'+key+'">'+''.join(f'<option {"selected" if val==o else ""}>{o}</option>' for o in opts)+'</select>'
  else:control=f'<input name="{key}" type="{typ}" value="{val}">'
  b+=f'<div><label>{label}</label>{control}</div>'
 return page(b+'</div><button class="btn green">Kaydi</button> <a class="btn light" href="/m/'+k+'">Noqo</a></form></div>')
@app.route("/m/<k>/del/<int:rid>")
@auth
def delete(k,rid):
 if k not in M:return "Not found",404
 denied=guard(k)
 if denied:return denied
 c=con();c.execute(f'DELETE FROM "{k}" WHERE id=?',(rid,));c.commit();c.close();flash("Waa la tirtiray.");return redirect(f"/m/{k}")
@app.route("/m/<k>/csv")
@auth
def csvout(k):
 if k not in M:return "Not found",404
 denied=guard(k)
 if denied:return denied
 c=con();rows=c.execute(f'SELECT * FROM "{k}"').fetchall();c.close();out=io.StringIO();w=csv.writer(out);w.writerow(["ID"]+[f[1] for f in M[k][1]])
 for r in rows:w.writerow([r["id"]]+[r[f[0]] for f in M[k][1]])
 return app.response_class("\ufeff"+out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":f"attachment; filename={k}.csv"})
@app.route("/settings",methods=["GET","POST"])
@auth
def settings():
 if session.get("role")!="Admin":
  return page('<h1>⛔ Admin kaliya</h1><div class="card">Sanad-dugsiyeedka iyo dejinta guud Admin-ka oo keliya ayaa beddeli kara.</div>'),403
 c=con()
 if request.method=="POST":
  c.execute("UPDATE settings SET school=?,phone=?,email=?,address=?,year=?,currency=? WHERE id=1",tuple(request.form[x] for x in ["school","phone","email","address","year","currency"]));c.commit();flash("Dejinta waa la kaydiyey.")
 s=c.execute("SELECT * FROM settings WHERE id=1").fetchone();c.close()
 labels=[("school","Magaca system-ka"),("phone","Telefoon"),("email","Gmail-kaaga"),("address","Cinwaanka"),("year","Sanad-dugsiyeedka"),("currency","Lacagta")]
 b='<h1>⚙️ Dejinta</h1><div class="card"><form method="post"><div class="formgrid">'
 for key,label in labels:b+=f'<div><label>{label}</label><input name="{key}" value="{s[key] or ""}"></div>'
 b+='</div><button class="btn green">Kaydi</button></form><hr><h3>🖼️ Logo-ga Dugsiga</h3><p class="muted">Halkan ka dooro logo-ga dugsiga (PNG, JPG ama WEBP; ugu badnaan 4MB).</p><form method="post" action="/settings/logo" enctype="multipart/form-data"><label>Dooro sawirka logo-ga</label><input type="file" name="school_logo" accept="image/png,image/jpeg,image/webp" required><button class="btn">Soo geli Logo-ga</button></form><img src="/static/bushra-logo.svg" alt="Logo-ga hadda" style="display:block;max-width:150px;max-height:150px;object-fit:contain;margin-top:15px"></div>'
 return page(b)
@app.route("/settings/logo",methods=["POST"])
@auth
def upload_school_logo():
 if session.get("role")!="Admin": return page('<h1>⛔ Admin kaliya</h1>'),403
 f=request.files.get("school_logo")
 if not f or not f.filename:
  flash("Fadlan dooro sawirka logo-ga."); return redirect(url_for("settings"))
 ext=os.path.splitext(f.filename)[1].lower()
 if ext not in (".png",".jpg",".jpeg",".webp"):
  flash("Isticmaal sawir PNG, JPG ama WEBP."); return redirect(url_for("settings"))
 try:
  from PIL import Image
  img=Image.open(f.stream).convert("RGBA"); img.thumbnail((1200,1200))
  os.makedirs(UPLOAD_DIR,exist_ok=True); img.save(LOGO_FILE,"PNG",optimize=True)
 except Exception:
  flash("Sawirka lama akhrin karin. Dooro sawir sax ah."); return redirect(url_for("settings"))
 flash("Logo-ga dugsiga waa la geliyey.")
 return redirect(url_for("settings"))

@app.route("/users",methods=["GET","POST"])
@auth
def users():
 denied=guard("users")
 if denied:return denied
 c=con()
 if request.method=="POST":
  try:
   cur=c.execute("INSERT INTO users(username,password,name,role,linked_type,linked_id,status) VALUES(?,?,?,?,?,?,?)",
    (request.form["username"].strip(),generate_password_hash(request.form["password"]),
     request.form["name"].strip(),request.form["role"],request.form.get("linked_type",""),
     int(request.form["linked_id"]) if request.form.get("linked_id","").isdigit() else None,
     request.form.get("status","ACTIVE")))
   uid=cur.lastrowid
   defaults=ROLE_DEFAULTS.get(request.form["role"],["dashboard"])
   for key in PERMISSIONS:
    c.execute("INSERT INTO permissions(user_id,permission,status) VALUES(?,?,?)",
      (uid,key,"ACTIVE" if key in defaults else "OFF"))
   c.commit();flash("User waa la sameeyey; rukhsadaha waxaad ka beddeli kartaa Permissions Admin.")
  except sqlite3.IntegrityError:flash("Username horay ayuu u jiray.")
 rows=c.execute("SELECT id,username,name,role,linked_type,linked_id,status FROM users ORDER BY id").fetchall();c.close()
 b='<h1>🔐 Users Management</h1><div class="card"><h3>Samee account cusub</h3><form method="post" class="formgrid"><div><label>Username</label><input name="username" required></div><div><label>Magac buuxa</label><input name="name" required></div><div><label>Password</label><input name="password" type="password" minlength="6" required></div><div><label>User Type</label><select name="role"><option>Admin</option><option>Teacher</option><option>Student</option><option>Parent</option><option>Finance</option><option>Staff</option></select></div><div><label>Ku xiro diiwaanka</label><select name="linked_type"><option value="">Midna</option><option>students</option><option>teachers</option><option>parents</option></select></div><div><label>Profile ID (ikhtiyaari)</label><input name="linked_id" type="number" min="1"></div><div><label>Xaaladda account-ka</label><select name="status"><option>ACTIVE</option><option>ON</option><option>OFF</option></select></div><button class="btn green">Samee User</button></form></div><br><div class="card scroll"><h3>Users-ka jira</h3><table><tr><th>ID</th><th>Username</th><th>Magac</th><th>Nooc</th><th>Ku xiran</th><th>Status</th><th>Permissions</th></tr>'
 for r in rows:
  b+=f'<tr><td>{r["id"]}</td><td>{html.escape(r["username"])}</td><td>{html.escape(r["name"] or "")}</td><td>{html.escape(r["role"] or "")}</td><td>{html.escape(r["linked_type"] or "")} {r["linked_id"] or ""}</td><td>{r["status"]}</td><td><a class="btn light" href="/permissions?user_id={r["id"]}">Permissions</a> <a class="btn red" href="/users/status/{r["id"]}/OFF">Deny / OFF</a> <a class="btn green" href="/users/status/{r["id"]}/ACTIVE">Allow / ON</a></td></tr>'
 return page(b+'</table></div>')

@app.route("/users/status/<int:uid>/<status>")
@auth
def set_user_status(uid,status):
 denied=guard("users")
 if denied:return denied
 if status not in ("ACTIVE","OFF"): return "Invalid status",400
 if session.get("uid")==uid and status=="OFF":
  flash("Ma damin kartid account-ka aad hadda ku jirto."); return redirect("/users")
 c=con();c.execute("UPDATE users SET status=? WHERE id=?",(status,uid));c.commit();c.close()
 flash("Xaaladda account-ka waa la beddelay."); return redirect("/users")

@app.route("/permissions",methods=["GET","POST"])

@auth
def permissions_admin():
 denied=guard("permissions")
 if denied:return denied
 c=con()
 users_list=c.execute("SELECT id,username,name,role FROM users ORDER BY id").fetchall()
 uid=request.values.get("user_id",str(users_list[0]["id"] if users_list else ""))
 selected=c.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone() if uid.isdigit() else None
 if not selected:
  c.close();return page('<h1>Permissions Admin</h1><div class="card">Ma jiro user la doortay.</div>')
 if request.method=="POST":
  for key in PERMISSIONS:
   status=request.form.get(key,"OFF")
   if status not in ("OFF","ON","ACTIVE"):status="OFF"
   c.execute("INSERT INTO permissions(user_id,permission,status) VALUES(?,?,?) ON CONFLICT(user_id,permission) DO UPDATE SET status=excluded.status",
             (selected["id"],key,status))
  c.commit();flash("Permissions-ka waa la cusboonaysiiyey.")
 rows={r["permission"]:r["status"] for r in c.execute("SELECT permission,status FROM permissions WHERE user_id=?",(selected["id"],)).fetchall()}
 c.close()
 opts="".join(f'<option value="{u["id"]}" {"selected" if str(u["id"])==str(selected["id"]) else ""}>{html.escape(u["name"] or u["username"])} — {html.escape(u["role"] or "")}</option>' for u in users_list)
 b=f'<h1>🛡️ Permissions Admin</h1><div class="card"><form method="get"><label>Dooro User</label><select name="user_id" onchange="this.form.submit()">{opts}</select></form><h3>{html.escape(selected["name"] or "")} ({html.escape(selected["role"] or "")})</h3><p class="muted">OFF = waa xiran yahay; ON / ACTIVE = waa la oggol yahay. Admin-ka guud wuxuu leeyahay rukhsad buuxda.</p><form method="post"><input type="hidden" name="user_id" value="{selected["id"]}"><div class="scroll"><table><tr><th>Management / Permission</th><th>Status</th></tr>'
 for key,label in PERMISSIONS.items():
  val=rows.get(key,"OFF")
  b+=f'<tr><td>{label}</td><td><select name="{key}"><option value="OFF" {"selected" if val=="OFF" else ""}>OFF</option><option value="ON" {"selected" if val=="ON" else ""}>ON</option><option value="ACTIVE" {"selected" if val=="ACTIVE" else ""}>ACTIVE</option></select></td></tr>'
 b+='</table></div><br><button class="btn green">Kaydi Permissions</button></form></div>'
 return page(b)

@app.route("/mobile")
@auth
def mobile():
 c=con(); counts={k:c.execute(f'SELECT COUNT(*) n FROM "{k}"').fetchone()["n"] for k in ("students","teachers","attendance","exams")}; c.close()
 b='<h1>📱 Qaybta Mobile-ka</h1><div class="card"><h3>Bushra Mobile Dashboard</h3><p>System-kan wuxuu la qabsadaa shaashadda telefoonka. Ka fur browser-ka mobile-ka; si kombiyuutarka iyo telefoonku xogta u wadaagaan waa inay ku jiraan isla Wi-Fi-ga, kadibna isticmaal cinwaanka kombiyuutarka.</p><div class="grid">'
 for k,label in [("students","Ardayda"),("attendance","Xaadirinta"),("exams","Imtixaannada"),("seating","Fadhiga Imtixaanka")]: b+=f'<div class="card"><b>{label}</b><div class="num">{counts.get(k,0)}</div><a class="btn" href="/m/{k}">Fur</a></div>'
 return page(b+'</div><p class="muted">Tani waa mobile-friendly web app; ma aha Android APK gaar ah ama cloud hosting.</p></div>')

@app.route("/shuffle",methods=["GET","POST"])
@auth
def shuffle():
 if request.method=="POST":
  exam=request.form.get("exam","").strip(); cls=request.form.get("class_name","").strip(); room=request.form.get("room","Hoolka 1").strip()
  if not exam or not cls: flash("Geli magaca imtixaanka iyo fasalka."); return redirect("/shuffle")
  c=con(); students=c.execute("SELECT name,exam_id FROM students WHERE class_name=? AND status='Active' ORDER BY name",(cls,)).fetchall(); random.shuffle(students)
  c.execute("DELETE FROM seating WHERE exam=? AND class_name=?",(exam,cls))
  for i,st in enumerate(students,1):
   eid=st["exam_id"] or f"BS-{datetime.now().year}-{i:04d}"
   c.execute("INSERT INTO seating(exam,class_name,room,seat_no,student,exam_id,created) VALUES(?,?,?,?,?,?,?)",(exam,cls,room,str(i),st["name"],eid,datetime.now().isoformat()))
  c.commit(); c.close(); flash(f"Ardayda waa la isku shandheeyey. Tirada: {len(students)}"); return redirect("/m/seating")
 c=con(); classes=c.execute("SELECT DISTINCT class_name FROM students WHERE class_name<>'' ORDER BY class_name").fetchall(); c.close()
 opts=''.join(f'<option>{html.escape(r["class_name"])}</option>' for r in classes)
 b=f'<h1>🔀 Isku-shandhaynta Ardayda</h1><div class="card"><p>Dooro imtixaanka iyo fasalka. Nidaamku si random ah ayuu kuraasta ugu kala qoondeynayaa ardayda firfircoon.</p><form method="post"><label>Magaca Imtixaanka</label><input name="exam" required placeholder="Imtixaanka Term 1"><label>Fasalka</label><select name="class_name" required>{opts}</select><label>Hoolka</label><input name="room" value="Hoolka 1" required><button class="btn green">🔀 Isku shandhee hadda</button></form></div>'
 return page(b)

@app.route("/certificates")
@auth
def certificates():
 c=con(); rows=c.execute("SELECT * FROM students ORDER BY name").fetchall(); c.close()
 b='<h1>🎓 Shahaadooyinka Ardayda</h1><div class="card scroll"><table><tr><th>Magaca</th><th>Fasalka</th><th>ID Imtixaan</th><th>Shahaado</th></tr>'
 for r in rows: b+=f'<tr><td>{html.escape(r["name"] or "")}</td><td>{html.escape(r["class_name"] or "")}</td><td>{html.escape(r["exam_id"] or "")}</td><td><a class="btn green" href="/certificate/{r["id"]}">Fur / Daabac</a></td></tr>'
 return page(b+'</table></div>')

@app.route("/certificate/<int:sid>")
@auth
def certificate(sid):
 c=con(); st=c.execute("SELECT * FROM students WHERE id=?",(sid,)).fetchone(); school=c.execute("SELECT * FROM settings WHERE id=1").fetchone(); c.close()
 if not st:return "Ardayga lama helin",404
 eid=st["exam_id"] or f'BS-{datetime.now().year}-{st["id"]:04d}'
 return f'''<!doctype html><html lang="so"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Shahaado</title><style>body{{font-family:Georgia,serif;background:#eef2f7;padding:20px;color:#17233d}}.cert{{max-width:900px;margin:20px auto;background:white;border:12px double #123b70;padding:55px;text-align:center;min-height:520px}}h1{{color:#123b70;font-size:38px}}.name{{font-size:32px;font-weight:bold;color:#0b8f63;margin:30px}}.line{{border-bottom:1px solid #555;display:inline-block;min-width:180px;margin:30px 20px 0}}.id{{margin-top:25px;color:#555}}button{{padding:12px 20px;background:#155eef;color:white;border:0;border-radius:6px}}@media print{{body{{background:white;padding:0}}.cert{{margin:0;max-width:none;min-height:95vh}}.noprint{{display:none}}}}</style><div class="cert"><h2>{html.escape(school["school"] or "")}</h2><p>{html.escape(school["phone"] or "")}</p><h1>SHAHAADADA</h1><h3>Waxaa la guddoonsiinayaa</h3><div class="name">{html.escape(st["name"] or "")}</div><p>Maamulka dugsigu wuxuu caddeynayaa in ardaygani ka tirsanaa fasalka <b>{html.escape(st["class_name"] or "")}</b>.</p><div class="id">ID-ga Imtixaanka: <b>{html.escape(eid)}</b></div><div><span class="line">Maamulka</span><span class="line">Taariikh</span></div></div><center class="noprint"><button onclick="window.print()">Daabac / Save PDF</button> <button onclick="location.href='/certificates'">Dib u noqo</button></center></html>'''

@app.route("/backup")
@auth
def backup():
 denied=guard("backup")
 if denied:return denied
 return send_file(DB,as_attachment=True,download_name="bushra_school_backup.db")
if __name__=="__main__":
 print("Bushra System: http://127.0.0.1:5000");app.run(host="0.0.0.0",port=int(os.environ.get("PORT", 5000)),debug=False)
