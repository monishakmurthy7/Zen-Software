"""Fill the project with realistic history: join dates, batches, trainers,
attendance, payments, certificates, notifications and chat.

Run once:   python src\\manage.py seed_history
Redo:       python src\\manage.py seed_demo --clear   then   seed_history again
"""
import random
import re
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from assignments.models import Submission
from attendance.models import Attendance
from batches.models import Batch
from certificates.models import Certificate
from chat.models import Message
from courses.models import Course
from notifications.models import Notification
from payments.models import Payment
from projects.models import ProjectSubmission
from students.models import Student
from trainers.models import Trainer

NEW_TRAINERS = [
    ("Meera", "Iyer"),
    ("Vikram", "Shetty"),
    ("Anjali", "Menon"),
    ("Suresh", "Gowda"),
    ("Deepa", "Pillai"),
    ("Naveen", "Hegde"),
]

# (label, timing, status, how far into the course it is, 0..1)
BATCH_PLAN = [
    ("Morning", "9:00 AM - 11:00 AM", "ongoing", 0.5),
    ("Evening", "5:00 PM - 7:00 PM", "ongoing", 0.25),
    ("Weekend", "10:00 AM - 1:00 PM", "completed", None),
]

# attendance rate per demo student, by position (some are low on purpose)
RATES = [0.95, 0.88, 0.55, 0.78, 0.42, 0.92, 0.68, 0.85, 0.50, 0.97]
# share of the course fee each demo student has paid
PAID = [1.0, 0.6, 0.35, 1.0, 0.8, 0.5, 0.0, 1.0, 0.7, 0.45]
METHODS = ["upi", "cash", "card", "bank", "upi"]

CHATS = [
    [
        (True, "Hi {t}, how is the new batch going?", 9),
        (False, "Going well. Most students are regular. A couple are missing classes.", 9),
        (True, "Please remind them. Attendance below 60% gets flagged to me.", 8),
        (False, "Sure, I will talk to them in tomorrow's session.", 8),
        (True, "Thanks. Also share the project topics by Friday.", 3),
        (False, "Will do. I'll send the list by Thursday evening.", 2),
    ],
    [
        (False, "Good morning. Can we move Saturday's class to 11 AM?", 6),
        (True, "Yes, that works. I'll inform the students.", 6),
        (False, "Thank you. Two students have asked for extra doubt-clearing time.", 4),
        (True, "Fine, use the last 30 minutes of the session.", 4),
    ],
    [
        (True, "Hi {t}, the certificates for the last batch are ready to issue.", 12),
        (False, "Great. Everyone above 75% attendance has completed the course.", 12),
        (True, "Perfect, I'll issue them this week.", 11),
        (False, "Also, one student needs a fee reminder before the certificate.", 5),
        (True, "Noted, I'll check the dues list.", 5),
    ],
]


