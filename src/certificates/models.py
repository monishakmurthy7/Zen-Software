from django.db import models

from batches.models import Batch
from students.models import Student


class Certificate(models.Model):
    certificate_no = models.CharField(
        max_length=20, unique=True, blank=True, editable=False
    )
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="certificates"
    )
    batch = models.ForeignKey(
        Batch, on_delete=models.CASCADE, related_name="certificates"
    )
    issued_on = models.DateField()

    class Meta:
        unique_together = ("student", "batch")
        ordering = ["-issued_on", "-id"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.certificate_no:
            self.certificate_no = f"CER{self.pk:04d}"
            super().save(update_fields=["certificate_no"])

    def __str__(self):
        return f"{self.certificate_no} - {self.student}"
