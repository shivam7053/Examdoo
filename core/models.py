from django.db import models

class Subject(models.Model):
    name = models.CharField(max_length=100)
    subject_code = models.CharField(max_length=10, unique=True, db_index=True)

    def __str__(self):
        return f"{self.name} ({self.subject_code})"


class Question(models.Model):
    ANSWER_CHOICES = [
        ('a', 'A'),
        ('b', 'B'),
        ('c', 'C'),
        ('d', 'D'),
    ]

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="questions")

    content = models.TextField()

    option_a = models.TextField()
    option_b = models.TextField()
    option_c = models.TextField()
    option_d = models.TextField()

    correct_answer = models.CharField(max_length=1, choices=ANSWER_CHOICES)
    solution = models.TextField()

    difficulty = models.CharField(max_length=10, choices=[
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard')
    ], default='medium', db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Q{self.id} - {self.subject.name}"