import json
import traceback

from db import get_connection
from arabic_processor import analyze_post, classify_severity, normalize_text, safe_log
from dataset.report_priority import calculate_priority_for_case

# ===== I6 - عقد تبادل موحد + سجل آمن =====
# المدخل من intake: {"content": str, "post_url": str|None, "published_at": datetime|None, "source": str}
# المخرج للتخزين: emergencycase + severityassessment + priority

def _safe_log(msg, content=None):
    safe_log("ANALYSIS", msg, content)

def prepare_value(value):
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)

# ===== 1. إصلاح type_id و case_type =====
TYPE_MAP = {
    "الإسعاف والحالات الطبية": 1,
    "إسعاف": 1, "طبي": 1, "مريض": 1, "مصاب": 1, "دواء": 1, "علاج": 1, "مستشفى": 1, "دم": 1,
    "الإجلاء": 2,
    "إجلاء": 2, "إخلاء": 2, "محاصر": 2, "عالق": 2, "إخراج": 2, "نزح": 2,
    "الغذاء والمياه": 3,
    "غذاء": 3, "مياه": 3, "أكل": 3, "موية": 3, "جوع": 3, "عطش": 3, "خبز": 3,
    "المأوى والإيواء": 4,
    "مأوى": 4, "إيواء": 4, "سكن": 4, "خيمة": 4, "بيت": 4, "نازح": 4,
    "البحث عن المفقودين": 5,
    "مفقود": 5, "تائه": 5, "ضائع": 5, "نبحث": 5,
    "الحالات الأمنية": 6,
    "أمني": 6, "هجوم": 6, "خطر": 6, "اشتباك": 6, "قصف": 6, "سرقة": 6,
    "الأجسام الغريبة ومخلفات الحرب": 7,
    "أجسام غريبة": 7, "مخلفات حرب": 7, "دانة": 7, "لغم": 7, "قذيفة": 7, "متفجر": 7,
}

ID_TO_TYPE = {
    1: "الإسعاف والحالات الطبية",
    2: "الإجلاء",
    3: "الغذاء والمياه",
    4: "المأوى والإيواء",
    5: "البحث عن المفقودين",
    6: "الحالات الأمنية",
    7: "الأجسام الغريبة ومخلفات الحرب",
}

def infer_type_id_from_text(text):
    if not text:
        return None
    t = normalize_text(text)
    for keyword, tid in TYPE_MAP.items():
        if normalize_text(keyword) in t:
            return tid
    return None

def _resolve_type_id_in_db(cursor, type_name, fallback_id=None):
    if not type_name:
        return fallback_id
    try:
        cursor.execute("SELECT type_id FROM CaseType WHERE type_name = %s LIMIT 1", (type_name,))
        row = cursor.fetchone()
        if row:
            return row["type_id"] if isinstance(row, dict) else row[0]
        cursor.execute("SELECT type_id FROM CaseType WHERE type_name LIKE %s LIMIT 1", (f"%{type_name}%",))
        row = cursor.fetchone()
        if row:
            return row["type_id"] if isinstance(row, dict) else row[0]
    except Exception:
        pass
    return fallback_id

def get_type_id(cursor, case_type, content="", needs=None, evidence=None):
    parts = [p for p in (content, prepare_value(needs), prepare_value(evidence)) if p]
    combined = " ".join(parts)
    if case_type and case_type != "حالة طارئة":
        if case_type in TYPE_MAP:
            tid = TYPE_MAP[case_type]
            canonical = ID_TO_TYPE.get(tid, case_type)
            return _resolve_type_id_in_db(cursor, canonical, tid)
        resolved = _resolve_type_id_in_db(cursor, case_type)
        if resolved:
            return resolved
    inferred = infer_type_id_from_text(combined)
    if inferred:
        canonical = ID_TO_TYPE.get(inferred)
        return _resolve_type_id_in_db(cursor, canonical, inferred)
    return None

def fix_case_type(case_type, type_id):
    if not case_type or case_type == "حالة طارئة":
        if type_id is None:
            return "غير محدد"
        return ID_TO_TYPE.get(type_id, "غير محدد")
    return case_type

