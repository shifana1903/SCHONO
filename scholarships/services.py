from datetime import timedelta
import re

from django.db.models import Q
from django.utils import timezone

from .models import Scholarship


def _norm(value):
    """Normalize text for comparison: lowercase, trim, collapse whitespace."""
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _norm_key(value):
    """Normalization key for alias lookups (safe punctuation/spacing variations)."""
    text = _norm(value)
    text = text.replace("&", " and ")
    text = re.sub(r"[\._\-/()]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _split_criteria(value):
    """Split configured criteria values. Supports comma/semicolon/newline separators."""
    if not value:
        return []
    parts = re.split(r"[,;\n]+", str(value))
    return [part.strip() for part in parts if part and part.strip()]


def _is_unrestricted_value(value, allowed_tokens):
    return _norm_key(value) in {_norm_key(token) for token in allowed_tokens}


def _is_unrestricted_list(values, allowed_tokens):
    return any(_is_unrestricted_value(v, allowed_tokens) for v in values)


# Explicit alias groups (controlled mappings only; never substring-inferred).
_COURSE_DEPARTMENT_ALIAS_GROUPS = {
    "computer_science": ("cse", "cs", "computer science", "computer science and engineering", "computer science engineering"),
    "information_technology": ("it", "information technology"),
    "electronics_communication": ("ece", "electronics and communication", "electronics and communication engineering"),
    "electrical_electronics": ("eee", "electrical and electronics", "electrical and electronics engineering"),
    "civil_engineering": ("ce", "civil", "civil engineering"),
    "mechanical_engineering": ("me", "mechanical", "mechanical engineering"),
    "aeronautical_engineering": ("ae", "aeronautical", "aeronautical engineering"),
    "ai_data_science": ("aids", "ai ds", "ai and ds", "artificial intelligence and data science"),
    "ai_machine_learning": ("aiml", "ai ml", "ai and ml", "artificial intelligence and machine learning"),
    "bachelor_of_science": ("bsc", "b sc", "bachelor of science"),
    "master_of_science": ("msc", "m sc", "master of science"),
    "bachelor_of_computer_applications": ("bca", "bachelor of computer applications"),
    "master_of_computer_applications": ("mca", "master of computer applications"),
    "bachelor_of_commerce": ("bcom", "b com", "bachelor of commerce", "commerce"),
    "master_of_commerce": ("mcom", "m com", "master of commerce"),
    "bachelor_of_arts": ("ba", "b a", "bachelor of arts"),
    "master_of_arts": ("ma", "m a", "master of arts"),
    "bachelor_of_business_administration": ("bba", "bachelor of business administration"),
    "master_of_business_administration": ("mba", "master of business administration"),
    "bachelor_of_engineering": ("be", "b e", "bachelor of engineering"),
    "bachelor_of_technology": ("btech", "b tech", "bachelor of technology"),
    "master_of_engineering": ("m e", "master of engineering"),
    "master_of_technology": ("mtech", "m tech", "master of technology"),
    "bachelor_of_pharmacy": ("bpharm", "b pharm", "bachelor of pharmacy"),
    "master_of_pharmacy": ("mpharm", "m pharm", "master of pharmacy"),
    "bachelor_of_architecture": ("barch", "b arch", "bachelor of architecture"),
    "bachelor_of_law": ("llb", "bachelor of law"),
    "master_of_law": ("llm", "master of law"),
}

# Build lookup: normalized key -> canonical group name
_COURSE_DEPT_ALIAS_LOOKUP = {
    _norm_key(alias): group
    for group, aliases in _COURSE_DEPARTMENT_ALIAS_GROUPS.items()
    for alias in aliases
}

# Controlled degree/qualification prefixes stripped to compare specializations
# (e.g. "B.E. CSE" <-> "CSE"). Longest prefixes checked first.
_COURSE_QUALIFICATION_PREFIXES = sorted(
    {
        _norm_key(prefix)
        for prefix in (
            "bachelor of engineering", "bachelor of technology", "bachelor of science",
            "bachelor of commerce", "bachelor of arts", "bachelor of architecture",
            "bachelor of pharmacy", "bachelor of business administration",
            "bachelor of computer applications", "bachelor of law",
            "master of engineering", "master of technology", "master of science",
            "master of commerce", "master of arts", "master of pharmacy",
            "master of business administration", "master of computer applications",
            "master of law", "b e", "b tech", "b sc", "b com", "b a",
            "b arch", "b pharm", "bba", "bca", "llb", "m e", "m tech",
            "m sc", "m com", "m a", "m pharm", "mba", "mca", "llm",
        )
    },
    key=len,
    reverse=True,
)

# Ambiguous abbreviation handling:
# "me" maps to Mechanical Engineering while "m e" (M.E.) maps to Master of Engineering.
# These are distinct controlled groups; no alias is inferred from arbitrary substrings.

_SCHOOL_BACKGROUND_ALIASES = {
    _norm_key("Government"): _norm_key("Government"),
    _norm_key("Govt"): _norm_key("Government"),
    _norm_key("Government School"): _norm_key("Government"),
    _norm_key("Government Aided"): _norm_key("Government Aided"),
    _norm_key("Govt Aided"): _norm_key("Government Aided"),
    _norm_key("Government-aided"): _norm_key("Government Aided"),
    _norm_key("Aided"): _norm_key("Government Aided"),
    _norm_key("Private"): _norm_key("Private"),
    _norm_key("Other"): _norm_key("Other"),
}

_STATE_ALIASES = {
    _norm_key("Tamil Nadu"): _norm_key("Tamil Nadu"),
    _norm_key("TN"): _norm_key("Tamil Nadu"),
}

_YEAR_CANONICAL = {
    _norm_key("1"): "1", _norm_key("1st"): "1", _norm_key("first"): "1", _norm_key("first year"): "1",
    _norm_key("1st year"): "1", _norm_key("year 1"): "1", _norm_key("i"): "1", _norm_key("i year"): "1",
    _norm_key("2"): "2", _norm_key("2nd"): "2", _norm_key("second"): "2", _norm_key("second year"): "2",
    _norm_key("2nd year"): "2", _norm_key("year 2"): "2", _norm_key("ii"): "2", _norm_key("ii year"): "2",
    _norm_key("3"): "3", _norm_key("3rd"): "3", _norm_key("third"): "3", _norm_key("third year"): "3",
    _norm_key("3rd year"): "3", _norm_key("year 3"): "3", _norm_key("iii"): "3", _norm_key("iii year"): "3",
    _norm_key("4"): "4", _norm_key("4th"): "4", _norm_key("fourth"): "4", _norm_key("fourth year"): "4",
    _norm_key("4th year"): "4", _norm_key("year 4"): "4", _norm_key("iv"): "4", _norm_key("iv year"): "4",
}


def _canonical_community(value):
    # Exact normalized community only (no substring); distinct categories stay distinct.
    return _norm_key(value)


def _match_community(profile_value, allowed_values):
    if _is_unrestricted_list(allowed_values, {"all", "any"}):
        return True
    profile_key = _canonical_community(profile_value)
    allowed_keys = {_canonical_community(v) for v in allowed_values}
    return profile_key in allowed_keys


def _canonical_school_background(value):
    key = _norm_key(value)
    return _SCHOOL_BACKGROUND_ALIASES.get(key, key)


def _match_school_background(profile_value, allowed_values):
    if _is_unrestricted_list(allowed_values, {"all", "any"}):
        return True
    return _canonical_school_background(profile_value) in {_canonical_school_background(v) for v in allowed_values}


def _canonical_state(value):
    key = _norm_key(value)
    return _STATE_ALIASES.get(key, key)


def _match_state(profile_value, allowed_values):
    if _is_unrestricted_list(allowed_values, {"all", "all india", "any"}):
        return True
    return _canonical_state(profile_value) in {_canonical_state(v) for v in allowed_values}


def _canonical_year(value):
    key = _norm_key(value)
    # Conservative canonical mapping for years 1-4 only.
    if key in _YEAR_CANONICAL:
        return _YEAR_CANONICAL[key]
    # Unknown labels use exact normalized matching only.
    return None


def _match_academic_year(profile_value, allowed_values):
    if _is_unrestricted_list(allowed_values, {"all", "any"}):
        return True
    profile_norm = _norm_key(profile_value)
    profile_year = _canonical_year(profile_value)
    for allowed in allowed_values:
        allowed_norm = _norm_key(allowed)
        if profile_norm == allowed_norm:
            return True
        allowed_year = _canonical_year(allowed)
        # Only use canonical year comparison when BOTH sides map to a known year 1-4.
        if profile_year is not None and allowed_year is not None and profile_year == allowed_year:
            return True
    return False


def _course_candidate_keys(value):
    """Return normalized key plus specialization key after a controlled degree prefix."""
    key = _norm_key(value)
    keys = {key}
    for prefix in _COURSE_QUALIFICATION_PREFIXES:
        if key.startswith(prefix + " "):
            specialization = key[len(prefix):].strip()
            if specialization:
                keys.add(specialization)
            break
    return keys


def _course_candidate_aliases(keys):
    return {_COURSE_DEPT_ALIAS_LOOKUP[key] for key in keys if key in _COURSE_DEPT_ALIAS_LOOKUP}


def _match_course_or_department(profile_value, allowed_values):
    if _is_unrestricted_list(allowed_values, {"all", "any"}):
        return True
    profile_keys = _course_candidate_keys(profile_value)
    profile_aliases = _course_candidate_aliases(profile_keys)
    for allowed in allowed_values:
        allowed_keys = _course_candidate_keys(allowed)
        if profile_keys & allowed_keys:
            return True
        allowed_aliases = _course_candidate_aliases(allowed_keys)
        # Explicit alias mapping only (no substring inference).
        if profile_aliases & allowed_aliases:
            return True
    return False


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
    allowed_courses = _split_criteria(scholarship.eligible_courses)
    if allowed_courses:
        if not profile.course:
            add(None, "Course information is missing in your profile.", True)
        elif _match_course_or_department(profile.course, allowed_courses):
            add(True, f"Course matches ({profile.course}).")
        else:
            add(False, f"Eligible courses: {', '.join(allowed_courses)}.")

    # Department
    allowed_depts = _split_criteria(scholarship.eligible_departments)
    if allowed_depts:
        dept = profile.department or profile.course
        if not dept:
            add(None, "Department/course information is missing in your profile.", True)
        elif _match_course_or_department(dept, allowed_depts):
            add(True, f"Department matches ({dept}).")
        else:
            add(False, f"Eligible departments: {', '.join(allowed_depts)}.")

    # Academic year
    allowed_years = _split_criteria(scholarship.eligible_academic_years)
    if allowed_years:
        if not profile.current_academic_year:
            add(None, "Current academic year is missing in your profile.", True)
        elif _match_academic_year(profile.current_academic_year, allowed_years):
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
    allowed_communities = _split_criteria(scholarship.community_eligibility)
    if allowed_communities:
        if not profile.community_category:
            add(None, f"Community category is missing. Eligible: {', '.join(allowed_communities)}.", True)
        elif _match_community(profile.community_category, allowed_communities):
            add(True, f"Community category matches ({profile.community_category}).")
        else:
            add(False, f"Eligible communities: {', '.join(allowed_communities)}.")

    # School background
    allowed_school = _split_criteria(scholarship.school_background_eligibility)
    if allowed_school:
        if not profile.school_background:
            add(None, f"School background is missing. Eligible: {', '.join(allowed_school)}.", True)
        elif _match_school_background(profile.school_background, allowed_school):
            add(True, f"School background matches ({profile.school_background}).")
        else:
            add(False, f"Eligible school backgrounds: {', '.join(allowed_school)}.")

    # State
    allowed_states = _split_criteria(scholarship.eligible_states)
    if allowed_states and not _is_unrestricted_list(allowed_states, {"all", "all india", "any"}):
        if not profile.state:
            add(None, f"State is missing. Eligible states: {', '.join(allowed_states)}.", True)
        elif _match_state(profile.state, allowed_states):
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


def get_eligible_scholarships(profile, *, limit=None, scholarships=None):
    """Return active scholarships passing check_eligibility() for a student profile.

    Modular rule-based results (status + reasons) that a future deterministic or
    ML ranking engine can consume without changing the authoritative eligibility gate.
    """
    if profile is None:
        return []
    active_scholarships = (
        list(scholarships) if scholarships is not None
        else list(Scholarship.objects.filter(is_active=True))
    )
    matches = []
    for scholarship in active_scholarships:
        status, reasons = check_eligibility(profile, scholarship)
        if status == "Eligible":
            matches.append({
                "scholarship": scholarship,
                "eligibility_status": status,
                "reasons": reasons,
            })
            if limit is not None and len(matches) >= limit:
                break
    return matches
