"""Input validation for student profile data. No GPA/test score conversions are made."""

import math

GPA_LIMITS = {"4.0": 4.0, "5.0": 5.0, "100": 100.0}
LANGUAGE_LIMITS = {"IELTS": 9.0, "TOEFL": 120.0, "Duolingo English Test": 160.0}

def validate_student(data):
    errors = []
    scale = str(data.get("gpa_scale", "")).strip()
    if scale not in GPA_LIMITS:
        errors.append("مقياس المعدل غير معروف.")
    try:
        gpa = float(data.get("gpa"))
        if not math.isfinite(gpa):
            errors.append("المعدل يجب أن يكون رقماً صالحاً.")
        elif scale in GPA_LIMITS and not 0 <= gpa <= GPA_LIMITS[scale]:
            errors.append(f"المعدل يجب أن يكون بين 0 و{GPA_LIMITS[scale]:g} وفق المقياس المحدد.")
    except (TypeError, ValueError):
        errors.append("أدخلي معدلًا رقميًا صحيحًا.")
    if not str(data.get("full_name", "")).strip():
        errors.append("اسم الطالب مطلوب.")
    if not str(data.get("major", "")).strip():
        errors.append("التخصص مطلوب.")

    test = str(data.get("english_test", "")).strip()
    score = data.get("english_score")
    if test and score not in (None, ""):
        try:
            numeric = float(score)
            if not math.isfinite(numeric) or numeric < 0:
                errors.append("درجة اختبار اللغة يجب أن تكون رقماً موجباً وصالحاً.")
            elif test in LANGUAGE_LIMITS and numeric > LANGUAGE_LIMITS[test]:
                errors.append(f"درجة {test} تتجاوز الحد الأعلى المعروف ({LANGUAGE_LIMITS[test]:g}).")
        except (TypeError, ValueError):
            errors.append("درجة اختبار اللغة غير صالحة.")
    return errors
