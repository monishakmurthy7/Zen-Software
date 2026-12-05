"""Fill blank phone numbers and add past chats between trainers and students.

Run:  python src\\manage.py seed_contacts
"""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from batches.models import Batch
from chat.models import Message

SCRIPTS = [
    [
        (True, "Hello sir, I missed yesterday's class. Can you share the notes?", 6),
        (False, "Sure. I'll upload them today. Please revise the last topic.", 6),
        (True, "Thank you sir, I will.", 5),
    ],
    [
        (False, "Your assignment was good. Try adding comments to your code next time.", 4),
        (True, "Thank you, I will do that.", 4),
        (True, "Sir, can I get an extension for the final project?", 2),
        (False, "Two extra days is fine. Please send a progress update tomorrow.", 2),
    ],
    [
        (True, "Good morning sir, I have a doubt in today's topic.", 8),
        (False, "Come 10 minutes early tomorrow and we will go through it.", 8),
        (True, "Okay sir, thank you.", 7),
    ],
]


class Command(BaseCommand):
    help = "Add phone numbers and trainer-student chat history."

    def handle(self, *args, **options):
        rng = random.Random(11)
        now = timezone.now()

        # 1. Phone numbers (only users who have none)
        filled = 0
        for user in User.objects.filter(phone=""):
            user.phone = str(rng.choice("6789")) + "".join(rng.choice("0123456789") for _ in range(9))
            user.save(update_fields=["phone"])
            filled += 1

        # 2. Trainer <-> student chats (demo students only)
        made = 0
        for batch in Batch.objects.select_related("trainer__user").filter(trainer__isnull=False):
            trainer = batch.trainer.user
            for i, student in enumerate(batch.students.select_related("user").order_by("pk")[:4]):
                s = student.user
                if not s.username.startswith("demo_"):
                    continue
                if Message.objects.filter(
                    Q(sender=trainer, recipient=s) | Q(sender=s, recipient=trainer)
                ).exists():
                    continue
                for student_says, text, days_ago in SCRIPTS[(batch.pk + i) % len(SCRIPTS)]:
                    sender, recipient = (s, trainer) if student_says else (trainer, s)
                    m = Message.objects.create(sender=sender, recipient=recipient, body=text, is_read=True)
                    Message.objects.filter(pk=m.pk).update(
                        created_at=now - timedelta(days=days_ago, hours=rng.randint(0, 6), minutes=rng.randint(0, 59))
                    )
                    made += 1
        self.stdout.write(self.style.SUCCESS(f"{filled} phone number(s) added, {made} chat message(s) created."))