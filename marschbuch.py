#!/usr/bin/env python3
"""
Marschbuch PDF Imposition

- Dupliziert jede PDF-Seite.
- Platziert zwei identische Seiten auf einem A4-Blatt.
- Erkennt automatisch Hoch- oder Querformat.
- Erhält Originalgröße und Vektorgrafiken.
- Unterstützt Schnittmarken, Seitenumrandung oder beides.
- Läuft vollständig lokal.
"""

from __future__ import annotations

import argparse
import copy
import sys
from pathlib import Path
from io import BytesIO

from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4, landscape


# ==========================================
# DEINE SEITENGRÖSSE
# ==========================================

PAGE_W_MM = 153.0
PAGE_H_MM = 115.0

A4_PORTRAIT = A4
A4_LANDSCAPE = landscape(A4)


# ==========================================
# SEITENUMBRANDUNG UND SCHNITTMARKEN
# ==========================================


def make_marks(sheet_w, sheet_h, boxes, mode, line_width, mark_offset, mark_length):
    buffer = BytesIO()

    c = canvas.Canvas(buffer, pagesize=(sheet_w, sheet_h))

    c.setStrokeColorRGB(0, 0, 0)
    c.setLineWidth(line_width)

    for x0, y0, x1, y1 in boxes:
        # Durchgehende Seitenumrandung
        if mode in ("border", "both"):
            c.rect(x0, y0, x1 - x0, y1 - y0, stroke=1, fill=0)

        # Schnittmarken
        if mode in ("crop", "both"):
            offset = mark_offset * mm
            length = mark_length * mm

            for x, sx in ((x0, -1), (x1, 1)):
                for y, sy in ((y0, -1), (y1, 1)):
                    # Horizontale Markierung
                    hx1 = x + sx * offset
                    hx2 = x + sx * (offset + length)
                    hy = y + sy * offset

                    c.line(hx1, hy, hx2, hy)

                    # Vertikale Markierung
                    vx = x + sx * offset
                    vy1 = y + sy * offset
                    vy2 = y + sy * (offset + length)

                    c.line(vx, vy1, vx, vy2)

    c.showPage()
    c.save()

    buffer.seek(0)

    return PdfReader(buffer).pages[0]


# ==========================================
# AUTOMATISCHE A4-ANORDNUNG
# ==========================================


def choose_layout(page_w, page_h, gutter):

    a4w, a4h = A4_PORTRAIT
    a4lw, a4lh = A4_LANDSCAPE

    # Zwei Seiten nebeneinander auf A4 quer
    if 2 * page_w + gutter <= 297 and page_h <= 210:
        sheet_w = a4lw
        sheet_h = a4lh

        margin_x = (297 - (2 * page_w + gutter)) / 2

        margin_y = (210 - page_h) / 2

        positions = [
            (margin_x * mm, margin_y * mm),
            ((margin_x + page_w + gutter) * mm, margin_y * mm),
        ]

        return (sheet_w, sheet_h, positions, "A4 quer")

    # Zwei Seiten untereinander auf A4 hoch
    if page_w <= 210 and 2 * page_h + gutter <= 297:
        sheet_w = a4w
        sheet_h = a4h

        margin_x = (210 - page_w) / 2

        margin_y = (297 - (2 * page_h + gutter)) / 2

        positions = [
            (margin_x * mm, margin_y * mm),
            (margin_x * mm, (margin_y + page_h + gutter) * mm),
        ]

        return (sheet_w, sheet_h, positions, "A4 hoch")

    raise ValueError("Zwei Seiten passen nicht auf A4 ohne Verkleinerung oder Drehung.")


# ==========================================
# HAUPTPROGRAMM
# ==========================================


