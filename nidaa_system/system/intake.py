import csv
import io
import re
from datetime import datetime

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)

from db import get_connection
from auth import login_required
from facebook_api import fetch_facebook_posts, get_facebook_config, FacebookAuthError
from arabic_processor import normalize_text, safe_log
from analysis_service import process_post
from location_service import parse_coords, set_case_location

intake_bp = Blueprint("intake", __name__)

KEYWORD_ROUTING_RULES = [
    {
        "keywords": [
            "دانه", "دانة", "دانات", "قذيفه", "قذيفة", "قذائف", "قصف", "تدوين",
            "هزه", "دوي", "دوى", "شظيه", "شظية", "شظايا", "صاروخ", "صواريخ",
            "مسيره", "مسيرة", "درون", "درونات", "طيران", "غاره", "غارة", "اشتباك",
            "اشتباكات", "رصاص", "طلق", "اطلاق نار", "إطلاق نار", "قناص", "قناصه",
            "قناصة", "دوشكا", "مضاد", "مدفعيه", "مدفعية", "نهب", "شفشفه", "شفشفة",
            "اقتحام", "هجوم", "حصار", "محاصرين", "محاصر", "مفقود", "مفقودين", "مختطف"
        ],
        "org_hints": ["الهلال الأحمر", "الإسعاف", "الاسعاف", "الدفاع المدني", "الطوارئ", "الصحة"],
        "category": "قصف / حوادث أمنية وطوارئ عاجلة"
    },
    {
        "keywords": [
            "حريق", "حريقه", "حريقة", "نار", "نيران", "ولعت", "مولع", "شبت نار",
            "اشتعال", "احتراق", "دخان", "انفجار", "انبوبة غاز", "أنبوبة غاز",
            "مطافي", "مطافئ", "اطفاء", "إطفاء", "دفاع مدني", "تلتهم", "محترق"
        ],
        "org_hints": ["الدفاع المدني", "الإطفاء", "الاطفاء", "حريق"],
        "category": "حريق / دفاع مدني"
    },
    {
        "keywords": [
            "جريح", "جرحى", "مصاب", "مصابين", "اصابه", "إصابة", "نزيف", "ينزف",
            "دم", "نقل دم", "فصيلة دم", "كسر", "مكسور", "غيبوبه", "غيبوبة",
            "اغماء", "إغماء", "فاقد الوعي", "اختناق", "مختنق", "حروق", "محروق",
            "حاله حرجه", "حالة حرجة", "يموت", "شهيد", "جثمان", "جثث", "اسعاف",
            "إسعاف", "مستشفى", "مشفى", "مركز صحي", "عياده", "عيادة", "دكتور",
            "طبيب", "عناية مكثفة", "اكسجين", "أكسجين", "انبوبة اكسجين", "دواء",
            "علاج", "روشته", "روشتة", "انسولين", "أنسولين", "ملاريا", "كوليرا",
            "اسهال", "إسهال", "حمى", "ضنك", "ولاده", "ولادة", "قابله", "قابلة", "دايه", "داية"
        ],
        "org_hints": ["الهلال الأحمر", "الإسعاف", "الاسعاف", "الصحة", "الطبية", "مستشفى"],
        "category": "طوارئ طبية وإسعاف"
    },
    {
        "keywords": [
            "كهرباء", "كهربا", "نور", "قاطع", "مقطوعه", "مقطوعة", "انقطاع",
            "سلك", "اسلاك", "أسلاك", "سلك مقطوع", "سلك واقع", "سلك عريان",
            "عمود", "عمود كهرباء", "عمود واقع", "عمود مايل", "محول", "ترانس",
            "ترانسفورمر", "ماس", "ماس كهربائي", "شرارة", "ضغط عالي", "عداد", "كابل", "كيبل"
        ],
        "org_hints": ["الكهرباء", "الطاقة"],
        "category": "طوارئ الكهرباء"
    },
    {
        "keywords": [
            "مويه", "موية", "مياه", "عطش", "ماسورة", "ماسوره", "كسر ماسورة",
            "خط مياه", "بئر", "دونكي", "صهريج", "تناكر", "غرق", "غرقان", "غريق",
            "سيول", "سيل", "فيضان", "مطره", "مطرة", "امطار", "أمطار", "غرقت",
            "مجاري", "صرف صحي", "طفح", "بيارة", "خور", "فاض الخور"
        ],
        "org_hints": ["المياه", "الصرف", "البنية"],
        "category": "طوارئ المياه والسيول"
    },
    {
        "keywords": [
            "انهيار", "انهار", "وقع", "طاح", "تهدم", "متهدم", "بيت وقع",
            "حيطه وقعت", "سقف وقع", "مبنى", "عمارة", "انقاض", "أنقاض",
            "محبوس", "محبوسين", "عالق", "عالقين", "حفره", "حفرة", "سقوط", "انقاذ", "إنقاذ"
        ],
        "org_hints": ["الإنقاذ", "الانقاذ", "الدفاع المدني", "الطوارئ"],
        "category": "إنقاذ وعالقين"
    },
    {
        "keywords": [
            "اكل", "أكل", "غذاء", "مواد غذائية", "تموين", "جوع", "جوعانين",
            "مجاعه", "مجاعة", "دقيق", "عيش", "رغيف", "زيت", "سكر", "عدس",
            "تكيه", "تكية", "مطبخ خيري", "اغاثه", "إغاثة", "عون", "مساعدات",
            "نازح", "نازحين", "مهجرين", "لاجئين", "ماوى", "مأوى", "مركز ايواء",
            "خيمه", "خيمة", "خيام", "مشمع", "بطاطين", "فرش", "كسوة", "شفع",
            "حليب اطفال", "لبن اطفال", "عجزه", "عجزة", "معاقين"
        ],
        "org_hints": ["الإغاثة", "الاغاثة", "العون", "الإنسانية", "المجتمعية"],
        "category": "إغاثة ودعم إنساني"
    },
]

