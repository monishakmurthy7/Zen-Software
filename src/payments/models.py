from django.db import models

from students.models import Student


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CARD = "card", "Card"
        BANK = "bank", "Bank transfer"

    receipt_no = models.CharField(
        max_length=20, unique=True, blank=True, editable=False
    )
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="payments"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_on = models.DateField()
    method = models.CharField(
        max_length=10, choices=Method.choices, default=Method.CASH
    )
    note = models.CharField(max_length=200, blank=True)
    razorpay_order_id = models.CharField(max_length=60, blank=True)
    razorpay_payment_id = models.CharField(
        max_length=60, blank=True, null=True, unique=True
    )
    class Meta:
        ordering = ["-paid_on", "-id"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.receipt_no:
            self.receipt_no = f"RCP{self.pk:04d}"
            super().save(update_fields=["receipt_no"])

    def __str__(self):
        return f"{self.receipt_no} - {self.student} - {self.amount}"
