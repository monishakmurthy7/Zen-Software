from django.db import models


class Course(models.Model):
    course_code = models.CharField(
        max_length=20, unique=True, blank=True, editable=False
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    duration_weeks = models.PositiveSmallIntegerField(default=4)
    fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_on = models.DateField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.course_code:
            self.course_code = f"CRS{self.pk:04d}"
            super().save(update_fields=["course_code"])

    def __str__(self):
        return f"{self.course_code} - {self.title}"
