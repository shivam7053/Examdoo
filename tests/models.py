from django.db import models
from django.conf import settings
from core.models import Subject, Question

User = settings.AUTH_USER_MODEL


class Test(models.Model):
    title = models.CharField(max_length=255)
    subjects = models.ManyToManyField(Subject)
    questions = models.ManyToManyField(Question, related_name='tests')
    description = models.TextField()

    total_questions = models.IntegerField(default=10)
    duration = models.IntegerField(help_text="Time in minutes")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class TestAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    test = models.ForeignKey(Test, on_delete=models.CASCADE)

    score = models.IntegerField(default=0)
    completed = models.BooleanField(default=False)

    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)


class Answer(models.Model):
    attempt = models.ForeignKey(TestAttempt, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)

    selected_option = models.CharField(max_length=1, null=True, blank=True)
    is_correct = models.BooleanField(default=False)

    # ✅ ADD THIS
    is_marked_for_review = models.BooleanField(default=False)