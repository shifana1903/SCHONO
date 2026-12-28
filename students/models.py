from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q


class StudentProfile(models.Model):
    GENDER_CHOICES = [
        ("Female", "Female"),
        ("Male", "Male"),
        ("Non-binary", "Non-binary"),
        ("Prefer not to say", "Prefer not to say"),
    ]
    COLLEGE_TYPE_CHOICES = [
        ("Government", "Government"),
        ("Government Aided", "Government Aided"),
        ("Private", "Private"),
        ("Autonomous", "Autonomous"),
        ("Other", "Other"),
    ]
    INCOME_CATEGORY_CHOICES = [
        ("Below 1 Lakh", "Below 1 Lakh"),
        ("1L - 2.5L", "1L - 2.5L"),
        ("2.5L - 5L", "2.5L - 5L"),
        ("5L - 8L", "5L - 8L"),
        ("Above 8L", "Above 8L"),
    ]
    SCHOOL_BACKGROUND_CHOICES = [
        ("Government", "Government"),
        ("Government Aided", "Government Aided"),
        ("Private", "Private"),
        ("Other", "Other"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    # Personal
    full_name = models.CharField(max_length=150)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=30, choices=GENDER_CHOICES, blank=True)
    email = models.EmailField()
    phone_number = models.CharField(
        max_length=10,
        blank=True,
        validators=[RegexValidator(r"^\d{10}$", "Enter a valid 10-digit phone number.")],
    )
    address = models.TextField(blank=True)
    district = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True, default="Tamil Nadu")
    pin_code = models.CharField(
        max_length=6,
        blank=True,
        validators=[RegexValidator(r"^\d{6}$", "Enter a valid 6-digit PIN code.")],
    )

    # Academic
    college_name = models.CharField(max_length=200, blank=True)
    college_type = models.CharField(max_length=30, choices=COLLEGE_TYPE_CHOICES, blank=True)
    education_level = models.CharField(max_length=50, blank=True)
    course = models.CharField(max_length=150, blank=True)
    department = models.CharField(max_length=150, blank=True)
    current_academic_year = models.CharField(max_length=50, blank=True)
    admission_year = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1990), MaxValueValidator(2100)],
    )
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    previous_academic_qualification = models.CharField(max_length=200, blank=True)
    # Legacy field retained for safe migration compatibility (data migrated to percentage/cgpa as needed).
    cgpa_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    # Financial
    annual_family_income = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    parent_guardian_occupation = models.CharField(max_length=150, blank=True)
    income_category = models.CharField(max_length=30, choices=INCOME_CATEGORY_CHOICES, blank=True)

    # Additional
    community_category = models.CharField(max_length=100, blank=True)
    school_background = models.CharField(max_length=30, choices=SCHOOL_BACKGROUND_CHOICES, blank=True)
    other_eligibility_info = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(cgpa__isnull=True) | (Q(cgpa__gte=0) & Q(cgpa__lte=10)),
                name="students_profile_cgpa_range",
            ),
            models.CheckConstraint(
                condition=Q(percentage__isnull=True) | (Q(percentage__gte=0) & Q(percentage__lte=100)),
                name="students_profile_percentage_range",
            ),
            models.CheckConstraint(
                condition=Q(cgpa_percentage__isnull=True) | (Q(cgpa_percentage__gte=0) & Q(cgpa_percentage__lte=100)),
                name="students_profile_legacy_cgpa_percentage_range",
            ),
            models.CheckConstraint(
                condition=Q(annual_family_income__isnull=True) | Q(annual_family_income__gte=0),
                name="students_profile_annual_family_income_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(admission_year__isnull=True) | (Q(admission_year__gte=1990) & Q(admission_year__lte=2100)),
                name="students_profile_admission_year_range",
            ),
        ]

    def __str__(self):
        return self.full_name or self.user.get_username()

    @property
    def phone(self):
        """Backward-compatible alias."""
        return self.phone_number

    @property
    def profile_completion_percent(self):
        # Weighted by key sections (personal/academic/financial/additional).
        checks = [
            bool(self.full_name),
            bool(self.date_of_birth),
            bool(self.gender),
            bool(self.email),
            bool(self.phone_number),
            bool(self.address),
            bool(self.district),
            bool(self.state),
            bool(self.pin_code),
            bool(self.college_name),
            bool(self.college_type),
            bool(self.course),
            bool(self.department),
            bool(self.current_academic_year),
            bool(self.admission_year),
            bool(self.cgpa is not None or self.percentage is not None or self.cgpa_percentage is not None),
            bool(self.previous_academic_qualification),
            bool(self.annual_family_income is not None),
            bool(self.parent_guardian_occupation),
            bool(self.income_category),
            bool(self.community_category),
            bool(self.school_background),
        ]
        completed = sum(1 for ok in checks if ok)
        return int(round((completed / len(checks)) * 100))

    def get_academic_score(self):
        """Return a percentage-like score for eligibility checks when available."""
        if self.percentage is not None:
            return float(self.percentage)
        if self.cgpa_percentage is not None:
            return float(self.cgpa_percentage)
        if self.cgpa is not None:
            # Common conversion fallback; treated as indicative.
            return float(self.cgpa) * 10
        return None
