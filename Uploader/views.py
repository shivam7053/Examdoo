"""
uploader/views.py
"""

from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db import transaction
from django.urls import reverse

from .models import UploadJob, ParsedQuestion
from .tasks import launch_parse_job


ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}
MAX_UPLOAD_MB = 20


# ══════════════════════════════════════════════════════════════
# HELPER — always returns a fresh subject queryset
# ══════════════════════════════════════════════════════════════

def _get_subjects():
    """
    Import Subject here so this works regardless of app label.
    Returns all subjects ordered by name.
    """
    try:
        from core.models import Subject
        return list(Subject.objects.all().order_by('name'))
    except Exception:
        return []


# ══════════════════════════════════════════════════════════════
# STEP 1 — UPLOAD
# ══════════════════════════════════════════════════════════════

@login_required
def upload_start(request):
    subjects = _get_subjects()

    if request.method == 'POST':
        f          = request.FILES.get('document')
        title      = request.POST.get('test_title', '').strip()
        desc       = request.POST.get('test_description', '').strip()
        duration   = request.POST.get('test_duration', '60').strip()
        subject_id = request.POST.get('subject_id', '').strip()
        new_subj_name = request.POST.get('new_subject_name', '').strip()
        new_subj_code = request.POST.get('new_subject_code', '').strip().upper()

        errors = []

        # Subject Logic
        is_creating_new = False
        if not subject_id:
            if new_subj_name and new_subj_code:
                from core.models import Subject
                if Subject.objects.filter(subject_code=new_subj_code).exists():
                    errors.append(f"Subject code '{new_subj_code}' already exists.")
                else:
                    is_creating_new = True
            else:
                errors.append("Please select a subject or provide details for a new one.")

        if not f:
            errors.append("Please select a file to upload.")
        else:
            ext = f.name.rsplit('.', 1)[-1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                errors.append(f"Unsupported file type '.{ext}'. Upload a PDF or DOCX.")
            if f.size > MAX_UPLOAD_MB * 1024 * 1024:
                errors.append(f"File too large. Maximum is {MAX_UPLOAD_MB} MB.")

        if not title:
            errors.append("Test title is required.")

        try:
            duration = int(duration)
            if not (1 <= duration <= 300):
                raise ValueError
        except (ValueError, TypeError):
            errors.append("Duration must be between 1 and 300 minutes.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'uploader/upload_start.html', {
                'subjects':  subjects,
                'form_data': request.POST,
            })

        # Create subject if needed
        if is_creating_new:
            from core.models import Subject
            s = Subject.objects.create(name=new_subj_name, subject_code=new_subj_code)
            subject_id = s.id

        ext = f.name.rsplit('.', 1)[-1].lower()
        job = UploadJob.objects.create(
            uploaded_by      = request.user,
            original_file    = f,
            file_name        = f.name,
            file_type        = ext,
            test_title       = title,
            test_description = desc,
            test_duration    = int(duration),
            subject_id       = int(subject_id),
            status           = 'pending',
        )

        launch_parse_job(job.id)
        return redirect('uploader:job_parsing', job_id=job.id)

    return render(request, 'uploader/upload_start.html', {
        'subjects': subjects,
    })


# ══════════════════════════════════════════════════════════════
# STEP 2 — PARSING PROGRESS + AJAX POLL
# ══════════════════════════════════════════════════════════════

@login_required
def job_parsing(request, job_id):
    job = get_object_or_404(UploadJob, id=job_id, uploaded_by=request.user)
    return render(request, 'uploader/job_parsing.html', {'job': job})


@login_required
def job_status_api(request, job_id):
    job = get_object_or_404(UploadJob, id=job_id, uploaded_by=request.user)

    redirect_url = None
    if job.status == 'review':
        redirect_url = reverse('uploader:job_review', kwargs={'job_id': job.id})
    elif job.status == 'done':
        redirect_url = reverse('uploader:job_done', kwargs={'job_id': job.id})

    return JsonResponse({
        'status':       job.status,
        'total_parsed': job.total_parsed,
        'error':        job.error_message,
        'redirect':     redirect_url,
    })


# ══════════════════════════════════════════════════════════════
# STEP 3 — REVIEW & EDIT
# ══════════════════════════════════════════════════════════════

@login_required
def job_review(request, job_id):
    job = get_object_or_404(UploadJob, id=job_id, uploaded_by=request.user)

    if job.status not in ('review', 'error'):
        return redirect('uploader:job_parsing', job_id=job.id)

    subjects = _get_subjects()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action in ('save_and_continue', 'save'):
            _save_review_form(request, job)
            messages.success(request, "Changes saved.")
            if action == 'save_and_continue':
                return redirect('uploader:job_import', job_id=job.id)
            return redirect('uploader:job_review', job_id=job.id)

        elif action == 're_parse':
            job.status = 'pending'
            job.error_message = ''
            job.save(update_fields=['status', 'error_message'])
            launch_parse_job(job.id)
            return redirect('uploader:job_parsing', job_id=job.id)

    questions = job.questions.all()
    return render(request, 'uploader/job_review.html', {
        'job':            job,
        'questions':      questions,
        'subjects':       subjects,
        'approved_count': questions.filter(is_approved=True).count(),
        'error_count':    questions.filter(has_error=True).count(),
    })


