def calculate_priority(
    severity,
    urgency,
    affected_people,
    report_age,
    information_completeness
):
    # أوزان المعايير وفق وثيقة D6
    weights = {
        "severity": 50,
        "urgency": 20,
        "affected_people": 15,
        "report_age": 10,
        "information_completeness": 5
    }

    # التحقق من أن جميع القيم بين 0 و 1
    values = {
        "severity": severity,
        "urgency": urgency,
        "affected_people": affected_people,
        "report_age": report_age,
        "information_completeness": information_completeness
    }

    for name, value in values.items():
        if not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(
                f"القيمة {name} يجب أن تكون رقماً بين 0 و 1"
            )

    # حساب الدرجة النهائية
    score = sum(
        values[name] * weights[name]
        for name in weights
    )

    # تحديد أولوية الاستجابة - موحد مع قيد report_chk_1 في قاعدة البيانات
    # القيد يقبل فقط: عاجلة، متوسطة، منخفضة
    if score >= 60:
        priority = "عاجلة"
    elif score >= 30:
        priority = "متوسطة"
    else:
        priority = "منخفضة"

    return {
        "priority_score": round(score, 2),
        "priority_level": priority,
        # عشان report_priority.py يلقاها بأي اسم
        "score": round(score, 2)
    }

# اختبار حساب الأولوية
if __name__ == "__main__":

    result = calculate_priority(
        severity=1.0,
        urgency=1.0,
        affected_people=0.8,
        report_age=1.0,
        information_completeness=0.8
    )

    print("نتيجة حساب الأولوية:")
    print(result)