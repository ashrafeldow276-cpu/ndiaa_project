from flask import Flask, render_template, redirect, url_for, flash, jsonify, request, session
import json
import os
import sys
import threading
import time
import traceback
from dotenv import load_dotenv
load_dotenv()

from auth import auth, login_required
from user import user as user_bp
from intake import intake_bp, import_from_facebook
from analysis_service import analyze_saved_posts
from dataset.report_priority import calculate_saved_report_priority
from db import get_connection
from facebook_api import FacebookAuthError, get_fb_sync_status, set_fb_sync_status
from location_service import CITY_COORDS, parse_coords, set_case_location

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or "CHANGE-ME-BEFORE-DEPLOYMENT"
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0") == "1",
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,
)

app.register_blueprint(auth)
app.register_blueprint(user_bp)
app.register_blueprint(intake_bp)

# ============ I8: إدارة البلاغات ومتابعة الاستجابة ============
ALLOWED_TRANSITIONS = {
    'new': ['in_progress', 'closed'],
    'in_progress': ['responded', 'closed'],
    'responded': ['closed'],
    'closed': []
}

ORG_TYPE_IDS = {
    2: {1},      # المنظمات الطبية -> الإسعاف والحالات الطبية
    3: set(),    # الدفاع المدني -> ما يوجَّه إليها (مثل الحريق)
    4: {2, 5},   # البحث والإنقاذ -> الإجلاء والبحث عن المفقودين
    5: {6},      # الشرطة -> الحالات الأمنية
    6: {7},      # مكافحة الألغام -> الأجسام الغريبة ومخلفات الحرب
    7: {3, 4},   # الجهات الحكومية -> الغذاء والمياه والمأوى
}

def is_admin_user(user):
    if not user:
        return False
    role = (user.get('role_name') or '').strip()
    return ('مدير' in role) or ('admin' in role.lower())

def _attach_assignments_and_filter(cur, rows, user):
    assign_map = {}
    try:
        cur.execute("""
            SELECT ro.report_id, ro.organization_id, o.name AS org_name
            FROM ReportOrganization ro
            JOIN Organization o ON o.organization_id = ro.organization_id
            WHERE ro.assignment_status = 'active'
            ORDER BY ro.report_org_id DESC
        """)
        for a in cur.fetchall():
            rid = a['report_id']
            entry = assign_map.setdefault(rid, {'ids': [], 'names': []})
            if a['organization_id'] not in entry['ids']:
                entry['ids'].append(a['organization_id'])
                entry['names'].append(a['org_name'])
    except Exception as e:
        print("assign fetch failed:", e)

    for r in rows:
        info = assign_map.get(r['report_id'], {'ids': [], 'names': []})
        r['assigned_org_ids'] = info['ids']
        r['assigned_org_names'] = info['names']

    if is_admin_user(user):
        return rows

    user_org_id = user.get('organization_id') if user else None
    if not user_org_id:
        return []

    allowed_types = ORG_TYPE_IDS.get(user_org_id, set())
    filtered = []
    for r in rows:
        if user_org_id in r['assigned_org_ids']:
            filtered.append(r)
        elif not r['assigned_org_ids'] and r.get('type_id') in allowed_types:
            filtered.append(r)
    return filtered

def get_current_user():
    uid = session.get('user_id')
    if not uid and isinstance(session.get('user'), dict):
        uid = session.get('user').get('user_id')
    if not uid:
        return None
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM User WHERE user_id=%s", (uid,))
        return cur.fetchone()
    except Exception as e:
        print("get_current_user failed:", e)
        return None
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

def is_coordinator(user):
    if not user:
        return False
    role = (user.get('role_name') or '').strip()
    return any(k in role for k in ['منسق', 'مدير', 'coordinator', 'admin'])

def log_followup(cur, report_id, user_id, action_type, description, resulting_status=None, notes=None):
    cur.execute(
        "INSERT INTO CaseFollowUp (report_id, user_id, action_type, description, resulting_status, notes) VALUES (%s,%s,%s,%s,%s,%s)",
        (report_id, user_id, action_type, description, resulting_status, notes)
    )

