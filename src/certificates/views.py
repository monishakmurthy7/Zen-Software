import math
from io import BytesIO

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


def _border(c, w, h):
    m, band = 28, 24
    mid = m + band / 2

    c.setFillColor(BG)
    c.rect(0, 0, w, h, fill=1, stroke=0)

    c.setStrokeColor(ACCENT_DARK)
    c.setLineWidth(2.2)
    c.rect(m, m, w - 2 * m, h - 2 * m)
    c.setLineWidth(1.2)
    c.rect(m + band, m + band, w - 2 * (m + band), h - 2 * (m + band))
    c.setStrokeColor(ACCENT)
    c.setLineWidth(0.6)
    c.rect(m + band + 6, m + band + 6, w - 2 * (m + band + 6), h - 2 * (m + band + 6))

    step = 12
    c.setFillColor(ACCENT)
    x = m + band + step / 2
    while x < w - m - band:
        _diamond(c, x, h - mid, 4.5)
        _diamond(c, x, mid, 4.5)
        x += step
    y = m + band + step / 2
    while y < h - m - band:
        _diamond(c, mid, y, 4.5)
        _diamond(c, w - mid, y, 4.5)
        y += step

    for cx, cy in [(mid, mid), (w - mid, mid), (mid, h - mid), (w - mid, h - mid)]:
        c.setFillColor(ACCENT_DARK)
        _diamond(c, cx, cy, 11)
        c.setFillColor(BG)
        _diamond(c, cx, cy, 6)
        c.setFillColor(ACCENT_DARK)
        _diamond(c, cx, cy, 2.5)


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


def _draw_seal(c, cx, cy, top_text, bottom_text, r=58, tilt=-8):
    c.saveState()
    c.translate(cx, cy)
    c.rotate(tilt)
    c.setStrokeColor(ACCENT_DARK)
    c.setFillColor(ACCENT_DARK)
    c.setFillAlpha(0.85)
    c.setStrokeAlpha(0.85)
    c.setLineWidth(2.4)
    c.circle(0, 0, r, stroke=1, fill=0)
    c.setLineWidth(0.9)
    c.circle(0, 0, r - 5, stroke=1, fill=0)
    c.circle(0, 0, r - 27, stroke=1, fill=0)
    _ring_text(
        c, top_text.upper(), r - 19.5, 90, "Helvetica-Bold", 10.5, clockwise=True
    )
    _ring_text(
        c, bottom_text.upper(), r - 13, 270, "Helvetica-Bold", 7.5, clockwise=False
    )
    for ang in (180, 0):
        c.saveState()
        c.translate(
            (r - 16) * math.cos(math.radians(ang)),
            (r - 16) * math.sin(math.radians(ang)),
        )
        _star(c, 0, 0, 3.2, 1.3)
        c.restoreState()
    _star(c, 0, 4, 15, 6.5)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(0, -17, "OFFICIAL")
    c.restoreState()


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


def _poly(c, pts, colour):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    c.setFillColor(colour)
    c.drawPath(p, fill=1, stroke=0)


