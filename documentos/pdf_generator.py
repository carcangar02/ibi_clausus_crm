import io
from decimal import Decimal
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT


def generar_pdf_convocatoria(evento):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    titulo_style = ParagraphStyle(
        'TituloDoc',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#1e3a8a')
    )
    subtitulo_style = ParagraphStyle(
        'SubtituloDoc',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=11,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#4b5563')
    )
    seccion_style = ParagraphStyle(
        'SeccionDoc',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1f2937'),
        spaceBefore=10,
        spaceAfter=6
    )
    texto_normal = ParagraphStyle(
        'TextoNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12
    )
    texto_bold = ParagraphStyle(
        'TextoBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12
    )

    story = []

    # Cabecera
    story.append(Paragraph("ASOCIACIÓN CULTURAL MUSICAL", subtitulo_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"HOJA DE CONVOCATORIA OFICIAL", titulo_style))
    story.append(Paragraph(f"{evento.nombre.upper()}", ParagraphStyle('BoloTitle', parent=titulo_style, fontSize=14, leading=18, textColor=colors.HexColor('#0f766e'))))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0f766e'), spaceAfter=12))

    # Ficha técnica del Evento
    citacion = evento.hora_citacion.strftime('%H:%M') if evento.hora_citacion else 'No especificada'
    inicio = evento.hora_inicio.strftime('%H:%M') if evento.hora_inicio else 'No especificada'
    
    datos_evento = [
        [Paragraph("<b>Fecha:</b>", texto_normal), Paragraph(evento.fecha.strftime('%d/%m/%Y'), texto_normal),
         Paragraph("<b>Cliente / Entidad:</b>", texto_normal), Paragraph(evento.cliente.nombre, texto_normal)],
        [Paragraph("<b>Hora Citación:</b>", texto_normal), Paragraph(f"<b>{citacion} h</b>", texto_normal),
         Paragraph("<b>Inicio Actuación:</b>", texto_normal), Paragraph(f"<b>{inicio} h</b>", texto_normal)],
        [Paragraph("<b>Lugar / Itinerario:</b>", texto_normal), Paragraph(evento.lugar or "Según indicaciones de dirección", texto_normal),
         Paragraph("<b>Tiempo Estimado:</b>", texto_normal), Paragraph(f"{evento.tiempo_estimado_horas} horas", texto_normal)],
    ]

    t_evento = Table(datos_evento, colWidths=[100, 150, 110, 160])
    t_evento.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_evento)
    story.append(Spacer(1, 15))

    # Músicos convocados organizados por cuerdas
    story.append(Paragraph("MÚSICOS CONVOCADOS Y ASISTENCIA", seccion_style))
    
    convocatorias = evento.convocatorias.select_related('musico', 'instrumento_asignado').order_by(
        'instrumento_asignado__familia',
        'instrumento_asignado__nombre',
        'musico__apellidos'
    )

    filas_musicos = [
        [
            Paragraph("<b>#</b>", texto_bold),
            Paragraph("<b>Músico</b>", texto_bold),
            Paragraph("<b>Instrumento</b>", texto_bold),
            Paragraph("<b>Familia</b>", texto_bold),
            Paragraph("<b>Confirmado</b>", texto_bold),
            Paragraph("<b>Asistió Real</b>", texto_bold),
        ]
    ]

    idx = 1
    for c in convocatorias:
        conf = "✓ Confirmado" if c.confirmado else "Pendiente"
        asist = "✓ SÍ" if c.asistio else ("Pendiente bolo" if evento.estado == 'planificado' else "✗ No asistió")
        filas_musicos.append([
            Paragraph(str(idx), texto_normal),
            Paragraph(c.musico.nombre_completo, texto_normal),
            Paragraph(c.instrumento_asignado.nombre, texto_normal),
            Paragraph(c.instrumento_asignado.get_familia_display(), texto_normal),
            Paragraph(conf, texto_normal),
            Paragraph(asist, texto_normal),
        ])
        idx += 1

    t_musicos = Table(filas_musicos, colWidths=[25, 175, 120, 95, 75, 70])
    t_musicos.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
    ]))
    story.append(t_musicos)
    story.append(Spacer(1, 15))

    # Vehículos y Transporte
    transportes = evento.transportes.select_related('conductor').all()
    if transportes.exists():
        story.append(Paragraph("LOGÍSTICA DE TRANSPORTE Y VEHÍCULOS", seccion_style))
        filas_transporte = [
            [
                Paragraph("<b>Conductor</b>", texto_bold),
                Paragraph("<b>Kilómetros</b>", texto_bold),
                Paragraph("<b>Tarifa</b>", texto_bold),
                Paragraph("<b>Importe</b>", texto_bold),
                Paragraph("<b>Observaciones / Ruta</b>", texto_bold),
            ]
        ]
        for t in transportes:
            filas_transporte.append([
                Paragraph(t.conductor.nombre_completo, texto_normal),
                Paragraph(f"{t.kilometros} km", texto_normal),
                Paragraph(f"{t.precio_km:.3f} €/km", texto_normal),
                Paragraph(f"{t.importe_total:.2f} €", texto_normal),
                Paragraph(t.notas or "-", texto_normal),
            ])
        t_trans = Table(filas_transporte, colWidths=[150, 65, 75, 65, 205])
        t_trans.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(t_trans)
        story.append(Spacer(1, 15))

    # Pie institucional
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#94a3b8'), spaceAfter=8))
    story.append(Paragraph(f"Documento interno emitido por la Dirección de la Banda el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}.", subtitulo_style))

    doc.build(story)
    buffer.seek(0)
    return buffer


