from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def export_text_to_pdf(output_path: Path, title: str, body: str) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(output_path), pagesize=letter)
    width, height = letter

    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, title[:80])
    y -= 30

    c.setFont("Helvetica", 10)

    for raw_line in body.splitlines():
        line = raw_line.strip()

        if not line:
            y -= 8
            continue

        while line:
            chunk = line[:100]
            line = line[100:]

            if y < 50:
                c.showPage()
                c.setFont("Helvetica", 10)
                y = height - 50

            c.drawString(50, y, chunk)
            y -= 14

    c.save()
    return output_path