def create_notification(cur, report_id, title, content, notification_type, recipient_user_ids):
    cur.execute(
        "INSERT INTO Notification (report_id, title, content, notification_type, delivery_status) VALUES (%s,%s,%s,%s,'sent')",
        (report_id, title, content, notification_type)
    )
    nid = cur.lastrowid
    for uid in dict.fromkeys(recipient_user_ids or []):
        cur.execute(
            "INSERT INTO NotificationRecipient (notification_id, user_id, receipt_status) VALUES (%s,%s,'sent')",
            (nid, uid)
        )
    return nid

def get_org_users(cur, organization_id):
    if not organization_id:
        return []
    cur.execute("SELECT user_id FROM User WHERE organization_id=%s", (organization_id,))
    return [r['user_id'] for r in cur.fetchall()]

def get_coordinator_users(cur):
    cur.execute("""
        SELECT user_id FROM User
        WHERE is_active = 1
          AND (role_name LIKE '%مدير%'
           OR role_name LIKE '%منسق%'
           OR LOWER(role_name) LIKE '%coordinator%'
           OR LOWER(role_name) LIKE '%admin%')
    """)
    return [r['user_id'] for r in cur.fetchall()]

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/login', methods=['GET'])
def login_page():
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/reports')
@login_required
def reports_page():
    return render_template('dashboard.html')

@app.route('/presentation')
@login_required
def presentation_page():
    # واجهة عرض مبسطة للمناقشة (شاشة كاملة: إحصائيات + خريطة + آخر البلاغات)
    return render_template('presentation.html')

@app.route('/user-page')
@login_required
def users_page():
    return render_template('user.html')

@app.route('/analyze', methods=['POST'])
@login_required
def analyze():
    try:
        analyze_saved_posts()
        flash('تم تشغيل تحليل المنشورات. راجع نتائج التحليل في قاعدة البيانات.', 'success')
    except Exception as e:
        flash(f'حدث خطأ أثناء التحليل: {e}', 'danger')
    return redirect(url_for('dashboard'))

@app.route('/priority/<int:report_id>', methods=['POST'])
@login_required
def calculate_priority_route(report_id):
    try:
        result = calculate_saved_report_priority(report_id)
        if result.get("success"):
            flash(f'تم حساب الأولوية: {result.get("priority_level")} ({result.get("priority_score")})', 'success')
        else:
            flash(f'فشل حساب الأولوية: {result.get("message")}', 'danger')
    except Exception as e:
        flash(f'حدث خطأ أثناء حساب الأولوية: {e}', 'danger')
    return redirect(url_for('dashboard'))

@app.route('/api/priority/<int:report_id>', methods=['POST'])
@login_required
def calculate_priority_api(report_id):
    result = calculate_saved_report_priority(report_id)
    return jsonify(result)