def _save_review_form(request, job):
    job.test_title       = request.POST.get('test_title',       job.test_title).strip()
    job.test_description = request.POST.get('test_description', job.test_description).strip()
    try:
        job.subject_id   = int(request.POST.get('subject_id',  job.subject_id))
    except (ValueError, TypeError):
        pass
    try:
        job.test_duration = int(request.POST.get('test_duration', job.test_duration))
    except (ValueError, TypeError):
        pass
    job.save(update_fields=['test_title', 'test_description', 'subject_id', 'test_duration'])

    question_ids = request.POST.getlist('question_ids')
    bulk_update  = []
    for qid in question_ids:
        try:
            q = ParsedQuestion.objects.get(id=int(qid), job=job)
        except (ParsedQuestion.DoesNotExist, ValueError):
            continue
        q.content        = request.POST.get(f'content_{qid}',    q.content).strip()
        q.option_a       = request.POST.get(f'option_a_{qid}',   q.option_a).strip()
        q.option_b       = request.POST.get(f'option_b_{qid}',   q.option_b).strip()
        q.option_c       = request.POST.get(f'option_c_{qid}',   q.option_c).strip()
        q.option_d       = request.POST.get(f'option_d_{qid}',   q.option_d).strip()
        q.correct_answer = request.POST.get(f'correct_{qid}',    q.correct_answer)
        q.solution       = request.POST.get(f'solution_{qid}',   q.solution).strip()
        q.difficulty     = request.POST.get(f'difficulty_{qid}', q.difficulty)
        q.is_approved    = f'approved_{qid}' in request.POST
        bulk_update.append(q)

    if bulk_update:
        ParsedQuestion.objects.bulk_update(
            bulk_update,
            ['content', 'option_a', 'option_b', 'option_c', 'option_d',
             'correct_answer', 'solution', 'difficulty', 'is_approved']
        )


# ══════════════════════════════════════════════════════════════
# STEP 4 — IMPORT
# ══════════════════════════════════════════════════════════════

@login_required
def job_import(request, job_id):
    job = get_object_or_404(UploadJob, id=job_id, uploaded_by=request.user)

    if job.status != 'review':
        messages.error(request, "Job is not ready for import.")
        return redirect('uploader:job_review', job_id=job.id)

    approved = job.questions.filter(is_approved=True)
    if not approved.exists():
        messages.error(request, "No approved questions to import.")
        return redirect('uploader:job_review', job_id=job.id)

    from core.models import Subject, Question
    from tests.models import Test

    try:
        subject = Subject.objects.get(id=job.subject_id)
    except Subject.DoesNotExist:
        messages.error(request, "Selected subject no longer exists.")
        return redirect('uploader:job_review', job_id=job.id)

    from tests.models import Test

    with transaction.atomic():
        test = Test.objects.create(
            title           = job.test_title,
            description     = job.test_description,
            total_questions = approved.count(),
            duration        = job.test_duration,
        )
        test.subjects.add(subject)

        imported = 0
        for pq in approved.order_by('position'):
            q = Question.objects.create(
                subject        = subject,
                content        = pq.content,
                option_a       = pq.option_a,
                option_b       = pq.option_b,
                option_c       = pq.option_c,
                option_d       = pq.option_d,
                correct_answer = pq.correct_answer,
                solution       = pq.solution,
                difficulty     = pq.difficulty,
            )
            pq.imported_question_id = q.id
            pq.save(update_fields=['imported_question_id'])
            
            # Link the question to the test
            test.questions.add(q)
            imported += 1

        job.status          = 'done'
        job.total_imported  = imported
        job.created_test_id = test.id
        job.save(update_fields=['status', 'total_imported', 'created_test_id'])

    messages.success(request,
        f'Successfully imported {imported} questions into "{test.title}".')
    return redirect('uploader:job_done', job_id=job.id)


# ══════════════════════════════════════════════════════════════
# STEP 5 — DONE
# ══════════════════════════════════════════════════════════════

@login_required
def job_done(request, job_id):
    job = get_object_or_404(UploadJob, id=job_id, uploaded_by=request.user)
    return render(request, 'uploader/job_done.html', {'job': job})


# ══════════════════════════════════════════════════════════════
# LIST + DELETE
# ══════════════════════════════════════════════════════════════

@login_required
def job_list(request):
    jobs = UploadJob.objects.filter(uploaded_by=request.user)
    return render(request, 'uploader/job_list.html', {'jobs': jobs})


@login_required
@require_POST
def job_delete(request, job_id):
    job = get_object_or_404(UploadJob, id=job_id, uploaded_by=request.user)
    job.original_file.delete(save=False)
    job.delete()
    messages.success(request, "Upload job deleted.")
    return redirect('uploader:job_list')