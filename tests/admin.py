from django.contrib import admin
from .models import Test, TestAttempt, Answer

admin.site.register(Test)
admin.site.register(TestAttempt)
admin.site.register(Answer)
