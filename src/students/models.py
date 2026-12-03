from django.conf import settings
from django.db import models
from django.utils import timezone


class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    student_id = models.CharField(
        max_length=20, unique=True, blank=True, editable=False
    )
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    joined_on = models.DateField(default=timezone.localdate)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.student_id:
            self.student_id = f"ZEN{self.pk:04d}"
            super().save(update_fields=["student_id"])

    def __str__(self):
        return f"{self.student_id} - {self.user.username}"
