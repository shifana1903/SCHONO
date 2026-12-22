from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from .models import Scholarship


def _norm(value):
    return str(value or "").strip().lower()


def _contains_any(haystack_list, needle):
    if not haystack_list:
        return True
    n = _norm(needle)
    return any(n == _norm(item) or n in _norm(item) or _norm(item) in n for item in haystack_list)


def _list_has(profile_value, allowed_list):
    if not allowed_list:
        return True, None
    if not profile_value:
        return None, "information required"
    ok = _contains_any(allowed_list, profile_value)
    return ok, None


def check_eligibility(profile, scholarship):
    """Return (status, reasons) using transparent rule-based checks."""
    reasons = []
    missing = False
    failed = False

    def add(ok, message, is_missing=False):
        nonlocal missing, failed
        if is_missing:
            missing = True
        elif ok is False:
            failed = True
        reasons.append({"ok": ok, "message": message})

    # Education level
    if scholarship.education_level and scholarship.education_level != Scholarship.EducationLevel.ANY:
        if not profile.education_level:
            add(None, "Education level is missing in your profile.", True)
        elif _norm(profile.education_level) == _norm(scholarship.education_level):
            add(True, f"Education level matches ({profile.education_level}).")
        else:
            add(False, f"Requires education level: {scholarship.education_level}.")

    # Course
    allowed_courses = scholarship.eligible_courses_list
    if allowed_courses:
        if not profile.course:
            add(None, "Course information is missing in your profile.", True)
        elif _contains_any(allowed_courses, profile.course):
            add(True, f"Course matches ({profile.course}).")
        else:
            add(False, f"Eligible courses: {', '.join(allowed_courses)}.")

    # Department
    allowed_depts = scholarship.eligible_departments_list
    if allowed_depts:
        dept = profile.department or profile.course
        if not dept:
            add(None, "Department/course information is missing in your profile.", True)
        elif _contains_any(allowed_depts, dept):
            add(True, f"Department matches ({dept}).")
        else:
            add(False, f"Eligible departments: {', '.join(allowed_depts)}.")

    # Academic year
    allowed_years = scholarship.eligible_academic_years_list
    if allowed_years:
        if not profile.current_academic_year:
            add(None, "Current academic year is missing in your profile.", True)
        elif _contains_any(allowed_years, profile.current_academic_year):
            add(True, f"Academic year matches ({profile.current_academic_year}).")
        else:
            add(False, f"Eligible academic years: {', '.join(allowed_years)}.")

    # CGPA / percentage
    min_pct = scholarship.minimum_percentage
    min_cgpa = scholarship.minimum_cgpa
    if min_pct is not None:
        score = profile.get_academic_score()
        if score is None:
            add(None, f"Academic score is missing. Minimum required: {min_pct}%.", True)
        elif score >= float(min_pct):
            add(True, f"Academic score {score:.2f}% meets minimum {min_pct}%.")
        else:
            add(False, f"Academic score {score:.2f}% is below minimum {min_pct}%.")
    if min_cgpa is not None:
        if profile.cgpa is None:
            add(None, f"CGPA is missing. Minimum required CGPA: {min_cgpa}.", True)
        elif float(profile.cgpa) >= float(min_cgpa):
            add(True, f"CGPA {profile.cgpa} meets minimum {min_cgpa}.")
        else:
            add(False, f"CGPA {profile.cgpa} is below minimum {min_cgpa}.")

    # Income
    if scholarship.maximum_annual_family_income is not None:
        if profile.annual_family_income is None:
            add(None, f"Annual family income is missing. Maximum allowed: Rs. {scholarship.maximum_annual_family_income}.", True)
        elif float(profile.annual_family_income) <= float(scholarship.maximum_annual_family_income):
            add(True, "Annual family income is within the allowed limit.")
        else:
            add(False, f"Annual family income exceeds the limit of Rs. {scholarship.maximum_annual_family_income}.")

    # Community
    allowed_communities = scholarship.community_list
    if allowed_communities:
        if not profile.community_category:
            add(None, f"Community category is missing. Eligible: {', '.join(allowed_communities)}.", True)
        elif _contains_any(allowed_communities, profile.community_category) or any(_norm(x) == "all" for x in allowed_communities):
            add(True, f"Community category matches ({profile.community_category}).")
        else:
            add(False, f"Eligible communities: {', '.join(allowed_communities)}.")

    # School background
    allowed_school = scholarship.school_background_list
    if allowed_school:
        if not profile.school_background:
            add(None, f"School background is missing. Eligible: {', '.join(allowed_school)}.", True)
        elif _contains_any(allowed_school, profile.school_background):
            add(True, f"School background matches ({profile.school_background}).")
        else:
            add(False, f"Eligible school backgrounds: {', '.join(allowed_school)}.")

    # State
    allowed_states = scholarship.eligible_states_list
    if allowed_states and not any(_norm(s) in {"all", "all india"} for s in allowed_states):
        if not profile.state:
            add(None, f"State is missing. Eligible states: {', '.join(allowed_states)}.", True)
        elif _contains_any(allowed_states, profile.state):
            add(True, f"State matches ({profile.state}).")
        else:
            add(False, f"Eligible states: {', '.join(allowed_states)}.")

    if not reasons:
        add(None, "Not enough eligibility criteria are configured for this scholarship.", True)

    if failed:
        status = "Not Eligible"
    elif missing:
        status = "Additional Information Required"
    else:
        status = "Eligible"
    return status, reasons


def filter_scholarships(queryset, params):
    q = str(params.get("q") or "").strip()
    category = str(params.get("category") or "").strip()
    education_level = str(params.get("education_level") or "").strip()
    state = str(params.get("state") or "").strip()
    max_amount = params.get("max_amount")
    deadline = str(params.get("deadline") or "").strip()

    if q:
        queryset = queryset.filter(Q(name__icontains=q) | Q(provider__icontains=q) | Q(description__icontains=q))
    if category:
        queryset = queryset.filter(category__iexact=category)
    if education_level:
        queryset = queryset.filter(Q(education_level__iexact=education_level) | Q(education_level=Scholarship.EducationLevel.ANY))
    if state:
        queryset = queryset.filter(Q(eligible_states__icontains=state) | Q(eligible_states__iexact="") | Q(eligible_states__icontains="All India"))
    if max_amount not in (None, ""):
        try:
            queryset = queryset.filter(amount__lte=float(max_amount))
        except (TypeError, ValueError):
            pass
    if deadline:
        today = timezone.localdate()
        if deadline == "upcoming":
            queryset = queryset.filter(application_deadline__gte=today)
        elif deadline == "30":
            queryset = queryset.filter(application_deadline__gte=today, application_deadline__lte=today + timedelta(days=30))
        elif deadline == "closed":
            queryset = queryset.filter(application_deadline__lt=today)
    return queryset
