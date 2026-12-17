"""FAMS web server: serves the page and exposes a JSON API over the football_academy MySQL database.

Run on your own computer:   python server.py      then open http://127.0.0.1:5000
Run online (Render, etc.):  gunicorn server:app    (see DEPLOY.md)

Settings come from environment variables:
  FAMS_DB_URL            mysql://user:password@host:port/dbname   (use this for hosted databases)
  FAMS_DB_HOST / _PORT / _USER / _PASSWORD / _NAME   used when FAMS_DB_URL is not set
                         (defaults match your db.py: localhost, 3306, root, root, football_academy)
  FAMS_DB_SSL_CA         path to the database's CA certificate file (hosted databases)
  FAMS_DB_SSL_CA_PEM     the certificate text itself, when you cannot upload a file
  FAMS_SECRET            long random text used to sign login cookies (set it when hosting)
  FAMS_OWNER_PASSWORD    first run only: password for the owner account (min 8 characters).
                         When set, no default staff account is created.
  FAMS_SECURE=1          send the login cookie over HTTPS only (set it when hosting)
  FAMS_PROXY=1           trust the host's proxy headers (set it on Render)
  FAMS_HOST / FAMS_PORT  address and port for `python server.py` (127.0.0.1 and 5000)
"""
import hashlib
import math
import os
import re
import secrets
import tempfile
import threading
import time
from urllib.parse import unquote, urlparse
from datetime import date, datetime
from decimal import Decimal

import mysql.connector
from flask import Flask, g, jsonify, request, send_from_directory, session

BASE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(BASE, "database_", "schema.sql")      # your existing schema, shared with the console app
app = Flask(__name__, static_folder=os.path.join(BASE, "static"), static_url_path="")


def load_secret():
    """Signing key for login cookies: FAMS_SECRET, else a key saved next to this file."""
    env = os.environ.get("FAMS_SECRET", "").strip()
    if env:
        return env
    path = os.path.join(BASE, ".fams_secret")
    try:
        with open(path) as f:
            saved = f.read().strip()
        if saved:
            return saved
    except OSError:
        pass
    key = secrets.token_hex(32)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(key)
    except OSError:
        pass            # read-only disk: the key lives for this process only
    return key


app.secret_key = load_secret()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FAMS_SECURE") == "1",
)
if os.environ.get("FAMS_PROXY") == "1":      # behind a host's proxy: see the real client address and https
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)


def db_settings():
    """Connection settings from the environment. Returns (connect_arguments, database_name)."""
    cfg = dict(
        host=os.environ.get("FAMS_DB_HOST", "localhost"),
        port=int(os.environ.get("FAMS_DB_PORT", "3306")),
        user=os.environ.get("FAMS_DB_USER", "root"),
        password=os.environ.get("FAMS_DB_PASSWORD", "root"),
    )
    name = os.environ.get("FAMS_DB_NAME", "football_academy")
    url = os.environ.get("FAMS_DB_URL", "").strip()
    if url:
        u = urlparse(url)
        if u.scheme not in ("mysql", "mysql+mysqlconnector", "mariadb"):
            raise RuntimeError("FAMS_DB_URL must look like mysql://user:password@host:port/dbname")
        cfg.update(host=u.hostname or cfg["host"], port=u.port or 3306,
                   user=unquote(u.username or ""), password=unquote(u.password or ""))
        if u.path.strip("/"):
            name = u.path.strip("/")
    ca = os.environ.get("FAMS_DB_SSL_CA", "").strip()
    pem = os.environ.get("FAMS_DB_SSL_CA_PEM", "").strip().replace("\\n", "\n")
    if pem:
        ca = os.path.join(tempfile.gettempdir(), "fams_db_ca.pem")
        with open(ca, "w") as f:
            f.write(pem + "\n")
    if ca:
        cfg.update(ssl_ca=ca, ssl_verify_cert=True)
    return cfg, name


DB_CFG, DB_NAME = db_settings()


