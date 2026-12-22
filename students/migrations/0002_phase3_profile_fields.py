from django.conf import settings
import django.core.validators
from django.db import migrations, models
import django.db.models.deletion


def copy_legacy_score(apps, schema_editor):
    StudentProfile = apps.get_model('students', 'StudentProfile')
    for profile in StudentProfile.objects.all():
        if profile.percentage is None and profile.cgpa_percentage is not None:
            profile.percentage = profile.cgpa_percentage
            profile.save(update_fields=['percentage'])


class Migration(migrations.Migration):

    dependencies = [
        ('students', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='studentprofile',
            options={'ordering': ['-updated_at']},
        ),
        migrations.RenameField(
            model_name='studentprofile',
            old_name='mobile',
            new_name='phone_number',
        ),
        migrations.RenameField(
            model_name='studentprofile',
            old_name='academic_year',
            new_name='current_academic_year',
        ),
        migrations.RenameField(
            model_name='studentprofile',
            old_name='school_type',
            new_name='school_background',
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='pin_code',
            field=models.CharField(blank=True, max_length=6, validators=[django.core.validators.RegexValidator('^\\d{6}$', 'Enter a valid 6-digit PIN code.')]),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='college_type',
            field=models.CharField(blank=True, choices=[('Government', 'Government'), ('Government Aided', 'Government Aided'), ('Private', 'Private'), ('Autonomous', 'Autonomous'), ('Other', 'Other')], max_length=30),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='admission_year',
            field=models.PositiveIntegerField(blank=True, null=True, validators=[django.core.validators.MinValueValidator(1990), django.core.validators.MaxValueValidator(2100)]),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='cgpa',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=4, null=True, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(10)]),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='percentage',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)]),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='previous_academic_qualification',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='parent_guardian_occupation',
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='income_category',
            field=models.CharField(blank=True, choices=[('Below 1 Lakh', 'Below 1 Lakh'), ('1L - 2.5L', '1L - 2.5L'), ('2.5L - 5L', '2.5L - 5L'), ('5L - 8L', '5L - 8L'), ('Above 8L', 'Above 8L')], max_length=30),
        ),
        migrations.AddField(
            model_name='studentprofile',
            name='other_eligibility_info',
            field=models.TextField(blank=True),
        ),
        migrations.RunPython(copy_legacy_score, migrations.RunPython.noop),
    ]
