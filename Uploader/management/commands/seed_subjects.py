"""
Management command: seed_subjects
Creates a default set of subjects so the uploader has options to show.

Usage:
    # Create the default built-in subject list
    python manage.py seed_subjects

    # Add a custom subject
    python manage.py seed_subjects --name "Organic Chemistry" --code OCH

    # List all existing subjects
    python manage.py seed_subjects --list
"""

from django.core.management.base import BaseCommand


DEFAULT_SUBJECTS = [
    ("Mathematics",          "MATH"),
    ("Physics",              "PHY"),
    ("Chemistry",            "CHEM"),
    ("Biology",              "BIO"),
    ("English",              "ENG"),
    ("History",              "HIST"),
    ("Geography",            "GEO"),
    ("Computer Science",     "CS"),
    ("Economics",            "ECO"),
    ("Political Science",    "POL"),
]


class Command(BaseCommand):
    help = 'Seed default subjects into the database for the Bulk Uploader'

    def add_arguments(self, parser):
        parser.add_argument(
            '--name', type=str,
            help='Name of a single custom subject to add',
        )
        parser.add_argument(
            '--code', type=str,
            help='Short code for the custom subject (e.g. PHY)',
        )
        parser.add_argument(
            '--list', action='store_true',
            help='List all existing subjects and exit',
        )

    def handle(self, *args, **options):
        from core.models import Subject

        # ── List mode ─────────────────────────────────────────
        if options['list']:
            subjects = Subject.objects.all().order_by('name')
            if not subjects:
                self.stdout.write(self.style.WARNING('No subjects in database yet.'))
                self.stdout.write('Run:  python manage.py seed_subjects')
                return
            self.stdout.write(
                self.style.HTTP_INFO(f'\n{"ID":>4}  {"Code":<10}  Name')
            )
            self.stdout.write('─' * 40)
            for s in subjects:
                self.stdout.write(f'{s.id:>4}  {s.subject_code:<10}  {s.name}')
            self.stdout.write(f'\nTotal: {subjects.count()} subject(s)\n')
            return

        # ── Single custom subject ──────────────────────────────
        if options['name'] or options['code']:
            name = (options['name'] or '').strip()
            code = (options['code'] or '').strip().upper()

            if not name or not code:
                self.stderr.write(self.style.ERROR(
                    'Both --name and --code are required when adding a custom subject.'
                ))
                return

            obj, created = Subject.objects.get_or_create(
                subject_code=code,
                defaults={'name': name},
            )
            if created:
                self.stdout.write(self.style.SUCCESS(
                    f'Created: {obj.name} ({obj.subject_code})'
                ))
            else:
                self.stdout.write(self.style.WARNING(
                    f'Already exists: {obj.name} ({obj.subject_code})'
                ))
            return

        # ── Default bulk seed ──────────────────────────────────
        self.stdout.write('Seeding default subjects...\n')
        created_count = 0
        skipped_count = 0

        for name, code in DEFAULT_SUBJECTS:
            obj, created = Subject.objects.get_or_create(
                subject_code=code,
                defaults={'name': name},
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ Created  : {name} ({code})')
                )
                created_count += 1
            else:
                self.stdout.write(
                    f'  – Skipped  : {name} ({code})  [already exists]'
                )
                skipped_count += 1

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(
            f'Done — {created_count} created, {skipped_count} already existed.'
        ))
        self.stdout.write(
            '\nRun  python manage.py seed_subjects --list  to see all subjects.'
        )