def _draw_z_mark(c, x, y, size, colour, bg):
    """Stylised Z with a slash. (x, y) is the bottom-left corner, size is the height."""
    s = size / 100.0

    def P(pts):
        return [(x + px * s, y + py * s) for px, py in pts]

    z = [
        (18, 100),
        (92, 100),
        (100, 86),
        (46, 20),
        (86, 20),
        (74, 0),
        (0, 0),
        (0, 14),
        (54, 80),
        (10, 80),
    ]
    _poly(c, P(z), colour)
    gap = [(-14, -10), (-6, -12), (118, 112), (110, 118)]  # cut-out around the slash
    _poly(c, P(gap), bg)
    slash = [(-12, -8), (-9, -9), (114, 114), (112, 116)]
    _poly(c, P(slash), colour)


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
    issued = cert.issued_on
    grade = _grade_for(cert)
    director_name = getattr(settings, "DIRECTOR_NAME", "")

    script = _font("Script", "GreatVibes-Regular.ttf", "Times-Italic")
    name_font = _font("ScriptName", "GreatVibes-Regular.ttf", "Times-BoldItalic")
    body_italic = "Times-Italic"
    body_bold = "Times-BoldItalic"

    w, h = A4
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    _border(c, w, h)

    def text(y, s, font, size, color=INK):
        c.setFillColor(color)
        c.setFont(font, size)
        c.drawCentredString(w / 2, y, s)

    def underline(y, half=170):
        c.setStrokeColor(GREY)
        c.setLineWidth(0.7)
        c.line(w / 2 - half, y, w / 2 + half, y)

    # Date of issue and serial number boxes
    c.setStrokeColor(ACCENT)
    c.setLineWidth(0.8)
    c.setFillColor(INK)
    c.setFont("Helvetica", 8)
    c.drawString(80, h - 92, "Date of issue")
    c.roundRect(135, h - 98, 90, 20, 4, stroke=1, fill=0)
    c.setFont("Helvetica", 9)
    c.drawCentredString(180, h - 91, f"{issued:%d-%b-%y}")
    c.setFont("Helvetica", 8)
    c.drawRightString(w - 215, h - 92, "Sr. No.")
    c.roundRect(w - 205, h - 98, 125, 20, 4, stroke=1, fill=0)
    c.setFillColor(HexColor("#B3261E"))
    c.setFont("Helvetica-Bold", 10)
    c.drawCentredString(w - 142.5, h - 91, cert.certificate_no)

    # Logo block
    c.setFillColor(ACCENT_DARK)
    c.roundRect(w / 2 - 80, h - 172, 160, 62, 6, fill=1, stroke=0)
    en_w = pdfmetrics.stringWidth("EN", "Helvetica-Bold", 28)
    start = w / 2 - (32 + en_w) / 2
    _draw_z_mark(c, start, h - 150, 30, HexColor("#FFFFFF"), ACCENT_DARK)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("Helvetica-Bold", 28)
    c.drawString(start + 32, h - 150, "EN")
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(w / 2, h - 165, "SOFTWARE")
    text(h - 188, "Training Institute", body_italic, 9, GREY)

    # Title
    text(h - 232, "Certificate of Completion", script, 40, ACCENT_DARK)

    text(h - 268, "This certificate is awarded by", body_italic, 16)
    text(h - 292, settings.INSTITUTE_NAME, body_bold, 17)
    text(h - 322, "to", body_italic, 14)

    size = 32
    while pdfmetrics.stringWidth(name, name_font, size) > 400 and size > 16:
        size -= 1
    text(h - 362, name, name_font, size, INK)
    underline(h - 372, 190)

    text(
        h - 408,
        f"on the {_ordinal(issued.day)} day of the month of {issued:%B}",
        body_italic,
        15,
    )
    text(
        h - 434,
        f"in the year {issued.year}  for successfully completing the following course",
        body_italic,
        15,
    )

    text(h - 468, course.upper(), "Helvetica-Bold", 14)
    underline(h - 478, 190)

    text(h - 512, f"at the {settings.CENTRE_NAME} centre during", body_italic, 15)
    period = f"the period from {batch.start_date:%d-%b-%y}"
    if batch.end_date:
        period += f" to {batch.end_date:%d-%b-%y}"
    if grade:
        period += f" with grade of {grade}."
    text(h - 538, period, body_italic, 15)

    # Director seal (bottom centre)
    _draw_seal(c, w / 2, 190, settings.INSTITUTE_NAME, "Training Institute")
    if director_name:
        text(112, director_name, body_bold, 13, INK)
    text(98, "Director", body_italic, 11, GREY)

    c.showPage()
    c.save()

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{cert.certificate_no}.pdf"'
    return response
