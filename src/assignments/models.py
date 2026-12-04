import os

from django.db import models
from django.utils import timezone

from batches.models import Batch
from students.models import Student


class Assignment(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    due_date = models.DateField()
    max_marks = models.PositiveSmallIntegerField(default=100)
    created_on = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ["-due_date", "-id"]

    @property
    def is_overdue(self):
        return timezone.localdate() > self.due_date

    def __str__(self):
        return f"{self.title} ({self.batch.batch_code})"


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="assignment_submissions")
    file = models.FileField(upload_to="submissions/%Y/%m/")
    notes = models.TextField(blank=True)
    submitted_on = models.DateTimeField(default=timezone.now)
    marks = models.PositiveSmallIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True)
    graded_on = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("assignment", "student")

    @property
    def is_graded(self):
        return self.marks is not None

    @property
    def is_late(self):
        return timezone.localtime(self.submitted_on).date() > self.assignment.due_date

    @property
    def filename(self):
        return os.path.basename(self.file.name)

    def __str__(self):
        return f"{self.student} - {self.assignment.title}"