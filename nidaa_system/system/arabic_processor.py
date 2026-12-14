import re
import unicodedata
import hashlib

# ===== I6 - عقد تبادل موحد + خصوصية =====
# المدخل من analysis_service: {"content": str} - نص أصلي
# المخرج لـ analysis_service: {"original_text": str, "processed_text": str, "case_type": str, "severity": str, ...}
# النص الأصلي بيتحفظ زي ما هو، ما بيتعدل أبداً
# ممنوع طباعة النص الكامل في اللوج

def normalize_text(text):
    """توحيد مبسط للنص العربي للمطابقة والتسجيل الآمن."""
    if not text:
        return ""
    t = str(text).strip()
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ٱ", "ا")
    t = t.replace("ى", "ي").replace("ة", "ه").replace("ـ", "")
    t = " ".join(t.split())
    return t.lower()

def safe_log(tag, msg, content=None):
    """تسجيل آمن بخصوصية: هاش + أول 30 حرف فقط بدون طباعة النص الكامل."""
    preview = ""
    if content:
        norm = normalize_text(content)
        digest = hashlib.sha256(norm.encode("utf-8", errors="ignore")).hexdigest()[:12]
        preview = f" | hash={digest} | preview={norm[:30]}"
    print(f"[{tag}] {msg}{preview}")

# ==========================================
# 1. الفئات المعتمدة في نظام نداء
# ==========================================

CASE_CATEGORIES = {
    "الإجلاء": [
        "اجلاء", "اخلاء", "محاصرين", "محاصرون",
        "عالقين", "عالقون", "فريق انقاذ",
        "ما قادرين نطلع", "نحتاج الخروج",
        "نريد الاجلاء", "انقاذنا من المنطقة"
    ],
    "الإسعاف والحالات الطبية": [
        "اسعاف", "مصابين", "مصابون", "جرحى",
        "مريض", "حالة طبية", "حالات مرضية", "رعاية طبية", "دواء",
        "مستشفى", "نزيف", "علاج"
    ],
    "الغذاء والمياه": [
        "غذاء", "طعام", "اكل",
        "مياه", "ماء شرب", "عطشان",
        "جوعان", "مواد غذائية"
    ],
    "المأوى والإيواء": [
        "مأوى", "ايواء", "نازحين",
        "خيمة", "مركز ايواء",
        "فقدوا منازلهم", "فقدت منزلها"
    ],
    "البحث عن المفقودين": [
        "مفقود", "مفقودة", "مفقودين", "فقدنا",
        "البحث عن", "انقطع الاتصال",
        "لا نعرف مكانه"
    ],
    "الحالات الأمنية": [
        "اشتباكات", "اطلاق نار",
        "قصف", "تهديد امني",
        "منطقة خطرة", "خطر امني"
    ],
    "الأجسام الغريبة ومخلفات الحرب": [
        "لغم", "الغام", "جسم غريب",
        "مخلفات حرب", "ذخيرة",
        "جسم مشبوه"
    ],
    "أخرى": [
        "مساعدة انسانية",
        "دعم نفسي",
        "مساعدة عاجلة",
        "نحتاج مساعدة"
    ]
}

# ==========================================
# 2. كلمات وعبارات الاستغاثة
# ==========================================

DISTRESS_WORDS = [
    "محتاجين اسعاف",
    "نحتاج الى اسعاف",
    "نحتاج اسعاف",
    "محتاج إسعاف",
    "محاصرين",
    "محاصرون",
    "عالقين",
    "اجلاء عاجل",
    "محتاجين إسعاف",
    "مصابين محتاجين",
    "جرحى محتاجين",
    "رعاية طبية عاجلة",
    "نحتاج علاج",
    "محتاجين علاج",
    "محتاجين دواء",
    "محتاجين مساعدة",
    "محتاجة مياه",
    "محتاجين مياه",
    "تحتاج الى مياه",
    "تحتاج مياه",
    "نحتاج مياه",
    "محتاجين غذاء",
    "محتاجين طعام",
    "تحتاج الى مأوى",
    "محتاجين مأوى",
    "نحتاج مأوى",
    "نحتاج فريق انقاذ",
    "انقذونا"
]

# ==========================================
# 3. قرائن النفي
# ==========================================

NEGATION_WORDS = [
    "لا يوجد",
    "لا توجد",
    "ليس هناك",
    "ما في",
    "ما عندنا",
    "لم يحدث",
    "غير محتاجين",
    "لسنا بحاجة",
    "لا نحتاج",
    "ما محتاجين",
    "بدون اصابات",
    "دون اصابات"
]