def map_severity(raw):
    if not raw:
        return "منخفضة"
    s = str(raw).strip().lower()
    if s in ["عاجلة", "متوسطة", "منخفضة"]:
        return s
    if s in ["عالية", "حرجة", "خطيرة", "طارئة", "critical", "high", "severe", "urgent", "major"]:
        return "عاجلة"
    if s in ["متوسط", "medium", "moderate", "normal"]:
        return "متوسطة"
    return "منخفضة"

def is_distress_value(result, severity):
    det = str(result.get("detection_result") or "").strip().lower()
    evidence = result.get("evidence") or []
    if det:
        has_negation = any(x in det for x in ["no", "not", "non", "لا", "بدون", "ليس", "غير"])
        has_distress_word = any(x in det for x in ["distress", "استغاث", "استغاثة", "استغاثه", "emergency", "urgent"])
        if has_distress_word and not has_negation:
            return 1
        if det in ["1", "true", "yes", "نعم"]:
            return 1
    if severity == "عاجلة" and len(evidence) > 0:
        return 1
    if len(evidence) > 0 and float(result.get("confidence_score") or 0) >= 0.8:
        return 1
    return 0

# ===== 2. إصلاح location_id =====
def normalize_location(text):
    if not text:
        return ""
    t = str(text).strip()
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace(" ", "").replace("ـ", "").replace("ة", "ه")
    return t

def get_or_create_location_id(cursor, location_text):
    if not location_text or str(location_text).strip() in ["", "None", "غير معروف", "unknown"]:
        return None
    loc = str(location_text).strip()
    norm_loc = normalize_location(loc)
    try:
        cursor.execute("SHOW COLUMNS FROM Location")
        cols = [r["Field"] for r in cursor.fetchall()]
        if not cols or "location_id" not in cols:
            return None
        text_cols = [c for c in cols if c.lower() not in ["location_id", "latitude", "longitude", "lat", "lng", "latutide", "long"]]
        cursor.execute("SELECT * FROM Location WHERE latitude IS NULL ORDER BY location_id LIMIT 1000")
        rows = cursor.fetchall()
        # المواقع المحددة يدوياً على الخريطة (لها إحداثيات) خاصة ببلاغها، لا نعيد استخدامها
        rows = [row for row in rows if row.get("latitude") is None]
        for row in rows:
            for c in text_cols:
                val = row.get(c)
                if val and normalize_location(val) == norm_loc:
                    return row["location_id"]
        for row in rows:
            for c in text_cols:
                val = row.get(c)
                if val:
                    norm_val = normalize_location(val)
                    if norm_val and (norm_val in norm_loc or norm_loc in norm_val):
                        return row["location_id"]
        city_col = text_cols[0] if text_cols else None
        if city_col:
            cursor.execute(f"INSERT INTO Location ({city_col}) VALUES (%s)", (loc,))
            return cursor.lastrowid
    except Exception as e:
        _safe_log(f"location_warning: {type(e).__name__}")
    return None

