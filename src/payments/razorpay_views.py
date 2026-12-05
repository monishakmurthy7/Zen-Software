import json
import time
from decimal import Decimal

import razorpay
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from students.models import Student

from .models import Payment

METHOD_MAP = {
    "card": Payment.Method.CARD,
    "upi": Payment.Method.UPI,
    "netbanking": Payment.Method.BANK,
}


def _client():
    return razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )


def _student_and_pending(user):
    student = Student.objects.select_related("user").filter(user=user).first()
    if student is None:
        return None, Decimal("0")
    total = sum(
        (b.course.fee for b in student.batches.select_related("course")),
        Decimal("0"),
    )
    paid = student.payments.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    return student, total - paid


@login_required
@require_POST
def create_order(request):
    if not (settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET):
        return JsonResponse({"error": "Online payments are not set up."}, status=500)

    student, pending = _student_and_pending(request.user)
    if student is None:
        return JsonResponse({"error": "Only students can pay fees."}, status=403)
    if pending <= 0:
        return JsonResponse({"error": "Nothing is pending."}, status=400)

    amount_paise = int((pending * 100).to_integral_value())
    try:
        order = _client().order.create(
            {
                "amount": amount_paise,
                "currency": "INR",
                "receipt": f"zen-{student.pk}-{int(time.time())}",
                "notes": {"student_id": str(student.pk)},
            }
        )
    except Exception:
        return JsonResponse(
            {"error": "Could not start the payment. Please try again."}, status=502
        )

    return JsonResponse(
        {
            "key": settings.RAZORPAY_KEY_ID,
            "order_id": order["id"],
            "amount": amount_paise,
            "name": student.user.get_full_name() or student.user.username,
            "email": student.user.email,
            "description": "Course fee",
        }
    )


@login_required
@require_POST
def verify_payment(request):
    try:
        data = json.loads(request.body)
        order_id = data["razorpay_order_id"]
        payment_id = data["razorpay_payment_id"]
        signature = data["razorpay_signature"]
    except (ValueError, KeyError):
        return JsonResponse({"error": "Bad request."}, status=400)

    student, _ = _student_and_pending(request.user)
    if student is None:
        return JsonResponse({"error": "Only students can pay fees."}, status=403)

    client = _client()
    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature,
            }
        )
    except razorpay.errors.SignatureVerificationError:
        return JsonResponse({"error": "Payment could not be verified."}, status=400)

    # Already recorded (for example a double click): just return the receipt.
    existing = Payment.objects.filter(razorpay_payment_id=payment_id).first()
    if existing:
        return JsonResponse(
            {"ok": True, "receipt_url": reverse("payment_receipt", args=[existing.pk])}
        )

    order = client.order.fetch(order_id)
    if order.get("notes", {}).get("student_id") != str(student.pk):
        return JsonResponse({"error": "This payment is not yours."}, status=403)

    amount = Decimal(order["amount"]) / 100

    method = Payment.Method.CARD
    try:
        info = client.payment.fetch(payment_id)
        method = METHOD_MAP.get(info.get("method"), Payment.Method.UPI)
    except Exception:
        pass

    payment = Payment.objects.create(
        student=student,
        amount=amount,
        paid_on=timezone.localdate(),
        method=method,
        note="Paid online via Razorpay (test mode)",
        razorpay_order_id=order_id,
        razorpay_payment_id=payment_id,
    )
    return JsonResponse(
        {"ok": True, "receipt_url": reverse("payment_receipt", args=[payment.pk])}
    )