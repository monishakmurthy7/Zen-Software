import re

from django.core.management.base import BaseCommand

from accounts.models import User


class Command(BaseCommand):
    help = "Set every user's email to <firstname>7@gmail.com and password to <firstname>zen"

    def handle(self, *args, **options):
        for user in User.objects.all():
            name = re.sub(r"[^a-z0-9]", "", (user.first_name or user.username).lower())
            user.email = f"{name}7@gmail.com"
            user.set_password(f"{name}zen")
            user.save()
            self.stdout.write(f"{user.username:16} {user.email:28} password: {name}zen")