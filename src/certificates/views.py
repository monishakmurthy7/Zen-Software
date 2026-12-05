import math
from io import BytesIO
from .design import draw_certificate
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from accounts.decorators import admin_required
from assignments.models import Submission

from .forms import CertificateForm
from .models import Certificate


@admin_required
def certificate_list(request):
    q = request.GET.get("q", "").strip()
    certificates = Certificate.objects.select_related("student__user", "batch__course")
    if q:
        certificates = certificates.filter(
            Q(certificate_no__icontains=q)
            | Q(student__student_id__icontains=q)
            | Q(student__user__first_name__icontains=q)
            | Q(student__user__last_name__icontains=q)
            | Q(student__user__username__icontains=q)
            | Q(batch__course__title__icontains=q)
        )
    return render(
        request,
        "certificates/certificate_list.html",
        {"certificates": certificates, "q": q},
    )


@admin_required
def certificate_add(request):
    form = CertificateForm(
        request.POST or None, initial={"issued_on": timezone.localdate()}
    )
    if request.method == "POST" and form.is_valid():
        cert = form.save()
        messages.success(request, f"Certificate {cert.certificate_no} issued.")
        return redirect("certificate_list")
    return render(
        request,
        "certificates/certificate_form.html",
        {"form": form, "title": "Issue Certificate"},
    )


@admin_required
def certificate_delete(request, pk):
    cert = get_object_or_404(Certificate, pk=pk)
    if request.method == "POST":
        cert.delete()
        messages.success(request, "Certificate deleted.")
        return redirect("certificate_list")
    return render(
        request, "certificates/certificate_confirm_delete.html", {"cert": cert}
    )


# ---------- PDF helpers ----------
# To change the colour scheme, edit only these five lines.

BG = HexColor("#F4F8FC")  # page background
ACCENT = HexColor("#3B6EA5")  # light accent (pattern, thin lines)
ACCENT_DARK = HexColor("#1F3A5F")  # dark accent (border, title, logo box, seal)
INK = HexColor("#222B38")  # body text
GREY = HexColor("#5F6B7A")  # small labels


def _font(name, filename, fallback):
    """Use a custom .ttf from static/fonts if present, else a built-in font."""
    path = settings.BASE_DIR.parent / "static" / "fonts" / filename
    if path.exists():
        try:
            pdfmetrics.registerFont(TTFont(name, str(path)))
            return name
        except Exception:
            pass
    return fallback


def _ordinal(n):
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _diamond(c, cx, cy, r):
    p = c.beginPath()
    p.moveTo(cx, cy + r)
    p.lineTo(cx + r, cy)
    p.lineTo(cx, cy - r)
    p.lineTo(cx - r, cy)
    p.close()
    c.drawPath(p, fill=1, stroke=0)




# ---------- Seal ----------


def _ring_text(c, text, radius, centre_deg, font, size, clockwise=True):
    """Write text along a circle. clockwise=True for the top arc, False for the bottom arc."""
    c.setFont(font, size)
    span = math.degrees(c.stringWidth(text, font, size) / radius)
    angle = centre_deg + span / 2 if clockwise else centre_deg - span / 2
    for ch in text:
        half = math.degrees(c.stringWidth(ch, font, size) / radius) / 2
        angle += -half if clockwise else half
        c.saveState()
        c.translate(
            radius * math.cos(math.radians(angle)),
            radius * math.sin(math.radians(angle)),
        )
        c.rotate(angle - 90 if clockwise else angle + 90)
        c.drawCentredString(0, 0, ch)
        c.restoreState()
        angle += -half if clockwise else half


def _star(c, cx, cy, r_out, r_in, points=5):
    p = c.beginPath()
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(90 + i * 180 / points)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if i == 0:
            p.moveTo(x, y)
        else:
            p.lineTo(x, y)
    p.close()
    c.drawPath(p, fill=1, stroke=0)




def _grade_for(cert):
    subs = Submission.objects.filter(
        assignment__batch=cert.batch, student=cert.student, marks__isnull=False
    ).select_related("assignment")
    pcts = [
        s.marks * 100 / s.assignment.max_marks for s in subs if s.assignment.max_marks
    ]
    if not pcts:
        return None
    avg = sum(pcts) / len(pcts)
    if avg >= 75:
        return "Distinction"
    if avg >= 60:
        return "Credit"
    if avg >= 40:
        return "Pass"
    return "Participation"






@login_required
def certificate_pdf(request, pk):
    from reportlab.lib.pagesizes import A4, landscape

    cert = get_object_or_404(
        Certificate.objects.select_related("student__user", "batch__course"), pk=pk
    )
    user = request.user
    is_admin = user.is_superuser or getattr(user, "role", "") == "admin"
    if not (is_admin or cert.student.user_id == user.pk):
        raise PermissionDenied

    grade = _grade_for(cert)
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    draw_certificate(c, cert, grade)
    c.showPage()
    c.save()

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{cert.certificate_no}.pdf"'
    return response
