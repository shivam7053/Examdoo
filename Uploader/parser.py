"""
uploader/parser.py
──────────────────
Two-stage pipeline:
  1. extract_text(path, file_type)  →  raw text string
  2. parse_mcqs_regex(text)        →  list of dicts

Dependencies (add to requirements.txt):
    pdfplumber>=0.10.0
    python-docx>=1.1.0
"""

from __future__ import annotations

import json
import re
import logging

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════
# STAGE 1 — TEXT EXTRACTION
# ══════════════════════════════════════════════════════════════

def extract_text_from_pdf(file_path: str) -> str:
    """Extract all text from a PDF using pdfplumber."""
    try:
        import pdfplumber
    except ImportError:
        raise ImportError(
            "pdfplumber is not installed. Run: pip install pdfplumber"
        )

    pages = []
    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                pages.append(f"[Page {i + 1}]\n{text.strip()}")

    if not pages:
        raise ValueError("Could not extract any text from the PDF. "
                         "It may be scanned/image-only.")
    return "\n\n".join(pages)


def extract_text_from_docx(file_path: str) -> str:
    """Extract all text from a DOCX file using python-docx."""
    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "python-docx is not installed. Run: pip install python-docx"
        )

    doc = Document(file_path)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    # Also pull text from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text and text not in paragraphs:
                    paragraphs.append(text)

    if not paragraphs:
        raise ValueError("Could not extract any text from the DOCX file.")
    return "\n".join(paragraphs)


def extract_text(file_path: str, file_type: str) -> str:
    """Route to the correct extractor based on file type."""
    ft = file_type.lower().strip('.')
    if ft == 'pdf':
        return extract_text_from_pdf(file_path)
    elif ft in ('docx', 'doc'):
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


# ══════════════════════════════════════════════════════════════
# STAGE 2 (FALLBACK) — Regex-based parser (no API needed)
# Use this when Claude API is not configured.
# Handles common MCQ formats found in PDFs/DOCX files.
# ══════════════════════════════════════════════════════════════

def parse_mcqs_regex(raw_text: str) -> list[dict]:
    """
    Fallback regex parser. Handles formats like:

    Q1. What is ...?
    (A) Option A
    (B) Option B
    (C) Option C
    (D) Option D
    Answer: A

    or:

    1) Question text
    a. Option A
    b. Option B
    c. Option C
    d. Option D
    Correct: b
    """

    questions = []

    # Split on question boundaries
    q_pattern = re.compile(
        r'(?:^|\n)\s*(?:Q\.?\s*)?(\d+)[.)]\s+(.+?)(?=\n\s*(?:Q\.?\s*)?\d+[.)]\s|\Z)',
        re.DOTALL | re.IGNORECASE
    )

    option_pattern = re.compile(
        r'(?:\n|^)\s*(?:\(?([A-Da-d])[.)]\)?)\s+(.+?)(?=\n\s*(?:\(?[A-Da-d][.)]\)?)\s|\n\s*(?:[Aa]ns|[Cc]orrect)|\Z)',
        re.DOTALL
    )

    answer_pattern = re.compile(
        r'(?:answer|correct|ans)[:\s]*\(?([A-Da-d])\)?',
        re.IGNORECASE
    )

    for match in q_pattern.finditer(raw_text):
        q_text  = match.group(2).strip()
        q_block = q_text

        opts = {'a': '', 'b': '', 'c': '', 'd': ''}
        for om in option_pattern.finditer('\n' + q_block):
            key = om.group(1).lower()
            val = om.group(2).strip()
            val = re.sub(r'\n\s*', ' ', val).strip()
            if key in opts:
                opts[key] = val

        am = answer_pattern.search(q_block)
        correct = am.group(1).lower() if am else 'a'

        # Extract question content by taking everything before the first option
        first_opt = option_pattern.search('\n' + q_block)
        content = q_block[:first_opt.start()].strip() if first_opt else q_block.strip()

        if not content:
            continue

        questions.append({
            'content':        content,
            'option_a':       opts['a'],
            'option_b':       opts['b'],
            'option_c':       opts['c'],
            'option_d':       opts['d'],
            'correct_answer': correct,
            'solution':       '',
            'difficulty':     'medium',
        })

    return questions
