from pathlib import Path

from django.conf import settings
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth

TEAL = HexColor("#0F766E")
TEAL_DARK = HexColor("#0B5C56")
TEAL_LIGHT = HexColor("#14B8A6")
TEAL_SOFT = HexColor("#E6F4F2")
AMBER = HexColor("#F59E0B")
INK = HexColor("#1E293B")
GREY = HexColor("#64748B")

IMAGES = Path(settings.BASE_DIR).parent / "static" / "images"


def _image(name):
    path = IMAGES / name
    return ImageReader(str(path)) if path.exists() else None


def _draw_image(c, img, cx, y, width):
    iw, ih = img.getSize()
    height = width * ih / iw
    c.drawImage(img, cx - width / 2, y, width=width, height=height, mask="auto")
    return height


def _poly(c, pts, colour):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    c.setFillColor(colour)
    c.drawPath(p, fill=1, stroke=0)


def _centred(c, x, y, text, font, size, colour=INK, spacing=0):
    width = stringWidth(text, font, size) + spacing * max(len(text) - 1, 0)
    t = c.beginText()
    t.setFont(font, size)
    t.setFillColor(colour)
    t.setCharSpace(spacing)
    t.setTextOrigin(x - width / 2, y)
    t.textOut(text)
    c.drawText(t)


def _left(c, x, y, text, font, size, colour=INK, spacing=0):
    t = c.beginText()
    t.setFont(font, size)
    t.setFillColor(colour)
    t.setCharSpace(spacing)
    t.setTextOrigin(x, y)
    t.textOut(text)
    c.drawText(t)


def _seal(c, cx, cy):
    c.setFillColor(AMBER)
    c.circle(cx, cy, 47, stroke=0, fill=1)
    c.setFillColor(white)
    c.circle(cx, cy, 44.5, stroke=0, fill=1)
    c.setFillColor(TEAL_DARK)
    c.circle(cx, cy, 42, stroke=0, fill=1)
    c.setStrokeColor(TEAL_LIGHT)
    c.setLineWidth(0.8)
    c.circle(cx, cy, 36, stroke=1, fill=0)
    mark = _image("mark-white.png")
    if mark:
        _draw_image(c, mark, cx, cy - 19, 38)


def draw_certificate(c, cert, grade=None):
    w, h = c._pagesize
    cx = w / 2

    student = cert.student.user.get_full_name() or cert.student.user.username
    batch = cert.batch
    course = batch.course.title
    centre = getattr(settings, "CENTRE_NAME", "ZEN")
    director = getattr(settings, "DIRECTOR_NAME", "")

    # Corner slashes that echo the slash in the logo
    _poly(c, [(0, h), (150, h), (0, h - 150)], TEAL)
    _poly(c, [(162, h), (178, h), (0, h - 178), (0, h - 162)], AMBER)
    _poly(c, [(w, 0), (w - 150, 0), (w, 150)], TEAL)
    _poly(c, [(w - 162, 0), (w - 178, 0), (w, 178), (w, 162)], AMBER)

    # Double border
    c.setStrokeColor(TEAL)
    c.setLineWidth(2.2)
    c.rect(24, 24, w - 48, h - 48, stroke=1, fill=0)
    c.setStrokeColor(TEAL_LIGHT)
    c.setLineWidth(0.7)
    c.rect(32, 32, w - 64, h - 64, stroke=1, fill=0)

    # Logo and tagline
    logo = _image("logo.png")
    if logo:
        _draw_image(c, logo, cx, h - 128, 150)
    _centred(c, cx, h - 142, "TRAINING INSTITUTE MANAGEMENT", "Helvetica", 8, GREY, 2.2)

    # Title
    _centred(c, cx, 402, "CERTIFICATE", "Helvetica-Bold", 38, TEAL_DARK, 6)
    _centred(c, cx, 378, "OF COMPLETION", "Helvetica", 12, TEAL, 5)

    # Divider with a diamond
    c.setStrokeColor(AMBER)
    c.setLineWidth(1)
    c.line(cx - 90, 362, cx - 10, 362)
    c.line(cx + 10, 362, cx + 90, 362)
    _poly(c, [(cx, 367), (cx + 5, 362), (cx, 357), (cx - 5, 362)], AMBER)

    # Body
    _centred(c, cx, 336, "This is to certify that", "Times-Italic", 15, GREY)
    _centred(c, cx, 298, student, "Times-BoldItalic", 34, INK)
    c.setStrokeColor(TEAL)
    c.setLineWidth(1)
    c.line(cx - 190, 288, cx + 190, 288)
    _centred(c, cx, 264, "has successfully completed the course", "Times-Italic", 15, GREY)
    _centred(c, cx, 234, course.upper(), "Helvetica-Bold", 19, TEAL, 1.2)

    period = f"at {centre} during the period from {batch.start_date:%d-%b-%y}"
    if batch.end_date:
        period += f" to {batch.end_date:%d-%b-%y}"
    _centred(c, cx, 208, period, "Times-Italic", 14, INK)

    if grade:
        label = f"GRADE  |  {grade.upper()}"
        pill_w = stringWidth(label, "Helvetica-Bold", 10) + 36
        c.setFillColor(TEAL_SOFT)
        c.setStrokeColor(TEAL_LIGHT)
        c.setLineWidth(0.8)
        c.roundRect(cx - pill_w / 2, 168, pill_w, 24, 12, stroke=1, fill=1)
        _centred(c, cx, 176, label, "Helvetica-Bold", 10, TEAL_DARK, 1.2)

    # Bottom row: details, seal, signature
    _seal(c, cx, 98)

    left = 76
    _left(c, left, 108, "CERTIFICATE NO.", "Helvetica", 7.5, GREY, 1.4)
    _left(c, left, 92, cert.certificate_no, "Helvetica-Bold", 11, INK)
    _left(c, left, 70, "ISSUED ON", "Helvetica", 7.5, GREY, 1.4)
    _left(c, left, 54, f"{cert.issued_on:%d %B %Y}", "Helvetica-Bold", 11, INK)

    sx = w - 200
    if director:
        _centred(c, sx, 98, director, "Times-Italic", 22, TEAL_DARK)
    c.setStrokeColor(INK)
    c.setLineWidth(0.8)
    c.line(sx - 85, 92, sx + 85, 92)
    if director:
        _centred(c, sx, 78, director, "Helvetica-Bold", 10.5, INK)
    _centred(c, sx, 64, "Director", "Helvetica", 9, GREY, 0.6)