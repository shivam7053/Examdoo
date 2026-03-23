# import random
# from datetime import datetime
# from django.utils import timezone

# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib.auth.decorators import login_required

# from .models import Test, TestAttempt, Answer
# from core.models import Question


# # ==============================
# # 📋 TEST LIST
# # ==============================
# @login_required
# def test_list(request):
#     tests = Test.objects.all()
#     return render(request, 'tests/test_list.html', {'tests': tests})


# # ==============================
# # 🚀 START TEST
# # ==============================
# @login_required
# def start_test(request, test_id):
#     test = get_object_or_404(Test, id=test_id)

#     # Resume existing attempt
#     existing_attempt = TestAttempt.objects.filter(
#         user=request.user,
#         test=test,
#         completed=False
#     ).first()

#     if existing_attempt:
#         request.session['attempt_id'] = existing_attempt.id
#         return redirect('attempt_test')

#     subjects = test.subjects.all()
#     questions = list(Question.objects.filter(subject__in=subjects))

#     random.shuffle(questions)
#     questions = questions[:test.total_questions]

#     attempt = TestAttempt.objects.create(user=request.user, test=test)

#     # Session setup
#     request.session['questions'] = [q.id for q in questions]
#     request.session['current'] = 0
#     request.session['attempt_id'] = attempt.id

#     request.session['start_time'] = timezone.now().isoformat()
#     request.session['duration'] = test.duration * 60

#     return redirect('attempt_test')


# # ==============================
# # 🧠 ATTEMPT TEST (FINAL CLEAN)
# # ==============================
# @login_required
# def attempt_test(request):
#     question_ids = request.session.get('questions', [])
#     current = request.session.get('current', 0)
#     attempt_id = request.session.get('attempt_id')

#     if not question_ids or not attempt_id:
#         return redirect('test_list')

#     attempt = get_object_or_404(TestAttempt, id=attempt_id, user=request.user)

#     # ==========================
#     # ⏱️ TIMER
#     # ==========================
#     start_time_str = request.session.get('start_time')
#     duration = request.session.get('duration', 600)

#     remaining_time = duration

#     if start_time_str:
#         start_time = datetime.fromisoformat(start_time_str)
#         elapsed = (timezone.now() - start_time).total_seconds()
#         remaining_time = max(0, int(duration - elapsed))

#     if remaining_time <= 0:
#         return redirect('submit_test')

#     # ==========================
#     # 🔀 JUMP NAVIGATION
#     # ==========================
#     jump_to = request.GET.get('q')
#     if jump_to is not None:
#         try:
#             jump_to = int(jump_to)
#             if 0 <= jump_to < len(question_ids):
#                 request.session['current'] = jump_to
#         except:
#             pass
#         return redirect('attempt_test')

#     # ==========================
#     # 📌 CURRENT QUESTION
#     # ==========================
#     question = get_object_or_404(Question, id=question_ids[current])

#     options = [
#         ('a', question.option_a),
#         ('b', question.option_b),
#         ('c', question.option_c),
#         ('d', question.option_d),
#     ]

#     # ==========================
#     # 📊 FETCH ANSWERS (OPTIMIZED)
#     # ==========================
#     answers = Answer.objects.filter(attempt=attempt)
#     answer_map = {a.question_id: a for a in answers}

#     saved_answer = answer_map.get(question.id)

#     # ==========================
#     # 📝 HANDLE ACTIONS (NTA LOGIC)
#     # ==========================
#     if request.method == "POST":
#         action = request.POST.get("action")
#         selected = request.POST.get("answer")

#         if action == "clear":
#             Answer.objects.filter(attempt=attempt, question=question).delete()

#         elif action == "review_next":
#             Answer.objects.update_or_create(
#                 attempt=attempt,
#                 question=question,
#                 defaults={
#                     "selected_option": selected,
#                     "is_marked_for_review": True
#                 }
#             )
#             request.session['current'] = min(current + 1, len(question_ids) - 1)

#         elif action == "next":
#             Answer.objects.update_or_create(
#                 attempt=attempt,
#                 question=question,
#                 defaults={
#                     "selected_option": selected,
#                     "is_marked_for_review": False
#                 }
#             )
#             request.session['current'] = min(current + 1, len(question_ids) - 1)

