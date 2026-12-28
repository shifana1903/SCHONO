from decimal import Decimal
from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q, F
from django.utils import timezone


class Scholarship(models.Model):
    class ProviderType(models.TextChoices):
        GOVERNMENT = "Government", "Government"
        PRIVATE = "Private", "Private"
        NGO = "NGO", "NGO"
        OTHER = "Other", "Other"

    class EducationLevel(models.TextChoices):
        HIGHER_SECONDARY = "Higher Secondary", "Higher Secondary"
        DIPLOMA = "Diploma", "Diploma"
        ITI = "ITI", "ITI"
        UNDERGRADUATE = "Undergraduate", "Undergraduate"
        POSTGRADUATE = "Postgraduate", "Postgraduate"
        ANY = "Any", "Any"

    class ApplicationStatusLabel(models.TextChoices):
        UPCOMING = "Upcoming", "Upcoming"
        OPEN = "Open", "Open"
        CLOSED = "Closed", "Closed"

    name = models.CharField(max_length=255)
    provider = models.CharField(max_length=255)
    provider_type = models.CharField(max_length=30, choices=ProviderType.choices, default=ProviderType.GOVERNMENT)
    description = models.TextField()
    category = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    amount_display = models.CharField(max_length=100, blank=True, help_text="Optional display label, e.g. ₹25,000 / year")
    education_level = models.CharField(max_length=50, choices=EducationLevel.choices, default=EducationLevel.ANY)
    eligible_courses = models.TextField(blank=True, help_text="Comma-separated course names/keywords. Leave blank for any.")
    eligible_departments = models.TextField(blank=True, help_text="Comma-separated departments. Leave blank for any.")
    eligible_academic_years = models.TextField(blank=True, help_text="Comma-separated academic years. Leave blank for any.")
    minimum_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    minimum_cgpa = models.DecimalField(
        max_digits=4, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    maximum_annual_family_income = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0)],
    )
    community_eligibility = models.TextField(blank=True, help_text="Comma-separated communities. Leave blank for all.")
    school_background_eligibility = models.TextField(blank=True, help_text="Comma-separated school backgrounds. Leave blank for all.")
    eligible_states = models.TextField(blank=True, help_text="Comma-separated states. Leave blank for all India.")
    required_documents = models.TextField(blank=True, help_text="Comma-separated required documents.")
    application_start_date = models.DateField(null=True, blank=True)
    application_deadline = models.DateField(null=True, blank=True)
    application_url = models.URLField(blank=True)
    terms_and_conditions = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["application_deadline", "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=0),
                name="scholarships_amount_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(minimum_percentage__isnull=True) | (Q(minimum_percentage__gte=0) & Q(minimum_percentage__lte=100)),
                name="scholarships_minimum_percentage_range",
            ),
            models.CheckConstraint(
                condition=Q(minimum_cgpa__isnull=True) | (Q(minimum_cgpa__gte=0) & Q(minimum_cgpa__lte=10)),
                name="scholarships_minimum_cgpa_range",
            ),
            models.CheckConstraint(
                condition=Q(maximum_annual_family_income__isnull=True) | Q(maximum_annual_family_income__gte=0),
                name="scholarships_max_family_income_non_negative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(application_start_date__isnull=True)
                    | Q(application_deadline__isnull=True)
                    | Q(application_deadline__gte=F("application_start_date"))
                ),
                name="scholarships_deadline_not_before_start",
            ),
        ]
        indexes = [
            models.Index(fields=["is_active", "application_deadline", "name"], name="sch_active_deadline_name_idx"),
            models.Index(fields=["is_active", "category"], name="sch_active_category_idx"),
            models.Index(fields=["application_deadline"], name="sch_deadline_idx"),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.application_url:
            parsed = urlparse(self.application_url.strip())
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValidationError({"application_url": "Enter a valid http:// or https:// application URL."})
        if self.application_start_date and self.application_deadline and self.application_deadline < self.application_start_date:
            raise ValidationError({"application_deadline": "Deadline cannot be earlier than the application start date."})

    @property
    def amount_text(self):
        if self.amount_display:
            return self.amount_display
        return f"Rs. {self.amount:,.2f}"

    @property
    def deadline_status(self):
        today = timezone.localdate()
        if self.application_start_date and today < self.application_start_date:
            return "Upcoming"
        if self.application_deadline and today > self.application_deadline:
            return "Closed"
        return "Open"

    def _split(self, value):
        return [item.strip() for item in (value or "").split(",") if item.strip()]

    @property
    def eligible_courses_list(self):
        return self._split(self.eligible_courses)

    @property
    def eligible_departments_list(self):
        return self._split(self.eligible_departments)

    @property
    def eligible_academic_years_list(self):
        return self._split(self.eligible_academic_years)

    @property
    def community_list(self):
        return self._split(self.community_eligibility)

    @property
    def school_background_list(self):
        return self._split(self.school_background_eligibility)

    @property
    def eligible_states_list(self):
        return self._split(self.eligible_states)

    @property
    def required_documents_list(self):
        return self._split(self.required_documents)