def generar_pdf_memoria_evento(evento):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        'TituloMemoria',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#15803d')
    )
    subtitulo_style = ParagraphStyle(
        'SubtituloMemoria',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#4b5563')
    )
    seccion_style = ParagraphStyle(
        'SeccionMemoria',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1f2937'),
        spaceBefore=12,
        spaceAfter=6
    )
    texto_normal = ParagraphStyle('TextoNormal', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12)
    texto_bold = ParagraphStyle('TextoBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, leading=12)
    texto_right = ParagraphStyle('TextoRight', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, alignment=TA_RIGHT)
    texto_right_bold = ParagraphStyle('TextoRightBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, leading=12, alignment=TA_RIGHT)

    story = []

    # Encabezado
    story.append(Paragraph("ASOCIACIÓN CULTURAL MUSICAL — ASAMBLEA GENERAL", subtitulo_style))
    story.append(Paragraph("MEMORIA ECONÓMICA DE ACTUACIÓN", titulo_style))
    story.append(Paragraph(f"{evento.nombre.upper()} ({evento.fecha.strftime('%d/%m/%Y')})", ParagraphStyle('BoloSub', parent=subtitulo_style, fontSize=11, fontName='Helvetica-Bold')))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#15803d'), spaceAfter=12))

    # 1. Ingresos de la Actuación
    story.append(Paragraph("1. APORTACIÓN ASOCIATIVA / INGRESOS (CLIENTE)", seccion_style))
    extras = evento.tiempo_extra_horas * evento.precio_por_tiempo_extra
    filas_ingresos = [
        [Paragraph("<b>Concepto</b>", texto_bold), Paragraph("<b>Detalle</b>", texto_bold), Paragraph("<b>Importe (€)</b>", texto_right_bold)],
        [Paragraph("Aportación Base Acordada", texto_normal), Paragraph(f"Servicio contratado por {evento.cliente.nombre}", texto_normal), Paragraph(f"{evento.precio_base_servicio:.2f} €", texto_right)],
        [Paragraph("Tiempo Extra Efectivo", texto_normal), Paragraph(f"{evento.tiempo_extra_horas} h @ {evento.precio_por_tiempo_extra:.2f} €/h", texto_normal), Paragraph(f"{extras:.2f} €", texto_right)],
        [Paragraph("<b>TOTAL APORTACIÓN CLIENTE</b>", texto_bold), Paragraph("", texto_normal), Paragraph(f"<b>{evento.total_a_cobrar_cliente:.2f} €</b>", texto_right_bold)]
    ]
    t_ing = Table(filas_ingresos, colWidths=[200, 220, 100])
    t_ing.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dcfce7')),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f0fdf4')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bbf7d0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_ing)
    story.append(Spacer(1, 10))

    # 2. Desglose de Compensaciones y Gastos
    story.append(Paragraph("2. DESGLOSE DE GASTOS ASOCIATIVOS (SALIDAS)", seccion_style))
    filas_gastos = [
        [Paragraph("<b>Partida</b>", texto_bold), Paragraph("<b>Descripción / Unidades</b>", texto_bold), Paragraph("<b>Importe (€)</b>", texto_right_bold)],
        [Paragraph("Dietas y Compensación Músicos", texto_normal), Paragraph(f"{evento.total_asistentes_reales} músicos asistentes (sueldo medio: {evento.sueldo_medio:.2f} €)", texto_normal), Paragraph(f"{evento.total_dietas_asistentes:.2f} €", texto_right)],
        [Paragraph("Compensación Transporte / Km", texto_normal), Paragraph(f"{evento.transportes.count()} vehículos utilizados", texto_normal), Paragraph(f"{evento.total_gastos_transporte:.2f} €", texto_right)],
        [Paragraph("Material e Instrumental Imputable", texto_normal), Paragraph(f"{evento.gastos_material.count()} conceptos imputados", texto_normal), Paragraph(f"{evento.total_gastos_material:.2f} €", texto_right)],
        [Paragraph("<b>TOTAL GASTOS DE LA ACTUACIÓN</b>", texto_bold), Paragraph("", texto_normal), Paragraph(f"<b>{evento.total_costes_evento:.2f} €</b>", texto_right_bold)]
    ]
    t_gas = Table(filas_gastos, colWidths=[200, 220, 100])
    t_gas.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#fee2e2')),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#fef2f2')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#fecaca')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_gas)
    story.append(Spacer(1, 12))

    # 3. Balance Final y Superávit para el Fondo Social
    story.append(Paragraph("3. LIQUIDACIÓN NETA / SUPERÁVIT PARA EL FONDO SOCIAL", seccion_style))
    superavit = evento.superavit_neto
    color_fondo = '#dcfce7' if superavit >= 0 else '#fee2e2'
    color_borde = '#15803d' if superavit >= 0 else '#b91c1c'
    
    filas_balance = [
        [
            Paragraph(f"<font size=11><b>REMANENTE NETO RESULTANTE PARA EL FONDO SOCIAL DE LA ASOCIACIÓN:</b></font>", texto_normal),
            Paragraph(f"<font size=13 color='{color_borde}'><b>{superavit:+.2f} €</b></font>", texto_right_bold)
        ]
    ]
    t_bal = Table(filas_balance, colWidths=[380, 140])
    t_bal.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(color_fondo)),
        ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor(color_borde)),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_bal)
    story.append(Spacer(1, 25))

    # Firmas
    firmas = [
        [Paragraph("<b>Vº Bº El Presidente / Director</b>", texto_normal), Paragraph("<b>El Tesorero / Secretario</b>", texto_normal)],
        [Spacer(1, 30), Spacer(1, 30)],
        [Paragraph("Fdo: ____________________________", texto_normal), Paragraph("Fdo: ____________________________", texto_normal)],
    ]
    t_firmas = Table(firmas, colWidths=[260, 260])
    t_firmas.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(t_firmas)

    doc.build(story)
    buffer.seek(0)
    return buffer
