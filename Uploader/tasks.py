"""
uploader/tasks.py
─────────────────
Handles the actual parsing work. Designed to run synchronously in a
thread (via threading.Thread) so no Celery/Redis is required.

If you later add Celery, just decorate parse_job with @shared_task.
"""

from __future__ import annotations

import logging
import threading
from django.conf import settings

logger = logging.getLogger(__name__)


def parse_job_sync(job_id: int) -> None:
    """
    Called in a background thread from the view.
    Reads the uploaded file, calls the parser, and saves ParsedQuestions.
    """
    # Import here to avoid circular imports
    from .models import UploadJob, ParsedQuestion
    from .parser import extract_text, parse_mcqs_regex

    try:
        job = UploadJob.objects.get(id=job_id)
    except UploadJob.DoesNotExist:
        logger.error("UploadJob #%d not found.", job_id)
        return

    job.status = 'parsing'
    job.save(update_fields=['status'])

    try:
        # ── 1. Extract text ───────────────────────
        file_path = job.original_file.path
        raw_text  = extract_text(file_path, job.file_type)

        # ── 2. Parse MCQs ─────────────────────────
        logger.info("Job #%d: parsing MCQs using regex.", job_id)
        parsed = parse_mcqs_regex(raw_text)

        if not parsed:
            job.status = 'error'
            job.error_message = (
                "No MCQs could be extracted from the file. "
                "Make sure the document contains properly formatted "
                "multiple-choice questions."
            )
            job.save(update_fields=['status', 'error_message'])
            return

        # ── 3. Save ParsedQuestions ───────────────
        # Delete any previous parsed questions for this job (re-parse support)
        ParsedQuestion.objects.filter(job=job).delete()

        bulk = []
        for i, q in enumerate(parsed):
            has_error = (
                not q['option_a'] or
                not q['option_b'] or
                not q['content']
            )
            bulk.append(ParsedQuestion(
                job=job,
                position=i,
                content=q['content'],
                option_a=q['option_a'],
                option_b=q['option_b'],
                option_c=q['option_c'],
                option_d=q['option_d'],
                correct_answer=q['correct_answer'],
                solution=q['solution'],
                difficulty=q['difficulty'],
                has_error=has_error,
                error_note='Missing options' if has_error else '',
                is_approved=not has_error,
            ))

        ParsedQuestion.objects.bulk_create(bulk)

        job.status       = 'review'
        job.total_parsed = len(bulk)
        job.save(update_fields=['status', 'total_parsed'])

        logger.info("Job #%d: parsed %d questions.", job_id, len(bulk))

    except Exception as exc:
        logger.exception("Job #%d failed: %s", job_id, exc)
        job.status        = 'error'
        job.error_message = str(exc)
        job.save(update_fields=['status', 'error_message'])


def launch_parse_job(job_id: int) -> None:
    """
    Spawns parse_job_sync in a daemon thread.
    Replace with Celery's .delay() call if you add Celery later.
    """
    t = threading.Thread(target=parse_job_sync, args=(job_id,), daemon=True)
    t.start()
