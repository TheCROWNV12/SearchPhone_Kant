import json
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether,
)
from reportlab.lib import colors
from reportlab.lib.units import mm
from modules.logger import get_logger

logger = get_logger()
REPORTS_DIR = "reports"


def _ensure_reports_dir():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def _timestamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _has_real_data(data):
    for k, v in data.items():
        if k in ("error", "resultados", "mensaje", "fuente"):
            continue
        if v is not None and v != "" and v != [] and v != {}:
            return True
    if data.get("resultados"):
        return True
    return False


def export_json(results, phone_input):
    _ensure_reports_dir()
    ts = _timestamp()
    filename = f"searchphone_{ts}.json"
    filepath = os.path.join(REPORTS_DIR, filename)

    output = {
        "consulta": {
            "numero_ingresado": phone_input,
            "timestamp": datetime.now().isoformat(),
            "herramienta": "SearchPhone OSINT",
        },
        "resultados": results,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    logger.info("Reporte JSON exportado: %s", filepath)
    return filepath


def export_pdf(results, phone_input):
    _ensure_reports_dir()
    ts = _timestamp()
    filename = f"searchphone_{ts}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)

    doc = SimpleDocTemplate(
        filepath, pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=20*mm, bottomMargin=20*mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle", parent=styles["Title"],
        fontSize=22, textColor=HexColor("#1a1a2e"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "CustomSubtitle", parent=styles["Normal"],
        fontSize=10, textColor=HexColor("#555555"),
        spaceAfter=20,
    )
    h1_style = ParagraphStyle(
        "H1", parent=styles["Heading1"],
        fontSize=16, textColor=HexColor("#16213e"),
        spaceBefore=16, spaceAfter=8,
        borderWidth=0, borderPadding=0,
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"],
        fontSize=13, textColor=HexColor("#0f3460"),
        spaceBefore=12, spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontSize=9.5, leading=14,
        spaceAfter=4,
    )
    error_style = ParagraphStyle(
        "Error", parent=styles["Normal"],
        fontSize=9.5, textColor=HexColor("#cc0000"),
        spaceAfter=4,
    )

    elements = []

    elements.append(Paragraph("SearchPhone — Reporte OSINT", title_style))
    elements.append(Paragraph(
        f"Numero consultado: <b>{phone_input}</b> | "
        f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
        subtitle_style,
    ))
    elements.append(Spacer(1, 6*mm))

    section_map = {
        "validacion": "Validacion y formato (phonenumbers)",
        "numverify": "API Numverify",
        "buscadores": "Motores de busqueda",
        "github": "GitHub",
        "reddit": "Reddit",
    }

    for key, title in section_map.items():
        data = results.get(key, {})
        elements.append(Paragraph(title, h1_style))

        has_error = "error" in data
        has_real = _has_real_data(data)

        if has_error and not has_real:
            elements.append(Paragraph(f"Error: {data['error']}", error_style))
            elements.append(Spacer(1, 3*mm))
            continue

        if not data:
            elements.append(Paragraph("Sin datos disponibles.", body_style))
            elements.append(Spacer(1, 3*mm))
            continue

        if key == "validacion":
            _add_validacion_pdf(elements, data, body_style)
        elif key == "numverify":
            _add_numverify_pdf(elements, data, body_style, error_style)
        elif key == "buscadores":
            _add_buscadores_pdf(elements, data, body_style, error_style, h2_style)
        elif key == "github":
            _add_github_pdf(elements, data, body_style, error_style)
        elif key == "reddit":
            _add_reddit_pdf(elements, data, body_style, error_style)

        elements.append(Spacer(1, 4*mm))

    doc.build(elements)
    logger.info("Reporte PDF exportado: %s", filepath)
    return filepath


def _safe_table(rows, col_widths):
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#16213e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#f8f9fa"), HexColor("#ffffff")]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("WORDWRAP", (0, 0), (-1, -1), "CJK"),
    ]))
    return t


