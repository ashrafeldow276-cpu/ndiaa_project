from pathlib import Path
import sys
import re
import json
from datetime import datetime, timezone

DATASET_DIR = Path(__file__).resolve().parent
PROJECT_DIR = DATASET_DIR.parent

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from db import get_connection
from arabic_processor import normalize_text, safe_log
from dataset.priority_calculator import calculate_priority

# ===== I6 - عقد تبادل موحد + سجل آمن =====
# المدخل من analysis_service: {"case_id": int, "severity": str, "content": str}
# المخرج للتخزين: {"success": bool, "priority_level": str, "priority_score": float}
# ممنوع طباعة النص الكامل في اللوج

def _safe_log(msg, content=None):
    safe_log("PRIORITY", msg, content)

SEVERITY_VALUES = {
    "عاجلة": 1.0,
    "متوسطة": 0.6,
    "منخفضة": 0.2
}

def extract_urgency(text):
    norm_text = normalize_text(text)
    urgent_words = [
        "عاجل",
        "عاجله",
        "فوري",
        "فوريه",
        "محاصرين",
        "محاصرون",
        "عالقين",
        "في خطر",
        "حاله حرجه",
        "ينزف",
        "نزيف",
        "انقذونا",
        "قصف",
        "مصابين",
        "مصابون",
        "جرحي"
    ]
    for word in urgent_words:
        if normalize_text(word) in norm_text:
            return 1.0
    return 0.5

def extract_affected_people(text):
    text = text or ""
    translation = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    text = text.translate(translation)
    match = re.search(r"(\d+)\s*(طفل|أطفال|اطفال|شخص|أشخاص|اشخاص|أسرة|اسرة|أسر|اسر|عائلة|عائله|عائلات|نفر|أفراد|افراد|مصاب|مصابين|مصابون|جريح|جرحى|حالة|حالات|مواطن|مواطنين)", text)
    if match:
        return int(match.group(1))
    return None

def affected_to_score(count):
    if count is None:
        return 0.5
    if count <= 2:
        return 0.4
    if count <= 5:
        return 0.6
    if count <= 10:
        return 0.8
    return 1.0

def calculate_report_age_score(published_at):
    if not published_at:
        return None
    if isinstance(published_at, str):
        try:
            published_at = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        except ValueError:
            return None
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    hours = (now - published_at).total_seconds() / 3600
    if hours < 1:
        return 1.0
    if hours < 6:
        return 0.8
    if hours < 24:
        return 0.6
    return 0.3

def calculate_completeness(location, needs, evidence, post_content):
    fields = [location, needs, evidence, post_content]
    filled = sum(1 for f in fields if f)
    return filled / len(fields)

def score_to_level(score):
    # مطابقة لقيد قاعدة البيانات report_chk_1
    # القيد يقبل فقط: عاجلة، متوسطة، منخفضة
    if score >= 60:
        return "عاجلة"
    if score >= 30:
        return "متوسطة"
    return "منخفضة"

def parse_description(description):
    # description في emergencycase محفوظ كـ JSON
    if not description:
        return {}
    if isinstance(description, dict):
        return description
    try:
        return json.loads(description)
    except Exception:
        return {}

def calculate_saved_report_priority(report_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT
                r.report_id,
                r.case_id,
                r.priority,
                c.post_id,
                c.description AS case_description,
                s.severity_level,
                s.confidence_score,
                s.reason AS severity_reason,
                s.location_id,
                p.published_at,
                p.content AS post_content
            FROM Report r
            JOIN EmergencyCase c
                ON r.case_id = c.case_id
            LEFT JOIN SeverityAssessment s
                ON c.case_id = s.case_id
            LEFT JOIN RescuePost p
                ON c.post_id = p.post_id
            WHERE r.report_id = %s
            ORDER BY s.assessed_at DESC, s.assessment_id DESC
            LIMIT 1
        """
        cursor.execute(query, (report_id,))
        report = cursor.fetchone()

        if not report:
            return {"success": False, "message": "البلاغ غير موجود"}

        if report["severity_level"] not in SEVERITY_VALUES:
            return {"success": False, "message": "تقييم الخطورة غير متوفر، يلزم إجراء مراجعة"}

        desc = parse_description(report.get("case_description"))
        location = desc.get("location")
        needs = desc.get("needs")
        evidence = desc.get("evidence")
        if not evidence and report.get("severity_reason"):
            try:
                evidence = json.loads(report["severity_reason"]) if isinstance(report["severity_reason"], str) else report["severity_reason"]
            except Exception:
                evidence = report["severity_reason"]

        urgency_score = extract_urgency(report["post_content"])
        affected_count = extract_affected_people(report["post_content"])
        affected_score = affected_to_score(affected_count)
        age_score = calculate_report_age_score(report["published_at"])
        if age_score is None:
            age_score = 0.5
        completeness = calculate_completeness(
            location, needs, evidence, report["post_content"]
        )
        severity_score = SEVERITY_VALUES[report["severity_level"]]
        result = calculate_priority(
            severity=severity_score,
            urgency=urgency_score,
            affected_people=affected_score,
            report_age=age_score,
            information_completeness=completeness
        )
        if isinstance(result, dict):
            final_score = result.get("score", result.get("priority_score", 0))
        else:
            final_score = float(result)
        level = score_to_level(final_score)
        needs_review = (affected_count is None) or (report["published_at"] is None)
        cursor.execute(
            "UPDATE Report SET priority = %s WHERE report_id = %s",
            (level, report_id)
        )
        conn.commit()
        return {
            "success": True,
            "message": "تم حساب الأولوية وحفظها بنجاح - I5 مكتملة",
            "report_id": report["report_id"],
            "case_id": report["case_id"],
            "severity_level": report["severity_level"],
            "post_content": report["post_content"],
            "location": location,
            "needs": needs,
            "evidence": evidence,
            "urgency_score": urgency_score,
            "affected_people_count": affected_count,
            "affected_people_score": affected_score,
            "report_age_score": age_score,
            "information_completeness": completeness,
            "priority_score": round(final_score, 2),
            "priority_level": level,
            "needs_review": needs_review,
            "review_reason": "عدد المتأثرين أو تاريخ النشر غير مذكور في المنشور" if needs_review else None
        }
    except Exception as e:
        if conn:
            conn.rollback()
        # I6 - سجل آمن بدون نص كامل
        _safe_log(f"calculate_saved_report_priority_error: {type(e).__name__}")
        return {"success": False, "message": f"خطأ في حساب الأولوية: {type(e).__name__}"}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def calculate_priority_for_case(case_id):
    """I5 + I6 - حساب الأولوية من case_id بعد التحليل"""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT report_id FROM Report WHERE case_id = %s LIMIT 1", (case_id,))
        row = cursor.fetchone()
        if row:
            report_id = row["report_id"]
        else:
            cursor.execute(
                "INSERT INTO Report (case_id, priority) VALUES (%s, %s)",
                (case_id, "منخفضة")
            )
            conn.commit()
            report_id = cursor.lastrowid
        return calculate_saved_report_priority(report_id)
    except Exception as e:
        if conn:
            conn.rollback()
        _safe_log(f"calculate_priority_for_case_error: {type(e).__name__}")
        return {"success": False, "message": f"خطأ في حساب الأولوية: {type(e).__name__}"}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == "__main__":
    result = calculate_saved_report_priority(2)
    print("\n===== حساب أولوية بلاغ نداء =====")
    print(result)