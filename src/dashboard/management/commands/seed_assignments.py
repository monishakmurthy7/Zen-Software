import random
from datetime import datetime, time, timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from assignments.models import Assignment, Submission
from batches.models import Batch
from certificates.models import Certificate

TOPICS = ["Fundamentals", "Practice Exercises", "Mini Project"]

FEEDBACK_HIGH = "Excellent work. Clean and well explained."
FEEDBACK_MID = "Good effort. Review the edge cases and tidy the structure."
FEEDBACK_LOW = "Needs improvement. Revisit the basics and resubmit similar practice."


def feedback_for(marks, max_marks):
    pct = marks * 100 / max_marks
    if pct >= 80:
        return FEEDBACK_HIGH
    if pct >= 60:
        return FEEDBACK_MID
    return FEEDBACK_LOW


def aware(day, hour=18):
    return timezone.make_aware(datetime.combine(day, time(hour, 0)))


class Command(BaseCommand):
    help = "Create demo assignments and submissions for ongoing and completed batches."

    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()
        made_a = made_s = 0

        batches = (
            Batch.objects.filter(
                status__in=[Batch.Status.ONGOING, Batch.Status.COMPLETED],
                students__isnull=False,
            )
            .distinct()
            .select_related("course")
        )

        for batch in batches:
            completed = batch.status == Batch.Status.COMPLETED
            students = list(batch.students.order_by("id"))
            certified = set(
                Certificate.objects.filter(batch=batch).values_list(
                    "student_id", flat=True
                )
            )

            # Due dates
            if completed:
                end = batch.end_date or today - timedelta(days=10)
                start = batch.start_date
                span = max((end - start).days, 6)
                dues = [start + timedelta(days=span * i // 3) for i in (1, 2, 3)]
                dues = [min(d, end) for d in dues]
            else:
                dues = [
                    today - timedelta(days=14),
                    today - timedelta(days=5),
                    today + timedelta(days=7),
                ]

            for idx, due in enumerate(dues):
                title = f"{batch.course.title}: Assignment {idx + 1} - {TOPICS[idx]}"
                assignment, created = Assignment.objects.get_or_create(
                    batch=batch,
                    title=title,
                    defaults={
                        "description": (
                            f"Complete the {TOPICS[idx].lower()} for "
                            f"{batch.course.title} and upload your work."
                        ),
                        "due_date": due,
                        "max_marks": 100,
                    },
                )
                made_a += int(created)

                for student in students:
                    rng = random.Random(batch.pk * 100000 + student.pk * 10 + idx)
                    ability_rng = random.Random(batch.pk * 100000 + student.pk)
                    if completed:
                        base = (
                            ability_rng.randint(72, 94)
                            if student.pk in certified
                            else ability_rng.randint(50, 85)
                        )
                    else:
                        base = ability_rng.randint(50, 92)

                    # Does this student submit?
                    if completed:
                        submits = True
                    elif assignment.due_date < today:
                        submits = rng.random() < 0.8
                    else:
                        submits = rng.random() < 0.25
                    if not submits:
                        continue

                    # Is it graded?
                    if completed:
                        graded = True
                    elif idx == 0:
                        graded = True
                    elif idx == 1:
                        graded = rng.random() < 0.5
                    else:
                        graded = False

                    late = rng.random() < 0.1
                    offset = rng.randint(0, 2)
                    sub_day = min(
                        assignment.due_date + timedelta(days=1 if late else -offset),
                        today,
                    )
                    submitted_on = min(aware(sub_day, rng.randint(9, 20)), now)

                    marks = None
                    graded_on = None
                    feedback = ""
                    if graded:
                        marks = max(35, min(100, base + rng.randint(-6, 6)))
                        graded_on = min(submitted_on + timedelta(days=rng.randint(1, 2)), now)
                        feedback = feedback_for(marks, assignment.max_marks)

                    sub, s_created = Submission.objects.get_or_create(
                        assignment=assignment,
                        student=student,
                        defaults={
                            "notes": "Submitted as per the instructions.",
                            "submitted_on": submitted_on,
                            "marks": marks,
                            "feedback": feedback,
                            "graded_on": graded_on,
                        },
                    )
                    if s_created:
                        name = f"{student.student_id}_a{assignment.pk}.txt"
                        text = (
                            f"Demo submission\n{student.student_id}\n{assignment.title}\n"
                        )
                        sub.file.save(name, ContentFile(text.encode()), save=True)
                        made_s += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {made_a} assignment(s) and {made_s} submission(s) created."
            )
        )