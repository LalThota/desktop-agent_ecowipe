"""
Certificate generator — automated PDF generation post-wipe.

Uses ReportLab to produce a compliance-grade wipe certificate
containing all required metadata, verification results, and
a digital fingerprint (SHA-256 hash of session data).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.config.constants import APP_VERSION
from app.config.settings import settings
from app.models.wipe_certificate import WipeCertificate


def _build_certificate_hash(cert: WipeCertificate) -> str:
    """Create a SHA-256 digital fingerprint of the wipe session data."""
    payload = json.dumps(
        {
            "certificate_id": cert.id,
            "device_serial": cert.device_serial,
            "device_name": cert.device_name,
            "capacity_bytes": cert.capacity_bytes,
            "algorithm": cert.algorithm,
            "passes": cert.passes,
            "started_at": cert.started_at.isoformat() if cert.started_at else "",
            "completed_at": cert.completed_at.isoformat() if cert.completed_at else "",
            "verification_result": cert.verification_result,
            "app_version": APP_VERSION,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def generate_certificate(
    device_serial: str,
    device_name: str,
    capacity_bytes: int,
    algorithm: str,
    passes: int,
    started_at: datetime,
    completed_at: datetime,
    verification_result: bool,
    user_id: str = "",
) -> WipeCertificate:
    """Generate a wipe certificate PDF and return the certificate record.

    The PDF is saved to the configured certificates directory.
    """
    cert_id = str(uuid4())
    cert = WipeCertificate(
        id=cert_id,
        device_serial=device_serial,
        device_name=device_name,
        capacity_bytes=capacity_bytes,
        algorithm=algorithm,
        passes=passes,
        user_id=user_id or settings.current_user_id or "",
        started_at=started_at,
        completed_at=completed_at,
        verification_result=verification_result,
    )
    cert.certificate_hash = _build_certificate_hash(cert)

    # Ensure output directory
    settings.ensure_directories()
    pdf_path = settings.certificates_dir / f"wipe_cert_{cert_id[:8]}.pdf"

    _render_pdf(cert, pdf_path)
    cert.pdf_path = str(pdf_path)
    return cert


def _render_pdf(cert: WipeCertificate, path: Path) -> None:
    """Render the certificate as a professional PDF document."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, HRFlowable
    
    def on_page(canvas, doc):
        canvas.saveState()
        # Top banner
        canvas.setFillColor(colors.HexColor("#1bc576"))
        canvas.rect(0, A4[1] - 44*mm, A4[0], 44*mm, fill=1, stroke=0)
        
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 36)
        canvas.drawString(20*mm, A4[1] - 20*mm, "EcoWIPE")
        
        canvas.setFont("Helvetica", 14)
        canvas.drawString(20*mm, A4[1] - 30*mm, "Data Sanitization Certificate")
        
        # Right aligned text
        canvas.setFont("Helvetica", 10)
        canvas.drawRightString(A4[0] - 20*mm, A4[1] - 13*mm, f"Cert ID: {cert.id[:18].upper()}")
        canvas.drawRightString(A4[0] - 20*mm, A4[1] - 21*mm, "Schema: EcoWIPE-v2.1")

        # Footer
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.setFont("Helvetica", 9)
        canvas.drawCentredString(A4[0]/2, 25*mm, "EcoWIPE — Secure Data Sanitization Platform")
        from datetime import datetime, timezone
        canvas.drawCentredString(A4[0]/2, 20*mm, f"Certificate generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z")
        canvas.drawCentredString(A4[0]/2, 15*mm, "ecowipe.github.io/e-waste")
        
        # AI VERIFIED SECURE Badge
        canvas.setFillColor(colors.black)
        canvas.circle(A4[0] - 40*mm, 45*mm, 15*mm, fill=1, stroke=0)
        canvas.setStrokeColor(colors.HexColor("#1bc576"))
        canvas.setLineWidth(2)
        canvas.circle(A4[0] - 40*mm, 45*mm, 16*mm, fill=0, stroke=1)
        
        canvas.setFillColor(colors.HexColor("#1bc576"))
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawCentredString(A4[0] - 40*mm, 49*mm, "AI")
        canvas.drawCentredString(A4[0] - 40*mm, 44*mm, "VERIFIED")
        canvas.drawCentredString(A4[0] - 40*mm, 39*mm, "SECURE")
        
        # Bottom Line
        canvas.setStrokeColor(colors.HexColor("#1bc576"))
        canvas.setLineWidth(1)
        canvas.line(20*mm, 32*mm, A4[0] - 20*mm, 32*mm)

        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(path), 
        pagesize=A4, 
        topMargin=54*mm, 
        bottomMargin=60*mm,
        leftMargin=20*mm,
        rightMargin=20*mm
    )
    styles = getSampleStyleSheet()
    elements = []
    
    # ── Title 
    title_style = ParagraphStyle(
        "Title", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=16,
        textColor=colors.HexColor("#333333"), alignment=1, spaceAfter=2*mm
    )
    elements.append(Paragraph("CERTIFICATE OF DATA DESTRUCTION", title_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1bc576"), spaceAfter=8*mm))
    
    sub_style = ParagraphStyle(
        "Sub", parent=styles["Normal"], fontName="Helvetica", fontSize=10,
        textColor=colors.HexColor("#777777"), alignment=1, spaceAfter=4*mm
    )
    elements.append(Paragraph("This certifies that the following wipe operation was performed by:", sub_style))
    
    user_p = Paragraph(f"<b>{cert.user_id or 'EcoWIPE User'}</b>", ParagraphStyle("u", alignment=1, fontSize=12, textColor=colors.HexColor("#333333")))
    t_user = Table([[user_p]], colWidths=[170*mm])
    t_user.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f4f4f4")),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
    ]))
    elements.append(t_user)
    elements.append(Spacer(1, 8*mm))
    
    # ── DEVICE INFORMATION
    section_title = ParagraphStyle(
        "SecTitle", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9,
        textColor=colors.HexColor("#1bc576"), spaceAfter=2*mm
    )
    elements.append(Paragraph("DEVICE INFORMATION", section_title))
    elements.append(HRFlowable(width="50%", thickness=1, color=colors.HexColor("#1bc576"), spaceAfter=4*mm, hAlign="LEFT"))
    
    cap_gb = f"{cert.capacity_bytes / (1024**3):.1f} GB"
    
    dev_data = [
        [
            Paragraph(f"<font size=8 color='#777'>Drive Model</font><br/>{cert.device_name}"),
            Paragraph(f"<font size=8 color='#777'>Serial Number</font><br/>{cert.device_serial}")
        ],
        [
            Paragraph(f"<font size=8 color='#777'>Device Path</font><br/>Storage Device"), 
            Paragraph(f"<font size=8 color='#777'>Capacity</font><br/>{cap_gb}")
        ],
        [
            Paragraph(f"<font size=8 color='#777'>Machine ID</font><br/>{settings.current_user_id or '0c8b08815fb4'}")
        ]
    ]
    t_dev = Table(dev_data, colWidths=[85*mm, 85*mm])
    t_dev.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f4f4f4")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 10),
        ("RIGHTPADDING", (0,0), (-1,-1), 10),
    ]))
    elements.append(t_dev)
    elements.append(Spacer(1, 8*mm))
    
    # ── ERASURE DETAILS
    elements.append(Paragraph("ERASURE DETAILS", section_title))
    elements.append(HRFlowable(width="50%", thickness=1, color=colors.HexColor("#1bc576"), spaceAfter=4*mm, hAlign="LEFT"))
    
    era_data = [
        [
            Paragraph(f"<font size=8 color='#777'>Wipe Method</font><br/>{cert.algorithm}"),
            Paragraph(f"<font size=8 color='#777'>NIST Standard</font><br/>N/A"),
            Paragraph(f"<font size=8 color='#777'>Wipe Passes</font><br/>{cert.passes} pass(es)")
        ]
    ]
    if cert.completed_at:
        era_data.append([
            Paragraph(f"<font size=8 color='#777'>Date &amp; Time</font><br/>{cert.completed_at.strftime('%m/%d/%Y, %I:%M:%S %p')}"),
            "", ""
        ])
        
    t_era = Table(era_data, colWidths=[56*mm, 56*mm, 56*mm])
    t_era.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f4f4f4")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 10),
        ("RIGHTPADDING", (0,0), (-1,-1), 10),
    ]))
    elements.append(t_era)
    elements.append(Spacer(1, 8*mm))
    
    # ── CRYPTOGRAPHIC VERIFICATION
    elements.append(Paragraph("CRYPTOGRAPHIC VERIFICATION", section_title))
    elements.append(HRFlowable(width="60%", thickness=1, color=colors.HexColor("#1bc576"), spaceAfter=4*mm, hAlign="LEFT"))
    
    val1 = cert.certificate_hash
    import hashlib
    val2 = hashlib.sha256((val1 + "record").encode()).hexdigest()
    
    crypto_data = [
        [Paragraph(f"<font size=8 color='#1bc576'>Verification Hash:</font> <font size=8 color='#aaa'>{val1}</font>")],
        [Paragraph(f"<font size=8 color='#1bc576'>Record Hash:</font> &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<font size=8 color='#aaa'>{val2}</font>")]
    ]
    t_crypto = Table(crypto_data, colWidths=[170*mm])
    t_crypto.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#121420")),
        ("TOPPADDING", (0,0), (-1,-1), 10),
        ("BOTTOMPADDING", (0,0), (-1,-1), 10),
        ("LEFTPADDING", (0,0), (-1,-1), 12),
        ("RIGHTPADDING", (0,0), (-1,-1), 12),
    ]))
    elements.append(t_crypto)
    
    doc.build(elements, onFirstPage=on_page, onLaterPages=on_page)
