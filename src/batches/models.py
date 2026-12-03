from django.db import models

from courses.models import Course
from students.models import Student
from trainers.models import Trainer


class Batch(models.Model):
    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        ONGOING = "ongoing", "Ongoing"
        COMPLETED = "completed", "Completed"

    batch_code = models.CharField(
        max_length=20, unique=True, blank=True, editable=False
    )
    name = models.CharField(max_length=100)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="batches")
    trainer = models.ForeignKey(
        Trainer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches",
    )
    students = models.ManyToManyField(Student, blank=True, related_name="batches")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    timing = models.CharField(max_length=60, blank=True)
    capacity = models.PositiveSmallIntegerField(default=30)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.UPCOMING
    )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.batch_code:
            self.batch_code = f"BAT{self.pk:04d}"
            super().save(update_fields=["batch_code"])

    def __str__(self):
        return f"{self.batch_code} - {self.name}"
