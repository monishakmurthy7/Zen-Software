from django.conf import settings
from django.db import models

from batches.models import Batch
from students.models import Student


class Assignment(models.Model):
    batch = models.ForeignKey(
        Batch, on_delete=models.CASCADE, related_name="assignments"
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    attachment = models.FileField(upload_to="assignments/", blank=True)
    due_date = models.DateField()
    max_marks = models.PositiveSmallIntegerField(default=100)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assignments_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.batch.batch_code})"


class Submission(models.Model):
    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE, related_name="submissions"
    )
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="submissions"
    )
    file = models.FileField(upload_to="submissions/")
    note = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now=True)
    marks = models.PositiveSmallIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True)

    class Meta:
        unique_together = ("assignment", "student")
        ordering = ["-submitted_at"]

    @property
    def is_graded(self):
        return self.marks is not None

    @property
    def is_late(self):
        return self.submitted_at.date() > self.assignment.due_date

    def __str__(self):
        return f"{self.student} - {self.assignment.title}"
