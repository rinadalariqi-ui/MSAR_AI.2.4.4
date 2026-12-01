from __future__ import annotations

import json
import re
import hashlib
import html
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from ai_engine import similarity_scores
from data_manager import load_scholarships
from matching_engine import evaluate
from trust import is_verified_https_url
from validation import validate_student
from workspace import build_workspace, restore_workspace as sanitize_workspace
from ai_provider import ask_masar, provider_status, test_gemini_connection, get_last_provider_error

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "masar_scholarships_demo.csv"

st.set_page_config(
    page_title="MASAR AI | Scholarship Intelligence",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# All personal information is kept in this browser session only. No shared
# profile file, account system, or cross-user persistence is claimed.
TEXT = {
    "en": {
        "nav": ["Home", "Academic profile", "Discover scholarships", "My matches", "Scholarship details", "Journey map", "Compare", "Saved scholarships", "MASAR assistant"],
        "tag": "SCHOLARSHIP INTELLIGENCE PLATFORM",
        "hero": "Your Future Deserves the Right Opportunity.",
        "subhero": "Discover scholarships that match your ambitions, qualifications, and academic journey.",
        "explore": "Explore scholarships", "build": "Build your academic profile",
        "demo": "DEMO DATASET · Verify every detail with the official provider before applying.",
        "home": "Your workspace", "welcome": "Welcome back", "start": "Your next step",
        "profile_needed": "Create your academic profile to unlock personalized matching.",
        "profile": "Academic profile", "discover": "Discover opportunities", "matches": "Your matches",
        "journey": "Your journey", "compare": "Compare scholarships", "assistant": "MASAR assistant",
        "count": "Scholarships in catalog", "countries": "Countries", "eligible": "Potentially eligible",
        "saved": "Saved", "completion": "Profile completion", "deadline": "Next listed deadline",
        "search": "Search name, university, country or major", "country": "Country", "degree": "Study level",
        "funding": "Funding", "sort": "Sort by", "all": "All", "relevance": "Best match first", "deadline_filter": "Deadline", "upcoming": "Upcoming", "expired": "Expired", "undated": "No date listed",
        "soon": "Deadline soonest", "name": "Name A–Z", "status": "Eligibility status",
        "any": "Any", "save": "Save", "unsave": "Saved ✓", "details": "View details",
        "add_compare": "Add to comparison", "results": "results", "no_results": "No scholarships match these filters.",
        "profile_intro": "Build your profile in small steps. Your information stays in this session and is not written to a shared server file.",
        "step": "Step", "next": "Continue", "back": "Back", "save_profile": "Save profile",
        "full_name": "Full name", "major": "Major / field of study", "current_degree": "Current qualification",
        "target_degree": "Degree you want to pursue", "gpa": "GPA", "scale": "Grading scale",
        "english_level": "English proficiency", "test": "Language test", "score": "Test score",
        "target_country": "Preferred country", "interests": "Academic interests", "review": "Review & confirm",
        "personal": "Personal & academic", "education": "Education level", "field": "Major & interests",
        "grades": "GPA & grading", "language": "Language proficiency",
        "matches_title": "Your scholarship matches", "explain": "Eligibility is checked first. Text similarity only helps rank results; it is never an admission probability.",
        "passed": "Known requirements met", "missing": "Needs verification", "failed": "Requirements not met",
        "why": "Why this match?", "unknown": "Not provided in catalog", "funding_details": "Funding details",
        "requirements": "Eligibility requirements", "documents": "Required documents", "official": "Official application link",
        "verification": "Verification status", "source": "Source", "updated": "Last updated",
        "journey_title": "Your scholarship journey", "journey_desc": "Every station is open. Open a station to go to its related tool, then track the remaining tasks here.",
        "station": ["Academic profile", "Discover opportunities", "Compare & select", "Document preparation", "Application preparation", "Application tracking"],
        "station_desc": ["Complete the academic profile used for matching.", "Explore the catalog and review eligibility evidence.", "Compare funding, requirements and deadlines before choosing.", "Collect the documents listed by the scholarship provider.", "Review the official form and prepare accurate answers.", "Track your own submission status and important dates."],
        "tasks": ["Complete your academic profile", "Review your profile for accuracy", "Search scholarships using relevant filters", "Open the eligibility analysis for promising options", "Compare at least two suitable options", "Select the scholarship you plan to pursue", "Check the official document checklist", "Prepare clear scans of required documents", "Request recommendation letters if required", "Review the official application instructions", "Prepare application responses and essays", "Proofread all information before submission", "Submit through the official provider website yourself", "Save the confirmation or reference number", "Record the status and next follow-up date"],
        "progress": "Journey progress", "station_tasks": "Station tasks", "not_submitted": "Not submitted", "in_progress": "In progress", "submitted": "Submitted by me", "accepted": "Accepted (confirmed)", "rejected": "Not selected (confirmed)",
        "status_note": "Only update an application outcome when you have received an official confirmation. MASAR does not submit applications.",
        "compare_title": "Scholarship comparison", "choose_compare": "Choose scholarships to compare",
        "assistant_title": "Ask MASAR", "assistant_hint": "Ask about catalog entries, eligibility, documents, deadlines, or your next step.",
        "suggestions": ["How does matching work?", "What information is missing from my profile?", "How should I start my journey?"],
        "send": "Send", "clear": "Clear conversation", "not_found": "I could not verify that from the current catalog, so I won't guess.",
        "not_auth": "No account or sign-in system is implemented. This prototype stores profile and progress only in the active session.",
        "save_profile_success": "Your profile is saved for this session.", "profile_saved": "Profile ready",
        "no_profile": "Create your academic profile first.", "no_deadline": "No deadline recorded",
        "select_scholarship": "Select a scholarship", "all_fields": "All fields", "major_filter": "Major",
        "details_page": "Scholarship intelligence", "overview": "Overview", "match_score": "Text similarity (not admission chance)",
        "not_demo": "Demo record — not verified for real applications.", "logout_clear": "Clear session profile",
        "backup": "Download workspace backup", "restore": "Restore workspace backup",
        "backup_help": "Export your profile, saved scholarships and journey progress to a JSON file. Keep it somewhere private.",
        "restore_success": "Workspace restored for this session.", "restore_error": "This backup file is invalid or incompatible.",
        "journey_done": "Completed", "journey_current": "Current station", "journey_up_next": "Up next",
        "station_progress": "Station progress", "overall_progress": "Overall journey progress",
        "top_matches": "Recommended next opportunities", "continue_journey": "Continue your journey",
        "compare_limit": "Compare up to four scholarships at a time.", "no_deadline_short": "No deadline listed",
        "catalog_notice": "The catalog contains synthetic demo records. Do not use it to make real application decisions.",
    },
    "ar": {
        "nav": ["الرئيسية", "ملفي الأكاديمي", "استكشاف المنح", "المنح المناسبة لي", "تفاصيل المنحة", "خريطة مساري", "المقارنة", "المنح المحفوظة", "مساعد MASAR"],
        "tag": "منصة ذكاء المنح الدراسية",
        "hero": "مستقبلك يستحق الفرصة المناسبة.",
        "subhero": "اكتشف المنح التي تتوافق مع طموحاتك ومؤهلاتك ورحلتك الأكاديمية.",
        "explore": "استكشف المنح", "build": "أنشئ ملفك الأكاديمي",
        "demo": "بيانات تجريبية · تحقق من كل معلومة لدى الجهة الرسمية قبل التقديم.",
        "home": "مساحة الطالب", "welcome": "مرحباً بعودتك", "start": "خطوتك التالية",
        "profile_needed": "أنشئ ملفك الأكاديمي لتفعيل المطابقة الشخصية.",
        "profile": "الملف الأكاديمي", "discover": "اكتشاف الفرص", "matches": "المنح المناسبة",
        "journey": "رحلتي", "compare": "مقارنة المنح", "assistant": "مساعد MASAR",
        "count": "منحة في الدليل", "countries": "الدول", "eligible": "مستوفاة مبدئياً",
        "saved": "محفوظة", "completion": "اكتمال الملف", "deadline": "أقرب موعد مسجل",
        "search": "ابحث بالاسم أو الجامعة أو الدولة أو التخصص", "country": "الدولة", "degree": "المرحلة الدراسية",
        "funding": "التمويل", "sort": "ترتيب حسب", "all": "الكل", "relevance": "الأكثر توافقاً", "deadline_filter": "الموعد النهائي", "upcoming": "قادمة", "expired": "منتهية", "undated": "بدون موعد",
        "soon": "أقرب موعد", "name": "الاسم أ–ي", "status": "حالة الأهلية",
        "any": "الكل", "save": "حفظ", "unsave": "محفوظة ✓", "details": "عرض التفاصيل",
        "add_compare": "أضف للمقارنة", "results": "نتيجة", "no_results": "لا توجد منح تطابق خيارات البحث.",
        "profile_intro": "أنشئ ملفك على خطوات بسيطة. تبقى بياناتك في جلسة الاستخدام الحالية ولا تُكتب في ملف مشترك على الخادم.",
        "step": "الخطوة", "next": "التالي", "back": "السابق", "save_profile": "حفظ الملف",
        "full_name": "الاسم الكامل", "major": "التخصص / المجال", "current_degree": "المؤهل الحالي",
        "target_degree": "المرحلة التي تريد دراستها", "gpa": "المعدل", "scale": "مقياس المعدل",
        "english_level": "مستوى الإنجليزية", "test": "اختبار اللغة", "score": "درجة الاختبار",
        "target_country": "الدولة المفضلة", "interests": "الاهتمامات الأكاديمية", "review": "مراجعة وتأكيد",
        "personal": "البيانات الشخصية والأكاديمية", "education": "المؤهل الدراسي", "field": "التخصص والاهتمامات",
        "grades": "المعدل ومقياسه", "language": "إتقان اللغة",
        "matches_title": "المنح المناسبة لملفك", "explain": "نفحص الأهلية أولاً. التشابه النصي يساعد في ترتيب النتائج فقط، ولا يمثل احتمال القبول.",
        "passed": "شروط معروفة مستوفاة", "missing": "تحتاج إلى تحقق", "failed": "شروط غير مستوفاة",
        "why": "لماذا ظهرت هذه النتيجة؟", "unknown": "غير متوفر في الدليل", "funding_details": "تفاصيل التمويل",
        "requirements": "شروط الأهلية", "documents": "المستندات المطلوبة", "official": "رابط التقديم الرسمي",
        "verification": "حالة التحقق", "source": "المصدر", "updated": "آخر تحديث",
        "journey_title": "خريطة رحلتك نحو الفرصة", "journey_desc": "جميع المحطات متاحة للفتح. افتح أي محطة للانتقال إلى أداتها المرتبطة، ثم تابع إنجاز المهام من هنا.",
        "station": ["الملف الأكاديمي", "اكتشاف الفرص", "المقارنة والاختيار", "تجهيز المستندات", "تجهيز الطلب", "متابعة الطلب"],
        "station_desc": ["أكمل الملف الأكاديمي الذي سيُستخدم في المطابقة.", "استكشف الدليل وراجع أدلة الأهلية.", "قارن التمويل والشروط والمواعيد قبل الاختيار.", "اجمع المستندات المذكورة من الجهة المانحة.", "راجع النموذج الرسمي وجهّز إجابات دقيقة.", "تابع حالة طلبك والمواعيد بنفسك."],
        "tasks": ["أكمل ملفك الأكاديمي", "راجع دقة بيانات الملف", "ابحث عن المنح باستخدام الفلاتر", "افتح تحليل الأهلية للفرص المناسبة", "قارن بين فرصتين مناسبتين على الأقل", "حدد المنحة التي ترغب في التقديم لها", "راجع قائمة المستندات الرسمية", "جهّز نسخاً واضحة من المستندات", "اطلب خطابات التوصية إذا كانت مطلوبة", "راجع تعليمات التقديم الرسمية", "جهّز إجابات الطلب والمقالات", "دقق جميع البيانات قبل الإرسال", "أرسل الطلب بنفسك عبر موقع الجهة الرسمية", "احتفظ برسالة التأكيد أو رقم الطلب", "سجّل الحالة وموعد المتابعة التالي"],
        "progress": "تقدم الرحلة", "station_tasks": "مهام المحطة", "not_submitted": "لم يُرسل", "in_progress": "قيد التجهيز", "submitted": "أُرسل بواسطتي", "accepted": "مقبول (بتأكيد رسمي)", "rejected": "لم يتم الاختيار (بتأكيد رسمي)",
        "status_note": "حدّث نتيجة الطلب فقط بعد استلام تأكيد رسمي. MASAR لا يرسل طلبات التقديم.",
        "compare_title": "مقارنة المنح", "choose_compare": "اختر المنح التي تريد مقارنتها",
        "assistant_title": "اسأل MASAR", "assistant_hint": "اسأل عن بيانات الدليل أو الأهلية أو المستندات أو المواعيد أو خطوتك التالية.",
        "suggestions": ["كيف تعمل المطابقة؟", "ما المعلومات الناقصة في ملفي؟", "كيف أبدأ رحلتي؟"],
        "send": "إرسال", "clear": "مسح المحادثة", "not_found": "لم أتمكن من التحقق من ذلك في الدليل الحالي، لذلك لن أخمّن.",
        "not_auth": "لا يوجد نظام حسابات أو تسجيل دخول في هذه النسخة. يُحفظ الملف والتقدم في جلسة الاستخدام الحالية فقط.",
        "save_profile_success": "تم حفظ ملفك في الجلسة الحالية.", "profile_saved": "الملف جاهز",
        "no_profile": "أنشئ ملفك الأكاديمي أولاً.", "no_deadline": "لا يوجد موعد مسجل",
        "select_scholarship": "اختر منحة", "all_fields": "كل التخصصات", "major_filter": "التخصص",
        "details_page": "ذكاء المنح", "overview": "نظرة عامة", "match_score": "التشابه النصي (ليس احتمال قبول)",
        "not_demo": "سجل تجريبي — غير متحقق للتقديم الفعلي.", "logout_clear": "مسح ملف الجلسة",
        "backup": "تنزيل نسخة احتياطية لمساحتي", "restore": "استعادة نسخة احتياطية",
        "backup_help": "صدّر ملفك الأكاديمي والمنح المحفوظة وتقدم الرحلة إلى ملف JSON. احتفظ به في مكان خاص.",
        "restore_success": "تمت استعادة بيانات المساحة لهذه الجلسة.", "restore_error": "ملف النسخة الاحتياطية غير صالح أو غير متوافق.",
        "journey_done": "مكتملة", "journey_current": "المحطة الحالية", "journey_up_next": "المحطة التالية",
        "station_progress": "إنجاز المحطة", "overall_progress": "التقدم الإجمالي للرحلة",
        "top_matches": "فرص مقترحة للخطوة التالية", "continue_journey": "تابع رحلتك",
        "compare_limit": "يمكنك مقارنة أربع منح كحد أقصى في المرة الواحدة.", "no_deadline_short": "لا يوجد موعد مسجل",
        "catalog_notice": "يحتوي الدليل على سجلات تجريبية مصطنعة. لا تستخدمه لاتخاذ قرارات تقديم فعلية.",
    },
}

def tr(key):
    return TEXT[st.session_state.get("lang", "ar")].get(key, key)

def term(en, ar):
    return ar if st.session_state.get("lang", "ar") == "ar" else en

def init_state():
    defaults = {
        "lang": "ar", "nav_page": None, "pending_nav_index": None,
        "profile_saved_notice": False, "profile": {}, "profile_step": 0, "saved_ids": [],
        "compare_ids": [], "selected_id": None, "journey_station": 0,
        "journey_done": {}, "journey_scholarship_id": None, "journey_return_station": None, "application_status": {}, "chat": [],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def request_navigation(page_index: int):
    """Queue a page change to be applied before the navigation widget is created.

    Streamlit does not allow changing a widget's keyed session state after that
    widget has already been instantiated in the current script run. Buttons
    rendered below the sidebar therefore queue the target and trigger a rerun.
    """
    st.session_state["pending_nav_index"] = int(page_index)
    st.rerun()


def mark_journey_task(scholarship_id, task_id, completed=True):
    """Update one task in the journey belonging to a specific scholarship."""
    if scholarship_id in (None, ""):
        return
    progress = dict(st.session_state.get("journey_done", {}))
    progress[f"{scholarship_id}:{int(task_id)}"] = bool(completed)
    st.session_state.journey_done = progress


def open_journey_station(station_index, scholarship_id=None):
    """Open the real app destination associated with a journey station.

    Stations 1–3 lead to profile, discovery and comparison. Document and
    application preparation open the selected scholarship details page, with
    a return action to the same journey station. Tracking opens the journey
    checklist and status controls directly.
    """
    index = int(station_index)
    if not 0 <= index < 6:
        return
    st.session_state.journey_station = index
    if scholarship_id not in (None, ""):
        st.session_state.journey_scholarship_id = str(scholarship_id)
    routes = {0: 1, 1: 2, 2: 6, 3: 4, 4: 4, 5: 5}
    if index in (3, 4):
        chosen = st.session_state.get("journey_scholarship_id")
        if chosen:
            st.session_state.selected_id = str(chosen)
        st.session_state.journey_return_station = index
    else:
        st.session_state.journey_return_station = None
    request_navigation(routes[index])


init_state()
rtl = st.session_state.lang == "ar"
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');
:root{{--ink:#201b2b;--muted:#777184;--purple:#7052a0;--purple-deep:#35234f;--mint:#24a786;--mint-soft:#e5f6f0;--lilac:#f0eafa;--paper:#f7f7fb;--line:#e9e6f0;}}
html,body,[class*="css"]{{font-family:{"'IBM Plex Sans Arabic'" if rtl else "'DM Sans'"},sans-serif;}}
.stApp{{background:radial-gradient(ellipse at 85% 0%,#eee8fa 0,transparent 32%),linear-gradient(180deg,#faf9fd 0%,#f5f7fa 100%);color:var(--ink);}}
[data-testid="stSidebar"]{{background:linear-gradient(165deg,#21172f 0%,#34234b 55%,#24483f 125%);border-right:1px solid #ffffff12;}}
[data-testid="stSidebar"] *{{color:#f8f5fc;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label{{padding:10px 13px;border-radius:13px;margin:3px 0;transition:all .18s ease;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{{background:#ffffff14;transform:translateX(2px);}}
[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"]{{background:linear-gradient(90deg,#7052a055,#24a78633);border:1px solid #ffffff20;}}
.block-container{{max-width:1480px;padding-top:2.2rem;padding-bottom:3.5rem;}}
.hero{{background:radial-gradient(circle at 80% 25%,#24a7863a,transparent 27%),radial-gradient(circle at 12% 0%,#a88bd344,transparent 32%),linear-gradient(125deg,#261b39 0%,#493267 57%,#315f55 120%);color:#fff;border:1px solid #ffffff18;border-radius:30px;padding:clamp(30px,5vw,66px);position:relative;overflow:hidden;box-shadow:0 24px 70px #35234f22;margin-bottom:25px;}}
.hero:after{{content:"";position:absolute;width:380px;height:380px;border:1px solid #ffffff20;border-radius:50%;right:-110px;top:-200px;box-shadow:0 0 0 34px #ffffff08,0 0 0 72px #ffffff06,0 0 0 112px #ffffff04;}}
.hero>*{{position:relative;z-index:1;}}.hero-layout{{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(230px,.8fr);gap:24px;align-items:center;}}
.hero-art{{min-height:220px;display:grid;place-items:center;position:relative;}}.hero-art svg{{width:min(100%,350px);height:auto;filter:drop-shadow(0 20px 35px #120b1e55);}}
.hero-orbit{{position:absolute;width:220px;height:220px;border:1px solid #ffffff27;border-radius:50%;animation:masarFloat 9s ease-in-out infinite;}}
@keyframes masarFloat{{0%,100%{{transform:translateY(0) rotate(0)}}50%{{transform:translateY(-9px) rotate(5deg)}}}}
.eyebrow{{display:inline-flex;align-items:center;gap:8px;border:1px solid #ffffff35;background:#ffffff12;border-radius:99px;padding:8px 13px;font-size:11px;letter-spacing:1.1px;font-weight:800;backdrop-filter:blur(8px);}}
.hero-tag{{color:#aee8d5;letter-spacing:2px;font-size:11px;font-weight:800;text-transform:uppercase;}}
.hero h1{{font-size:clamp(31px,4vw,56px);line-height:1.16;font-weight:800;max-width:820px;margin:14px 0;letter-spacing:-1.3px;}}
.hero p{{font-size:clamp(14px,1.4vw,18px);color:#eee8f5;max-width:680px;line-height:1.9;}}
.panel,.metric,.scholarship{{background:rgba(255,255,255,.86);border:1px solid var(--line);border-radius:22px;box-shadow:0 10px 35px #2c21400a;backdrop-filter:blur(12px);}}
.panel{{padding:22px 24px;margin-bottom:13px;}}.metric{{padding:18px 20px;min-height:112px;transition:transform .2s ease,box-shadow .2s ease;}}.metric:hover,.scholarship:hover{{transform:translateY(-3px);box-shadow:0 18px 42px #2c214018;}}
.metric b{{font-size:30px;color:#4b356b;display:block;letter-spacing:-1px;}}.metric span{{font-size:13px;color:var(--muted);}}
.kicker,.section-kicker{{font-size:11px;color:#8a7b9e;font-weight:800;letter-spacing:1.2px;text-transform:uppercase;}}
.scholarship{{padding:20px 22px;margin:12px 0;transition:all .2s ease;}}.pill,.score-chip{{display:inline-flex;align-items:center;border-radius:99px;padding:6px 11px;background:#e9f7f2;color:#18775f;font-size:11px;font-weight:800;}}
.score-chip{{background:#f0eafa;color:#62468a;}}.note{{background:linear-gradient(100deg,#f0eafa,#e8f7f1);border:1px solid #e5e0ed;border-radius:16px;padding:14px 17px;color:#51475e;font-size:13px;}}
.road-wrap{{background:linear-gradient(135deg,#f7f3fc,#edf8f4);border:1px solid #e8e3ef;border-radius:25px;padding:17px;overflow:hidden;}}.road-svg{{width:100%;height:auto;display:block;}}
.station-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;margin-top:15px;}}.station-card{{background:#fff;border:1px solid #e8e3ef;border-radius:19px;padding:16px;min-height:118px;transition:all .2s ease;}}.station-card:hover{{transform:translateY(-3px);box-shadow:0 12px 30px #33234b12;}}.station-card.complete{{border-color:#b9dfd0;background:linear-gradient(145deg,#fff,#f0faf6);}}.station-card.active{{border:2px solid #7052a0;box-shadow:0 10px 25px #7052a01a;}}
.station-num{{width:32px;height:32px;border-radius:11px;display:inline-flex;align-items:center;justify-content:center;background:#eee8f8;color:#5a407e;font-weight:800;margin-bottom:9px;}}
.progress-ring{{width:112px;height:112px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(#24a786 var(--progress),#eeeaf3 0);position:relative;}}.progress-ring:before{{content:"";position:absolute;inset:9px;background:#fff;border-radius:50%;}}.progress-ring strong{{position:relative;font-size:24px;color:#4b356b;}}
div.stButton>button,div.stDownloadButton>button{{border-radius:13px;border:1px solid #e5e0eb;min-height:44px;font-weight:700;transition:all .18s ease;background:#fff;}}div.stButton>button:hover,div.stDownloadButton>button:hover{{border-color:#8b70b1;transform:translateY(-1px);box-shadow:0 8px 20px #35234f12;}}div.stButton>button[kind="primary"]{{background:linear-gradient(105deg,#62458d,#7052a0 55%,#258d75);color:#fff;border:0;box-shadow:0 8px 20px #5a407e28;}}
.stProgress>div>div>div>div{{background:linear-gradient(90deg,#7052a0,#24a786);}}[data-testid="stMetric"]{{background:#fff;padding:13px 15px;border:1px solid var(--line);border-radius:16px;}}
[data-testid="stChatMessage"]{{border:1px solid #e9e4ef;border-radius:18px;background:#fff;padding:13px 16px;}}[data-testid="stChatInput"]{{border-radius:16px;}}
input,textarea,[data-baseweb="select"]>div{{border-radius:12px!important;}}hr{{border-color:#e9e5ef;}}
@media(max-width:760px){{.station-grid{{grid-template-columns:repeat(2,minmax(0,1fr));}}.hero{{padding:27px 22px;border-radius:22px;}}.panel{{padding:16px;}}.hero-layout{{grid-template-columns:1fr;}}.hero-art{{min-height:145px;}}.hero-art svg{{max-width:235px;}}}}
@media(max-width:480px){{.station-grid{{grid-template-columns:1fr;}}.block-container{{padding-left:1rem;padding-right:1rem;}}}}
@media(prefers-reduced-motion:reduce){{*,*::before,*::after{{animation-duration:.01ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important;transition-duration:.01ms!important;}}}}
*:focus-visible{{outline:3px solid #24a786!important;outline-offset:3px!important;}}button,[role='button']{{min-height:42px;}}

/* MASAR FUTURE / 3D visual refresh */
:root{{--ink:#f4f0fb;--muted:#b8adc9;--purple:#a78bfa;--mint:#45e0b1;--line:#ffffff20;}}
.stApp{{background:radial-gradient(ellipse at 82% 3%,#56358a66 0,transparent 31%),radial-gradient(ellipse at 5% 48%,#087b6655 0,transparent 28%),linear-gradient(145deg,#0b0912 0%,#171022 48%,#0c1718 100%);color:#f4f0fb;}}
.stApp:before{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.12;background-image:radial-gradient(#c5a8ff .7px,transparent .7px);background-size:29px 29px;}}
[data-testid="stHeader"]{{background:transparent;}}
[data-testid="stSidebar"]{{background:linear-gradient(165deg,#100b1b 0%,#241638 58%,#103a34 125%);border-right:1px solid #ffffff18;box-shadow:12px 0 50px #0005;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label{{border-radius:13px;margin:3px 0;transition:all .22s ease;}}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{{background:#ffffff14;transform:translateX(3px);}}
[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"]{{background:linear-gradient(100deg,#8b5cf655,#20c99733);border:1px solid #b99aff55;box-shadow:inset 3px 0 #a78bfa,0 8px 25px #0003;}}
.block-container{{max-width:1520px;padding-top:2rem;padding-bottom:3.5rem;position:relative;z-index:1;}}
.hero{{background:radial-gradient(circle at 76% 46%,#20d6a544,transparent 23%),radial-gradient(circle at 18% 5%,#a78bfa66,transparent 35%),linear-gradient(125deg,#160f25 0%,#30204a 52%,#10483e 125%);border:1px solid #ffffff25;border-radius:32px;box-shadow:0 28px 90px #05030b99,inset 0 1px #ffffff24;isolation:isolate;}}
.hero:before{{content:"";position:absolute;inset:0;background:linear-gradient(115deg,transparent 30%,#ffffff0c 48%,transparent 66%);transform:translateX(-100%);animation:masarSweep 9s ease-in-out infinite;z-index:-1;}}
@keyframes masarSweep{{0%,55%{{transform:translateX(-100%)}}85%,100%{{transform:translateX(100%)}}}}
.hero-art{{perspective:900px;min-height:250px;}}.hero-art svg{{filter:drop-shadow(0 25px 42px #05030bcc);animation:masarFloat 7s ease-in-out infinite;transform-style:preserve-3d;}}
.hero-orbit{{width:230px;height:230px;border:1px solid #7ef5d677;box-shadow:0 0 28px #37e6b322,inset 0 0 26px #37e6b322;transform:rotateX(68deg) rotateZ(-22deg);animation:masarOrbit 18s linear infinite;}}
.hero-orbit:before,.hero-orbit:after{{content:"";position:absolute;width:9px;height:9px;border-radius:50%;background:#8fffe0;box-shadow:0 0 18px #5bffcf;top:18px;left:30px;}}
.hero-orbit:after{{top:auto;left:auto;right:25px;bottom:30px;background:#c4a7ff;box-shadow:0 0 18px #b58cff;}}
@keyframes masarFloat{{0%,100%{{transform:translateY(0) rotateY(-8deg)}}50%{{transform:translateY(-13px) rotateY(8deg)}}}}@keyframes masarOrbit{{to{{transform:rotateX(68deg) rotateZ(338deg)}}}}
.hero h1{{text-shadow:0 5px 30px #0005;}}.hero p{{color:#e7dff3;}}
.panel,.metric,.scholarship{{background:linear-gradient(145deg,#ffffff14,#ffffff07);border:1px solid #ffffff22;border-radius:23px;box-shadow:0 15px 45px #05030b55,inset 0 1px #ffffff12;backdrop-filter:blur(18px);color:#f4f0fb;}}
.panel p{{color:#c9bfd7;}}.metric{{transition:transform .25s ease,box-shadow .25s ease,border-color .25s ease;}}.metric:hover,.scholarship:hover{{transform:translateY(-5px);border-color:#a78bfa77;box-shadow:0 22px 55px #05030b80,0 0 28px #8b5cf622;}}
.metric b{{color:#aef8df;text-shadow:0 0 22px #3ce1b044;}}.metric span{{color:#c6bbd4;}}
.kicker,.section-kicker{{color:#bda7e8;}}.pill{{background:#143e35;color:#8af0ce;border:1px solid #4be0b333;}}.score-chip{{background:#332449;color:#d8c4ff;border:1px solid #b99aff33;}}
.note{{background:linear-gradient(100deg,#2a1d3d,#143a34);border:1px solid #ffffff22;color:#e6dff0;box-shadow:0 10px 30px #0003;}}
.road-wrap{{background:linear-gradient(135deg,#20172f,#12332e);border:1px solid #ffffff20;box-shadow:0 18px 45px #0004;}}
.station-card{{background:linear-gradient(145deg,#ffffff14,#ffffff07);border:1px solid #ffffff22;}}.station-card.complete{{border-color:#45e0b166;background:linear-gradient(145deg,#17483d99,#ffffff08);}}.station-card.active{{border:1px solid #b99aff;box-shadow:0 0 0 1px #b99aff44,0 12px 35px #0005;}}
.station-num{{background:#3b2b52;color:#d8c4ff;}}.progress-ring{{background:conic-gradient(#45e0b1 var(--progress),#3a3047 0);box-shadow:0 0 32px #45e0b122;}}.progress-ring:before{{background:#1b1427;}}.progress-ring strong{{color:#aef8df;}}
div.stButton>button,div.stDownloadButton>button{{border:1px solid #ffffff28;background:linear-gradient(145deg,#ffffff18,#ffffff08);color:#f6f0ff;box-shadow:0 7px 20px #0003,inset 0 1px #ffffff15;}}div.stButton>button:hover,div.stDownloadButton>button:hover{{border-color:#a78bfa;transform:translateY(-2px);box-shadow:0 12px 28px #0005,0 0 20px #a78bfa22;}}div.stButton>button[kind="primary"]{{background:linear-gradient(110deg,#7651b6,#9369d4 48%,#168c70);border:1px solid #ffffff35;box-shadow:0 10px 28px #754cb655,inset 0 1px #ffffff35;}}
[data-testid="stMetric"]{{background:linear-gradient(145deg,#ffffff14,#ffffff07);border:1px solid #ffffff22;color:#f4f0fb;}}[data-testid="stChatMessage"]{{border:1px solid #ffffff22;background:linear-gradient(145deg,#ffffff14,#ffffff08);color:#f4f0fb;}}
input,textarea,[data-baseweb="select"]>div{{background-color:#21182f!important;color:#f5efff!important;border-color:#ffffff28!important;}}[data-testid="stMarkdownContainer"]{{color:#eee7f7;}}[data-testid="stCaptionContainer"]{{color:#b8adc9!important;}}hr{{border-color:#ffffff1e;}}
@media(max-width:760px){{.hero-layout{{grid-template-columns:1fr;}}.hero-art{{min-height:165px;}}.hero-art svg{{max-width:245px;}}.hero{{padding:27px 22px;border-radius:23px;}}}}
@media(prefers-reduced-motion:reduce){{*,*::before,*::after{{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;}}}}
*:focus-visible{{outline:3px solid #45e0b1!important;outline-offset:3px!important;}}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def get_catalog():
    return load_scholarships(DATA_PATH)

try:
    catalog = get_catalog()
except Exception as exc:
    st.error(f"Catalog load failed: {exc}")
    st.stop()

required_cols = {"scholarship_id", "scholarship_name", "country", "university", "study_level", "eligible_degrees", "eligible_majors"}
missing_cols = required_cols - set(catalog.columns)
if missing_cols:
    st.error("Missing required catalog columns: " + ", ".join(sorted(missing_cols)))
    st.stop()

# Explicitly label every current record as demo data; no synthetic URL is
# represented as an official application destination.
if "verification_status" not in catalog:
    catalog["verification_status"] = "Demo"
if "source" not in catalog:
    catalog["source"] = "MASAR synthetic demo dataset"
if "last_updated" not in catalog:
    catalog["last_updated"] = None

records = catalog.to_dict(orient="records")
profile = st.session_state.profile or None
if profile:
    similarities = similarity_scores(profile, records)
    matches = []
    for item, sim in zip(records, similarities):
        check = evaluate(profile, item)
        preferred = profile.get("target_country", "Any") in ("Any", item.get("country"))
        matches.append({**item, **check, "ai_similarity": sim, "country_preference": preferred})
    order = {"Eligible": 0, "Needs Information": 1, "Not Eligible": 2}
    matches.sort(key=lambda x: (order[x["status"]], not x["country_preference"], -x["rule_score"], -x["ai_similarity"]))
else:
    matches = []

def pct_profile(p):
    if not p:
        return 0
    # Optional language test scores do not block profile completion.
    checks = {
        "full_name": bool(str(p.get("full_name", "")).strip()),
        "target_country": bool(p.get("target_country")),
        "degree_level": bool(p.get("degree_level")),
        "preferred_study_level": bool(p.get("preferred_study_level")),
        "major": bool(str(p.get("major", "")).strip()),
        "interests": bool(str(p.get("interests", "")).strip()),
        "gpa": p.get("gpa") is not None and p.get("gpa") != "",
        "gpa_scale": bool(p.get("gpa_scale")),
        "english_level": bool(p.get("english_level")),
    }
    return round(sum(checks.values()) / len(checks) * 100)

def money_or_unknown(value):
    return value if value not in (None, "", "nan") else tr("unknown")

def get_by_id(sid):
    return next((x for x in records if str(x.get("scholarship_id")) == str(sid)), None)

def status_label(status):
    mapping = {
        "Eligible": "مستوفٍ مبدئياً" if rtl else "Potentially eligible",
        "Needs Information": "تحتاج معلومات" if rtl else "Needs information",
        "Not Eligible": "غير مستوفٍ" if rtl else "Not eligible",
    }
    return mapping.get(status, status)

def localize_reason(reason):
    if rtl:
        return reason
    replacements = {
        "المؤهل الدراسي غير محدد": "Current qualification is missing",
        "المؤهلات المقبولة غير موضحة في بيانات المنحة": "Accepted qualifications are not specified in this scholarship record",
        "المنحة لا تقيّد المؤهل وفق البيانات المسجلة": "The recorded data does not restrict the current qualification",
        "المؤهل الدراسي متوافق": "Current qualification matches the recorded requirement",
        "المرحلة الدراسية المطلوبة غير محددة": "Target study level is missing",
        "المرحلة الدراسية للمنحة غير موضحة": "Scholarship study level is not specified",
        "المرحلة الدراسية متوافقة": "Target study level matches",
        "التخصص غير محدد": "Major is missing",
        "التخصصات المقبولة غير موضحة في بيانات المنحة": "Accepted majors are not specified in this scholarship record",
        "المنحة تقبل جميع التخصصات بحسب البيانات المسجلة": "The recorded data indicates that all majors are accepted",
        "التخصص متوافق أو قريب من أحد التخصصات المقبولة": "Major matches or is closely related to a listed field",
        "المعدل يحقق الحد الأدنى المسجل": "GPA meets the recorded minimum",
        "المعدل أو الحد الأدنى المطلوب غير متوفر بصيغة قابلة للتحقق": "GPA or required minimum is unavailable in a verifiable numeric format",
        "مقياس المعدل غير محدد لدى الطالب أو المنحة": "GPA scale is missing from the student profile or scholarship record",
        "لا يوجد اختبار لغة محدد في بيانات المنحة": "No language test is specified in the scholarship record",
        "متطلب اللغة مستوفى وفق الدرجة المسجلة": "Language requirement is met according to the recorded score",
        "نوع اختبار اللغة موجود لكن الحد الأدنى للدرجة غير موضح": "A language test is listed, but its minimum score is not specified",
        "درجة اختبار اللغة غير صالحة": "Language test score is invalid",
        "درجة اختبار اللغة أو الحد الأدنى غير صالح": "Language test score or minimum is invalid",
    }
    for ar, en in replacements.items():
        if reason == ar:
            return en
    patterns = [
        ("المؤهل الحالي (", "Current qualification ("),
        (") غير مدرج ضمن المؤهلات المقبولة", ") is not among the accepted qualifications"),
        ("المرحلة الدراسية المطلوبة غير متوافقة", "Target study level does not match"),
        ("التخصص (", "Major ("),
        (") لا يطابق التخصصات المسجلة للمنحة", ") does not match the majors listed for this scholarship"),
        ("المعدل (", "GPA ("),
        (") أقل من الحد الأدنى (", ") is below the required minimum ("),
        ("مقياس المعدل مختلف (", "GPA scales differ ("),
        ("؛ يلزم تحويل موثوق قبل الحكم", "; a reliable conversion is required before comparison"),
        ("نتيجة اختبار ", "Result for test "),
        (" غير متوفرة", " is not available"),
        ("الاختبار المطلوب ", "Required test is "),
        (" بينما المسجل ", " while the profile lists "),
        ("درجة ", "Score for "),
        (" أقل من الحد الأدنى (", " is below the minimum ("),
    ]
    translated = reason
    for old, new in patterns:
        translated = translated.replace(old, new)
    return translated

def scholarship_card(item, match=None):
    sid = str(item.get("scholarship_id"))
    saved = sid in st.session_state.saved_ids
    st.markdown('<div class="scholarship">', unsafe_allow_html=True)
    top1, top2 = st.columns([4, 1])
    with top1:
        st.markdown(f"### {html.escape(str(item.get('scholarship_name') or tr('unknown')))}")
        st.caption(f"{item.get('university') or tr('unknown')} · {item.get('country') or tr('unknown')} · {item.get('study_level') or tr('unknown')}")
    with top2:
        safe_status = html.escape(str(item.get('verification_status', 'Demo')))
        st.markdown(f"<span class='pill'>{safe_status}</span>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.caption(("التمويل" if rtl else "Funding")); c1.write(money_or_unknown(item.get("funding_type")))
    c2.caption(tr("deadline")); c2.write(money_or_unknown(item.get("deadline")))
    c3.caption(tr("major_filter")); c3.write(", ".join(item.get("eligible_majors") or [])[:90] or tr("unknown"))
    if match:
        st.write(f"**{status_label(match['status'])}** · {tr('passed')}: {match['checks_passed']}")
        st.markdown(f"<span class='score-chip'>{tr('match_score')}: {match['ai_similarity']}%</span>", unsafe_allow_html=True)
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button(tr("unsave") if saved else tr("save"), key=f"save_{sid}", use_container_width=True):
            if saved: st.session_state.saved_ids.remove(sid)
            else: st.session_state.saved_ids.append(sid)
            st.rerun()
    with b2:
        if st.button(tr("details"), key=f"detail_{sid}", use_container_width=True):
            st.session_state.selected_id = sid
            st.session_state.journey_scholarship_id = sid
            st.session_state.journey_return_station = None
            request_navigation(4)
    with b3:
        if st.button(tr("add_compare"), key=f"compare_{sid}", use_container_width=True):
            if sid not in st.session_state.compare_ids:
                st.session_state.compare_ids.append(sid)
            st.toast("Added to comparison" if not rtl else "أُضيفت للمقارنة")
    st.markdown('</div>', unsafe_allow_html=True)

def render_details(item):
    return_station = st.session_state.get("journey_return_station")
    if return_station in (3, 4):
        return_label = "Return to journey checklist" if not rtl else "العودة إلى قائمة مهام الرحلة"
        if st.button(return_label, key="return_to_journey", use_container_width=False):
            st.session_state.journey_station = int(return_station)
            st.session_state.journey_return_station = None
            request_navigation(5)
    st.title(str(item.get('scholarship_name') or tr('unknown')))
    st.caption(f"{item.get('university')} · {item.get('country')} · {item.get('study_level')}")
    if str(item.get("verification_status", "Demo")).lower() in ("demo", "unverified", "غير متحقق"):
        st.warning(tr("not_demo"))
    cols = st.columns(3)
    cols[0].metric(tr("funding"), money_or_unknown(item.get("funding_type")))
    cols[1].metric(tr("deadline"), money_or_unknown(item.get("deadline")))
    cols[2].metric(tr("verification"), item.get("verification_status", "Demo"))
    st.markdown(f"### {tr('overview')}")
    st.write(money_or_unknown(item.get("description")))
    st.markdown(f"### {tr('requirements')}")
    rows = [
        (term("Eligible degrees", "المؤهلات المقبولة"), item.get("eligible_degrees")),
        (term("Eligible majors", "التخصصات المقبولة"), item.get("eligible_majors")),
        (term("Minimum GPA", "الحد الأدنى للمعدل"), item.get("min_gpa")),
        (term("GPA scale", "مقياس المعدل"), item.get("gpa_scale")),
        (term("Language test", "اختبار اللغة"), item.get("english_test")),
        (term("Minimum language score", "الحد الأدنى لدرجة اللغة"), item.get("min_english_score")),
    ]
    for label, val in rows:
        st.write(f"**{label}:** {', '.join(map(str,val)) if isinstance(val,list) else money_or_unknown(val)}")
    st.markdown(f"### {tr('funding_details')}")
    for label, key in [(term("Tuition coverage", "تغطية الرسوم الدراسية"), "tuition_coverage"), (term("Living allowance", "بدل المعيشة"), "living_allowance"), (term("Application fee", "رسوم التقديم"), "application_fee"), (term("Duration (years)", "المدة (بالسنوات)"), "duration_years")]:
        st.write(f"**{label}:** {money_or_unknown(item.get(key))}")
    st.markdown(f"### {tr('documents')}")
    docs = item.get("required_documents") or []
    st.write(", ".join(map(str, docs)) if docs else tr("unknown"))
    # Reaching the document list from the document-preparation station is a
    # verifiable action, so complete that specific task automatically.
    if return_station == 3:
        mark_journey_task(str(item.get("scholarship_id")), 6, True)
    st.markdown(f"### {tr('source')} & {tr('updated')}")
    st.write(f"{money_or_unknown(item.get('source'))} · {money_or_unknown(item.get('last_updated'))}")
    url = item.get("application_url")
    if is_verified_https_url(url, item.get("verification_status", "Demo")):
        st.markdown(f"[{tr('official')}]({url})")
    else:
        st.info("No verified official application URL is available for this demo record." if not rtl else "لا يتوفر رابط تقديم رسمي متحقق لهذا السجل التجريبي.")
    if profile:
        match = next((x for x in matches if str(x["scholarship_id"]) == str(item["scholarship_id"])), None)
        if match:
            st.markdown(f"### {tr('why')}")
            mark_journey_task(str(item.get("scholarship_id")), 3, True)
            st.write(f"**{status_label(match['status'])}**")
            for title, arr in [(tr("passed"), match["reasons"]), (tr("failed"), match["failed"]), (tr("missing"), match["missing"])]:
                if arr:
                    st.markdown(f"**{title}**")
                    for reason in arr: st.write("• " + localize_reason(reason))

def profile_wizard():
    steps = [tr("personal"), tr("education"), tr("field"), tr("grades"), tr("language"), tr("review")]
    p = st.session_state.profile
    idx = st.session_state.profile_step
    st.markdown(f"### {tr('profile')} · {tr('step')} {idx+1}/6")
    st.progress((idx+1)/6)
    st.caption(tr("profile_intro"))
    with st.form(f"profile_step_{idx}"):
        if idx == 0:
            name = st.text_input(tr("full_name"), value=p.get("full_name", ""))
            country = st.selectbox(tr("target_country"), ["Any"] + sorted(catalog.country.dropna().astype(str).unique().tolist()), index=(["Any"] + sorted(catalog.country.dropna().astype(str).unique().tolist())).index(p.get("target_country", "Any")) if p.get("target_country", "Any") in (["Any"] + sorted(catalog.country.dropna().astype(str).unique().tolist())) else 0)
        elif idx == 1:
            degrees = ["High School", "Diploma", "Bachelor", "Master", "PhD"]
            current = st.selectbox(tr("current_degree"), degrees, index=degrees.index(p.get("degree_level")) if p.get("degree_level") in degrees else 2)
            targets = ["Bachelor", "Master", "PhD"]
            target = st.selectbox(tr("target_degree"), targets, index=targets.index(p.get("preferred_study_level")) if p.get("preferred_study_level") in targets else 1)
        elif idx == 2:
            major = st.text_input(tr("major"), value=p.get("major", ""), placeholder="e.g. Computer Science")
            interests = st.text_area(tr("interests"), value=p.get("interests", ""))
        elif idx == 3:
            scales = ["4.0", "5.0", "100"]
            scale = st.selectbox(tr("scale"), scales, index=scales.index(str(p.get("gpa_scale", "4.0"))) if str(p.get("gpa_scale", "4.0")) in scales else 0)
            max_gpa = {"4.0": 4.0, "5.0": 5.0, "100": 100.0}[scale]
            gpa = st.number_input(tr("gpa"), min_value=0.0, max_value=max_gpa, value=min(float(p.get("gpa", 0) or 0), max_gpa), step=0.05 if scale != "100" else 1.0)
        elif idx == 4:
            levels = ["Beginner", "Intermediate", "Advanced"]
            english = st.selectbox(tr("english_level"), levels, index=levels.index(p.get("english_level")) if p.get("english_level") in levels else 1)
            tests = ["", "IELTS", "TOEFL", "Duolingo English Test", "Other"]
            test = st.selectbox(tr("test"), tests, index=tests.index(p.get("english_test", "")) if p.get("english_test", "") in tests else 0)
            if test:
                score_max = {"IELTS": 9.0, "TOEFL": 120.0, "Duolingo English Test": 160.0}.get(test, 1000.0)
                score = st.number_input(tr("score"), min_value=0.0, max_value=score_max, value=min(float(p.get("english_score") or 0), score_max), step=0.5)
            else:
                score = 0.0
                st.caption("Select a language test to enter a score." if not rtl else "اختر اختبار اللغة لإدخال الدرجة.")
        else:
            st.write(f"**{tr('full_name')}:** {p.get('full_name','—')}")
            st.write(f"**{tr('major')}:** {p.get('major','—')}")
            st.write(f"**{tr('current_degree')}:** {p.get('degree_level','—')} → {p.get('preferred_study_level','—')}")
            st.write(f"**{tr('gpa')}:** {p.get('gpa','—')} / {p.get('gpa_scale','—')}")
            st.write(f"**{tr('test')}:** {p.get('english_test') or '—'} {p.get('english_score') or ''}")
            st.info(tr("not_auth"))
        left, right = st.columns(2)
        with left:
            back = st.form_submit_button(tr("back"), disabled=idx == 0, use_container_width=True)
        with right:
            label = tr("save_profile") if idx == 5 else tr("next")
            forward = st.form_submit_button(label, type="primary", use_container_width=True)
    if back:
        st.session_state.profile_step = max(0, idx-1)
        st.rerun()
    if forward:
        if idx == 0:
            if not name.strip():
                st.error("Name is required" if not rtl else "الاسم مطلوب.")
                return
            p.update({"full_name": name.strip(), "target_country": country})
        elif idx == 1:
            p.update({"degree_level": current, "preferred_study_level": target})
        elif idx == 2:
            if not major.strip():
                st.error("Major is required" if not rtl else "التخصص مطلوب.")
                return
            p.update({"major": major.strip(), "interests": interests.strip()})
        elif idx == 3:
            p.update({"gpa": float(gpa), "gpa_scale": scale})
        elif idx == 4:
            p.update({"english_level": english, "english_test": test, "english_score": float(score) if test and score > 0 else None})
            language_errors = validate_student({**p, "full_name": p.get("full_name") or "Student", "major": p.get("major") or "Undeclared"})
            language_errors = [e for e in language_errors if "درجة اختبار اللغة" in e or "درجة IELTS" in e or "درجة TOEFL" in e or "درجة Duolingo" in e]
            if language_errors:
                for error in language_errors:
                    st.error(error)
                return
        else:
            validation_errors = validate_student(p)
            if validation_errors:
                for error in validation_errors:
                    st.error(error if rtl else {
                        "اسم الطالب مطلوب.": "Full name is required.",
                        "التخصص مطلوب.": "Major is required.",
                        "مقياس المعدل غير معروف.": "Choose a supported GPA scale.",
                        "أدخلي معدلًا رقميًا صحيحًا.": "Enter a valid numeric GPA.",
                    }.get(error, error))
                return
            st.session_state.profile = p
            st.session_state.profile_step = 0
            st.session_state.profile_saved_notice = True
            request_navigation(3)
            return
        st.session_state.profile = p
        st.session_state.profile_step = min(5, idx+1)
        st.rerun()

def sync_journey_task(scholarship_id, task_id):
    key = f"{scholarship_id}:{task_id}"
    widget_key = f"journey_{scholarship_id}_{task_id}"
    progress = dict(st.session_state.get("journey_done", {}))
    progress[key] = bool(st.session_state.get(widget_key, False))
    st.session_state.journey_done = progress

def workspace_payload():
    return build_workspace(
        profile=st.session_state.profile,
        saved_ids=st.session_state.saved_ids,
        compare_ids=st.session_state.compare_ids,
        journey_done=st.session_state.journey_done,
        application_status=st.session_state.application_status,
        journey_scholarship_id=st.session_state.journey_scholarship_id,
        chat=st.session_state.chat,
    )

def restore_workspace(raw_bytes):
    """Restore a size-limited, versioned and allow-listed JSON workspace."""
    valid_ids = {str(row.get("scholarship_id")) for row in records}
    restored = sanitize_workspace(raw_bytes, valid_ids)
    if restored is None:
        return False
    for key, value in restored.items():
        st.session_state[key] = value
    st.session_state.profile_step = 0
    return True

# Sidebar and language control
with st.sidebar:
    st.markdown("<div style='padding:12px 8px 6px'><div style='font-size:23px;font-weight:850;letter-spacing:-.8px'>MASAR<span style='color:#69d5b4'>.</span></div><div style='font-size:10px;letter-spacing:1.5px;color:#c9bdd8;font-weight:700'>SCHOLARSHIP INTELLIGENCE</div></div>", unsafe_allow_html=True)
    st.caption("✦ " + ("مساعدك الذكي" if rtl else "Your intelligent companion"))
    language = st.selectbox("Language / اللغة", ["العربية", "English"], index=0 if rtl else 1)
    new_lang = "ar" if language == "العربية" else "en"
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        st.session_state.pending_nav_index = None
        st.session_state.nav_page = TEXT[new_lang]["nav"][0]
        st.rerun()
    st.divider()
    # Apply queued navigation BEFORE st.radio creates the keyed widget.
    pending_index = st.session_state.pop("pending_nav_index", None)
    if pending_index is not None:
        try:
            pending_index = int(pending_index)
        except (TypeError, ValueError):
            pending_index = None
        if pending_index is not None and 0 <= pending_index < len(tr("nav")):
            st.session_state.nav_page = tr("nav")[pending_index]
    if st.session_state.nav_page not in tr("nav"):
        st.session_state.nav_page = tr("nav")[0]
    page = st.radio("Navigate" if not rtl else "التنقل", tr("nav"), key="nav_page", label_visibility="collapsed")
    st.divider()
    active_sidebar_provider = provider_status()
    provider_label = (
        "● نموذج الذكاء السحابي مهيأ" if active_sidebar_provider in {"groq", "gemini"} and rtl else
        "● Cloud AI configured" if active_sidebar_provider in {"groq", "gemini"} else
        "● نموذج محلي متصل" if active_sidebar_provider == "ollama" and rtl else
        "● Local language model connected" if active_sidebar_provider == "ollama" else
        "○ لم يتم تفعيل نموذج المحادثة" if rtl else
        "○ Generative model not configured"
    )
    st.markdown("<div style='padding:10px 12px;border:1px solid #ffffff20;border-radius:13px;background:#ffffff0c;font-size:12px'>" + provider_label + "</div>", unsafe_allow_html=True)
    st.caption(f"{len(catalog)} {'سجلاً تجريبياً' if rtl else 'demo records'}")
    st.caption(term("No live provider verification", "لا يوجد تحقق مباشر من الجهات المانحة"))
    st.caption(tr("not_auth"))
    st.divider()
    st.caption(tr("backup_help"))
    st.download_button(tr("backup"), json.dumps(workspace_payload(), ensure_ascii=False, indent=2),
                       file_name="masar_workspace_backup.json", mime="application/json", use_container_width=True)
    uploaded_backup = st.file_uploader(tr("restore"), type=["json"], key="workspace_restore_upload")
    if uploaded_backup is not None:
        digest = hashlib.sha256(uploaded_backup.getvalue()).hexdigest()
        if st.session_state.get("restored_backup_digest") != digest:
            if restore_workspace(uploaded_backup.getvalue()):
                st.session_state.restored_backup_digest = digest
                st.success(tr("restore_success"))
                st.rerun()
            else:
                st.error(tr("restore_error"))

# RTL/LTR is set at the page level; individual controls remain native Streamlit.
if rtl:
    st.markdown("<style>.block-container{text-align:right;} [data-testid='stMarkdownContainer']{direction:rtl;} .stSelectbox,.stTextInput,.stTextArea{direction:rtl;}</style>", unsafe_allow_html=True)

if page == tr("nav")[0]:
    hero_dir = "rtl" if rtl else "ltr"
    hero_art = """<div class='hero-art' aria-hidden='true'><div class='hero-orbit'></div><svg viewBox='0 0 360 280' xmlns='http://www.w3.org/2000/svg' role='presentation'><defs><radialGradient id='masarCore' cx='35%' cy='28%'><stop stop-color='#e8fff8'/><stop offset='.22' stop-color='#8cf5d5'/><stop offset='.58' stop-color='#35bda0'/><stop offset='1' stop-color='#31517b'/></radialGradient><linearGradient id='masarRing' x1='0' x2='1'><stop stop-color='#b99aff'/><stop offset='.5' stop-color='#e7dcff'/><stop offset='1' stop-color='#48f0c0'/></linearGradient><filter id='masarGlow'><feGaussianBlur stdDeviation='7' result='b'/><feMerge><feMergeNode in='b'/><feMergeNode in='SourceGraphic'/></feMerge></filter></defs><ellipse cx='180' cy='145' rx='118' ry='44' fill='none' stroke='url(#masarRing)' stroke-width='2.5' transform='rotate(-24 180 145)' opacity='.9'/><ellipse cx='180' cy='145' rx='108' ry='53' fill='none' stroke='#a78bfa' stroke-width='1.5' transform='rotate(48 180 145)' opacity='.7'/><circle cx='180' cy='137' r='66' fill='#49e3bc' opacity='.13' filter='url(#masarGlow)'/><circle cx='180' cy='137' r='53' fill='url(#masarCore)' stroke='#d5fff3' stroke-width='2' filter='url(#masarGlow)'/><path d='M148 137 Q180 91 212 137 Q180 183 148 137Z' fill='#e9fff8' opacity='.22'/><path d='M180 84V190 M127 137H233 M143 100L217 174 M217 100L143 174' stroke='#eafffa' stroke-width='1.2' opacity='.48'/><circle cx='180' cy='137' r='13' fill='#f4fffc' opacity='.9'/><circle cx='75' cy='91' r='6' fill='#b99aff' filter='url(#masarGlow)'/><circle cx='281' cy='184' r='7' fill='#69f5cc' filter='url(#masarGlow)'/><circle cx='260' cy='67' r='4' fill='#fff' filter='url(#masarGlow)'/><path d='M75 91L126 112 M233 158L281 184 M215 99L260 67' stroke='#b7fce8' stroke-width='1' stroke-dasharray='3 6' opacity='.7'/><rect x='35' y='220' width='104' height='28' rx='14' fill='#ffffff14' stroke='#ffffff45'/><text x='87' y='238' text-anchor='middle' fill='#eafff8' font-size='10' font-weight='700'>SMART MATCH</text><rect x='222' y='220' width='104' height='28' rx='14' fill='#ffffff14' stroke='#ffffff45'/><text x='274' y='238' text-anchor='middle' fill='#eafff8' font-size='10' font-weight='700'>YOUR FUTURE</text></svg></div>"""
    st.markdown(f"<section class='hero'><div class='hero-layout' dir='{hero_dir}'><div><div class='eyebrow'>✦ {tr('tag')}</div><h1>{tr('hero')}</h1><p>{tr('subhero')}</p></div>{hero_art}</div></section>", unsafe_allow_html=True)
    st.markdown(f"<div class='note'>ⓘ {tr('demo')} {tr('catalog_notice')}</div>", unsafe_allow_html=True)
    cta1, cta2 = st.columns(2)
    with cta1:
        if st.button(tr("explore"), type="primary", use_container_width=True):
            request_navigation(2)
    with cta2:
        if st.button(tr("build"), use_container_width=True):
            request_navigation(1)
    st.write("")
    a,b,c,d = st.columns(4)
    for col, val, label in [(a,len(catalog),tr("count")),(b,catalog.country.nunique(),tr("countries")),(c,sum(x["status"]=="Eligible" for x in matches),tr("eligible")),(d,len(st.session_state.saved_ids),tr("saved"))]:
        with col: st.markdown(f"<div class='metric'><span>{label}</span><b>{val}</b></div>", unsafe_allow_html=True)
    left,right = st.columns([1.35,1])
    with left:
        st.markdown(f"### {tr('home')}")
        st.caption(term("A focused overview of your current workspace", "ملخص واضح لحالة مساحة عملك الحالية"))
        st.markdown(f"<div class='panel'><div class='kicker'>01 · DISCOVER</div><h3>{tr('discover')}</h3><p>{'Search a demo catalog with filters for country, degree and funding.' if not rtl else 'ابحث في دليل تجريبي باستخدام الدولة والمرحلة ونوع التمويل.'}</p></div>", unsafe_allow_html=True)
        st.markdown(f"<div class='panel'><div class='kicker'>02 · UNDERSTAND</div><h3>{tr('matches')}</h3><p>{'Review eligibility evidence and missing information.' if not rtl else 'راجع شروط الأهلية والمعلومات التي تحتاج إلى تحقق.'}</p></div>", unsafe_allow_html=True)
        st.markdown(f"<div class='panel'><div class='kicker'>03 · MOVE FORWARD</div><h3>{tr('journey')}</h3><p>{'Turn your chosen opportunity into an actionable preparation plan.' if not rtl else 'حوّل الفرصة المختارة إلى خطة تحضير قابلة للمتابعة.'}</p></div>", unsafe_allow_html=True)
    with right:
        st.markdown(f"### {tr('start')}")
        if profile:
            st.success(f"{tr('welcome')}, {profile.get('full_name')} · {tr('profile_saved')}")
            completion = pct_profile(profile)
            st.markdown(f"<div style='display:flex;align-items:center;gap:18px;margin:14px 0 18px'><div class='progress-ring' style='--progress:{completion*3.6}deg'><strong>{completion}%</strong></div><div><div class='section-kicker'>{tr('completion')}</div><b>{tr('profile_saved')}</b><p style='color:#756b7d;font-size:13px'>{tr('continue_journey')}</p></div></div>", unsafe_allow_html=True)
            if matches:
                st.metric(tr("eligible"), sum(x["status"] == "Eligible" for x in matches))
        else:
            st.info(tr("profile_needed"))
            st.markdown("<div class='progress-ring' style='--progress:0deg'><strong>0%</strong></div>", unsafe_allow_html=True)
        st.markdown(f"**{tr('deadline')}:**")
        dates = pd.to_datetime(catalog["deadline"], errors="coerce").dropna()
        future = dates[dates >= pd.Timestamp(date.today())]
        st.write(future.min().date().isoformat() if not future.empty else tr("no_deadline"))
        st.markdown(f"<div class='note'>{tr('not_auth')}</div>", unsafe_allow_html=True)
    st.divider()
    st.markdown("### " + ("انتقل مباشرة" if rtl else "Jump back in"))
    quick = st.columns(4)
    quick_routes = [(1, "الملف الأكاديمي" if rtl else "Profile"), (2, "اكتشاف المنح" if rtl else "Discover"), (5, "رحلتي" if rtl else "Journey"), (8, "مساعد MASAR" if rtl else "AI assistant")]
    for col, (route_index, label) in zip(quick, quick_routes):
        with col:
            if st.button(label, key=f"quick_route_{route_index}", use_container_width=True):
                request_navigation(route_index)
    if matches:
        st.divider()
        st.markdown(f"### {tr('top_matches')}")
        for recommendation in [x for x in matches if x["status"] != "Not Eligible"][:2]:
            scholarship_card(recommendation, recommendation)

elif page == tr("nav")[1]:
    st.markdown(f"## {tr('profile')}")
    profile_wizard()
    if profile:
        st.divider()
        if st.button(tr("logout_clear")):
            st.session_state.profile = {}
            st.session_state.profile_step = 0
            st.rerun()
        st.download_button("Download profile JSON" if not rtl else "تنزيل نسخة الملف JSON", json.dumps(profile, ensure_ascii=False, indent=2), "masar_profile.json", "application/json")

elif page == tr("nav")[2]:
    st.markdown(f"## {tr('discover')}")
    q = st.text_input(tr("search"))
    c1,c2,c3,c4 = st.columns(4)
    countries = [tr("any")] + sorted(catalog.country.dropna().astype(str).unique().tolist())
    degrees = [tr("any")] + sorted(catalog.study_level.dropna().astype(str).unique().tolist())
    funds = [tr("any")] + sorted(catalog.funding_type.dropna().astype(str).unique().tolist())
    majors = [tr("all_fields")] + sorted({m for vals in catalog.eligible_majors for m in (vals or [])})
    with c1: country = st.selectbox(tr("country"), countries)
    with c2: degree = st.selectbox(tr("degree"), degrees)
    with c3: funding = st.selectbox(tr("funding"), funds)
    with c4: major = st.selectbox(tr("major_filter"), majors)
    deadline_filter = st.selectbox(tr("deadline_filter"), [tr("any"), tr("upcoming"), tr("expired"), tr("undated")])
    sort = st.selectbox(tr("sort"), [tr("name"), tr("soon"), tr("relevance")])
    view = catalog.copy()
    if q:
        view = view[view.astype(str).apply(lambda row: row.str.contains(q, case=False, na=False, regex=False).any(), axis=1)]
    if country != tr("any"): view = view[view.country == country]
    if degree != tr("any"): view = view[view.study_level == degree]
    if funding != tr("any"): view = view[view.funding_type == funding]
    if major != tr("all_fields"): view = view[view.eligible_majors.apply(lambda arr: major in (arr or []))]
    parsed_deadlines = pd.to_datetime(view.deadline, errors="coerce")
    today = pd.Timestamp(date.today())
    if deadline_filter == tr("upcoming"):
        view = view[parsed_deadlines >= today]
    elif deadline_filter == tr("expired"):
        view = view[parsed_deadlines < today]
    elif deadline_filter == tr("undated"):
        view = view[parsed_deadlines.isna()]
    if sort == tr("name"): view = view.sort_values("scholarship_name")
    elif sort == tr("soon"): view = view.assign(_date=pd.to_datetime(view.deadline, errors="coerce")).sort_values("_date", na_position="last").drop(columns="_date")
    elif profile:
        rank = {str(x["scholarship_id"]): i for i,x in enumerate(matches)}
        view = view.assign(_rank=view.scholarship_id.astype(str).map(rank)).sort_values("_rank").drop(columns="_rank")
    discovery_used = bool(
        q.strip()
        or country != tr("any")
        or degree != tr("any")
        or funding != tr("any")
        or major != tr("all_fields")
        or deadline_filter != tr("any")
    )
    if discovery_used and st.session_state.get("journey_scholarship_id"):
        mark_journey_task(st.session_state.journey_scholarship_id, 2, True)
    st.caption(f"{len(view)} {tr('results')}")
    if view.empty: st.info(tr("no_results"))
    else:
        lookup = {str(x["scholarship_id"]): x for x in matches}
        for item in view.to_dict(orient="records"):
            scholarship_card(item, lookup.get(str(item["scholarship_id"])))

elif page == tr("nav")[3]:
    if st.session_state.get("profile_saved_notice"):
        st.success(tr("save_profile_success"))
        st.session_state.profile_saved_notice = False
    st.markdown(f"## {tr('matches_title')}")
    st.caption(tr("explain"))
    if not profile: st.info(tr("no_profile"))
    else:
        c1,c2,c3 = st.columns(3)
        c1.metric(tr("passed"), sum(x["status"]=="Eligible" for x in matches))
        c2.metric(tr("missing"), sum(x["status"]=="Needs Information" for x in matches))
        c3.metric(tr("failed"), sum(x["status"]=="Not Eligible" for x in matches))
        status_chart = pd.DataFrame({"Status": [term("Potentially eligible", "مستوفاة مبدئياً"), term("Needs information", "تحتاج معلومات"), term("Not eligible", "غير مستوفاة")], "Count": [sum(x["status"]=="Eligible" for x in matches), sum(x["status"]=="Needs Information" for x in matches), sum(x["status"]=="Not Eligible" for x in matches)]}).set_index("Status")
        st.bar_chart(status_chart, height=180)
        filt = st.selectbox(tr("status"), [tr("any"), status_label("Eligible"), status_label("Needs Information"), status_label("Not Eligible")])
        for item in matches:
            if filt != tr("any") and filt != status_label(item["status"]): continue
            scholarship_card(item, item)
            with st.expander(tr("why")):
                for title, arr in [(tr("passed"),item["reasons"]),(tr("failed"),item["failed"]),(tr("missing"),item["missing"])]:
                    if arr:
                        st.markdown(f"**{title}**")
                        for reason in arr: st.write("• " + localize_reason(reason))
        export = pd.DataFrame([{"scholarship_id":x["scholarship_id"],"scholarship_name":x["scholarship_name"],"status":x["status"],"rule_score":x["rule_score"],"text_similarity":x["ai_similarity"]} for x in matches])
        st.download_button("Download matching results CSV" if not rtl else "تنزيل نتائج المطابقة CSV", export.to_csv(index=False).encode("utf-8-sig"), "masar_matches.csv", "text/csv")

elif page == tr("nav")[4]:
    item = get_by_id(st.session_state.selected_id) if st.session_state.selected_id else None
    if item:
        render_details(item)
    else:
        st.markdown(f"## {tr('details_page')}")
        selected = st.selectbox(tr("select_scholarship"), [str(x["scholarship_id"]) for x in records], format_func=lambda sid: get_by_id(sid)["scholarship_name"])
        if st.button(tr("details"), type="primary"):
            st.session_state.selected_id = selected
            st.rerun()

elif page == tr("nav")[5]:
    st.markdown(f"## {tr('journey_title')}")
    st.caption(tr("journey_desc"))
    journey_ids = [str(x["scholarship_id"]) for x in records]
    if st.session_state.journey_scholarship_id not in journey_ids:
        st.session_state.journey_scholarship_id = journey_ids[0] if journey_ids else None

    # Choose which scholarship this journey follows.
    select_col, confirm_col = st.columns([3, 1])
    with select_col:
        journey_sid = st.selectbox(
            tr("select_scholarship"), journey_ids,
            index=journey_ids.index(st.session_state.journey_scholarship_id) if st.session_state.journey_scholarship_id in journey_ids else 0,
            format_func=lambda sid: get_by_id(sid)["scholarship_name"],
        ) if journey_ids else None
    st.session_state.journey_scholarship_id = journey_sid
    with confirm_col:
        st.write("")
        confirm_label = "Use for my journey" if not rtl else "اعتماد للرحلة"
        if st.button(confirm_label, key="confirm_journey_scholarship", use_container_width=True, disabled=not bool(journey_sid)):
            mark_journey_task(journey_sid, 5, True)
            st.success("Scholarship selected for this journey." if not rtl else "تم اعتماد المنحة لهذه الرحلة.")

    station_names = tr("station")
    station_desc = tr("station_desc")
    task_ranges = [range(0, 2), range(2, 4), range(4, 6), range(6, 9), range(9, 12), range(12, 15)]
    task_labels = tr("tasks")
    done = st.session_state.journey_done
    prefix = f"{journey_sid}:"

    # Profile tasks are completed only when the saved profile passes validation.
    required_profile_fields = ("full_name", "target_country", "degree_level", "preferred_study_level", "major", "gpa", "gpa_scale", "english_level")
    profile_ready = (
        bool(st.session_state.profile)
        and all(st.session_state.profile.get(field) not in (None, "") for field in required_profile_fields)
        and not validate_student(st.session_state.profile)
    )
    if journey_sid:
        done[f"{journey_sid}:0"] = profile_ready
        done[f"{journey_sid}:1"] = profile_ready
        # Comparing two or more records is an observable action.
        if len(st.session_state.compare_ids) >= 2:
            done[f"{journey_sid}:4"] = True
        st.session_state.journey_done = done

    station_sizes = [len(x) for x in task_ranges]
    station_done = [sum(bool(done.get(f"{journey_sid}:{task}")) for task in task_range) for task_range in task_ranges]
    completed_stations = sum(count == size for count, size in zip(station_done, station_sizes))
    total_done = sum(station_done)
    overall = round(total_done / 15 * 100)
    st.markdown(f"<div class='panel'><div style='display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap'><div><div class='section-kicker'>{tr('overall_progress')}</div><h2 style='margin:5px 0'>{overall}%</h2><span style='color:#756b7d;font-size:13px'>{completed_stations}/6 {tr('journey_done')}</span></div><div style='min-width:180px;flex:1'><div style='height:10px;background:#eee8f2;border-radius:99px;overflow:hidden'><div style='height:100%;width:{overall}%;background:linear-gradient(90deg,#76529b,#d6b77a);border-radius:99px'></div></div><small style='color:#756b7d'>{total_done}/15 {'مهام' if rtl else 'tasks'}</small></div></div></div>", unsafe_allow_html=True)

    # The SVG is a visual overview; the actual station buttons below perform navigation.
    path_d = "M65 150 C150 20 250 20 330 120 S500 220 590 105 S750 10 835 100"
    nodes = [(65,150),(220,55),(390,143),(555,153),(700,48),(835,100)]
    circles = []
    for i, (x, y) in enumerate(nodes):
        complete = station_done[i] == station_sizes[i]
        fill = "#4c8a65" if complete else ("#553477" if i == st.session_state.journey_station else "#b9a2d1")
        radius = 29 if i == st.session_state.journey_station else 23
        label = "✓" if complete else str(i+1)
        circles.append(f"<circle cx='{x}' cy='{y}' r='{radius}' fill='{fill}' stroke='white' stroke-width='6'/><text x='{x}' y='{y+6}' fill='white' font-size='17' font-weight='700' text-anchor='middle'>{label}</text>")
    road_svg = f"<div class='road-wrap'><svg class='road-svg' viewBox='0 0 900 220' role='img' aria-label='Six-stage student journey overview'><path d='{path_d}' fill='none' stroke='#ded4e6' stroke-width='30' stroke-linecap='round'/><path d='{path_d}' fill='none' stroke='#fff' stroke-width='3' stroke-dasharray='12 12' stroke-linecap='round'/>{''.join(circles)}</svg></div>"
    st.markdown(road_svg, unsafe_allow_html=True)

    action_labels = (
        ["Open academic profile", "Explore scholarships", "Compare scholarships", "Open document checklist", "Prepare application", "Track application"]
        if not rtl else
        ["افتح الملف الأكاديمي", "استكشف المنح", "قارن المنح", "افتح قائمة المستندات", "جهّز طلبك", "تابع الطلب"]
    )
    cols = st.columns(3)
    for i, (col, name) in enumerate(zip(cols * 2, station_names)):
        with col:
            active = st.session_state.journey_station == i
            complete = station_done[i] == station_sizes[i]
            css_state = "complete" if complete else ("active" if active else "available")
            state_label = tr("journey_done") if complete else (tr("journey_current") if active else f"{station_done[i]}/{station_sizes[i]}")
            safe_name = html.escape(str(name))
            safe_desc = html.escape(str(station_desc[i]))
            st.markdown(f"<div class='station-card {css_state}'><div class='station-num'>{'✓' if complete else i+1}</div><b>{safe_name}</b><p style='font-size:12px;color:#766b7d;min-height:36px'>{safe_desc}</p><div style='height:6px;background:#eee8f2;border-radius:99px;overflow:hidden'><div style='height:100%;width:{station_done[i]/station_sizes[i]*100}%;background:#76529b'></div></div><small style='color:#756b7d'>{state_label}</small></div>", unsafe_allow_html=True)
            if st.button(action_labels[i], key=f"station_{i}", use_container_width=True, type="primary" if active else "secondary"):
                open_journey_station(i, journey_sid)

    idx = st.session_state.journey_station
    st.markdown(f"### {station_names[idx]}")
    st.write(station_desc[idx])
    st.markdown(f"**{tr('station_progress')}:** {station_done[idx]}/{station_sizes[idx]}")
    st.progress(station_done[idx]/station_sizes[idx])
    if idx == 0:
        if profile_ready:
            st.success("Your academic profile is saved and validated." if not rtl else "تم حفظ ملفك الأكاديمي والتحقق من بياناته.")
        else:
            st.info("Complete and save your academic profile to finish this station. Its progress updates automatically." if not rtl else "أكمل ملفك الأكاديمي واحفظه لإتمام هذه المحطة. سيُحدّث التقدم تلقائيًا.")
            profile_button = "Go to academic profile" if not rtl else "الانتقال إلى الملف الأكاديمي"
            if st.button(profile_button, key="journey_profile_action", type="primary"):
                open_journey_station(0, journey_sid)
    else:
        for task_id in task_ranges[idx]:
            key = f"{journey_sid}:{task_id}"
            checked = st.checkbox(
                task_labels[task_id], value=bool(done.get(key, False)),
                key=f"journey_{journey_sid}_{task_id}",
                on_change=sync_journey_task, args=(journey_sid, task_id),
            )
            done[key] = checked
    st.session_state.journey_done = done
    total_done = sum(bool(v) for k, v in done.items() if k.startswith(prefix))
    st.progress(total_done/15, text=f"{tr('progress')}: {total_done}/15")
    st.markdown(f"<div class='note'>{tr('status_note')}</div>", unsafe_allow_html=True)
    statuses = ["Not submitted", "In progress", "Submitted by me", "Accepted (confirmed)", "Not selected (confirmed)"]
    status_ar_list = [tr("not_submitted"), tr("in_progress"), tr("submitted"), tr("accepted"), tr("rejected")]
    current = st.session_state.application_status.get(journey_sid or "general", statuses[0])
    current_label = status_ar_list[statuses.index(current)] if rtl and current in statuses else current
    opts = status_ar_list if rtl else statuses
    if current_label not in opts:
        current_label = opts[0]
    choice = st.selectbox("Application status" if not rtl else "حالة الطلب", opts, index=opts.index(current_label), key=f"application_status_{journey_sid or 'general'}")
    st.session_state.application_status[journey_sid or "general"] = statuses[opts.index(choice)]
    st.download_button("Download journey plan JSON" if not rtl else "تنزيل خطة الرحلة JSON", json.dumps({"done": done, "application_status": st.session_state.application_status}, ensure_ascii=False, indent=2), "masar_journey.json", "application/json")

elif page == tr("nav")[6]:
    st.markdown(f"## {tr('compare_title')}")
    ids = [str(x) for x in st.session_state.compare_ids if get_by_id(x)]
    all_options = {str(x["scholarship_id"]): x["scholarship_name"] for x in records}
    selected = st.multiselect(tr("choose_compare"), list(all_options.keys()), default=ids[:4], format_func=lambda sid: all_options[sid])
    if len(selected) > 4:
        st.warning(tr("compare_limit"))
        selected = selected[:4]
    st.session_state.compare_ids = selected
    st.caption(tr("compare_limit"))
    selected_records = [get_by_id(sid) for sid in selected]
    if len(selected_records) >= 2:
        fields = [
            (term("University", "الجامعة"), "university"), (term("Country", "الدولة"), "country"), (term("Study level", "المرحلة الدراسية"), "study_level"),
            (term("Eligible degrees", "المؤهلات المقبولة"), "eligible_degrees"), (term("Eligible majors", "التخصصات المقبولة"), "eligible_majors"),
            (term("Minimum GPA", "الحد الأدنى للمعدل"), "min_gpa"), (term("GPA scale", "مقياس المعدل"), "gpa_scale"), (term("Language test", "اختبار اللغة"), "english_test"),
            (term("Minimum language score", "الحد الأدنى لدرجة اللغة"), "min_english_score"), (term("Funding", "التمويل"), "funding_type"),
            (term("Tuition coverage", "تغطية الرسوم"), "tuition_coverage"), (term("Living allowance", "بدل المعيشة"), "living_allowance"),
            (term("Application fee", "رسوم التقديم"), "application_fee"), (term("Deadline", "الموعد النهائي"), "deadline"),
            (term("Documents", "المستندات"), "required_documents"), (term("Verification", "التحقق"), "verification_status"),
        ]
        data = {}
        for item in selected_records:
            data[item["scholarship_name"]] = {label: ", ".join(map(str,item.get(key) or [])) if isinstance(item.get(key),list) else money_or_unknown(item.get(key)) for label,key in fields}
        comparison_frame = pd.DataFrame(data)
        st.dataframe(comparison_frame, use_container_width=True, height=min(620, 46 * (len(comparison_frame) + 1)), hide_index=True)
        st.download_button(
            term("Download comparison CSV", "تنزيل المقارنة CSV"),
            comparison_frame.to_csv(index=True).encode("utf-8-sig"),
            "masar_scholarship_comparison.csv", "text/csv",
        )
    else:
        st.info("Select at least two scholarships." if not rtl else "اختر منحتين على الأقل لعرض المقارنة.")

elif page == tr("nav")[7]:
    st.markdown(f"## {term('Saved scholarships', 'المنح المحفوظة')}")
    saved_records = [get_by_id(sid) for sid in st.session_state.saved_ids if get_by_id(sid)]
    if not saved_records:
        st.info(term("You have not saved any scholarships yet.", "لم تحفظ أي منحة بعد. يمكنك حفظ الفرص من صفحة الاستكشاف."))
    else:
        st.caption(f"{len(saved_records)} {tr('results')}")
        for saved_item in saved_records:
            saved_match = next((x for x in matches if str(x['scholarship_id']) == str(saved_item['scholarship_id'])), None)
            scholarship_card(saved_item, saved_match)

elif page == tr("nav")[8]:
    st.markdown(f"## {tr('assistant_title')}")
    st.caption(tr("assistant_hint"))
    active_provider = provider_status()
    if active_provider == "groq":
        st.success("المساعد التوليدي السحابي جاهز للإجابة؛ سيُتحقق من الاتصال عند إرسال الرسالة." if rtl else "Cloud generative assistant is configured; connectivity is checked when you send a message.")
    elif active_provider == "gemini":
        st.success("المساعد التوليدي السحابي جاهز للإجابة؛ سيُتحقق من الاتصال عند إرسال الرسالة." if rtl else "Cloud generative assistant is configured; connectivity is checked when you send a message.")
    elif active_provider == "ollama":
        st.success("المساعد يستخدم نموذجًا لغويًا محليًا." if rtl else "MASAR is using a local language model.")
    else:
        st.warning(
            "المحادثة السحابية غير مفعّلة بعد. أضيفي مفتاحك GEMINI_API_KEY داخل "
            "`.streamlit/secrets.toml` ثم أعيدي تشغيل المشروع. لا تضعي المفتاح في المحادثة أو في GitHub." if rtl else
            "Cloud chat is not configured yet. Add your GEMINI_API_KEY to `.streamlit/secrets.toml`, then restart MASAR. Do not paste the key into the chat or commit it to GitHub."
        )

    if st.button("اختبار اتصال Gemini" if rtl else "Test Gemini connection", key="test_gemini_connection"):
        with st.spinner("جارٍ اختبار اتصال Gemini..." if rtl else "Testing Gemini connection..."):
            test_ok, test_message = test_gemini_connection()
        if test_ok:
            st.success(test_message if rtl else "Gemini connection succeeded. " + test_message.split("النموذج المستخدم:")[-1].strip())
        else:
            st.error(test_message)

    with st.expander("طريقة ربط مفتاح Gemini" if rtl else "How to connect your Gemini key"):
        if rtl:
            st.markdown(
                "1. افتحي المجلد `.streamlit`.\n"
                "2. انسخي `secrets.toml.example` وسمّي النسخة `secrets.toml`.\n"
                "3. ضعي مفتاحك في السطر `GEMINI_API_KEY = \"...\"`.\n"
                "4. احفظي الملف ثم أعيدي تشغيل MASAR واختبري الاتصال."
            )
        else:
            st.markdown(
                "1. Open the `.streamlit` folder.\n"
                "2. Copy `secrets.toml.example` and name the copy `secrets.toml`.\n"
                "3. Paste your key into `GEMINI_API_KEY = \"...\"`.\n"
                "4. Save, restart MASAR, then test the connection."
            )

    for entry in st.session_state.chat:
        with st.chat_message(entry["role"]):
            st.markdown(entry["content"])

    def generate_chat_reply(user_message: str) -> str:
        """Call a real provider and report unavailable service honestly."""
        with st.spinner("أفكر في سؤالك وأراجع سياق المحادثة..." if rtl else "Thinking through your question and conversation context..."):
            answer = ask_masar(
                user_message,
                profile=profile,
                matches=matches,
                catalog=records,
                history=st.session_state.chat[:-1],
                language=st.session_state.lang,
            )
        if answer:
            return answer
        if provider_status() == "local":
            return (
                "لم يتم العثور على مفتاح Gemini أو مزوّد ذكاء اصطناعي متصل. أضيفي `GEMINI_API_KEY` في ملف `.streamlit/secrets.toml` ثم أعيدي تشغيل MASAR. راجعي نافذة «طريقة ربط مفتاح Gemini» أعلاه."
                if rtl else
                "No Gemini key or connected AI provider was found. Add `GEMINI_API_KEY` to `.streamlit/secrets.toml`, then restart MASAR. See the key setup instructions above."
            )
        detail = get_last_provider_error()
        if detail:
            return (
                "تعذر الحصول على رد من مزوّد الذكاء الاصطناعي. هذه تفاصيل تساعد في معرفة السبب:\n\n"
                f"`{detail}`\n\n"
                "راجعي المفتاح واسم النموذج واتصال الإنترنت، ثم اضغطي «اختبار اتصال Gemini»."
                if rtl else
                "The AI provider did not return a reply. Diagnostic details:\n\n"
                f"`{detail}`\n\n"
                "Check the API key, model name and internet connection, then use Test Gemini connection."
            )
        return (
            "تعذر الاتصال بمزوّد الذكاء الاصطناعي هذه المرة. تحققي من اتصال الإنترنت وحدود الاستخدام، ثم اضغطي «اختبار اتصال Gemini»."
            if rtl else
            "The AI provider could not be reached. Check the internet connection and usage limits, then use Test Gemini connection."
        )

    for i, suggestion in enumerate(tr("suggestions")):
        if st.button(suggestion, key=f"suggestion_{i}", use_container_width=True):
            st.session_state.chat.append({"role": "user", "content": suggestion})
            st.session_state.chat.append({"role": "assistant", "content": generate_chat_reply(suggestion)})
            st.rerun()

    prompt = st.chat_input("Ask MASAR anything about your study journey..." if not rtl else "اكتب سؤالك أو تابع حديثك مع MASAR...")
    if prompt and prompt.strip():
        st.session_state.chat.append({"role": "user", "content": prompt.strip()})
        st.session_state.chat.append({"role": "assistant", "content": generate_chat_reply(prompt.strip())})
        st.rerun()
    if st.button(tr("clear")):
        st.session_state.chat = []
        st.rerun()

st.divider()
st.caption(term("MASAR AI · Demo prototype. Eligibility analysis is informational, not an admission decision. Verify every requirement with the official provider.", "MASAR AI · نموذج تجريبي. تحليل الأهلية إرشادي وليس قرار قبول. تحقق من كل شرط لدى الجهة الرسمية."))