@app.route('/api/dashboard-stats')
@login_required
def dashboard_stats():
    conn = None
    cur = None
    try:
        user = get_current_user()
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT r.report_id, r.status, r.priority, ec.type_id,
                   COALESCE(ct.type_name, 'غير محدد') as type_name,
                   sa.severity_level
            FROM Report r
            LEFT JOIN EmergencyCase ec ON r.case_id = ec.case_id
            LEFT JOIN CaseType ct ON ec.type_id = ct.type_id
            LEFT JOIN SeverityAssessment sa ON sa.assessment_id = (
                SELECT sa2.assessment_id FROM SeverityAssessment sa2
                WHERE sa2.case_id = r.case_id
                ORDER BY sa2.assessed_at DESC, sa2.assessment_id DESC
                LIMIT 1
            )
            ORDER BY r.report_id DESC
        """)
        rows = _attach_assignments_and_filter(cur, cur.fetchall(), user)

        total = len(rows)
        by_type = {}
        by_severity = {}
        by_status = {}
        for r in rows:
            t = r.get('type_name') or 'غير محدد'
            by_type[t] = by_type.get(t, 0) + 1
            sev = str(r.get('severity_level') or r.get('priority') or '')
            if sev:
                by_severity[sev] = by_severity.get(sev, 0) + 1
            st = str(r.get('status') or '')
            if st:
                by_status[st] = by_status.get(st, 0) + 1

        def count_keys(*keys):
            s = 0
            for k in keys:
                for kk, v in by_severity.items():
                    if k in kk.lower():
                        s += v
            return s
        urgent = count_keys('عاجلة', 'عالية', 'high', 'urgent', 'critical', 'حرج')
        medium = count_keys('متوسطة', 'medium', 'moderate')
        low = count_keys('منخفضة', 'low')
        if total > (urgent + medium + low):
            low = total - urgent - medium
        return jsonify({
            "success": True, "total": total,
            "urgent": urgent, "medium": medium, "low": low,
            "by_type": by_type, "by_status": by_status, "by_severity": by_severity
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/reports')
@login_required
def api_reports():
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT r.report_id, r.case_id, r.status, r.priority, r.created_at, r.notes,
                   ec.title, ec.description, ec.type_id,
                   ct.type_name,
                   sa.severity_level, sa.confidence_score, sa.location_id
            FROM Report r
            LEFT JOIN EmergencyCase ec ON r.case_id = ec.case_id
            LEFT JOIN CaseType ct ON ec.type_id = ct.type_id
            LEFT JOIN SeverityAssessment sa ON sa.assessment_id = (
                SELECT sa2.assessment_id FROM SeverityAssessment sa2
                WHERE sa2.case_id = r.case_id
                ORDER BY sa2.assessed_at DESC, sa2.assessment_id DESC
                LIMIT 1
            )
            ORDER BY r.report_id DESC LIMIT 100
        """)
        rows = cur.fetchall()
        loc_map = {}
        try:
            cur.execute("SELECT * FROM Location")
            for loc in cur.fetchall():
                city = loc.get('مدينة') or loc.get('city')
                lat = loc.get('خط العرض') or loc.get('latitude')
                lng = loc.get('خط الطول') or loc.get('longitude')
                loc_map[loc['location_id']] = (city, lat, lng)
        except Exception as e:
            print("location fetch failed:", e)
        city_map = CITY_COORDS
        for r in rows:
            original = ''
            if r.get('description'):
                try:
                    d = json.loads(r['description'])
                    original = d.get('النص_الأصلي') or d.get('original_text') or d.get('النص_المعالج') or d.get('processed_text') or ''
                    if d.get('location'):
                        r['city'] = d.get('location')
                    if not r.get('location_id') and d.get('location_id'):
                        r['location_id'] = d.get('location_id')
                except Exception:
                    original = r['description'][:80]
            if original and len(original.strip()) > 3:
                r['title'] = original[:80]
            else:
                r['title'] = f"{r.get('type_name','بلاغ')} - {r.get('city') or 'بدون موقع'}"
            if not r.get('title'):
                r['title'] = r.get('type_name') or 'بلاغ'
            lid = r.get('location_id')
            if lid in loc_map:
                city, lat, lng = loc_map[lid]
                r['city'] = city
                r['latitude'] = float(lat) if lat is not None else None
                r['longitude'] = float(lng) if lng is not None else None
            if r.get('latitude') is None and r.get('city') in city_map:
                r['latitude'], r['longitude'] = city_map[r['city']]
        user = get_current_user()
        rows = _attach_assignments_and_filter(cur, rows, user)
        return jsonify({"success": True, "reports": rows})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/reports/<int:report_id>/assign', methods=['POST'])