def clean(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def short_title(course):
    return course.title.split(" with ")[0].strip()


def match_trainer(course, trainers):
    key = short_title(course).lower()
    for t in trainers:
        spec = t.specialization.lower()
        if key in spec or spec in key:
            return t
    words = [w for w in key.split() if len(w) > 2]
    for t in trainers:
        if any(w in t.specialization.lower() for w in words):
            return t
    return None


def workdays(start, end):
    d, days = start, []
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


class Command(BaseCommand):
    help = "Create realistic demo history (attendance, payments, chat, etc.)"

    def handle(self, *args, **options):
        rng = random.Random(7)
        today = timezone.localdate()
        now = timezone.now()

        demo = list(
            Student.objects.filter(user__username__startswith="demo_")
            .select_related("user")
            .order_by("pk")
        )
        if not demo:
            self.stdout.write("No demo students. Run: python src\\manage.py seed_demo")
            return
        if Payment.objects.filter(student__in=demo).exists():
            self.stdout.write(
                "Already seeded. To redo: seed_demo --clear, seed_demo, seed_history"
            )
            return

        last_note_id = Notification.objects.order_by("-id").values_list("id", flat=True).first() or 0

        # 1. Spread join dates for ALL students
        students = list(Student.objects.order_by("pk"))
        n = len(students)
        for i, s in enumerate(students):
            days_ago = 330 - int(i * 300 / max(n - 1, 1)) + rng.randint(-6, 6)
            Student.objects.filter(pk=s.pk).update(joined_on=today - timedelta(days=max(days_ago, 15)))

        # 2. Trainers: one per course (create demo ones if none teaches it)
        courses = list(Course.objects.filter(is_active=True).order_by("pk"))
        trainers = list(Trainer.objects.select_related("user"))
        new_names = list(NEW_TRAINERS)
        for course in courses:
            if match_trainer(course, trainers) or not new_names:
                continue
            first, last = new_names.pop(0)
            name = clean(first)
            user = User.objects.create(
                username=f"demo_{name}", first_name=first, last_name=last,
                email=f"{name}7@gmail.com", role=User.Role.TRAINER,
            )
            user.set_password(f"{name}zen")
            user.save()
            trainer = Trainer.objects.create(
                user=user, specialization=short_title(course),
                experience_years=rng.randint(3, 9),
            )
            trainers.append(trainer)

        # 3. Batches: morning, evening and a finished weekend batch per course
        by_course = {}
        for course in courses:
            trainer = match_trainer(course, trainers)
            weeks = max(course.duration_weeks, 4)
            for label, timing, status, progress in BATCH_PLAN:
                batch = Batch.objects.filter(course=course, name__icontains=label).first()
                if batch is None:
                    if status == "completed":
                        end = today - timedelta(days=30)
                        start = end - timedelta(weeks=weeks)
                    else:
                        start = today - timedelta(days=int(weeks * 7 * progress))
                        end = start + timedelta(weeks=weeks)
                    batch = Batch.objects.create(
                        name=f"{short_title(course)} {label} Batch", course=course,
                        trainer=trainer, start_date=start, end_date=end,
                        timing=timing, capacity=30, status=status,
                    )
                elif batch.trainer is None and trainer:
                    batch.trainer = trainer
                    batch.save()
                by_course.setdefault(course.pk, {})[label] = batch

        # 4. Enrol demo students (each takes 1-2 courses, trainer follows the batch)
        all_batches = list(Batch.objects.all())
        for b in all_batches:
            b.students.remove(*demo)
        enrolled = {}
        for i, s in enumerate(demo):
            picks = [courses[i % len(courses)]]
            if i % 3 == 0 and len(courses) > 1:
                picks.append(courses[(i + 1) % len(courses)])
            mine = []
            for j, course in enumerate(picks):
                label = "Morning" if (i + j) % 2 == 0 else "Evening"
                mine.append(by_course[course.pk][label])
            if i % 3 == 1:
                mine.append(by_course[courses[(i + 1) % len(courses)].pk]["Weekend"])
            for b in mine:
                if b.students.count() < b.capacity:
                    b.students.add(s)
            enrolled[s.pk] = mine
            keep = [b.pk for b in mine]
            Submission.objects.filter(student=s).exclude(assignment__batch_id__in=keep).delete()
            ProjectSubmission.objects.filter(student=s).exclude(project__batch_id__in=keep).delete()

        # 5. Attendance (last ~6 weeks, different rate per student)
        rate_of = {s.pk: RATES[i % len(RATES)] for i, s in enumerate(demo)}
        records = []
        for batch in Batch.objects.filter(students__in=demo).distinct():
            end = min(batch.end_date or today, today - timedelta(days=1))
            start = max(batch.start_date, end - timedelta(days=42))
            if start > end:
                continue
            members = [s for s in demo if batch.students.filter(pk=s.pk).exists()]
            for day in workdays(start, end):
                for s in members:
                    if rng.random() < rate_of[s.pk]:
                        status = "late" if rng.random() < 0.1 else "present"
                    else:
                        status = "absent"
                    records.append(Attendance(batch=batch, student=s, date=day, status=status))
        Attendance.objects.bulk_create(records, ignore_conflicts=True, batch_size=500)

        # 6. Certificates for finished-batch students who attended well
        certified = set()
        for s in demo:
            for batch in enrolled[s.pk]:
                if batch.status == "completed" and rate_of[s.pk] >= 0.6:
                    Certificate.objects.get_or_create(
                        student=s, batch=batch,
                        defaults={"issued_on": (batch.end_date or today) + timedelta(days=3)},
                    )
                    certified.add(s.pk)

        # 7. Payments: installments, some paid in full, some pending
        for i, s in enumerate(demo):
            fee = sum({b.course_id: b.course.fee for b in s.batches.select_related("course")}.values(), Decimal("0"))
            share = Decimal("1.0") if s.pk in certified else Decimal(str(PAID[i % len(PAID)]))
            total = (fee * share / 100).quantize(Decimal("1")) * 100
            if total <= 0:
                continue
            parts = 1 if total < 3000 else rng.choice([2, 3])
            each = (total / parts / 100).quantize(Decimal("1")) * 100
            first = max(s.joined_on, today - timedelta(days=120))
            span = max((today - timedelta(days=3) - first).days, 1)
            for k in range(parts):
                amount = each if k < parts - 1 else total - each * (parts - 1)
                if amount <= 0:
                    continue
                when = first + timedelta(days=int(span * (k + rng.random() * 0.8) / parts))
                Payment.objects.create(
                    student=s, amount=amount, paid_on=min(when, today - timedelta(days=1)),
                    method=rng.choice(METHODS),
                    note="Full fee" if parts == 1 else f"Installment {k + 1} of {parts}",
                )

        # 8. Chat history between admin and trainers
        admin = User.objects.filter(is_superuser=True).first() or User.objects.filter(role=User.Role.ADMIN).first()
        trainer_users = [t.user for t in Trainer.objects.select_related("user")]
        if admin:
            for idx, tu in enumerate(trainer_users):
                if Message.objects.filter(sender__in=[admin, tu], recipient__in=[admin, tu]).exists():
                    continue
                script = CHATS[idx % len(CHATS)]
                for admin_says, text, days_ago in script:
                    sender, recipient = (admin, tu) if admin_says else (tu, admin)
                    m = Message.objects.create(
                        sender=sender, recipient=recipient,
                        body=text.format(t=tu.first_name or tu.username), is_read=True,
                    )
                    Message.objects.filter(pk=m.pk).update(
                        created_at=now - timedelta(days=days_ago, hours=rng.randint(0, 5), minutes=rng.randint(0, 59))
                    )
                if idx % 2 == 0:  # one fresh unread message for the admin
                    Message.objects.create(
                        sender=tu, recipient=admin, is_read=False,
                        body="Quick update: this week's classes are on track.",
                    )

        # 8b. Old and recent notifications
        notes = []
        for s in demo:
            for batch in enrolled[s.pk][:1]:
                tr = batch.trainer.user.get_full_name() if batch.trainer else "Your trainer"
                notes.append((s.user, f"{tr} posted a new assignment in {batch.name}", reverse("assignment_list")))
                notes.append((s.user, f"Class reminder: {batch.name} at {batch.timing}", ""))
            pct = round(rate_of[s.pk] * 100)
            if pct < 60 and admin:
                notes.append((admin, f"Low attendance: {s.user.get_full_name()} is at {pct}%", reverse("attendance_overview")))
        for t in Trainer.objects.select_related("user"):
            for b in t.batches.all()[:2]:
                notes.append((t.user, f"{b.students.count()} students are enrolled in {b.name}", reverse("trainer_batches")))
        if admin:
            for tu in trainer_users[:3]:
                notes.append((admin, f"New message from {tu.get_full_name() or tu.username}", reverse("chat_thread", args=[tu.pk])))
        Notification.objects.bulk_create([Notification(user=u, message=m[:255], link=l) for u, m, l in notes])

        # spread all notifications created in this run over the last 3 weeks
        fresh = list(Notification.objects.filter(id__gt=last_note_id).order_by("id"))
        rng.shuffle(fresh)
        for i, note in enumerate(fresh):
            if i < 4:  # a few that look "just now" and unread
                when, read = now - timedelta(minutes=rng.randint(2, 90)), False
            else:
                when = now - timedelta(days=rng.randint(0, 21), hours=rng.randint(0, 20), minutes=rng.randint(0, 59))
                read = rng.random() < 0.65
            Notification.objects.filter(pk=note.pk).update(created_at=when, is_read=read)

        self.stdout.write(self.style.SUCCESS("History created."))
        self.stdout.write(f"Batches: {Batch.objects.count()}  Attendance rows: {Attendance.objects.count()}  "
                          f"Payments: {Payment.objects.count()}  Certificates: {Certificate.objects.count()}")