def _add_validacion_pdf(elements, data, style):
    rows = [
        ["Campo", "Valor"],
        ["E.164", str(data.get("e164", "-"))],
        ["Nacional", str(data.get("nacional", "-"))],
        ["Internacional", str(data.get("internacional", "-"))],
        ["Codigo Pais", str(data.get("codigo_pais", "-"))],
        ["Region", str(data.get("region", "-"))],
        ["Ubicacion (ES)", str(data.get("ubicacion_es", "-"))],
        ["Ubicacion (EN)", str(data.get("ubicacion_en", "-"))],
        ["Zonas Horarias", str(data.get("zonas_horarias", "-"))],
        ["Carrier", str(data.get("carrier", "-"))],
        ["Tipo Linea", str(data.get("tipo_linea", "-"))],
    ]
    elements.append(_safe_table(rows, [120, 320]))


def _add_numverify_pdf(elements, data, style, error_style):
    if "error" in data:
        elements.append(Paragraph(f"{data['error']}", error_style))
        return
    rows = [
        ["Campo", "Valor"],
        ["Valido", str(data.get("valido", "-"))],
        ["Local", str(data.get("numero_local", "-"))],
        ["Internacional", str(data.get("numero_internacional", "-"))],
        ["Pais", str(data.get("nombre_pais", "-"))],
        ["Localizacion", str(data.get("localizacion", "-"))],
        ["Carrier", str(data.get("carrier", "-"))],
        ["Tipo Linea", str(data.get("tipo_linea", "-"))],
    ]
    elements.append(_safe_table(rows, [120, 320]))


def _add_buscadores_pdf(elements, data, style, error_style, h2_style):
    if not data:
        elements.append(Paragraph("Sin datos de buscadores.", style))
        return
    for engine_name in ["google", "bing", "duckduckgo"]:
        edata = data.get(engine_name, {})
        label = engine_name.capitalize()
        elements.append(Paragraph(f"{label}", h2_style))
        if "error" in edata:
            elements.append(Paragraph(f"{edata['error']}", error_style))
            continue
        resultados = edata.get("resultados", [])
        if not resultados:
            elements.append(Paragraph("Sin resultados.", style))
            continue
        for i, r in enumerate(resultados[:5], 1):
            elements.append(Paragraph(
                f"<b>{i}. {str(r.get('titulo', 'Sin titulo'))[:100]}</b>",
                style,
            ))
            elements.append(Paragraph(
                f"URL: <font color='#0066cc'>{str(r.get('url', '-'))[:120]}</font>",
                style,
            ))
            if r.get("snippet"):
                elements.append(Paragraph(
                    f"Snippet: {str(r['snippet'])[:200]}",
                    style,
                ))


def _add_github_pdf(elements, data, style, error_style):
    if "error" in data and not data.get("resultados"):
        elements.append(Paragraph(f"{data['error']}", error_style))
        return
    resultados = data.get("resultados", [])
    if not resultados:
        elements.append(Paragraph("No se encontraron archivos en GitHub.", style))
        return
    fuente = data.get("fuente", "desconocida")
    elements.append(Paragraph(f"Fuente: {fuente}", style))
    elements.append(Paragraph(f"Total de resultados: {data.get('total', len(resultados))}", style))
    for i, r in enumerate(resultados[:8], 1):
        elements.append(Paragraph(
            f"<b>{i}. {str(r.get('archivo', '-'))}</b> en <i>{str(r.get('repo', '-'))}</i>",
            style,
        ))
        elements.append(Paragraph(
            f"URL: <font color='#0066cc'>{str(r.get('url', '-'))[:120]}</font>",
            style,
        ))
        elements.append(Paragraph(
            f"Ruta: {r.get('ruta', '-')}",
            style,
        ))


def _add_reddit_pdf(elements, data, style, error_style):
    if "error" in data:
        elements.append(Paragraph(f"{data['error']}", error_style))
        return
    resultados = data.get("resultados", [])
    if not resultados:
        elements.append(Paragraph("No se encontraron menciones en Reddit.", style))
        return
    elements.append(Paragraph(f"Total de resultados: {data.get('total', len(resultados))}", style))
    for i, r in enumerate(resultados[:8], 1):
        sb = f" [{r.get('subreddit', '')}]" if r.get("subreddit") else ""
        elements.append(Paragraph(
            f"<b>{i}. {str(r.get('titulo', 'Sin titulo'))[:100]}</b>{sb}",
            style,
        ))
        elements.append(Paragraph(
            f"URL: <font color='#0066cc'>{str(r.get('url', '-'))[:120]}</font>",
            style,
        ))
        if r.get("snippet"):
            elements.append(Paragraph(
                f"{str(r['snippet'])[:200]}",
                style,
            ))
