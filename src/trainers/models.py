from django.conf import settings
from django.db import models


class Trainer(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trainer_profile",
    )
    trainer_id = models.CharField(
        max_length=20, unique=True, blank=True, editable=False
    )
    specialization = models.CharField(max_length=100)
    experience_years = models.PositiveSmallIntegerField(default=0)
    joined_on = models.DateField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.trainer_id:
            self.trainer_id = f"TRN{self.pk:04d}"
            super().save(update_fields=["trainer_id"])

    def __str__(self):
        return f"{self.trainer_id} - {self.user.username}"
