from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


class UploadJob(models.Model):
    """
    Tracks a single bulk-upload session.
    One file → one job → many ParsedQuestions.
    """

    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('parsing',    'Parsing'),
        ('review',     'Ready for Review'),
        ('importing',  'Importing'),
        ('done',       'Done'),
        ('error',      'Error'),
    ]

    uploaded_by  = models.ForeignKey(User, on_delete=models.CASCADE)
    original_file = models.FileField(upload_to='uploads/bulk/')
    file_name     = models.CharField(max_length=255)
    file_type     = models.CharField(max_length=10)   # 'pdf' | 'docx'

    status        = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True)

    # After review, these are set before creating the real Test
    test_title       = models.CharField(max_length=255, blank=True)
    test_description = models.TextField(blank=True)
    test_duration    = models.IntegerField(default=60, help_text="Minutes")
    subject_id       = models.IntegerField(null=True, blank=True)

    # Link to the created Test (set after import)
    created_test_id  = models.IntegerField(null=True, blank=True)

    total_parsed   = models.IntegerField(default=0)
    total_imported = models.IntegerField(default=0)

    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Job #{self.id} — {self.file_name} [{self.status}]"


class ParsedQuestion(models.Model):
    """
    A question extracted from the uploaded file, before it becomes
    a real core.Question. The user can edit / delete these before import.
    """

    DIFFICULTY_CHOICES = [
        ('easy',   'Easy'),
        ('medium', 'Medium'),
        ('hard',   'Hard'),
    ]

    ANSWER_CHOICES = [
        ('a', 'A'), ('b', 'B'), ('c', 'C'), ('d', 'D'),
    ]

    job      = models.ForeignKey(UploadJob, on_delete=models.CASCADE, related_name='questions')
    position = models.IntegerField(default=0)   # order in file

    content        = models.TextField()
    option_a       = models.TextField()
    option_b       = models.TextField()
    option_c       = models.TextField()
    option_d       = models.TextField()
    correct_answer = models.CharField(max_length=1, choices=ANSWER_CHOICES)
    solution       = models.TextField(blank=True)
    difficulty     = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')

    # Review flags
    is_approved = models.BooleanField(default=True)   # unchecked = skip on import
    has_error   = models.BooleanField(default=False)  # flagged by parser
    error_note  = models.TextField(blank=True)

    # After import
    imported_question_id = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ['position']

    def __str__(self):
        return f"PQ #{self.id} (Job #{self.job_id}) — {self.content[:60]}"
