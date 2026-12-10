"""Export dell'immagine corrente in JPG, copia DICOM, o referto PDF (con immagini e misure)."""
from __future__ import annotations

import datetime
import os
import shutil

import numpy as np
from fpdf import FPDF
from PIL import Image
from PySide6.QtGui import QImage

from app.core.dicom_loader import DicomInstance
from app.models.measurement import Measurement

_ACCENT_RGB = (43, 108, 176)  # stesso blu dell'icona dell'app
_LIGHT_FILL_RGB = (238, 242, 248)
_TEXT_RGB = (30, 33, 38)
_MUTED_RGB = (110, 118, 130)


def export_jpg(gray_u8: np.ndarray, dest_path: str) -> None:
    Image.fromarray(gray_u8, mode="L").save(dest_path, "JPEG", quality=95)


def export_dicom(instance: DicomInstance, dest_path: str) -> None:
    if instance.zip_source:
        import io
        import zipfile

        with zipfile.ZipFile(instance.zip_source) as zf:
            data = zf.read(instance.zip_entry)
        with open(dest_path, "wb") as out:
            out.write(data)
    else:
        shutil.copyfile(instance.path, dest_path)


def _format_patient_name(raw: str) -> str:
    return raw.replace("^", " ").strip()


_UNICODE_REPLACEMENTS = {
    "—": "-", "–": "-", "‘": "'", "’": "'",
    "“": '"', "”": '"', "…": "...", "•": "-",
}


def _safe_text(text: str) -> str:
    """I font base di fpdf2 (Helvetica) coprono solo latin-1/cp1252: un trattino
    lungo, virgolette "intelligenti" o altri unicode "esotici" nel testo del
    referto (digitato liberamente) farebbero fallire la generazione del PDF."""
    for old, new in _UNICODE_REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        return _ACCENT_RGB
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


class _ReportPDF(FPDF):
    def header(self) -> None:
        self.set_fill_color(*_ACCENT_RGB)
        self.rect(0, 0, self.w, 16, style="F")
        self.set_xy(self.l_margin, 4)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 13)
        self.cell(0, 8, "DICOM Viewer Pro  -  Referto", new_x="LMARGIN", new_y="TOP")
        self.set_font("Helvetica", size=9)
        self.set_xy(-self.r_margin - 60, 5)
        self.cell(60, 8, _safe_text(datetime.date.today().strftime("%d/%m/%Y")), align="R")
        self.set_text_color(*_TEXT_RGB)
        self.set_y(22)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_draw_color(*_LIGHT_FILL_RGB)
        self.set_line_width(0.4)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.set_y(-11)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*_MUTED_RGB)
        self.cell(0, 8, f"Pagina {self.page_no()}/{{nb}}  -  bozza generata automaticamente, da firmare dopo revisione", align="C")
        self.set_text_color(*_TEXT_RGB)

    def section_title(self, text: str) -> None:
        self.ln(3)
        self.set_fill_color(*_ACCENT_RGB)
        self.rect(self.l_margin, self.get_y(), 3, 6, style="F")
        self.set_xy(self.l_margin + 5, self.get_y())
        self.set_font("Helvetica", "B", 12)
        self.cell(0, 6, _safe_text(text), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)


def export_report_pdf(
    patient_info: dict[str, str],
    findings_text: str,
    images: list[tuple[QImage, str, list[Measurement]]],
    dest_path: str,
) -> None:
    """Crea il PDF del referto: dati paziente in tabella, testo del referto, poi una
    pagina per ogni immagine inclusa (gia' con le misure/annotazioni disegnate sopra),
    seguita dall'elenco colorato delle misure di quell'immagine."""
    pdf = _ReportPDF(format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(True, margin=20)
    pdf.add_page()

    pdf.section_title("Dati paziente")
    rows = [
        ("Paziente", patient_info.get("patient_name", "")),
        ("ID Paziente", patient_info.get("patient_id", "")),
        ("Data studio", patient_info.get("study_date", "")),
        ("Modalita'", patient_info.get("modality", "")),
        ("Descrizione studio", patient_info.get("study_description", "")),
    ]
    rows = [(label, value) for label, value in rows if value]
    label_w = 45
    value_w = pdf.w - pdf.l_margin - pdf.r_margin - label_w
    for i, (label, value) in enumerate(rows):
        pdf.set_fill_color(*(_LIGHT_FILL_RGB if i % 2 == 0 else (255, 255, 255)))
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(label_w, 8, _safe_text(label), fill=True)
        pdf.set_font("Helvetica", size=10)
        pdf.cell(value_w, 8, _safe_text(str(value)), new_x="LMARGIN", new_y="NEXT", fill=True)

    if findings_text.strip():
        pdf.section_title("Referto / osservazioni")
        pdf.set_font("Helvetica", size=11)
        pdf.multi_cell(0, 6, _safe_text(findings_text.strip()))

    tmp_files: list[str] = []
    try:
        for index, (qimage, caption, measurements) in enumerate(images):
            pdf.add_page()
            pdf.section_title(caption or f"Immagine {index + 1}")

            tmp_path = f"{dest_path}._tmp_{index}.jpg"
            qimage.save(tmp_path, "JPG", 90)
            tmp_files.append(tmp_path)

            page_width = pdf.w - 2 * pdf.l_margin
            ratio = qimage.height() / qimage.width() if qimage.width() else 1.0
            img_w = page_width
            img_h = img_w * ratio
            max_h = pdf.h - pdf.get_y() - pdf.b_margin - 30
            if img_h > max_h:
                img_h = max_h
                img_w = img_h / ratio
            img_x = pdf.l_margin + (page_width - img_w) / 2
            pdf.set_draw_color(*_LIGHT_FILL_RGB)
            pdf.rect(img_x - 1, pdf.get_y() - 1, img_w + 2, img_h + 2)
            pdf.image(tmp_path, x=img_x, w=img_w, h=img_h)
            pdf.set_y(pdf.get_y() + img_h + 4)

            if measurements:
                pdf.set_font("Helvetica", "B", 10)
                pdf.set_text_color(*_MUTED_RGB)
                pdf.cell(0, 6, "Misure e annotazioni", new_x="LMARGIN", new_y="NEXT")
                pdf.set_text_color(*_TEXT_RGB)
                pdf.set_font("Helvetica", size=10)
                for m in measurements:
                    y = pdf.get_y() + 2.2
                    pdf.set_fill_color(*_hex_to_rgb(m.color))
                    pdf.ellipse(pdf.l_margin + 1, y, 3, 3, style="F")
                    pdf.set_x(pdf.l_margin + 6)
                    pdf.cell(0, 6, _safe_text(f"{m.kind_label}: {m.text}"), new_x="LMARGIN", new_y="NEXT")

        pdf.output(dest_path)
    finally:
        for tmp_path in tmp_files:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