# ==========================================
# 4. مؤشرات الأخبار
# ==========================================

NEWS_WORDS = [
    "اعلنت",
    "اعلان",
    "خبر",
    "اخبار",
    "صرحت",
    "بيان رسمي",
    "قالت الوزارة",
    "عقد اجتماعا",
    "عقد اجتماع",
    "افتتاح",
    "زيارة رسمية"
]

# ==========================================
# 5. مواقع سودانية معروفة
# ==========================================

SUDAN_LOCATIONS = [
    "الخرطوم",
    "أم درمان",
    "ام درمان",
    "أمدرمان",
    "امدرمان",
    "الخرطوم بحري",
    "بحري",
    "الجزيرة",
    "مدني",
    "ود مدني",
    "سنار",
    "كسلا",
    "القضارف",
    "عطبرة",
    "شندي",
    "بورتسودان",
    "الفاشر",
    "نيالا",
    "الجنينة",
    "الأبيض",
    "كوستي",
    "الدمازين",
    "بابنوسة",
    "الدلنج",
    "كادوقلي",
    "مروي",
    "دنقلا",
    "النهود"
]

# ==========================================
# 6. تنظيف وتوحيد النص العربي
# ==========================================

def normalize_arabic(text):
    if not text:
        return ""
    text = str(text)
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
        and char != "ـ"
    )
    text = re.sub("[إأآٱ]", "ا", text)
    text = text.replace("ى", "ي")
    text = text.replace("ة", "ه")
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = text.replace("#", "")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# ==========================================
# 7. استخراج قرائن النفي
# ==========================================

def extract_negations(text):
    found = []
    words = text.split()
    for phrase in NEGATION_WORDS:
        normalized_phrase = normalize_arabic(phrase)
        phrase_words = normalized_phrase.split()
        for i in range(len(words) - len(phrase_words) + 1):
            if words[i:i + len(phrase_words)] == phrase_words:
                found.append(phrase)
                break
    return list(dict.fromkeys(found))

# ==========================================
# 8. استخراج نوع الحالة
# ==========================================

def extract_case_type(text):
    matches = []
    for category, keywords in CASE_CATEGORIES.items():
        for keyword in keywords:
            normalized_keyword = normalize_arabic(keyword)
            if normalized_keyword in text:
                matches.append(category)
                break
    if len(matches) == 1:
        return matches[0], matches
    if len(matches) > 1:
        return None, matches
    return None, []

# ==========================================
# 9. استخراج الموقع
# ==========================================

def extract_location(text, inferred_location=None):
    for location in SUDAN_LOCATIONS:
        normalized_location = normalize_arabic(location)
        if normalized_location in text:
            return {
                "location": location,
                "location_status": "mentioned"
            }
    if inferred_location:
        return {
            "location": inferred_location,
            "location_status": "inferred"
        }
    return {
        "location": None,
        "location_status": "unavailable"
    }

# ==========================================
# 10. استخراج الاحتياج
# ==========================================

def extract_need(text):
    needs = []
    need_words = [
        "اسعاف",
        "علاج",
        "دواء",
        "مياه",
        "ماء",
        "غذاء",
        "طعام",
        "اجلاء",
        "اخلاء",
        "مأوى",
        "ايواء",
        "مساعدة",
        "البحث عن المفقودين"
    ]
    for word in need_words:
        normalized_word = normalize_arabic(word)
        if normalized_word in text:
            needs.append(word)
    return list(dict.fromkeys(needs))

# ==========================================
# 11. اكتشاف الأخبار
# ==========================================

def is_news(text):
    for word in NEWS_WORDS:
        if normalize_arabic(word) in text:
            return True
    return False

# ==========================================
# 12. كشف الاستغاثة
# ==========================================

def detect_distress(text, negations, case_matches):
    distress_matches = []
    for word in DISTRESS_WORDS:
        normalized_word = normalize_arabic(word)
        if normalized_word in text:
            distress_matches.append(word)
    direct_negations = [
        "ما محتاجين",
        "ما محتاجة",
        "لا نحتاج",
        "غير محتاجين",
        "لسنا بحاجة"
    ]
    words = text.split()
    for phrase in direct_negations:
        phrase_words = normalize_arabic(phrase).split()
        if any(words[i:i + len(phrase_words)] == phrase_words for i in range(len(words) - len(phrase_words) + 1)):
            return "غير استغاثة", []
    if negations and distress_matches:
        return "تحتاج مراجعة", distress_matches
    if negations:
        return "غير استغاثة", distress_matches
    if is_news(text) and not distress_matches:
        return "غير استغاثة", distress_matches
    if distress_matches:
        return "استغاثة محتملة", distress_matches
    if case_matches:
        return "تحتاج مراجعة", distress_matches
    return "غير استغاثة", distress_matches

