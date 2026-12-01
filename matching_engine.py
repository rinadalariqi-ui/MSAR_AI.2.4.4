"""Rule-based scholarship eligibility checks for MASAR.

Eligibility is deliberately separate from text similarity: a semantic score must
never override a failed hard requirement or be presented as an acceptance chance.
"""
from __future__ import annotations
import json
import math
import re
import unicodedata


def _list(value):
    if isinstance(value, float) and not math.isfinite(value):
        return []
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if value is None:
        return []
    try:
        parsed = json.loads(str(value))
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except (ValueError, TypeError):
        pass
    return [x.strip() for x in re.split(r"[,;|]", str(value)) if x.strip()]


def _norm(value):
    value = unicodedata.normalize("NFKD", str(value or "")).casefold().strip()
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-z0-9\u0600-\u06ff]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


ALIASES = {
    "ai": "artificial intelligence",
    "artificial intelligence": "artificial intelligence",
    "ذكاء اصطناعي": "artificial intelligence",
    "data science": "data science",
    "علوم البيانات": "data science",
    "computer science": "computer science",
    "علوم الحاسوب": "computer science",
    "علوم الكمبيوتر": "computer science",
    "information technology": "information technology",
    "تقنية المعلومات": "information technology",
    "it": "information technology",
    "bsc": "bachelor",
    "bachelor degree": "bachelor",
    "بكالوريوس": "bachelor",
    "ثانوية عامة": "high school",
    "high school diploma": "high school",
    "ماجستير": "master",
    "دكتوراه": "phd",
}


def _canonical(value):
    normalized = _norm(value)
    return ALIASES.get(normalized, normalized)


def _scale(value):
    """Normalize notation only; never convert GPA values between scales."""
    raw = str(value or "").strip()
    try:
        number = float(raw)
        return str(int(number)) if number.is_integer() else str(number)
    except (TypeError, ValueError):
        return _norm(raw)


def evaluate(student, scholarship):
    reasons, failed, missing = [], [], []

    degree = _canonical(student.get("degree_level"))
    allowed_degrees = [_canonical(x) for x in _list(scholarship.get("eligible_degrees"))]
    if not degree:
        missing.append("المؤهل الدراسي غير محدد")
    elif not allowed_degrees:
        missing.append("المؤهلات المقبولة غير موضحة في بيانات المنحة")
    elif any(x in {"all", "all degrees", "any"} for x in allowed_degrees):
        reasons.append("المنحة لا تقيّد المؤهل وفق البيانات المسجلة")
    elif degree not in allowed_degrees:
        failed.append(f"المؤهل الحالي ({student.get('degree_level')}) غير مدرج ضمن المؤهلات المقبولة")
    else:
        reasons.append("المؤهل الدراسي متوافق")

    level = _canonical(student.get("preferred_study_level"))
    target_level = _canonical(scholarship.get("study_level"))
    if not level:
        missing.append("المرحلة الدراسية المطلوبة غير محددة")
    elif not target_level:
        missing.append("المرحلة الدراسية للمنحة غير موضحة")
    elif level != target_level:
        failed.append("المرحلة الدراسية المطلوبة غير متوافقة")
    else:
        reasons.append("المرحلة الدراسية متوافقة")

    major = _canonical(student.get("major"))
    majors = [_canonical(x) for x in _list(scholarship.get("eligible_majors"))]
    if not major:
        missing.append("التخصص غير محدد")
    elif not majors:
        missing.append("التخصصات المقبولة غير موضحة في بيانات المنحة")
    elif any(x in {"all majors", "all", "any major"} for x in majors):
        reasons.append("المنحة تقبل جميع التخصصات بحسب البيانات المسجلة")
    elif any(
        x == major
        or re.search(rf"(?<![\w]){re.escape(x)}(?![\w])", major)
        or re.search(rf"(?<![\w]){re.escape(major)}(?![\w])", x)
        for x in majors
    ):
        reasons.append("التخصص متوافق أو قريب من أحد التخصصات المقبولة")
    else:
        failed.append(f"التخصص ({student.get('major')}) لا يطابق التخصصات المسجلة للمنحة")

    try:
        gpa = float(student.get("gpa"))
        min_gpa = float(scholarship.get("min_gpa"))
        scale = _scale(student.get("gpa_scale", ""))
        sch_scale = _scale(scholarship.get("gpa_scale", ""))
        if not math.isfinite(gpa) or not math.isfinite(min_gpa):
            missing.append("المعدل أو الحد الأدنى المطلوب غير متوفر بصيغة قابلة للتحقق")
        elif not scale or not sch_scale:
            missing.append("مقياس المعدل غير محدد لدى الطالب أو المنحة")
        elif scale != sch_scale:
            missing.append(f"مقياس المعدل مختلف ({scale} مقابل {sch_scale})؛ يلزم تحويل موثوق قبل الحكم")
        elif gpa < min_gpa:
            failed.append(f"المعدل ({gpa:g}/{scale}) أقل من الحد الأدنى ({min_gpa:g}/{sch_scale})")
        else:
            reasons.append("المعدل يحقق الحد الأدنى المسجل")
    except (TypeError, ValueError):
        missing.append("المعدل أو الحد الأدنى المطلوب غير متوفر بصيغة قابلة للتحقق")

    required_test = str(scholarship.get("english_test") or "").strip()
    min_score = scholarship.get("min_english_score")
    if required_test and min_score not in (None, ""):
        student_test = str(student.get("english_test") or "").strip()
        score = student.get("english_score")
        if not student_test or score in (None, ""):
            missing.append(f"نتيجة اختبار {required_test} غير متوفرة")
        elif _norm(student_test) != _norm(required_test):
            failed.append(f"الاختبار المطلوب {required_test} بينما المسجل {student_test}")
        else:
            try:
                numeric_score = float(score)
                numeric_min_score = float(min_score)
                if not math.isfinite(numeric_score) or not math.isfinite(numeric_min_score):
                    missing.append("درجة اختبار اللغة أو الحد الأدنى غير صالح")
                elif numeric_score < numeric_min_score:
                    failed.append(f"درجة {required_test} أقل من الحد الأدنى ({min_score})")
                else:
                    reasons.append("متطلب اللغة مستوفى وفق الدرجة المسجلة")
            except (TypeError, ValueError):
                missing.append("درجة اختبار اللغة غير صالحة")
    elif not required_test:
        missing.append("متطلبات اختبار اللغة غير موضحة في بيانات المنحة؛ يلزم التحقق")
    else:
        missing.append("نوع اختبار اللغة موجود لكن الحد الأدنى للدرجة غير موضح")

    status = "Not Eligible" if failed else ("Needs Information" if missing else "Eligible")
    checked = len(reasons) + len(failed)
    known_score = round((len(reasons) / checked) * 100) if checked else 0
    return {
        "status": status,
        "rule_score": known_score,
        "reasons": reasons,
        "failed": failed,
        "missing": missing,
        "checks_passed": len(reasons),
        "checks_failed": len(failed),
        "checks_missing": len(missing),
    }