def _parse_datetime(value, formats):
    if not value:
        return None
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported datetime format: {value}")

def _safe_log(msg, content=None):
    safe_log("INTAKE", msg, content)

def get_source(cursor, method):
    cursor.execute("""
        SELECT source_id
        FROM Source
        WHERE platform_name = 'Facebook'
        AND source_type = %s
        LIMIT 1
    """, (method,))
    result = cursor.fetchone()
    if result:
        return result[0] if isinstance(result, (list, tuple)) else result["source_id"]
    cursor.execute("""
        INSERT INTO Source (platform_name, source_type, source_url, connection_status)
        VALUES ('Facebook', %s, NULL, 'active')
    """, (method,))
    return cursor.lastrowid

def _match_keyword_rule(content):
    norm_clean = re.sub(r"[^\w\s]", " ", normalize_text(content))
    norm_clean = " ".join(norm_clean.split())
    if not norm_clean:
        return None, None
    for rule in KEYWORD_ROUTING_RULES:
        for kw in rule["keywords"]:
            norm_kw = " ".join(re.sub(r"[^\w\s]", " ", normalize_text(kw)).split())
            if not norm_kw:
                continue
            pattern = rf"(?:^|\s)(?:و|ف|ب|ك|ل|ال|وال|بال|كال|فال|لل)?{re.escape(norm_kw)}(?:$|\s)"
            if re.search(pattern, norm_clean):
                return rule, kw
    return None, None

def _find_org_by_hints(cur, hints):
    for hint in hints:
        cur.execute(
            "SELECT organization_id, name AS org_name FROM Organization WHERE name LIKE %s LIMIT 1",
            (f"%{hint}%",)
        )
        row = cur.fetchone()
        if row:
            return row
    return None

def _get_admin_user_ids(cur):
    cur.execute("SELECT user_id FROM User WHERE role_name = 'مدير النظام' AND is_active = 1")
    admins = [u["user_id"] for u in cur.fetchall()]
    if not admins:
        cur.execute("SELECT user_id FROM User WHERE role_name LIKE '%مدير%' AND is_active = 1")
        admins = [u["user_id"] for u in cur.fetchall()]
    return admins

