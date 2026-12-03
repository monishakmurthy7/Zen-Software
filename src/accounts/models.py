from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        TRAINER = "trainer", "Trainer"
        STUDENT = "student", "Student"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=15, blank=True)
    photo = models.ImageField(upload_to="profiles/", blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"