# ==========================================
# 13. تحديد مستوى خطورة الاستغاثة
# ==========================================

def classify_severity(case_type, text):
    urgent_words = [
        "عاجل", "فوري", "نزيف",
        "مصابين", "جرحى", "محاصرين",
        "عالقين", "خطر على الحياة",
        "قصف", "اشتباكات"
    ]
    medium_words = [
        "نحتاج", "محتاجين",
        "مياه", "غذاء", "دواء",
        "مأوى", "مفقود"
    ]
    if not case_type:
        return None
    if any(normalize_arabic(word) in text for word in urgent_words):
        return "عاجلة"
    if any(normalize_arabic(word) in text for word in medium_words):
        return "متوسطة"
    return "منخفضة"

# ==========================================
# 14. الدالة الرئيسية لوحدة I4 + I6
# ==========================================

def analyze_post(original_text, inferred_location=None):
    if not original_text or not str(original_text).strip():
        safe_log("ARABIC", "analyze_post: empty_text")
        return {
            "error": "نص المنشور فارغ"
        }
    # I6 - النص الأصلي بيتحفظ زي ما هو، بدون تعديل
    original = str(original_text)
    processed = normalize_arabic(original)
    negations = extract_negations(processed)
    case_type, case_matches = extract_case_type(processed)
    location_result = extract_location(
        processed,
        inferred_location
    )
    needs = extract_need(processed)
    detection, evidence = detect_distress(
        processed,
        negations,
        case_matches
    )
    review_status = "لا تحتاج مراجعة"
    if detection == "تحتاج مراجعة":
        review_status = "تحتاج مراجعة"
    elif detection == "استغاثة محتملة":
        if len(case_matches) > 1:
            review_status = "تحتاج مراجعة"
        elif negations:
            review_status = "تحتاج مراجعة"
        elif not location_result["location"]:
            review_status = "تحتاج مراجعة"
    severity = None
    if detection == "استغاثة محتملة":
        effective_type = case_type or (case_matches[0] if case_matches else None)
        severity = classify_severity(
            effective_type,
            processed
        )
    confidence = 0.50
    if detection == "استغاثة محتملة" and evidence:
        confidence = 0.85
    elif detection == "غير استغاثة" and is_news(processed):
        confidence = 0.80
    elif detection == "غير استغاثة":
        confidence = 0.70
    elif detection == "تحتاج مراجعة":
        confidence = 0.40
    return {
        "original_text": original,
        "processed_text": processed,
        "detection_result": detection,
        "case_type": case_type,
        "case_matches": case_matches,
        "severity": severity,
        "location": location_result["location"],
        "location_status": location_result["location_status"],
        "needs": needs,
        "evidence": evidence,
        "negation_cues": negations,
        "confidence_score": confidence,
        "review_status": review_status
    }

# ==========================================
# 15. اختبار سريع للوحدة
# ==========================================

if __name__ == "__main__":
    test_posts = [
        "نحن محاصرين في أم درمان ومحتاجين إجلاء عاجل",
        "هناك مصابون في بحري محتاجين إسعاف",
        "لا توجد إصابات في المنطقة",
        "أعلنت وزارة الصحة عن اجتماع اليوم",
        "الأسر في المنطقة محتاجة مياه وغذاء",
        "ما محتاجين مياه",
        "لا نحتاج إسعاف",
        "محتاجين إسعاف لكن لا توجد إصابات"
    ]
    for number, post in enumerate(test_posts, 1):
        result = analyze_post(post)
        print("\n" + "=" * 50)
        print("الاختبار رقم:", number)
        # I6 - في الاختبار ما نطبع النص كامل، نطبع هاش بس
        safe_log("ARABIC", f"test {number} detection={result.get('detection_result')}", post)
        print("الكشف:", result["detection_result"])
        print("نوع الحالة:", result["case_type"])
        print("مستوى الخطورة:", result["severity"])
        print("الموقع:", result["location"])
        print("حالة الموقع:", result["location_status"])
        print("الاحتياج:", result["needs"])
        print("قرائن الاستغاثة:", result["evidence"])
        print("قرائن النفي:", result["negation_cues"])
        print("الثقة:", result["confidence_score"])
        print("المراجعة:", result["review_status"])