def connect(with_db=True):
    cfg = dict(DB_CFG)
    if with_db:
        cfg["database"] = DB_NAME
    return mysql.connector.connect(**cfg)


# ---------------------------------------------------------------- permissions
# Same table as MENUS in main.py. Keep this in step with PERM in static/index.html.
OWNER = ("owner",)
BOTH = ("owner", "staff")
PERM = {
    "players": {"add": BOTH, "view": BOTH, "update": BOTH, "delete": BOTH},
    "programs": {"add": BOTH, "view": BOTH, "update": OWNER, "delete": OWNER},
    "batches": {"add": BOTH, "view": BOTH, "delete": OWNER},
    "coaches": {"add": OWNER, "view": OWNER, "delete": OWNER},
    "attendance": {"mark": BOTH, "view": BOTH, "update": BOTH, "delete": OWNER},
    "fees": {"add": BOTH, "view": BOTH, "pay": BOTH},
    "users": {"add": OWNER, "view": OWNER, "delete": OWNER},
}


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


@app.errorhandler(ApiError)
def on_api_error(e):
    return jsonify(error=e.message), e.status


@app.errorhandler(mysql.connector.IntegrityError)
def on_integrity(e):
    return jsonify(error="That value already exists or is still in use."), 409


@app.errorhandler(mysql.connector.Error)
def on_db_error(e):
    return jsonify(error="Database error: " + str(getattr(e, "msg", e))), 500


def guard(module, action):
    """Decorator: the user must be logged in and their role must be allowed for this action."""
    def wrap(fn):
        def inner(*a, **k):
            role = session.get("role")
            if not role:
                raise ApiError("Please log in.", 401)
            if module and role not in PERM[module][action]:
                raise ApiError("Your role is not allowed to do this.", 403)
            return fn(*a, **k)
        inner.__name__ = fn.__name__
        return inner
    return wrap


# ---------------------------------------------------------------- database helpers
def db():
    if "db" not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d is not None:
        d.close()      # anything not committed is rolled back


def clean(row):
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            v = float(v)
        elif isinstance(v, (date, datetime)):
            v = v.strftime("%Y-%m-%d")
        out[k] = v
    return out


def rows(sql, params=()):
    cur = db().cursor(dictionary=True)
    cur.execute(sql, params)
    result = [clean(r) for r in cur.fetchall()]
    cur.close()
    return result


def one(sql, params=()):
    r = rows(sql, params)
    return r[0] if r else None


def run(sql, params=()):
    cur = db().cursor()
    cur.execute(sql, params)
    out = (cur.lastrowid, cur.rowcount)
    cur.close()
    return out


def commit():
    db().commit()


# ---------------------------------------------------------------- validation (mirrors utils/validation.py)
def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Send the data as JSON.")
    return data


def text(data, key, label, required=True, maxlen=255):
    v = data.get(key)
    v = v.strip() if isinstance(v, str) else ("" if v is None else str(v))
    if required and not v:
        raise ApiError("Enter the " + label + ".")
    if len(v) > maxlen:
        raise ApiError(label.capitalize() + " is too long.")
    return v


def integer(data, key, label, lo=1, hi=2147483647):
    v = data.get(key)
    if isinstance(v, bool) or not (isinstance(v, int) or (isinstance(v, str) and re.fullmatch(r"\d+", v.strip()))):
        raise ApiError(label.capitalize() + " must be a whole number.")
    v = int(v)
    if v < lo or v > hi:
        raise ApiError("%s must be between %d and %d." % (label.capitalize(), lo, hi))
    return v


def money(data, key, label, lo=0.0, hi=99999999.99):
    v = data.get(key)
    try:
        if isinstance(v, bool):
            raise ValueError
        n = float(v)
    except (TypeError, ValueError):
        raise ApiError(label.capitalize() + " must be an amount like 5000 or 2500.50.")
    if not math.isfinite(n) or n < lo or n > hi:
        raise ApiError("%s must be between %s and %s." % (label.capitalize(), lo, hi))
    return round(n, 2)


