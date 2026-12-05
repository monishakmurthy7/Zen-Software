"""One common final project for every programming batch (only the language
changes) and a separate one for web development batches.

Run:  python src\\manage.py seed_final_projects
Safe to run again: batches that already have a final project are skipped.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from batches.models import Batch
from projects.models import Project, ProjectSubmission

PREFIX = "Final Project"
WEB_WORDS = ("web", "html", "css", "javascript", "react", "django", "php", "frontend")

PROGRAMMING = (
    "Expense Tracker ({language})",
    "Build an application in {language} that tracks the monthly expenses of 10 users.\n\n"
    "Must have:\n"
    "- Add, edit and delete an expense (amount, category, date)\n"
    "- Monthly total for each user\n"
    "- A simple summary report (top categories, highest spender)\n"
    "- Clear instructions to run it\n\n"
    "You are free to use any library or resource. "
    "Submit your GitHub link, a ZIP of the project, or both.",
)
WEB = (
    "Business Website (Web Development)",
    "Build a responsive multi-page website for a small local business "
    "(a bakery, gym, salon or similar).\n\n"
    "Must have:\n"
    "- Home, About, Services and Contact pages\n"
    "- A contact form with validation\n"
    "- Works well on mobile and desktop\n"
    "- Clean, consistent design\n\n"
    "You are free to use any framework or library. "
    "Submit your GitHub link, a ZIP of the project, or both.",
)

REVIEWS = [
    ("approved", "Well done. Clean code and a clear README."),
    ("submitted", ""),
    ("changes_requested", "Please add the monthly summary and update the README."),
]


def is_web(course):
    return any(w in course.title.lower() for w in WEB_WORDS)


class Command(BaseCommand):
    help = "Create the common final project for every batch."

    def handle(self, *args, **options):
        deadline = timezone.localdate() + timedelta(days=30)
        made = 0
        for batch in Batch.objects.select_related("course", "trainer__user"):
            if batch.status == "completed":
                continue
            if Project.objects.filter(batch=batch, title__startswith=PREFIX).exists():
                continue
            if is_web(batch.course):
                title, brief = WEB
            else:
                language = batch.course.title.split(" with ")[0].strip()
                title, brief = PROGRAMMING[0].format(language=language), PROGRAMMING[1].format(language=language)
            project = Project.objects.create(
                batch=batch,
                title=f"{PREFIX}: {title}",
                description=brief,
                deadline=deadline,
                created_by=batch.trainer.user if batch.trainer else None,
            )
            made += 1
            members = list(batch.students.select_related("user").order_by("pk"))
            for (status, feedback), s in zip(REVIEWS, members):
                if not s.user.username.startswith("demo_"):
                    continue
                ProjectSubmission.objects.get_or_create(
                    project=project, student=s,
                    defaults={
                        "repo_url": f"https://github.com/{s.user.username}/final-project",
                        "note": "Final project submission.",
                        "status": status,
                        "feedback": feedback,
                    },
                )
        self.stdout.write(self.style.SUCCESS(f"{made} final project(s) created."))