def _send_notification(cur, report_id, title, content, notification_type, recipient_ids):
    if not recipient_ids:
        return
    cur.execute(
        "INSERT INTO Notification (report_id, title, content, notification_type, delivery_status) VALUES (%s,%s,%s,%s,'sent')",
        (report_id, title, content, notification_type)
    )
    nid = cur.lastrowid
    for uid in dict.fromkeys(recipient_ids):
        cur.execute(
            "INSERT INTO NotificationRecipient (notification_id, user_id, receipt_status) VALUES (%s,%s,'sent')",
            (nid, uid)
        )

def _auto_route_by_keywords(post_id, content):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT r.report_id, r.status, r.priority, ec.type_id, ct.type_name
            FROM Report r
            JOIN EmergencyCase ec ON r.case_id = ec.case_id
            LEFT JOIN CaseType ct ON ec.type_id = ct.type_id
            WHERE ec.post_id = %s
            ORDER BY r.report_id DESC
            LIMIT 1
        """, (post_id,))
        report = cur.fetchone()
        if not report:
            _safe_log(f"auto_route_no_report post_id={post_id}")
            return

        report_id = report["report_id"]
        matched_rule, matched_keyword = _match_keyword_rule(content)
        target_org = _find_org_by_hints(cur, matched_rule["org_hints"]) if matched_rule else None
        admins = _get_admin_user_ids(cur)
        preview_text = content[:120] + ("..." if len(content) > 120 else "")

        if matched_rule and target_org:
            org_id = target_org["organization_id"]
            org_name = target_org["org_name"]
            route_note = f"توجيه تلقائي ({matched_rule['category']}) - الكلمة المفتاحية: [{matched_keyword}]"

            cur.execute(
                "SELECT 1 FROM ReportOrganization WHERE report_id=%s AND organization_id=%s",
                (report_id, org_id)
            )
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (%s, %s, 'active', %s)",
                    (report_id, org_id, route_note)
                )

            if report["status"] == "new":
                cur.execute("UPDATE Report SET status='in_progress' WHERE report_id=%s", (report_id,))

            cur.execute("SELECT user_id FROM User WHERE organization_id=%s AND is_active=1", (org_id,))
            org_users = [u["user_id"] for u in cur.fetchall()]

            actor_id = (admins[0] if admins else None) or (org_users[0] if org_users else None)
            if not actor_id:
                cur.execute("SELECT user_id FROM User ORDER BY user_id ASC LIMIT 1")
                first_u = cur.fetchone()
                actor_id = first_u["user_id"] if first_u else None

            if actor_id:
                cur.execute(
                    "INSERT INTO CaseFollowUp (report_id, user_id, action_type, description, resulting_status, notes) VALUES (%s,%s,'auto_assign',%s,'in_progress',%s)",
                    (report_id, actor_id, f"توجيه آلي إلى {org_name}", route_note)
                )

            _send_notification(
                cur, report_id,
                f"بلاغ جديد موجه لجهتكم ({matched_rule['category']})",
                f"البلاغ رقم {report_id}: {preview_text} ({route_note})",
                "assigned", org_users
            )
            _send_notification(
                cur, report_id,
                f"بلاغ #{report_id} وُجّه تلقائياً إلى {org_name}",
                f"{preview_text} ({route_note})",
                "auto_routed_info", admins
            )

            conn.commit()
            _safe_log(f"auto_routed report_id={report_id} -> org={org_name} (org_users={len(org_users)}, admins={len(admins)})", content)
            return

        # بلاغ عام / غير محدد: يصل لمدير النظام في تنبيه ليمرره للجهة المسؤولة
        cur.execute(
            "SELECT notification_id FROM Notification WHERE report_id=%s AND notification_type='new_report' LIMIT 1",
            (report_id,)
        )
        if not cur.fetchone() and admins:
            title = f"بلاغ عام جديد #{report_id} ({report.get('priority') or 'جديد'}) يحتاج توجيه"
            _send_notification(
                cur, report_id, title,
                f"{preview_text} - بانتظار التوجيه للجهة المعنية",
                "new_report", admins
            )
            conn.commit()
            _safe_log(f"admin_notified_general report_id={report_id} admins={len(admins)}", content)
    except Exception as e:
        conn.rollback()
        _safe_log(f"auto_route_error post_id={post_id}: {e}", content)
    finally:
        cur.close()
        conn.close()

def _run_auto_analysis(post_id, content):
    try:
        result = process_post(post_id)
        if result.get("success"):
            _safe_log(f"auto_analysis_done post_id={post_id}", content)
            _auto_route_by_keywords(post_id, content)
        else:
            _safe_log(f"auto_analysis_failed post_id={post_id}: {result.get('message')}", content)
    except Exception as e:
        _safe_log(f"auto_analysis_error post_id={post_id}: {type(e).__name__}", content)

def save_post(content, post_url=None, published_at=None, method="manual", coords=None):
    content = (content or "").strip()
    post_url = (post_url or "").strip() or None
    if not published_at:
        published_at = None
    if not content:
        return False, "نص المنشور مطلوب."

    connection = get_connection()
    cursor = connection.cursor()
    try:
        if post_url:
            cursor.execute("""
                SELECT r.post_id
                FROM RescuePost r
                JOIN Source s ON r.source_id = s.source_id
                WHERE s.platform_name = 'Facebook' AND r.post_url = %s
                LIMIT 1
            """, (post_url,))
            if cursor.fetchone():
                _safe_log("duplicate_blocked - لم يتم إنشاء بلاغ إضافي", content)
                connection.rollback()
                return False, "المنشور موجود مسبقاً."

        cursor.execute("""
            SELECT r.post_id, r.content, r.post_url
            FROM RescuePost r
            JOIN Source s ON r.source_id = s.source_id
            WHERE s.platform_name = 'Facebook'
            ORDER BY r.post_id DESC
            LIMIT 500
        """)

        rows = cursor.fetchall()
        norm_new = normalize_text(content)
        for r in rows:
            old_content = r[1] if isinstance(r, (list, tuple)) else r.get("content")
            if normalize_text(old_content) == norm_new:
                _safe_log("duplicate_blocked - لم يتم إنشاء بلاغ إضافي", content)
                connection.rollback()
                return False, "المنشور موجود مسبقاً."

        source_id = get_source(cursor, method)

        cursor.execute("""
            INSERT INTO RescuePost (source_id, content, published_at, post_url, processing_status)
            VALUES (%s, %s, %s, %s, 'pending')
        """, (source_id, content, published_at, post_url or None))
        post_id = cursor.lastrowid
        connection.commit()

        _run_auto_analysis(post_id, content)

        if coords:
            _apply_map_location(post_id, coords)

        return True, "تم استقبال المنشور وحفظه وتحليله وإرسال تنبيه لمدير النظام للتوجيه."
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

def _apply_map_location(post_id, coords):
    """يربط الموقع المحدد على الخريطة (في نموذج الاستقبال) بالحالة الناتجة عن التحليل."""
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT case_id FROM EmergencyCase WHERE post_id = %s", (post_id,))
        row = cur.fetchone()
        if not row:
            return
        set_case_location(cur, row["case_id"], coords[0], coords[1])
        conn.commit()
    except Exception as e:
        if conn:
            conn.rollback()
        _safe_log(f"map_location_error post_id={post_id}: {type(e).__name__}")
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@intake_bp.route("/intake", methods=["GET", "POST"])
@login_required
def manual_intake():
    if request.method == "POST":
        content = request.form.get("content", "").strip()
        post_url = request.form.get("post_url", "").strip()
        date_value = request.form.get("published_at", "").strip()
        published_at = None
        if date_value:
            try:
                published_at = _parse_datetime(
                    date_value,
                    ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d")
                )
            except ValueError:
                flash("تاريخ النشر غير صحيح.", "danger")
                return redirect(url_for("intake.manual_intake"))
        try:
            coords = parse_coords(request.form.get("latitude"), request.form.get("longitude"))
            success, message = save_post(content, post_url, published_at, "manual", coords=coords)
            flash(message, "success" if success else "warning")
        except Exception as error:
            _safe_log(f"manual_intake_error: {type(error).__name__}", content)
            flash("حدث خطأ أثناء حفظ المنشور.", "danger")
        return redirect(url_for("intake.manual_intake"))
    return render_template("intake.html")

@intake_bp.route("/intake/import", methods=["GET", "POST"])
@login_required
def import_posts():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename.lower().endswith(".csv"):
            flash("اختر ملف CSV صحيحاً.", "danger")
            return redirect(url_for("intake.import_posts"))
        saved = duplicates = invalid = 0
        try:
            content = file.read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(content))
            if not reader.fieldnames or "content" not in reader.fieldnames:
                flash("يجب أن يحتوي الملف على عمود content.", "danger")
                return redirect(url_for("intake.import_posts"))
            for row in reader:
                post_text = (row.get("content") or "").strip()
                post_url = (row.get("post_url") or "").strip()
                date_value = (row.get("published_at") or "").strip()
                published_at = None
                if date_value:
                    try:
                        published_at = _parse_datetime(
                            date_value,
                            ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d")
                        )
                    except ValueError:
                        invalid += 1
                        continue
                try:
                    success, message = save_post(post_text, post_url, published_at, "csv")
                    if success:
                        saved += 1
                    elif "مسبقاً" in message:
                        duplicates += 1
                    else:
                        invalid += 1
                except Exception as error:
                    _safe_log(f"csv_row_error: {type(error).__name__}", post_text)
                    invalid += 1
            flash(f"تم الحفظ: {saved} | المكرر: {duplicates} | غير الصالح: {invalid}", "info")
        except UnicodeDecodeError:
            flash("تعذر قراءة الملف. استخدم UTF-8.", "danger")
        return redirect(url_for("intake.import_posts"))
    return render_template("import_posts.html")

def import_from_facebook(page_id=None, access_token=None, limit=20):
    items = fetch_facebook_posts(page_id, access_token, limit=limit, retries=3)
    saved = duplicates = invalid = 0
    for item in items:
        content = (item.get("message") or "").strip()
        post_url = (item.get("permalink_url") or "").strip() or None
        source_method = item.get("source") or "facebook_api"
        created = item.get("created_time")
        published_at = None
        if created:
            try:
                published_at = datetime.strptime(created, "%Y-%m-%dT%H:%M:%S%z").replace(tzinfo=None)
            except ValueError:
                try:
                    published_at = datetime.fromisoformat(created.replace("Z", "+00:00")).replace(tzinfo=None)
                except ValueError:
                    published_at = None
        try:
            success, message = save_post(content, post_url, published_at, source_method)
            if success:
                saved += 1
            elif "مسبقاً" in message:
                duplicates += 1
            else:
                invalid += 1
        except Exception as error:
            _safe_log(f"facebook_row_error: {type(error).__name__}", content)
            invalid += 1
    return {"saved": saved, "duplicates": duplicates, "invalid": invalid, "total": len(items)}

@intake_bp.route("/intake/facebook", methods=["GET", "POST"])
@login_required
def facebook_intake():
    cfg = get_facebook_config()
    if request.method == "POST":
        page_id = request.form.get("page_id", "").strip() or cfg.get("page_id")
        access_token = request.form.get("access_token", "").strip() or cfg.get("access_token")
        if not page_id or not access_token:
            flash("أدخل Page ID و Access Token أو اضبطهما في ملف .env.", "danger")
            return redirect(url_for("intake.facebook_intake"))
        try:
            result = import_from_facebook(page_id, access_token, limit=20)
            flash(
                f"تم الحفظ والتوجيه: {result['saved']} | "
                f"المكرر: {result['duplicates']} | "
                f"غير الصالح: {result['invalid']} | "
                f"الإجمالي من فيسبوك: {result['total']}",
                "info"
            )
        except FacebookAuthError as error:
            _safe_log(f"facebook_token_expired: {type(error).__name__}")
            flash(str(error), "danger")
        except Exception as error:
            _safe_log(f"facebook_source_unavailable: {type(error).__name__}")
            flash("تعذر جلب المنشورات. تحقق من الصلاحية.", "danger")
        return redirect(url_for("intake.facebook_intake"))
    return render_template("facebook_intake.html", default_page_id=cfg.get("page_id", "me"), has_env_token=bool(cfg.get("access_token")))