#         elif action == "prev":
#             request.session['current'] = max(current - 1, 0)

#         elif action == "submit":
#             return redirect('submit_test')

#         return redirect('attempt_test')

#     # ==========================
#     # 🎨 PALETTE
#     # ==========================
#     palette = []
#     for i, qid in enumerate(question_ids):
#         ans = answer_map.get(qid)

#         palette.append({
#             'number': i + 1,
#             'index': i,
#             'answered': bool(ans and ans.selected_option),
#             'review': bool(ans and getattr(ans, 'is_marked_for_review', False)),
#             'current': i == current
#         })

#     return render(request, 'tests/attempt.html', {
#         'question': question,
#         'options': options,
#         'index': current + 1,
#         'total': len(question_ids),
#         'saved_answer': saved_answer,
#         'palette': palette,
#         'remaining_time': remaining_time
#     })


# # ==============================
# # 📊 SUBMIT TEST
# # ==============================
# @login_required
# def submit_test(request):
#     attempt_id = request.session.get('attempt_id')

#     if not attempt_id:
#         return redirect('test_list')

#     attempt = get_object_or_404(TestAttempt, id=attempt_id, user=request.user)

#     answers = Answer.objects.filter(attempt=attempt)

#     total_questions = len(request.session.get('questions', []))
#     correct = 0
#     incorrect = 0
#     attempted = 0

#     subject_stats = {}

#     for ans in answers:
#         q = ans.question
#         subject_name = q.subject.name

#         # Initialize subject
#         if subject_name not in subject_stats:
#             subject_stats[subject_name] = {
#                 'total': 0,
#                 'correct': 0,
#                 'incorrect': 0
#             }

#         subject_stats[subject_name]['total'] += 1

#         if ans.selected_option:
#             attempted += 1

#             if ans.selected_option == q.correct_answer:
#                 correct += 1
#                 subject_stats[subject_name]['correct'] += 1
#                 ans.is_correct = True
#             else:
#                 incorrect += 1
#                 subject_stats[subject_name]['incorrect'] += 1
#                 ans.is_correct = False

#             ans.save()

#     unattempted = total_questions - attempted

#     accuracy = round((correct / attempted) * 100, 2) if attempted > 0 else 0

#     # Weak & Strong topics
#     weak_topics = []
#     strong_topics = []

#     for subject, data in subject_stats.items():
#         if data['total'] > 0:
#             acc = (data['correct'] / data['total']) * 100

#             if acc < 50:
#                 weak_topics.append(subject)
#             elif acc > 75:
#                 strong_topics.append(subject)

#     # Save attempt
#     attempt.score = correct
#     attempt.completed = True
#     attempt.submitted_at = timezone.now()
#     attempt.save()

#     # Clear session
#     for key in ['questions', 'current', 'attempt_id', 'start_time', 'duration']:
#         request.session.pop(key, None)

#     return render(request, 'tests/result.html', {
#         'score': correct,
#         'total': total_questions,
#         'attempted': attempted,
#         'incorrect': incorrect,
#         'unattempted': unattempted,
#         'accuracy': accuracy,
#         'subject_stats': subject_stats,
#         'weak_topics': weak_topics,
#         'strong_topics': strong_topics
#     })


# # ==============================
# # 📜 HISTORY
# # ==============================
# @login_required
# def test_history(request):
#     attempts = TestAttempt.objects.filter(user=request.user).order_by('-started_at')
#     return render(request, 'tests/history.html', {'attempts': attempts})

import random
from datetime import datetime
from django.utils import timezone

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required

from .models import Test, TestAttempt, Answer
from core.models import Question, Subject


# ==============================
# 📋 TEST LIST
# ==============================
@login_required
def test_list(request):
    tests = Test.objects.all()
    return render(request, 'tests/test_list.html', {'tests': tests})