# ===== I6 - دالة الربط الرئيسية: الاستقبال -> التحليل -> التصنيف -> التخزين =====
def process_post(post_id, conn=None, cursor=None):
    own_conn = False
    if conn is None:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        own_conn = True
    try:
        cursor.execute("SELECT post_id, content, post_url, published_at FROM RescuePost WHERE post_id = %s", (post_id,))
        post = cursor.fetchone()
        if not post:
            _safe_log(f"process_post: post_not_found id={post_id}")
            return {"success": False, "message": "المنشور غير موجود", "post_id": post_id}

        content = post["content"]
        result = analyze_post(content)
        raw_case_type = result.get("case_type")
        type_id = get_type_id(cursor, raw_case_type, content, result.get("needs"), result.get("evidence"))
        case_type = fix_case_type(raw_case_type, type_id)
        raw_severity = result.get("severity")
        if raw_severity is None and result.get("detection_result") != "غير استغاثة":
            raw_severity = classify_severity(case_type if case_type != "غير محدد" else "عام", result.get("processed_text", ""))
        severity = map_severity(raw_severity)
        is_distress = is_distress_value(result, severity)
        title = case_type
        location_id = get_or_create_location_id(cursor, result.get("location"))

        description = prepare_value({
            "original_text": result["original_text"],
            "processed_text": result["processed_text"],
            "case_type": case_type,
            "location": result["location"],
            "location_status": result["location_status"],
            "location_id": location_id,
            "needs": result["needs"],
            "evidence": result["evidence"],
            "negation_cues": result["negation_cues"],
            "detection_result": result.get("detection_result"),
        })

        cursor.execute("SELECT case_id FROM EmergencyCase WHERE post_id = %s", (post_id,))
        existing = cursor.fetchone()
        if existing:
            case_id = existing["case_id"]
            cursor.execute("""
                UPDATE EmergencyCase
                SET type_id = %s, title = %s, description = %s,
                    verification_status = %s, is_distress = %s
                WHERE case_id = %s
            """, (type_id, title, description, result["review_status"], is_distress, case_id))
            _safe_log(f"duplicate_case_updated case_id={case_id}", content)
        else:
            cursor.execute("""
                INSERT INTO EmergencyCase (post_id, type_id, title, description, verification_status, is_distress)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (post_id, type_id, title, description, result["review_status"], is_distress))
            case_id = cursor.lastrowid

        cursor.execute("""
            SELECT sa.assessment_id, sa.location_id, l.latitude AS pinned_lat
            FROM SeverityAssessment sa
            LEFT JOIN Location l ON l.location_id = sa.location_id
            WHERE sa.case_id = %s
        """, (case_id,))
        sev_existing = cursor.fetchone()
        # لو الموقع محدد مسبقاً على الخريطة (بإحداثيات) نحافظ عليه عند إعادة التحليل
        if sev_existing and sev_existing.get("pinned_lat") is not None:
            location_id = sev_existing["location_id"]
        reason = prepare_value(result["evidence"])
        if sev_existing:
            cursor.execute("""
                UPDATE SeverityAssessment
                SET severity_level = %s, confidence_score = %s, reason = %s, location_id = %s
                WHERE case_id = %s
            """, (severity, result["confidence_score"], reason, location_id, case_id))
        else:
            try:
                cursor.execute("""
                    INSERT INTO SeverityAssessment (case_id, severity_level, confidence_score, reason, location_id)
                    VALUES (%s, %s, %s, %s, %s)
                """, (case_id, severity, result["confidence_score"], reason, location_id))
            except Exception:
                cursor.execute("""
                    INSERT INTO SeverityAssessment (case_id, severity_level, confidence_score, reason)
                    VALUES (%s, %s, %s, %s)
                """, (case_id, severity, result["confidence_score"], reason))

        cursor.execute(
            "UPDATE RescuePost SET processing_status = 'processed' WHERE post_id = %s",
            (post_id,)
        )
        conn.commit()

        prio = {"success": False}
        try:
            prio = calculate_priority_for_case(case_id)
        except Exception as e:
            _safe_log(f"priority_warning: {type(e).__name__}", content)

        return {
            "success": True,
            "post_id": post_id,
            "case_id": case_id,
            "case_type": case_type,
            "severity": severity,
            "is_distress": is_distress,
            "location_id": location_id,
            "priority": prio,
            "original_text": result["original_text"],
        }
    except Exception as e:
        if conn:
            conn.rollback()
        traceback.print_exc()
        _safe_log(f"process_post_error: {type(e).__name__}")
        return {"success": False, "message": str(type(e).__name__), "post_id": post_id}
    finally:
        if own_conn:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

def analyze_saved_posts(limit=20):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT post_id, content
            FROM RescuePost
            ORDER BY post_id DESC
            LIMIT %s
        """, (limit,))
        posts = cursor.fetchall()
        print("\n===== نتائج تحليل منشورات نداء =====")
        print("عدد المنشورات:", len(posts))
        for post in posts:
            res = process_post(post["post_id"], conn, cursor)
            if res.get("success"):
                print("\n" + "=" * 40)
                print("رقم المنشور:", res["post_id"])
                print("نوع الحالة:", res["case_type"])
                print("مستوى الخطورة:", res["severity"])
                print("تم الحفظ في emergencycase + severityassessment")
                if res.get("priority", {}).get("success"):
                    print("تم حساب الأولوية:", res["priority"].get("priority_level"), "-", res["priority"].get("priority_score"))
            else:
                _safe_log(f"analyze_saved_failed post_id={post['post_id']}", post["content"])
        conn.commit()
        print("\nتم حفظ نتائج التحليل بنجاح.")
    except Exception as e:
        if conn:
            conn.rollback()
        traceback.print_exc()
        _safe_log(f"process_post_error: {type(e).__name__}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == "__main__":
    analyze_saved_posts()