def main():

    parser = argparse.ArgumentParser(description="Marschbuch PDF auf A4 anordnen.")

    parser.add_argument("input", help="MuseScore PDF")

    parser.add_argument("-o", "--output", help="Ausgabe-PDF")

    parser.add_argument(
        "--gutter", type=float, default=8.0, help="Abstand zwischen den Seiten in mm"
    )

    parser.add_argument(
        "--marks",
        choices=["crop", "border", "both", "none"],
        default="border",
        help="Darstellung: crop, border, both oder none",
    )

    parser.add_argument(
        "--line-width", type=float, default=0.5, help="Linienstärke der Umrandung in pt"
    )

    parser.add_argument(
        "--mark-offset", type=float, default=1.0, help="Abstand der Schnittmarken in mm"
    )

    parser.add_argument(
        "--mark-length", type=float, default=6.0, help="Länge der Schnittmarken in mm"
    )

    parser.add_argument(
        "--tolerance",
        type=float,
        default=0.5,
        help="Toleranz bei der Seitengrößenprüfung in mm",
    )

    args = parser.parse_args()

    source_path = Path(args.input).expanduser().resolve()

    if not source_path.is_file():
        parser.error("Eingabe-PDF nicht gefunden.")

    if args.gutter < 0:
        parser.error("Der Abstand darf nicht negativ sein.")

    if args.line_width <= 0:
        parser.error("Die Linienstärke muss größer als 0 sein.")

    output_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else source_path.with_name(source_path.stem + "_A4_Druck.pdf")
    )

    try:
        reader = PdfReader(str(source_path))

        if reader.is_encrypted:
            raise ValueError("Die PDF ist verschlüsselt.")

        if not reader.pages:
            raise ValueError("Die PDF enthält keine Seiten.")

        sheet_w, sheet_h, positions, layout_name = choose_layout(
            PAGE_W_MM, PAGE_H_MM, args.gutter
        )

        writer = PdfWriter()

        writer.add_metadata(
            {
                "/Title": source_path.stem + " – Marschbuchdruck",
                "/Producer": "Marschbuch PDF Tool",
            }
        )

        for page_num, original_page in enumerate(reader.pages, start=1):
            source_page = copy.deepcopy(original_page)

            if getattr(source_page, "rotation", 0):
                source_page.transfer_rotation_to_content()

            actual_w = float(source_page.mediabox.width) / mm

            actual_h = float(source_page.mediabox.height) / mm

            if (
                abs(actual_w - PAGE_W_MM) > args.tolerance
                or abs(actual_h - PAGE_H_MM) > args.tolerance
            ):
                raise ValueError(
                    f"Seite {page_num}: "
                    f"{actual_w:.2f} x {actual_h:.2f} mm. "
                    f"Erwartet: {PAGE_W_MM} x {PAGE_H_MM} mm."
                )

            sheet = writer.add_blank_page(width=sheet_w, height=sheet_h)

            boxes = []

            # Jede Seite zweimal platzieren
            for x, y in positions:
                sheet.merge_transformed_page(
                    copy.deepcopy(source_page),
                    Transformation().translate(tx=x, ty=y),
                    over=True,
                )

                boxes.append((x, y, x + PAGE_W_MM * mm, y + PAGE_H_MM * mm))

            # Umrandungen / Schnittmarken erzeugen
            if args.marks != "none":
                marks_page = make_marks(
                    sheet_w,
                    sheet_h,
                    boxes,
                    args.marks,
                    args.line_width,
                    args.mark_offset,
                    args.mark_length,
                )

                sheet.merge_page(marks_page, over=True)

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("wb") as f:
            writer.write(f)

        print("\nERFOLGREICH ERSTELLT")
        print("--------------------")
        print(f"Datei: {output_path}")
        print(f"Seiten: {len(reader.pages)}")
        print(f"Anordnung: {layout_name}")
        print(f"Format: {PAGE_W_MM} x {PAGE_H_MM} mm")
        print(f"Markierungen: {args.marks}")
        print(f"Linienstärke: {args.line_width} pt")
        print("Skalierung: 100 %")

        return 0

    except Exception as exc:
        print(f"\nFEHLER: {exc}", file=sys.stderr)

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
