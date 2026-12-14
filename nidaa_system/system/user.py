from flask import Blueprint, request, jsonify
from db import get_connection
from auth import login_required, require_role
from werkzeug.security import generate_password_hash

user = Blueprint('user', __name__)

ROLE_ORG_MAP = {
    "مدير النظام": 1,
    "المنظمات الطبية": 2,
    "فرق الحماية المدنية والدفاع المدني": 3,
    "فرق البحث والإنقاذ": 4,
    "الشرطة": 5,
    "جهات مكافحة الألغام ومخلفات الحرب": 6,
    "الجهات الحكومية وصناع القرار": 7,
}

def _resolve_org_id(cursor, role_name):
    if role_name in ROLE_ORG_MAP:
        return ROLE_ORG_MAP[role_name]
    try:
        cursor.execute("SELECT organization_id FROM Organization WHERE name = %s LIMIT 1", (role_name,))
        row = cursor.fetchone()
        if row:
            return row[0] if isinstance(row, (list, tuple)) else row.get("organization_id")
    except Exception:
        pass
    return None

# 1. عرض المستخدمين - هسي مقفول لمدير النظام بس
@user.route('/users')
@login_required
@require_role("مدير النظام")
def show_users():
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT user_id, full_name, email, phone, role_name, is_active FROM `User`")
        data = cur.fetchall()
        return jsonify({"users": data})
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# 2. إضافة مستخدم
@user.route("/users", methods=["POST"])
@login_required
@require_role("مدير النظام")
def add_user():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip() or None
    role_name = (data.get("role_name") or data.get("role") or "المنظمات الطبية").strip() or "المنظمات الطبية"

    if not full_name or not email or not password:
        return jsonify({"success": False, "message": "الاسم والبريد وكلمة المرور مطلوبين"}), 400
    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"success": False, "message": "صيغة البريد الإلكتروني غير صحيحة"}), 400

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        org_id = _resolve_org_id(cursor, role_name)
        cursor.execute(
            "INSERT INTO `User` (organization_id, full_name, email, phone, password_hash, role_name, is_active) VALUES (%s, %s, %s, %s, %s, %s, 1)",
            (org_id, full_name, email, phone, generate_password_hash(password), role_name)
        )
        conn.commit()
        return jsonify({"success": True, "message": "تم إضافة المستخدم بنجاح"}), 201
    except Exception as e:
        if conn:
            conn.rollback()
        print("Add user error:", e)
        return jsonify({"success": False, "message": "البريد مسجل من قبل أو حدث خطأ"}), 400
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# 3. تعديل مستخدم
@user.route("/users/<int:user_id>", methods=["PUT"])
@login_required
@require_role("مدير النظام")
def update_user(user_id):
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    role_name = (data.get("role_name") or data.get("role") or "").strip()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if not full_name and not email and not role_name and not password and not phone:
        return jsonify({"success": False, "message": "ما في حاجة تتعدل"}), 400
    if email and ("@" not in email or "." not in email.split("@")[-1]):
        return jsonify({"success": False, "message": "صيغة البريد الإلكتروني غير صحيحة"}), 400

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        if password:
            cursor.execute(
                "UPDATE `User` SET full_name=COALESCE(NULLIF(%s,''), full_name), email=COALESCE(NULLIF(%s,''), email), phone=COALESCE(NULLIF(%s,''), phone), role_name=COALESCE(NULLIF(%s,''), role_name), password_hash=%s WHERE user_id=%s",
                (full_name, email, phone, role_name, generate_password_hash(password), user_id)
            )
        else:
            cursor.execute(
                "UPDATE `User` SET full_name=COALESCE(NULLIF(%s,''), full_name), email=COALESCE(NULLIF(%s,''), email), phone=COALESCE(NULLIF(%s,''), phone), role_name=COALESCE(NULLIF(%s,''), role_name) WHERE user_id=%s",
                (full_name, email, phone, role_name, user_id)
            )

        affected = cursor.rowcount
        conn.commit()

        if affected == 0:
            return jsonify({"success": False, "message": "المستخدم ما موجود"}), 404

        return jsonify({"success": True, "message": "تم تعديل المستخدم بنجاح"})
    except Exception as e:
        if conn:
            conn.rollback()
        print("Update user error:", e)
        return jsonify({"success": False, "message": "حدث خطأ أثناء التعديل"}), 400
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

# 4. حذف مستخدم
@user.route("/users/<int:user_id>", methods=["DELETE"])
@login_required
@require_role("مدير النظام")
def delete_user(user_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM `User` WHERE user_id=%s", (user_id,))
        affected = cursor.rowcount
        conn.commit()

        if affected == 0:
            return jsonify({"success": False, "message": "المستخدم ما موجود"}), 404

        return jsonify({"success": True, "message": "تم حذف المستخدم بنجاح"})
    except Exception as e:
        if conn:
            conn.rollback()
        print("Delete user error:", e)
        return jsonify({"success": False, "message": "تعذر حذف المستخدم لارتباطه بسجلات في النظام"}), 400
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()