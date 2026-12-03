from django.conf import settings
from django.db import models

from batches.models import Batch
from students.models import Student


class Project(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="projects")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    deadline = models.DateField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.batch.batch_code})"


class ProjectSubmission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        CHANGES = "changes_requested", "Needs changes"
        APPROVED = "approved", "Approved"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="submissions"
    )
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="project_submissions"
    )
    repo_url = models.URLField(blank=True)
    file = models.FileField(upload_to="projects/", blank=True)
    note = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SUBMITTED
    )
    feedback = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("project", "student")
        ordering = ["-submitted_at"]

    @property
    def is_late(self):
        return self.submitted_at.date() > self.project.deadline

    def __str__(self):
        return f"{self.student} - {self.project.title}"
