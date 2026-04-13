from django.conf import settings
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='UploadJob',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('original_file', models.FileField(upload_to='uploads/bulk/')),
                ('file_name', models.CharField(max_length=255)),
                ('file_type', models.CharField(max_length=10)),
                ('status', models.CharField(
                    choices=[
                        ('pending',   'Pending'),
                        ('parsing',   'Parsing'),
                        ('review',    'Ready for Review'),
                        ('importing', 'Importing'),
                        ('done',      'Done'),
                        ('error',     'Error'),
                    ],
                    default='pending', max_length=20,
                )),
                ('error_message',    models.TextField(blank=True)),
                ('test_title',       models.CharField(blank=True, max_length=255)),
                ('test_description', models.TextField(blank=True)),
                ('test_duration',    models.IntegerField(default=60, help_text='Minutes')),
                ('subject_id',       models.IntegerField(blank=True, null=True)),
                ('created_test_id',  models.IntegerField(blank=True, null=True)),
                ('total_parsed',     models.IntegerField(default=0)),
                ('total_imported',   models.IntegerField(default=0)),
                ('created_at',       models.DateTimeField(auto_now_add=True)),
                ('updated_at',       models.DateTimeField(auto_now=True)),
                ('uploaded_by', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='ParsedQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('position',       models.IntegerField(default=0)),
                ('content',        models.TextField()),
                ('option_a',       models.TextField()),
                ('option_b',       models.TextField()),
                ('option_c',       models.TextField()),
                ('option_d',       models.TextField()),
                ('correct_answer', models.CharField(
                    choices=[('a','A'),('b','B'),('c','C'),('d','D')],
                    max_length=1,
                )),
                ('solution',    models.TextField(blank=True)),
                ('difficulty',  models.CharField(
                    choices=[('easy','Easy'),('medium','Medium'),('hard','Hard')],
                    default='medium', max_length=10,
                )),
                ('is_approved', models.BooleanField(default=True)),
                ('has_error',   models.BooleanField(default=False)),
                ('error_note',  models.TextField(blank=True)),
                ('imported_question_id', models.IntegerField(blank=True, null=True)),
                ('job', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='questions',
                    to='uploader.uploadjob',
                )),
            ],
            options={'ordering': ['position']},
        ),
    ]
