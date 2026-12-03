from io import BytesIO

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

from accounts.decorators import admin_required

from .forms import CertificateForm
from .models import Certificate


@admin_required
def certificate_list(request):
    q = request.GET.get("q", "").strip()
    certificates = Certificate.objects.select_related("student__user", "batch__course")
    if q:
        certificates = certificates.filter(
            Q(certificate_no__icontains=q) | Q(student__student_id__icontains=q)
            | Q(student__user__first_name__icontains=q) | Q(student__user__last_name__icontains=q)
            | Q(student__user__username__icontains=q) | Q(batch__course__title__icontains=q)
        )
    return render(request, "certificates/certificate_list.html", {"certificates": certificates, "q": q})


@admin_required
def certificate_add(request):
    form = CertificateForm(request.POST or None, initial={"issued_on": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        cert = form.save()
        messages.success(request, f"Certificate {cert.certificate_no} issued.")
        return redirect("certificate_list")
    return render(request, "certificates/certificate_form.html", {"form": form, "title": "Issue Certificate"})


@admin_required
def certificate_delete(request, pk):
    cert = get_object_or_404(Certificate, pk=pk)
    if request.method == "POST":
        cert.delete()
        messages.success(request, "Certificate deleted.")
        return redirect("certificate_list")
    return render(request, "certificates/certificate_confirm_delete.html", {"cert": cert})


@login_required
def certificate_pdf(request, pk):
    cert = get_object_or_404(
        Certificate.objects.select_related("student__user", "batch__course"), pk=pk
    )
    user = request.user
    is_admin = user.is_superuser or getattr(user, "role", "") == "admin"
    if not (is_admin or cert.student.user_id == user.pk):
        raise PermissionDenied
    name = cert.student.user.get_full_name() or cert.student.user.username
    course = cert.batch.course.title
    batch = cert.batch

    width, height = landscape(A4)
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(width, height))
    teal = HexColor("#0F766E")
    dark = HexColor("#1E293B")
    grey = HexColor("#64748B")

    # Borders
    c.setStrokeColor(teal)
    c.setLineWidth(6)
    c.rect(25, 25, width - 50, height - 50)
    c.setLineWidth(1.5)
    c.rect(38, 38, width - 76, height - 76)

    # Heading
    c.setFillColor(teal)
    c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(width / 2, height - 105, "ZEN SOFTWARE")
    c.setFillColor(grey)
    c.setFont("Helvetica", 13)
    c.drawCentredString(width / 2, height - 128, "Training Institute")

    c.setFillColor(dark)
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(width / 2, height - 190, "CERTIFICATE OF COMPLETION")

    c.setFillColor(grey)
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 235, "This is to certify that")

    # Student name
    c.setFillColor(teal)
    c.setFont("Helvetica-Bold", 32)
    c.drawCentredString(width / 2, height - 285, name)
    c.setStrokeColor(teal)
    c.setLineWidth(1)
    c.line(width / 2 - 200, height - 296, width / 2 + 200, height - 296)

    c.setFillColor(grey)
    c.setFont("Helvetica", 14)
    c.drawCentredString(width / 2, height - 330, "has successfully completed the course")

    c.setFillColor(dark)
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(width / 2, height - 368, course)

    dates = f"Batch: {batch.name}  |  Started {batch.start_date:%d %b %Y}"
    if batch.end_date:
        dates += f"  |  Ended {batch.end_date:%d %b %Y}"
    c.setFillColor(grey)
    c.setFont("Helvetica", 12)
    c.drawCentredString(width / 2, height - 395, dates)

    # Footer
    c.setFillColor(dark)
    c.setFont("Helvetica", 11)
    c.drawString(70, 85, f"Certificate No: {cert.certificate_no}")
    c.drawString(70, 68, f"Issued on: {cert.issued_on:%d %b %Y}")
    c.setStrokeColor(dark)
    c.line(width - 260, 85, width - 70, 85)
    c.drawCentredString(width - 165, 68, "Authorized Signature")

    c.showPage()
    c.save()

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{cert.certificate_no}.pdf"'
    return response