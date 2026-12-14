from flask import Blueprint, request, jsonify, session, redirect
from werkzeug.security import check_password_hash
from db import get_connection
from functools import wraps

auth = Blueprint("auth", __name__)

def _wants_json():
    if request.path.startswith("/api/") or request.path.startswith("/users"):
        return True
    if request.is_json:
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return best == "application/json" and (
        request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]
    )

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            if _wants_json():
                return jsonify({"success": False, "message": "يجب تسجيل الدخول أولاً"}), 401
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated

def require_role(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                return jsonify({"success": False, "message": "يجب تسجيل الدخول أولاً"}), 401
            if session.get("role_name") not in roles:
                return jsonify({"success": False, "message": "ليس لديك صلاحية لهذا الإجراء"}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

# تسجيل الدخول
@auth.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"success": False, "message": "البريد وكلمة المرور مطلوبين"}), 400

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT user_id, full_name, email, password_hash, role_name, is_active, organization_id FROM `User` WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()

        if not user:
            return jsonify({"success": False, "message": "البريد غير مسجل"}), 401

        if user.get("is_active") is False or user.get("is_active") == 0:
            return jsonify({"success": False, "message": "الحساب موقوف"}), 403

        if not check_password_hash(user["password_hash"], password):
            return jsonify({"success": False, "message": "كلمة المرور غير صحيحة"}), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role_name"] = user["role_name"]
        if user.get("organization_id") is not None:
            session["organization_id"] = user["organization_id"]

        return jsonify({
            "success": True,
            "message": "تم تسجيل الدخول بنجاح",
            "user": {
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role_name": user["role_name"]
            }
        }), 200

    except Exception as e:
        print("Login error:", e)
        return jsonify({"success": False, "message": "حدث خطأ أثناء الاتصال بقاعدة البيانات"}), 500
    finally:
        if conn:
            conn.close()

# التحقق من المستخدم الحالي
@auth.route("/me", methods=["GET"])
def current_user():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "يجب تسجيل الدخول أولاً"}), 401
    return jsonify({
        "success": True,
        "user": {
            "user_id": session["user_id"],
            "full_name": session["full_name"],
            "email": session["email"],
            "role_name": session["role_name"]
        }
    }), 200

# تسجيل الخروج
@auth.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "تم تسجيل الخروج بنجاح"}), 200