@login_required
def assign_report(report_id):
    user = get_current_user()
    if not user or not is_coordinator(user):
        return jsonify({'error': 'غير مصرح - التوجيه للمنسق فقط'}), 403
    data = request.get_json(silent=True) or {}
    org_id = data.get('organization_id')
    note = data.get('notes', '')
    if not org_id:
        return jsonify({'error': 'organization_id مطلوب'}), 400
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM Report WHERE report_id=%s", (report_id,))
        rep = cur.fetchone()
        if not rep:
            return jsonify({'error': 'البلاغ غير موجود'}), 404
        if rep['status'] == 'closed':
            return jsonify({'error': 'لا يمكن توجيه بلاغ مغلق'}), 400
        cur.execute("SELECT organization_id FROM Organization WHERE organization_id=%s", (org_id,))
        if not cur.fetchone():
            return jsonify({'error': 'الجهة غير موجودة'}), 404
        cur.execute("INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (%s,%s,'active',%s)",
                    (report_id, org_id, note))
        if rep['status'] == 'new':
            cur.execute("UPDATE Report SET status='in_progress' WHERE report_id=%s", (report_id,))
        log_followup(cur, report_id, user['user_id'], 'assign',
                     f"تم توجيه البلاغ للجهة رقم {org_id}", 'in_progress', note)
        recipients = get_org_users(cur, org_id)
        create_notification(cur, report_id, 'بلاغ جديد مسند إليكم',
                            f"تم إسناد البلاغ رقم {report_id} إلى جهتكم. {note}",
                            'assigned', recipients)
        cur.execute("""
            UPDATE NotificationRecipient
            SET receipt_status = 'read', read_at = COALESCE(read_at, NOW())
            WHERE user_id = %s
              AND notification_id IN (
                  SELECT notification_id FROM Notification
                  WHERE report_id = %s AND notification_type = 'new_report'
              )
        """, (user['user_id'], report_id))
        conn.commit()
        return jsonify({'ok': True, 'message': 'تم التوجيه والتنبيه'})
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({'error': f'خطأ أثناء التوجيه: {e}'}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/reports/<int:report_id>/status', methods=['POST'])
@login_required
def update_report_status(report_id):
    user = get_current_user()
    if not user:
        return jsonify({'error': 'سجل دخول أولا'}), 401
    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    note = (data.get('notes') or '').strip()
    if new_status not in ['new','in_progress','responded','closed']:
        return jsonify({'error': 'حالة غير صالحة'}), 400
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM Report WHERE report_id=%s", (report_id,))
        rep = cur.fetchone()
        if not rep:
            return jsonify({'error': 'البلاغ غير موجود'}), 404
        cur.execute("SELECT * FROM ReportOrganization WHERE report_id=%s AND organization_id=%s AND assignment_status='active'",
                    (report_id, user.get('organization_id')))
        is_assigned = cur.fetchone() is not None
        if not is_coordinator(user) and not is_assigned:
            return jsonify({'error': 'البلاغ غير مسند لجهتك'}), 403
        if new_status == 'closed' and not is_coordinator(user):
            return jsonify({'error': 'الإغلاق عبر المنسق المخول فقط'}), 403
        old = rep['status'] or 'new'
        if new_status not in ALLOWED_TRANSITIONS.get(old, []):
            return jsonify({'error': f'انتقال غير مسموح: {old} -> {new_status}'}), 400
        cur.execute("UPDATE Report SET status=%s, notes=COALESCE(NULLIF(%s, ''), notes) WHERE report_id=%s", (new_status, note, report_id))
        log_followup(cur, report_id, user['user_id'], 'status_change',
                     f"تغيير الحالة من {old} إلى {new_status}", new_status, note)
        if is_coordinator(user):
            cur.execute("SELECT DISTINCT organization_id FROM ReportOrganization WHERE report_id=%s", (report_id,))
            for r in cur.fetchall():
                create_notification(cur, report_id, 'تحديث على بلاغكم',
                                    f"تم تحديث البلاغ {report_id} إلى {new_status} بواسطة المنسق",
                                    'updated', get_org_users(cur, r['organization_id']))
        else:
            create_notification(cur, report_id, 'تحديث حالة بلاغ',
                                f"الجهة {user.get('organization_id')} حدثت البلاغ {report_id} إلى {new_status}",
                                'updated', get_coordinator_users(cur))
        conn.commit()
        return jsonify({'ok': True, 'old': old, 'new': new_status})
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({'error': f'خطأ أثناء تحديث الحالة: {e}'}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/reports/<int:report_id>/location', methods=['POST'])
@login_required
def set_report_location(report_id):
    """تحديد موقع الاستغاثة بالضغط على الخريطة."""
    user = get_current_user()
    if not user:
        return jsonify({'error': 'سجل دخول أولا'}), 401
    data = request.get_json(silent=True) or {}
    coords = parse_coords(data.get('latitude'), data.get('longitude'))
    if not coords:
        return jsonify({'error': 'إحداثيات غير صالحة'}), 400
    lat, lng = coords
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM Report WHERE report_id=%s", (report_id,))
        rep = cur.fetchone()
        if not rep:
            return jsonify({'error': 'البلاغ غير موجود'}), 404
        cur.execute("SELECT 1 FROM ReportOrganization WHERE report_id=%s AND organization_id=%s AND assignment_status='active'",
                    (report_id, user.get('organization_id')))
        is_assigned = cur.fetchone() is not None
        if not is_coordinator(user) and not is_assigned:
            return jsonify({'error': 'البلاغ غير مسند لجهتك'}), 403
        location_id, label = set_case_location(cur, rep['case_id'], lat, lng, data.get('label'))
        log_followup(cur, report_id, user['user_id'], 'set_location',
                     f"تحديد موقع الاستغاثة على الخريطة: {label} ({lat}, {lng})", None, None)
        conn.commit()
        return jsonify({'ok': True, 'location_id': location_id, 'city': label, 'latitude': lat, 'longitude': lng})
    except Exception as e:
        if conn:
            conn.rollback()
        traceback.print_exc()
        return jsonify({'error': f'خطأ أثناء حفظ الموقع: {e}'}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/reports/<int:report_id>/followups', methods=['GET'])
@login_required
def get_followups(report_id):
    user = get_current_user()
    if not user:
        return jsonify({'error': 'سجل دخول أولا'}), 401
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT f.*, u.full_name, u.role_name FROM CaseFollowUp f
                       JOIN User u ON u.user_id=f.user_id
                       WHERE f.report_id=%s ORDER BY f.action_date DESC""", (report_id,))
        rows = cur.fetchall()
        return jsonify(rows)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
    user = get_current_user()
    if not user:
        return jsonify({'error': 'سجل دخول أولا'}), 401
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT n.*, r.receipt_status, r.read_at FROM Notification n
                       JOIN NotificationRecipient r ON r.notification_id=n.notification_id
                       WHERE r.user_id=%s ORDER BY n.sent_at DESC LIMIT 50""", (user['user_id'],))
        rows = cur.fetchall()
        return jsonify(rows)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/notifications/<int:nid>/read', methods=['POST'])
@login_required
def read_notification(nid):
    user = get_current_user()
    if not user:
        return jsonify({'error': 'سجل دخول أولا'}), 401
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE NotificationRecipient SET receipt_status='read', read_at=NOW() WHERE notification_id=%s AND user_id=%s",
                    (nid, user['user_id']))
        conn.commit()
        return jsonify({'ok': True})
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/organizations', methods=['GET'])
@login_required
def list_organizations():
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM Organization")
        rows = cur.fetchall()
        return jsonify(rows)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.route('/api/facebook-status', methods=['GET'])
@login_required
def api_facebook_status():
    user = get_current_user()
    if not is_admin_user(user):
        return jsonify({"ok": True, "error": None, "code": None})
    return jsonify(get_fb_sync_status())

def _facebook_background_poller():
    interval = int(os.getenv("FB_POLL_INTERVAL", "60"))
    time.sleep(5)
    while True:
        try:
            if os.getenv("FB_ACCESS_TOKEN"):
                res = import_from_facebook(limit=20)
                if res.get("saved", 0) > 0:
                    print(f"[AUTO-POLL] تم استيراد وتوجيه {res['saved']} بلاغ جديد من فيسبوك (منشورات/تعليقات/رسائل).", flush=True)
            else:
                set_fb_sync_status(False, "رمز الوصول لفيسبوك (FB_ACCESS_TOKEN) غير مضبوط في .env.", "MISSING_TOKEN")
        except FacebookAuthError as e:
            set_fb_sync_status(False, str(e), "TOKEN_EXPIRED")
            print(f"[AUTO-POLL] تحذير توكن فيسبوك: {e}", flush=True)
        except Exception as e:
            set_fb_sync_status(False, f"تعذر تحديث بيانات فيسبوك ({type(e).__name__}).", "SYNC_ERROR")
            print(f"[AUTO-POLL] تعذر التحديث الدوري: {type(e).__name__}", flush=True)
        time.sleep(interval)

if (os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug) and not os.environ.get("PYTEST_CURRENT_TEST") and "unittest" not in sys.modules:
    threading.Thread(target=_facebook_background_poller, daemon=True).start()

def _print_local_links(host, port):
    import socket
    print("\n" + "=" * 55)
    print(" نظام نداء يعمل الآن (بدون إنترنت)")
    print(f"   على هذا الجهاز:  http://127.0.0.1:{port}")
    print(f"   واجهة العرض:     http://127.0.0.1:{port}/presentation")
    if host == '0.0.0.0':
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
            s.close()
            print(f"   من جوال/لابتوب على نفس الشبكة: http://{ip}:{port}")
        except Exception:
            pass
    print("=" * 55 + "\n", flush=True)

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    # HOST=127.0.0.1 (افتراضي): الجهاز نفسه فقط
    # HOST=0.0.0.0: يسمح للأجهزة على نفس شبكة الواي فاي/الهوتسبوت بفتح الموقع
    host = os.getenv('HOST', '127.0.0.1')
    _print_local_links(host, port)
    app.run(host=host, debug=False, port=port, use_reloader=False)