# ==============================
# 🚀 START TEST
# ==============================
@login_required
def start_test(request, test_id):
    test = get_object_or_404(Test, id=test_id)

    existing_attempt = TestAttempt.objects.filter(
        user=request.user, test=test, completed=False
    ).first()

    if existing_attempt:
        request.session['attempt_id'] = existing_attempt.id

        if 'questions' not in request.session:
            subjects  = test.subjects.all()
            questions = list(Question.objects.filter(subject__in=subjects).select_related('subject'))
            random.shuffle(questions)
            questions = questions[:test.total_questions]
            request.session['questions'] = [q.id for q in questions]
            request.session['current']   = 0

        if 'start_time' not in request.session:
            request.session['start_time'] = existing_attempt.started_at.isoformat()
            request.session['duration']   = test.duration * 60

        return redirect('attempt_test')

    # ── Fresh attempt ────────────────────────────
    subjects  = test.subjects.all()
    questions = list(Question.objects.filter(subject__in=subjects).select_related('subject'))
    random.shuffle(questions)
    questions = questions[:test.total_questions]

    attempt = TestAttempt.objects.create(user=request.user, test=test)

    request.session['questions']  = [q.id for q in questions]
    request.session['current']    = 0
    request.session['attempt_id'] = attempt.id
    request.session['start_time'] = timezone.now().isoformat()
    request.session['duration']   = test.duration * 60

    return redirect('attempt_test')


# ==============================
# 🧠 ATTEMPT TEST
# ==============================
@login_required
def attempt_test(request):
    question_ids = request.session.get('questions', [])
    current      = request.session.get('current', 0)
    attempt_id   = request.session.get('attempt_id')

    if not question_ids or not attempt_id:
        return redirect('test_list')

    attempt = get_object_or_404(TestAttempt, id=attempt_id, user=request.user)

    # ── Timer ─────────────────────────────────────
    start_time_str = request.session.get('start_time')
    duration       = request.session.get('duration', 600)
    remaining_time = duration

    if start_time_str:
        start_time     = datetime.fromisoformat(start_time_str)
        elapsed        = (timezone.now() - start_time).total_seconds()
        remaining_time = max(0, int(duration - elapsed))

    if remaining_time <= 0:
        return redirect('submit_test')

    # ── Jump navigation ───────────────────────────
    jump_to = request.GET.get('q')
    if jump_to is not None:
        try:
            jump_to = int(jump_to)
            if 0 <= jump_to < len(question_ids):
                request.session['current'] = jump_to
        except (ValueError, TypeError):
            pass
        return redirect('attempt_test')

    # ── Current question ──────────────────────────
    question = get_object_or_404(
        Question.objects.select_related('subject'),
        id=question_ids[current]
    )

    options = [
        ('a', question.option_a),
        ('b', question.option_b),
        ('c', question.option_c),
        ('d', question.option_d),
    ]

    # ── All answers — single DB query ─────────────
    answers    = Answer.objects.filter(attempt=attempt)
    answer_map = {a.question_id: a for a in answers}
    saved_answer = answer_map.get(question.id)

    # ── POST actions ──────────────────────────────
    if request.method == "POST":
        action   = request.POST.get("action")
        selected = request.POST.get("answer")

        if action == "clear":
            Answer.objects.filter(attempt=attempt, question=question).delete()

        elif action == "review_next":
            Answer.objects.update_or_create(
                attempt=attempt, question=question,
                defaults={"selected_option": selected or "", "is_marked_for_review": True}
            )
            request.session['current'] = min(current + 1, len(question_ids) - 1)

        elif action == "next":
            if selected:
                Answer.objects.update_or_create(
                    attempt=attempt, question=question,
                    defaults={"selected_option": selected, "is_marked_for_review": False}
                )
            request.session['current'] = min(current + 1, len(question_ids) - 1)

        elif action == "prev":
            request.session['current'] = max(current - 1, 0)

        elif action == "submit":
            return redirect('submit_test')

        return redirect('attempt_test')

    # ── Build subject-grouped palette ─────────────
    #
    # Fetch all questions in the session in one query,
    # preserving session order and keeping subject info.
    #
    qs_in_session = Question.objects.filter(
        id__in=question_ids
    ).select_related('subject').in_bulk()  # → {id: Question}

    # subject_groups: OrderedDict preserving first-seen subject order
    subject_groups = {}   # subject_name → { 'code': str, 'items': [...] }

    for i, qid in enumerate(question_ids):
        q   = qs_in_session.get(qid)
        ans = answer_map.get(qid)

        subject_name = q.subject.name if q else "Unknown"
        subject_code = q.subject.subject_code if q else "?"

        if subject_name not in subject_groups:
            subject_groups[subject_name] = {
                'code':  subject_code,
                'items': [],
                # counters updated below
                'answered': 0,
                'review':   0,
                'total':    0,
            }

        is_answered = bool(ans and ans.selected_option)
        is_review   = bool(ans and ans.is_marked_for_review)

        subject_groups[subject_name]['items'].append({
            'number':   i + 1,
            'index':    i,
            'answered': is_answered,
            'review':   is_review,
            'current':  i == current,
            'qid':      qid,
        })

        subject_groups[subject_name]['total'] += 1
        if is_answered: subject_groups[subject_name]['answered'] += 1
        if is_review:   subject_groups[subject_name]['review']   += 1

    # Flat palette (kept for backward-compat / summary strip)
    palette_flat = []
    for grp in subject_groups.values():
        palette_flat.extend(grp['items'])
    palette_flat.sort(key=lambda x: x['index'])

    # Which subject tab is active? (subject of current question)
    active_subject = question.subject.name

    # Global counts for summary strip
    total_answered = sum(1 for p in palette_flat if p['answered'])
    total_review   = sum(1 for p in palette_flat if p['review'])
    total_pending  = len(question_ids) - total_answered - total_review

    return render(request, 'tests/attempt.html', {
        'question':        question,
        'options':         options,
        'index':           current + 1,
        'total':           len(question_ids),
        'saved_answer':    saved_answer,
        # grouped palette
        'subject_groups':  subject_groups,
        'active_subject':  active_subject,
        # summary counts
        'total_answered':  total_answered,
        'total_review':    total_review,
        'total_pending':   total_pending,
        'remaining_time':  remaining_time,
        # test meta
        'test_title':      attempt.test.title,
    })


