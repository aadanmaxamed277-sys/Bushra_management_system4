"""Versioned JSON API for Bushra Management System.

All endpoints use the same SQLite database as the Flask website. Android can
later use the same endpoints after the database is migrated to PostgreSQL.
"""
import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import Blueprint, current_app, jsonify, request, g
from werkzeug.security import check_password_hash

RESOURCE_PERMISSION = {
    "students": "students", "teachers": "teachers", "parents": "parents",
    "subjects": "subjects", "classes": "classes", "attendance": "attendance",
    "exams": "exams", "teacher_fees": "teacher_fees", "fees": "fees",
    "expenses": "expenses", "seating": "seating", "timetable": "timetable",
    "exam_catalog": "exam_setup", "fee_rates": "finance_admin",
    "fee_discounts": "finance_admin", "promotion_history": "promotion",
    "settings": "settings", "users": "users", "permissions": "permissions",
}
READ_ONLY = {"promotion_history"}


def register_api(app, db_path, fields, permission_names):
    bp = Blueprint("bushra_api", __name__, url_prefix="/api/v1")
    allowed_resources = set(RESOURCE_PERMISSION)
    field_map = {name: [f[0] for f in config[1]] for name, config in fields.items()}
    field_map.update({
        "exam_catalog": ["exam_name", "exam_type", "term", "class_name", "exam_date", "academic_year", "status"],
        "fee_rates": ["level", "class_name", "registration_fee", "tuition_fee", "fee_period"],
        "fee_discounts": ["student_id", "student_name", "discount_type", "discount_value", "reason", "active"],
        "promotion_history": ["student_id", "student_name", "old_class", "new_class", "exam_name", "average", "result", "old_year", "new_year", "promoted_at", "admin_user"],
        "settings": ["school", "phone", "email", "address", "year", "currency"],
        "users": ["username", "name", "role", "linked_type", "linked_id", "status"],
        "permissions": ["user_id", "permission", "status"],
    })

    def connect():
        c = sqlite3.connect(db_path)
        c.row_factory = sqlite3.Row
        return c

    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS api_tokens(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        )""")

    def error(message, status):
        return jsonify({"ok": False, "error": message}), status

    @bp.before_request
    def authenticate():
        if request.method == "OPTIONS":
            return "", 204
        if request.endpoint == "bushra_api.login" or request.endpoint == "bushra_api.health":
            return None
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return error("Bearer token ayaa loo baahan yahay.", 401)
        token = header[7:].strip()
        if not token:
            return error("Token-ku ma saxna.", 401)
        digest = hashlib.sha256(token.encode()).hexdigest()
        now = datetime.now(timezone.utc).isoformat()
        with connect() as c:
            row = c.execute("""SELECT u.id,u.username,u.name,u.role,u.status,t.expires_at
                FROM api_tokens t JOIN users u ON u.id=t.user_id
                WHERE t.token_hash=?""", (digest,)).fetchone()
        if not row or row["expires_at"] <= now or (row["status"] or "ACTIVE").upper() != "ACTIVE":
            return error("Token-ku wuu dhacay ama user-ku ma shaqaynayo. Mar kale gal.", 401)
        g.api_user = dict(row)

    @bp.get("/health")
    def health():
        return jsonify({"ok": True, "service": "Bushra Management System API", "version": "1.0"})

    @bp.post("/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        if not username or not password:
            return error("Geli username iyo password.", 400)
        with connect() as c:
            user = c.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            if not user or not check_password_hash(user["password"], password):
                return error("Username ama password waa khalad.", 401)
            if (user["status"] or "ACTIVE").upper() != "ACTIVE":
                return error("Akoonkan waa la joojiyey.", 403)
            token = secrets.token_urlsafe(40)
            expires = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
            c.execute("INSERT INTO api_tokens(user_id,token_hash,expires_at,created_at) VALUES(?,?,?,?)",
                      (user["id"], hashlib.sha256(token.encode()).hexdigest(), expires, datetime.now(timezone.utc).isoformat()))
        return jsonify({"ok": True, "token": token, "token_type": "Bearer", "expires_at": expires,
                        "user": {"id": user["id"], "username": user["username"], "name": user["name"], "role": user["role"]}})

    @bp.post("/auth/logout")
    def logout():
        header = request.headers.get("Authorization", "")
        token = header[7:].strip()
        digest = hashlib.sha256(token.encode()).hexdigest()
        with connect() as c:
            c.execute("DELETE FROM api_tokens WHERE token_hash=?", (digest,))
        return jsonify({"ok": True, "message": "Waad ka baxday."})

    @bp.get("/auth/me")
    def me():
        u = g.api_user
        return jsonify({"ok": True, "user": {k: u[k] for k in ("id", "username", "name", "role")}})

    def permitted(resource):
        u = g.api_user
        if u["role"] == "Admin":
            return True
        key = RESOURCE_PERMISSION[resource]
        with connect() as c:
            row = c.execute("SELECT status FROM permissions WHERE user_id=? AND permission=?", (u["id"], key)).fetchone()
        return bool(row and row["status"] in ("ACTIVE", "ON"))

    @bp.get("/resources")
    def resources():
        return jsonify({"ok": True, "resources": sorted(allowed_resources)})

    @bp.route("/<resource>", methods=["GET", "POST"])
    def collection(resource):
        if resource not in allowed_resources:
            return error("Qaybtan lama aqoonsana.", 404)
        if not permitted(resource):
            return error("Ogolaansho uma lihid qaybtan.", 403)
        if request.method == "GET":
            limit = min(max(request.args.get("limit", 100, type=int), 1), 500)
            offset = max(request.args.get("offset", 0, type=int), 0)
            with connect() as c:
                rows = c.execute(f'SELECT * FROM "{resource}" ORDER BY id DESC LIMIT ? OFFSET ?', (limit, offset)).fetchall()
            return jsonify({"ok": True, "items": [dict(r) for r in rows], "limit": limit, "offset": offset})
        if resource in READ_ONLY or resource in ("settings", "users", "permissions"):
            return error("POST looma oggola qaybtan API-ga.", 405)
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return error("Body-ga waa inuu noqdaa JSON object.", 400)
        clean = {k: v for k, v in data.items() if k in field_map[resource]}
        if not clean:
            return error("Ma jiraan fields sax ah oo la kaydin karo.", 400)
        cols = list(clean)
        sql = f'INSERT INTO "{resource}" (' + ",".join('"'+x+'"' for x in cols)
        vals = [clean[x] for x in cols]
        if "created" in [r[1] for r in connect().execute(f'PRAGMA table_info("{resource}")')]:
            sql += ',"created"'; vals.append(datetime.now().isoformat(timespec="seconds"))
        sql += ") VALUES (" + ",".join("?" for _ in vals) + ")"
        with connect() as c:
            cur = c.execute(sql, vals); new_id = cur.lastrowid
            row = c.execute(f'SELECT * FROM "{resource}" WHERE id=?', (new_id,)).fetchone()
        return jsonify({"ok": True, "item": dict(row)}), 201

    @bp.route("/<resource>/<int:item_id>", methods=["GET", "PUT", "PATCH", "DELETE"])
    def item(resource, item_id):
        if resource not in allowed_resources:
            return error("Qaybtan lama aqoonsana.", 404)
        if not permitted(resource):
            return error("Ogolaansho uma lihid qaybtan.", 403)
        with connect() as c:
            row = c.execute(f'SELECT * FROM "{resource}" WHERE id=?', (item_id,)).fetchone()
            if not row:
                return error("Xogtan lama helin.", 404)
            if request.method == "GET":
                return jsonify({"ok": True, "item": dict(row)})
            if resource in READ_ONLY or resource in ("settings", "users", "permissions"):
                return error("Wax ka beddelka qaybtan weli API-ga looma oggola.", 405)
            if request.method == "DELETE":
                c.execute(f'DELETE FROM "{resource}" WHERE id=?', (item_id,))
                return jsonify({"ok": True, "message": "Waa la tirtiray."})
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                return error("Body-ga waa inuu noqdaa JSON object.", 400)
            clean = {k: v for k, v in data.items() if k in field_map[resource]}
            if not clean:
                return error("Ma jiraan fields sax ah oo la cusboonaysiin karo.", 400)
            assignments = ",".join('"'+k+'"=?' for k in clean)
            c.execute(f'UPDATE "{resource}" SET {assignments} WHERE id=?', list(clean.values())+[item_id])
            updated = c.execute(f'SELECT * FROM "{resource}" WHERE id=?', (item_id,)).fetchone()
        return jsonify({"ok": True, "item": dict(updated)})

    app.register_blueprint(bp)
