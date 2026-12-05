from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from assignments.models import Assignment, Submission
from batches.models import Batch
from projects.models import Project, ProjectSubmission
from students.models import Student

DEMO_STUDENTS = [
    ("demo_arjun", "Arjun", "Kumar"),
    ("demo_priya", "Priya", "Nair"),
    ("demo_sahana", "Sahana", "Rao"),
    ("demo_stella", "Stella", "Joseph"),
    ("demo_kavitha", "Kavitha", "Nagaraj"),
    ("demo_irfan", "Mohammad", "Irfan"),
    ("demo_rohan", "Rohan", "Sharma"),
    ("demo_ananya", "Ananya", "Deshmukh"),
    ("demo_sourav", "Sourav", "Banerjee"),
    ("demo_disha", "Disha", "Reddy"),
]
DEMO_PASSWORD = "Demo@1234"


class Command(BaseCommand):
    help = "Create demo students, assignments and submissions for testing."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Delete all demo data")

    def handle(self, *args, **options):
        if options["clear"]:
            Assignment.objects.filter(title__startswith="Demo - ").delete()
            deleted = User.objects.filter(username__startswith="demo_").delete()
            self.stdout.write(self.style.SUCCESS(f"Demo data removed. {deleted}"))
            return

        today = timezone.localdate()
        now = timezone.now()

        # 1. Demo students
        students = []
        for username, first, last in DEMO_STUDENTS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": f"{username}@example.com",
                    "role": User.Role.STUDENT,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
            student, _ = Student.objects.get_or_create(user=user)
            students.append(student)

        # 2. Put them in every batch (as long as there is room)
        for batch in Batch.objects.select_related("course"):
            room = batch.capacity - batch.students.count()
            for s in students:
                if room > 0 and not batch.students.filter(pk=s.pk).exists():
                    batch.students.add(s)
                    room -= 1
            members = [s for s in students if batch.students.filter(pk=s.pk).exists()]

            # 3. Two assignments per batch: one past due, one upcoming
            specs = [
                (f"Demo - {batch.course.title} basics", -7, 100),
                (f"Demo - {batch.course.title} mini task", 5, 50),
            ]
            for title, offset, max_marks in specs:
                assignment, _ = Assignment.objects.get_or_create(
                    batch=batch,
                    title=title,
                    defaults={
                        "description": "Demo assignment created for testing.",
                        "due_date": today + timedelta(days=offset),
                        "max_marks": max_marks,
                    },
                )
                for i, s in enumerate(members):
                    if offset < 0:
                        if i == len(members) - 1:
                            continue  # last student has not submitted
                    elif i != 0:
                        continue  # upcoming: only the first student submitted
                    if Submission.objects.filter(assignment=assignment, student=s).exists():
                        continue

                    late = offset < 0 and i == 1
                    sub = Submission(
                        assignment=assignment,
                        student=s,
                        notes="Demo submission.",
                        submitted_on=now - timedelta(days=3 if late else 8 if offset < 0 else 1),
                    )
                    sub.file.save(
                        f"demo_{s.user.username}.txt",
                        ContentFile(f"Demo work by {s.user.username}".encode()),
                        save=False,
                    )
                    if offset < 0 and i < 2:
                        sub.marks = int(max_marks * (0.9 if i == 0 else 0.7))
                        sub.feedback = "Good work." if i == 0 else "Needs a little more detail."
                        sub.graded_on = now
                    sub.save()

        # 4. Submissions on the projects that already exist
        for project in Project.objects.select_related("batch"):
            members = [s for s in students if project.batch.students.filter(pk=s.pk).exists()]
            for i, s in enumerate(members[:3]):
                ProjectSubmission.objects.get_or_create(
                    project=project,
                    student=s,
                    defaults={
                        "repo_url": f"https://github.com/{s.user.username}/project",
                        "note": "Demo project submission.",
                        "status": (
                            ProjectSubmission.Status.APPROVED
                            if i == 0
                            else ProjectSubmission.Status.SUBMITTED
                        ),
                        "feedback": "Approved." if i == 0 else "",
                    },
                )

        self.stdout.write(self.style.SUCCESS("Demo data created."))
        self.stdout.write(f"Student logins: demo_arjun, demo_priya, demo_sahana, ... / {DEMO_PASSWORD}")