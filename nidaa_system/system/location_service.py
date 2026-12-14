# -*- coding: utf-8 -*-
"""
خدمة المواقع - نظام نداء
- إحداثيات المدن السودانية (تُستخدم عندما يذكر المنشور اسم المدينة فقط).
- حفظ موقع دقيق يحدده المستخدم بالضغط على الخريطة.
"""
import json
import math

# إحداثيات تقريبية لمراكز المدن (خط العرض، خط الطول)
CITY_COORDS = {
    'بورتسودان': (19.61, 37.22),
    'الخرطوم': (15.50, 32.56),
    'أمدرمان': (15.65, 32.48),
    'امدرمان': (15.65, 32.48),
    'أم درمان': (15.65, 32.48),
    'ام درمان': (15.65, 32.48),
    'الخرطوم بحري': (15.65, 32.53),
    'بحري': (15.65, 32.53),
    'كسلا': (15.45, 36.40),
    'الجزيرة': (14.40, 33.52),
    'مدني': (14.40, 33.51),
    'ود مدني': (14.40, 33.51),
    'سنار': (13.55, 33.63),
    'القضارف': (14.03, 35.38),
    'عطبرة': (17.70, 33.98),
    'الدامر': (17.59, 33.96),
    'شندي': (16.69, 33.43),
    'الفاشر': (13.63, 25.35),
    'نيالا': (12.05, 24.88),
    'الجنينة': (13.45, 22.44),
    'الأبيض': (13.18, 30.22),
    'الابيض': (13.18, 30.22),
    'كوستي': (13.16, 32.66),
    'الدمازين': (11.79, 34.36),
    'بابنوسة': (11.33, 27.80),
    'الدلنج': (12.05, 29.65),
    'كادوقلي': (11.01, 29.72),
    'مروي': (18.47, 31.82),
    'دنقلا': (19.17, 30.48),
    'النهود': (12.70, 28.43),
    'دارفور': (13.50, 24.50),
    'كردفان': (13.00, 30.20),
}

# أسماء "رئيسية" فقط لاختيار أقرب مدينة (بدون التكرارات الإملائية والأقاليم)
_MAIN_CITIES = [
    'بورتسودان', 'الخرطوم', 'أم درمان', 'الخرطوم بحري', 'كسلا', 'ود مدني', 'سنار',
    'القضارف', 'عطبرة', 'الدامر', 'شندي', 'الفاشر', 'نيالا', 'الجنينة', 'الأبيض',
    'كوستي', 'الدمازين', 'بابنوسة', 'الدلنج', 'كادوقلي', 'مروي', 'دنقلا', 'النهود',
]


def _distance_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_city_label(lat, lng):
    """يرجع اسماً مقروءاً للموقع المحدد على الخريطة بناءً على أقرب مدينة."""
    best, best_d = None, None
    for name in _MAIN_CITIES:
        clat, clng = CITY_COORDS[name]
        d = _distance_km(lat, lng, clat, clng)
        if best_d is None or d < best_d:
            best, best_d = name, d
    if best_d is None:
        return 'موقع محدد على الخريطة'
    if best_d <= 40:
        return best
    if best_d <= 200:
        return f'قرب {best} (~{int(round(best_d))} كم)'
    return 'موقع محدد على الخريطة'


def parse_coords(lat, lng):
    """يتحقق من الإحداثيات ويرجع (lat, lng) كأرقام أو None إذا كانت غير صالحة."""
    try:
        lat = float(lat)
        lng = float(lng)
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return round(lat, 6), round(lng, 6)


def set_case_location(cur, case_id, lat, lng, label=None):
    """
    يحفظ موقعاً دقيقاً (من الخريطة) لحالة طارئة:
    1) ينشئ سجل في جدول Location بالإحداثيات.
    2) يربطه بتقييم الخطورة SeverityAssessment (المصدر الذي تقرأ منه الخريطة).
    3) يحدّث الموقع داخل وصف الحالة EmergencyCase.description.
    يرجع (location_id, label).
    `cur` يجب أن يكون cursor(dictionary=True).
    """
    label = (label or '').strip() or nearest_city_label(lat, lng)
    cur.execute(
        "INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES (%s, %s, %s, %s)",
        (label, 'تحديد يدوي على الخريطة', lat, lng)
    )
    location_id = cur.lastrowid

    cur.execute(
        "UPDATE SeverityAssessment SET location_id = %s WHERE case_id = %s",
        (location_id, case_id)
    )
    if cur.rowcount == 0:
        cur.execute("SELECT priority FROM Report WHERE case_id = %s", (case_id,))
        rep = cur.fetchone()
        level = (rep or {}).get('priority') or 'منخفضة'
        cur.execute(
            "INSERT INTO SeverityAssessment (case_id, location_id, severity_level, reason) VALUES (%s, %s, %s, %s)",
            (case_id, location_id, level, 'موقع محدد يدوياً')
        )

    cur.execute("SELECT description FROM EmergencyCase WHERE case_id = %s", (case_id,))
    row = cur.fetchone()
    if row is not None:
        try:
            desc = json.loads(row.get('description') or '{}')
            if not isinstance(desc, dict):
                desc = {}
        except Exception:
            desc = None
        if desc is not None:
            desc['location'] = label
            desc['location_status'] = 'map_pin'
            desc['location_id'] = location_id
            cur.execute(
                "UPDATE EmergencyCase SET description = %s WHERE case_id = %s",
                (json.dumps(desc, ensure_ascii=False), case_id)
            )
    return location_id, label
