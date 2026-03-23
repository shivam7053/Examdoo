from django.shortcuts import render,redirect
from .models import Subject, Question
from django.contrib.auth.decorators import login_required
from accounts.decorators import admin_required
from tests.models import TestAttempt, Test


@login_required
def dashboard(request):
    attempts = TestAttempt.objects.filter(user=request.user).order_by('-id')
    tests = Test.objects.all()[:5]   # show top 5 tests

    total_tests = attempts.count()
    avg_score = 0

    if total_tests > 0:
        avg_score = sum([a.score for a in attempts]) / total_tests

    return render(request, 'core/dashboard.html', {
        'total_tests': total_tests,
        'avg_score': round(avg_score, 2),
        'latest_attempts': attempts[:5],
        'tests': tests   # ✅ pass tests
    })




@admin_required
def admin_panel(request):
    return render(request, 'core/admin_panel.html')


@admin_required
def add_subject(request):
    if request.method == "POST":
        name = request.POST['name']
        code = request.POST['code']

        Subject.objects.create(name=name, subject_code=code)
        return redirect('admin_panel')

    return render(request, 'core/add_subject.html')


@admin_required
def add_question(request):
    subjects = Subject.objects.all()

    if request.method == "POST":
        Question.objects.create(
            subject_id=request.POST['subject'],
            content=request.POST['content'],
            option_a=request.POST['a'],
            option_b=request.POST['b'],
            option_c=request.POST['c'],
            option_d=request.POST['d'],
            correct_answer=request.POST['correct'],
            difficulty=request.POST['difficulty']
        )
        return redirect('question_list')

    return render(request, 'core/add_question.html', {'subjects': subjects})


@admin_required
def question_list(request):
    subject_filter = request.GET.get('subject')

    questions = Question.objects.all()

    if subject_filter:
        questions = questions.filter(subject_id=subject_filter)

    subjects = Subject.objects.all()

    return render(request, 'core/question_list.html', {
        'questions': questions,
        'subjects': subjects
    })