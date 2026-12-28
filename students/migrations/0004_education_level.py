from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('students', '0003_phase3_field_options'),
    ]

    operations = [
        migrations.AddField(
            model_name='studentprofile',
            name='education_level',
            field=models.CharField(blank=True, max_length=50),
        ),
    ]