def real_date(data, key, label):
    v = text(data, key, label)
    try:
        return datetime.strptime(v, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ApiError("Enter a real " + label + " as YYYY-MM-DD.")


def choice(data, key, label, options):
    v = text(data, key, label)
    for o in options:
        if v.lower() == o.lower():
            return o
    raise ApiError("%s must be one of: %s." % (label.capitalize(), ", ".join(options)))


def mobile(data):
    v = text(data, "mobile", "mobile number")
    if len(v) != 10 or not v.isdigit():
        raise ApiError("Mobile number should be 10 digits only.")
    return v


def email(data):
    v = text(data, "email", "email")
    if "@" not in v or "." not in v:
        raise ApiError("Invalid email address.")
    return v


def need(sql, params, message):
    r = one(sql, params)
    if not r:
        raise ApiError(message, 404)
    return r


# ---------------------------------------------------------------- auth
def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()     # same hash as services/auth_service.py


_fails = {}


@app.post("/api/login")
def login():
    data = body()
    ip = request.remote_addr or "?"
    count, until = _fails.get(ip, (0, 0))
    if until > time.time():
        raise ApiError("Too many wrong attempts. Try again in %d seconds." % (until - time.time() + 1), 429)
    u = one("select user_id, username, role from users where username=%s and password=%s",
            (str(data.get("username", "")).strip(), hash_password(str(data.get("password", "")))))
    if not u:
        count += 1
        if count >= 3:
            _fails[ip] = (0, time.time() + 30)
            raise ApiError("Too many wrong attempts. Login is locked for 30 seconds.", 429)
        _fails[ip] = (count, 0)
        raise ApiError("Wrong username or password. Attempts left: %d" % (3 - count), 401)
    _fails.pop(ip, None)
    session.clear()
    session.update(user_id=u["user_id"], username=u["username"], role=u["role"])
    return jsonify(id=u["user_id"], username=u["username"], role=u["role"])


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def me():
    if not session.get("role"):
        raise ApiError("Not logged in.", 401)
    return jsonify(id=session["user_id"], username=session["username"], role=session["role"])


@app.get("/api/status")
def status():
    """Lets the login page show a first-run hint while the owner still has the default password."""
    d = one("select 1 as x from users where username='owner' and password=%s", (hash_password("owner123"),))
    return jsonify(default_owner=bool(d))


@app.post("/api/password")
@guard(None, None)
def change_password():
    data = body()
    old, new = str(data.get("old", "")), str(data.get("new", ""))
    if not one("select 1 as x from users where user_id=%s and password=%s", (session["user_id"], hash_password(old))):
        raise ApiError("Current password is wrong.")
    if len(new) < 6:
        raise ApiError("Password is too short. Use at least 6 characters.")
    run("update users set password=%s where user_id=%s", (hash_password(new), session["user_id"]))
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- read everything the role may see
@app.get("/api/data")
@guard(None, None)
def all_data():
    role = session["role"]
    coaches = rows("select * from coaches order by coach_id")
    if role != "owner":      # staff only need names to show who coaches a batch
        coaches = [{"coach_id": c["coach_id"], "coach_name": c["coach_name"]} for c in coaches]
    return jsonify(
        programs=rows("select * from programs order by program_id"),
        coaches=coaches,
        batches=rows("select * from batches order by batch_id"),
        players=rows("select * from players order by player_id"),
        attendance=rows("select * from attendance order by attendance_id"),
        fees=rows("select * from fees order by fee_id"),
        users=rows("select user_id, username, role from users order by user_id") if role == "owner" else [],
    )


# ---------------------------------------------------------------- players
@app.post("/api/players")
@guard("players", "add")
def add_player():
    d = body()
    name = text(d, "player_name", "player name", maxlen=100)
    mob, mail = mobile(d), email(d)
    address = text(d, "address", "address", required=False, maxlen=2000)
    position = choice(d, "position", "position", ["GK", "DEF", "MID", "FWD"])
    admitted = real_date(d, "admission_date", "admission date")
    program = need("select * from programs where program_id=%s", (integer(d, "program_id", "program id"),), "Program id doesnt exist in table")
    batch_id = integer(d, "batch_id", "batch id")
    need("select 1 as x from batches where batch_id=%s", (batch_id,), "Batch id doesnt exist in table")
    if one("select 1 as x from players where mobile=%s", (mob,)):
        raise ApiError("This mobile number is already used by another player.", 409)
    pid, _ = run("""insert into players(player_name,mobile,email,address,position,admission_date,program_id,batch_id)
                    values(%s,%s,%s,%s,%s,%s,%s,%s)""",
                 (name, mob, mail, address, position, admitted, program["program_id"], batch_id))
    run("insert into fees(player_id,total_fee,paid_amount,pending_amount) values(%s,%s,0,%s)",
        (pid, program["fees"], program["fees"]))
    commit()
    return jsonify(player_id=pid), 201


@app.put("/api/players/<int:pid>")
@guard("players", "update")
def update_player(pid):
    need("select 1 as x from players where player_id=%s", (pid,), "Player not found")
    mob = mobile(body())
    if one("select 1 as x from players where mobile=%s and player_id<>%s", (mob, pid)):
        raise ApiError("This mobile number is already used by another player.", 409)
    run("update players set mobile=%s where player_id=%s", (mob, pid))
    commit()
    return jsonify(ok=True)


@app.delete("/api/players/<int:pid>")
@guard("players", "delete")
def delete_player(pid):
    need("select 1 as x from players where player_id=%s", (pid,), "Player not found")
    run("delete from attendance where player_id=%s", (pid,))
    run("delete from fees where player_id=%s", (pid,))
    run("delete from players where player_id=%s", (pid,))
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- programs
@app.post("/api/programs")
@guard("programs", "add")
def add_program():
    d = body()
    name = text(d, "program_name", "program name", maxlen=100)
    if one("select 1 as x from programs where lower(program_name)=lower(%s)", (name,)):
        raise ApiError("A program with this name already exists.", 409)
    pid, _ = run("insert into programs(program_name,duration,fees) values(%s,%s,%s)",
                 (name, integer(d, "duration", "duration", 1, 120), money(d, "fees", "fees")))
    commit()
    return jsonify(program_id=pid), 201


@app.put("/api/programs/<int:pid>")
@guard("programs", "update")
def update_program(pid):
    need("select 1 as x from programs where program_id=%s", (pid,), "Program id doesnt exist in table")
    run("update programs set fees=%s where program_id=%s", (money(body(), "fees", "fees"), pid))
    commit()
    return jsonify(ok=True)


@app.delete("/api/programs/<int:pid>")
@guard("programs", "delete")
def delete_program(pid):
    need("select 1 as x from programs where program_id=%s", (pid,), "Program not found")
    if one("select 1 as x from batches where program_id=%s", (pid,)) or one("select 1 as x from players where program_id=%s", (pid,)):
        raise ApiError("Cannot delete: batches or players are using this program.", 409)
    run("delete from programs where program_id=%s", (pid,))
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- batches
@app.post("/api/batches")
@guard("batches", "add")
def add_batch():
    d = body()
    name = text(d, "batch_name", "batch name", maxlen=100)
    timing = choice(d, "timing", "timing", ["Morning", "Evening"])
    start = real_date(d, "start_date", "start date")
    prog = integer(d, "program_id", "program id")
    coach = integer(d, "coach_id", "coach id")
    need("select 1 as x from programs where program_id=%s", (prog,), "Program id doesnt exist in table")
    need("select 1 as x from coaches where coach_id=%s", (coach,), "Coach id doesnt exist in table")
    bid, _ = run("insert into batches(batch_name,timing,start_date,program_id,coach_id) values(%s,%s,%s,%s,%s)",
                 (name, timing, start, prog, coach))
    commit()
    return jsonify(batch_id=bid), 201


@app.delete("/api/batches/<int:bid>")
@guard("batches", "delete")
def delete_batch(bid):
    need("select 1 as x from batches where batch_id=%s", (bid,), "Batch not found")
    if one("select 1 as x from players where batch_id=%s", (bid,)):
        raise ApiError("Cannot delete: players are in this batch.", 409)
    run("delete from attendance where batch_id=%s", (bid,))
    run("delete from batches where batch_id=%s", (bid,))
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- coaches
@app.post("/api/coaches")
@guard("coaches", "add")
def add_coach():
    d = body()
    name = text(d, "coach_name", "coach name", maxlen=100)
    mob, mail = mobile(d), email(d)
    spec = text(d, "specialization", "specialization", required=False, maxlen=100)
    joined = real_date(d, "joining_date", "joining date")
    if one("select 1 as x from coaches where mobile=%s", (mob,)):
        raise ApiError("This mobile number is already used by another coach.", 409)
    cid, _ = run("insert into coaches(coach_name,mobile,email,specialization,joining_date) values(%s,%s,%s,%s,%s)",
                 (name, mob, mail, spec, joined))
    commit()
    return jsonify(coach_id=cid), 201


@app.delete("/api/coaches/<int:cid>")
@guard("coaches", "delete")
def delete_coach(cid):
    need("select 1 as x from coaches where coach_id=%s", (cid,), "Coach not found")
    if one("select 1 as x from batches where coach_id=%s", (cid,)):
        raise ApiError("Cannot delete: this coach is assigned to a batch.", 409)
    run("delete from coaches where coach_id=%s", (cid,))
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- attendance
@app.post("/api/attendance")
@guard("attendance", "mark")
def mark_attendance():
    d = body()
    pid, bid = integer(d, "player_id", "player id"), integer(d, "batch_id", "batch id")
    day = real_date(d, "attendance_date", "date")
    status = choice(d, "status", "status", ["Present", "Absent"])
    need("select 1 as x from players where player_id=%s", (pid,), "Player id doesnt exist in table")
    need("select 1 as x from batches where batch_id=%s", (bid,), "batch id doesnt exist in table")
    if one("select 1 as x from attendance where player_id=%s and batch_id=%s and attendance_date=%s", (pid, bid, day)):
        raise ApiError("Attendance for this player, batch and date is already marked. Use Change to edit it.", 409)
    aid, _ = run("insert into attendance(player_id,batch_id,attendance_date,status) values(%s,%s,%s,%s)", (pid, bid, day, status))
    commit()
    return jsonify(attendance_id=aid), 201


@app.put("/api/attendance/<int:aid>")
@guard("attendance", "update")
def update_attendance(aid):
    need("select 1 as x from attendance where attendance_id=%s", (aid,), "Attendance record not found")
    run("update attendance set status=%s where attendance_id=%s", (choice(body(), "status", "status", ["Present", "Absent"]), aid))
    commit()
    return jsonify(ok=True)


@app.delete("/api/attendance/<int:aid>")
@guard("attendance", "delete")
def delete_attendance(aid):
    need("select 1 as x from attendance where attendance_id=%s", (aid,), "Attendance record not found")
    run("delete from attendance where attendance_id=%s", (aid,))
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- fees
@app.post("/api/fees")
@guard("fees", "add")
def add_fee_record():
    d = body()
    pid = integer(d, "player_id", "player id")
    need("select 1 as x from players where player_id=%s", (pid,), "Player id doesnt exist in table")
    if one("select 1 as x from fees where player_id=%s", (pid,)):
        raise ApiError("This player already has a fee record (it is created when the player is added).", 409)
    total, paid = money(d, "total_fee", "total fee"), money(d, "paid_amount", "paid amount")
    if paid > total:
        raise ApiError("Paid amount cannot be more than the total fee.")
    run("insert into fees(player_id,total_fee,paid_amount,pending_amount) values(%s,%s,%s,%s)",
        (pid, total, paid, round(total - paid, 2)))
    commit()
    return jsonify(ok=True), 201


@app.post("/api/fees/<int:pid>/pay")
@guard("fees", "pay")
def pay_fee(pid):
    fee = need("select total_fee, paid_amount, pending_amount from fees where player_id=%s", (pid,), "No fee record for this player.")
    amount = money(body(), "amount", "amount", 0.01)
    if amount > float(fee["pending_amount"]):
        raise ApiError("Amount is more than pending fee!")
    paid = round(float(fee["paid_amount"]) + amount, 2)
    pending = round(float(fee["total_fee"]) - paid, 2)
    run("update fees set paid_amount=%s, pending_amount=%s where player_id=%s", (paid, pending, pid))
    commit()
    return jsonify(pending_amount=pending)


# ---------------------------------------------------------------- users
@app.post("/api/users")
@guard("users", "add")
def add_staff():
    d = body()
    username = text(d, "username", "username", maxlen=50)
    password = str(d.get("password", ""))
    if one("select 1 as x from users where username=%s", (username,)):
        raise ApiError("Username already exists.", 409)
    if len(password) < 6:
        raise ApiError("Password is too short. Use at least 6 characters.")
    run("insert into users(username,password,role) values(%s,%s,'staff')", (username, hash_password(password)))
    commit()
    return jsonify(ok=True), 201


@app.delete("/api/users/<int:uid>")
@guard("users", "delete")
def delete_staff(uid):
    _, count = run("delete from users where user_id=%s and role='staff'", (uid,))
    if count == 0:
        raise ApiError("No staff account with that id (owner accounts cannot be deleted).", 404)
    commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- static page + start-up
@app.after_request
def no_cache_api(resp):
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


_init_lock = threading.Lock()
_ready = False


def ensure_schema():
    """Create the database (if allowed), the tables (schema.sql) and the first accounts."""
    try:
        c = connect(with_db=False)
        c.cursor().execute("CREATE DATABASE IF NOT EXISTS `%s`" % DB_NAME)
        c.commit()
        c.close()
    except mysql.connector.Error:
        pass            # hosted databases already exist and often do not allow CREATE DATABASE
    c = connect()
    cur = c.cursor()
    sql = "\n".join(l for l in open(SCHEMA_FILE, encoding="utf-8").read().splitlines() if not l.strip().startswith("--"))
    for stmt in [x.strip() for x in sql.split(";") if x.strip()]:
        if not re.match(r"(CREATE DATABASE|USE)\b", stmt, re.I):
            cur.execute(stmt)
    cur.execute("select count(*) from users")
    if cur.fetchone()[0] == 0:
        owner_pw = os.environ.get("FAMS_OWNER_PASSWORD", "")
        if owner_pw:
            if len(owner_pw) < 8:
                raise RuntimeError("FAMS_OWNER_PASSWORD must be at least 8 characters.")
            accounts = (("owner", owner_pw, "owner"),)
            print("First run: owner account created with the password from FAMS_OWNER_PASSWORD.")
        else:
            accounts = (("owner", "owner123", "owner"), ("staff", "staff123", "staff"))
            print("First run: default accounts created -> owner/owner123 and staff/staff123. Change them after logging in.")
        for name, pw, role in accounts:
            cur.execute("insert into users(username,password,role) values(%s,%s,%s)", (name, hash_password(pw), role))
    c.commit()
    c.close()


@app.before_request
def init_once():
    """When run by gunicorn there is no __main__ step, so set the database up on the first request."""
    global _ready
    if _ready or request.path == "/healthz":
        return
    with _init_lock:
        if not _ready:
            ensure_schema()
            _ready = True


@app.get("/healthz")
def healthz():
    return "ok"


if __name__ == "__main__":
    try:
        ensure_schema()
        _ready = True
    except mysql.connector.Error as err:
        raise SystemExit("Cannot reach MySQL: %s\nCheck the FAMS_DB_* settings." % getattr(err, "msg", err))
    port = int(os.environ.get("FAMS_PORT", "5000"))
    host = os.environ.get("FAMS_HOST", "127.0.0.1")
    print("FAMS running at http://%s:%d" % (host, port))
    app.run(host=host, port=port)