# ==============================
# 📊 SUBMIT TEST
# ==============================
@login_required
def submit_test(request):
    attempt_id = request.session.get('attempt_id')
    if not attempt_id:
        return redirect('test_list')

    attempt = get_object_or_404(TestAttempt, id=attempt_id, user=request.user)

    if attempt.completed:
        for key in ['questions', 'current', 'attempt_id', 'start_time', 'duration']:
            request.session.pop(key, None)
        return redirect('test_history')

    answers = Answer.objects.filter(attempt=attempt).select_related('question__subject')

    total_questions = len(request.session.get('questions', []))
    if total_questions == 0:
        total_questions = attempt.test.total_questions

    correct   = 0
    incorrect = 0
    attempted = 0
    subject_stats = {}

    for ans in answers:
        q            = ans.question
        subject_name = q.subject.name

        if subject_name not in subject_stats:
            subject_stats[subject_name] = {'total': 0, 'correct': 0, 'incorrect': 0}

        subject_stats[subject_name]['total'] += 1

        if ans.selected_option:
            attempted += 1
            if ans.selected_option == q.correct_answer:
                correct  += 1
                subject_stats[subject_name]['correct'] += 1
                ans.is_correct = True
            else:
                incorrect += 1
                subject_stats[subject_name]['incorrect'] += 1
                ans.is_correct = False
            ans.save()

    unattempted = total_questions - attempted
    accuracy    = round((correct / attempted) * 100, 2) if attempted > 0 else 0

    weak_topics   = []
    strong_topics = []
    for subject, data in subject_stats.items():
        if data['total'] > 0:
            acc = (data['correct'] / data['total']) * 100
            if acc < 50:
                weak_topics.append(subject)
            elif acc > 75:
                strong_topics.append(subject)

    attempt.score        = correct
    attempt.completed    = True
    attempt.submitted_at = timezone.now()
    attempt.save()

    for key in ['questions', 'current', 'attempt_id', 'start_time', 'duration']:
        request.session.pop(key, None)

    return render(request, 'tests/result.html', {
        'score':         correct,
        'total':         total_questions,
        'attempted':     attempted,
        'incorrect':     incorrect,
        'unattempted':   unattempted,
        'accuracy':      accuracy,
        'subject_stats': subject_stats,
        'weak_topics':   weak_topics,
        'strong_topics': strong_topics,
    })


# ==============================
# 📜 HISTORY
# ==============================
@login_required
def test_history(request):
    attempts = TestAttempt.objects.filter(
        user=request.user, completed=True
    ).select_related('test').order_by('-started_at')
    return render(request, 'tests/history.html', {'attempts': attempts})