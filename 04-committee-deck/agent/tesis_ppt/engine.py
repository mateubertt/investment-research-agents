"""TesisEngine: layouts para tesis de inversion ante un comite (estilo McKinsey, version 2).

Convenciones
- Titulos de accion: una frase completa que afirma la conclusion de la lamina.
- Cada lamina de contenido lleva fuente y "Confidencial · n/N" en el pie.
- Texto con **negrita** inline: "**Caja.** Genera USD 10,100M..." -> la parte entre ** va en negrita.
- Color: azul marino para la estructura; AZUL electrico para destacar la empresa; CIAN para el
  comparable directo o la serie secundaria; grises para los pares; ROJO solo para lo negativo.
- Graficos nativos de PowerPoint (editables): columnas, barras, lineas, areas, combinados
  (barras + linea en eje secundario) y dispersion.
"""
import copy
import re

from lxml import etree
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE,
                             XL_TICK_LABEL_POSITION, XL_TICK_MARK)
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from mck_ppt import MckEngine
from mck_ppt.constants import (BG_GRAY, BLACK, BODY_SIZE, CONTENT_TOP, CW, DARK_GRAY, FONT_BODY,
                               FONT_HEADER, FOOTNOTE_SIZE, LINE_GRAY, LM, MED_GRAY, NAVY, SH,
                               SMALL_SIZE, SOURCE_Y, SW, WHITE)
from mck_ppt.core import (_clean_shape, add_action_title, add_block_arc, add_hline, add_oval,
                          add_rect, add_text, set_ea_font)

# ─────────────────────────────── paleta ───────────────────────────────
AZUL = RGBColor(0x22, 0x51, 0xFF)        # destaca la empresa
CIAN = RGBColor(0x00, 0xA9, 0xF4)        # comparable directo / serie secundaria
AZUL_PALIDO = RGBColor(0xE9, 0xEF, 0xFF)  # fondos de destaque
AZUL_MEDIO = RGBColor(0x8F, 0xA8, 0xFF)
ROJO = RGBColor(0xE5, 0x48, 0x4D)
ROJO_PALIDO = RGBColor(0xFD, 0xE7, 0xE8)
GRIS = RGBColor(0xA6, 0xA6, 0xA6)
GRIS_CLARO = RGBColor(0xD9, 0xD9, 0xD9)
GRIS_OSCURO = RGBColor(0x6E, 0x6E, 0x6E)
PARES = [RGBColor(0x9A, 0x9A, 0x9A), RGBColor(0xBF, 0xBF, 0xBF), RGBColor(0x7F, 0x7F, 0x7F),
         RGBColor(0xC9, 0xC9, 0xC9), RGBColor(0xB0, 0xB0, 0xB0), RGBColor(0x8C, 0x8C, 0x8C)]
NOMBRES = {"azul": AZUL, "cian": CIAN, "marino": NAVY, "gris": GRIS, "gris_claro": GRIS_CLARO,
           "gris_oscuro": GRIS_OSCURO, "rojo": ROJO, "azul_medio": AZUL_MEDIO}
DEFAULT = [AZUL, CIAN, NAVY, GRIS, AZUL_MEDIO, GRIS_OSCURO]
CHART_TYPES = {
    "columnas": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "columnas_apiladas": XL_CHART_TYPE.COLUMN_STACKED,
    "barras": XL_CHART_TYPE.BAR_CLUSTERED,
    "barras_apiladas": XL_CHART_TYPE.BAR_STACKED,
    "lineas": XL_CHART_TYPE.LINE_MARKERS,
    "area_apilada": XL_CHART_TYPE.AREA_STACKED,
}
CONF = "Confidencial"
_BOLD_RX = re.compile(r"\*\*(.+?)\*\*|~~(.+?)~~")   # **negrita**  ~~rojo negrita~~


def col(c, default=AZUL):
    if c is None:
        return default
    return NOMBRES.get(c, default) if isinstance(c, str) else c


# ─────────────────────────────── texto ───────────────────────────────
def _runs(text):
    out, pos = [], 0
    for m in _BOLD_RX.finditer(text):
        if m.start() > pos:
            out.append((text[pos:m.start()], False))
        out.append((m.group(1), True) if m.group(1) is not None else (m.group(2), "rojo"))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], False))
    return out or [("", False)]


def rich(slide, x, y, w, h, paras, size=BODY_SIZE, color=DARK_GRAY, bullet=None,
         space=Pt(8), anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, bold_color=None,
         font=FONT_BODY, bullet_color=AZUL):
    """Caja de texto con parrafos que admiten **negrita** inline y viñeta opcional."""
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    body = tf._txBody.find(qn("a:bodyPr"))
    body.set("anchor", {MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}.get(anchor, "t"))
    for attr in ("lIns", "tIns", "rIns", "bIns"):
        body.set(attr, "45720")
    paras = paras if isinstance(paras, list) else [paras]
    for i, ptxt in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = space if i else Pt(0)
        p.line_spacing = Pt(size.pt * 1.22)
        parts = _runs(ptxt)
        if bullet:
            parts = [(bullet + " ", None)] + parts
        for txt, b in parts:
            r = p.add_run()
            r.text = txt
            r.font.size = size
            r.font.name = font
            r.font.bold = bool(b)
            if b == "rojo":
                r.font.color.rgb = ROJO
            else:
                r.font.color.rgb = bullet_color if b is None else ((bold_color or color) if b else color)
            set_ea_font(r, font)
    return box


def _txt(s, x, y, w, h, text, size=Pt(11), color=DARK_GRAY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=FONT_BODY):
    return add_text(s, x, y, w, h, text, font_size=size, font_color=color, bold=bold,
                    alignment=align, anchor=anchor, font_name=font)


def _triangle(slide, x, y, w, h, color=NAVY):
    x, y, w, h = (int(v) for v in (x, y, w, h))
    ff = slide.shapes.build_freeform(x, y)
    ff.add_line_segments([(x + w, y + h // 2), (x, y + h)], close=True)
    shp = ff.convert_to_shape()
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    _clean_shape(shp)
    return shp


def _outline(slide, x, y, w, h, color=NAVY, width=Pt(2)):
    r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    r.fill.background()
    r.line.color.rgb = color
    r.line.width = width
    _clean_shape(r)
    return r


def harvey(slide, x, y, score, size=Inches(0.32)):
    """Harvey ball 0-4 con arcos nativos (relleno horario desde las 12)."""
    score = max(0, min(4, int(round(score))))
    r = size // 2
    base = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, size, size)
    base.fill.solid()
    base.fill.fore_color.rgb = WHITE if score < 4 else NAVY
    base.line.fill.background()
    _clean_shape(base)
    if 0 < score < 4:
        sweep = 90 * score
        # PowerPoint mide desde las 3 en punto; inicio en -180 - sweep = partir en las 12 (horario).
        add_block_arc(slide, x + r, y + r, r, -180 - sweep, sweep, NAVY, inner_ratio=50000)
    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, size, size)
    ring.fill.background()
    ring.line.color.rgb = NAVY
    ring.line.width = Pt(1.25)
    _clean_shape(ring)


def fmt_val(v, excel_fmt):
    """Formatea un numero en Python imitando un formato de Excel simple."""
    if v is None:
        return ""
    f = excel_fmt.split(";")[0]
    dec = len(f.split(".")[1].split('"')[0].rstrip("x%")) if "." in f else 0
    sign = "+" if f.startswith("+") and v >= 0 else ""
    txt = f"{v:,.{dec}f}" if "#,##" in f else f"{v:.{dec}f}"
    suf = "%" if "%" in f else ("x" if "x" in f.replace("0x", "x") and '"x"' in f else "")
    return sign + txt + suf


# ─────────────────────────────── graficos ───────────────────────────────
C_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _el(tag, **attrs):
    ns, name = tag.split(":")
    e = etree.SubElement(etree.Element("dummy"), qn(tag))
    for k, v in attrs.items():
        e.set(k, str(v))
    return e


def _line_sppr(color, width_pt, dashed=False):
    sppr = etree.fromstring(
        f'<c:spPr xmlns:c="{C_NS}" xmlns:a="{A_NS}"><a:ln w="{int(width_pt * 12700)}" cap="rnd">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        + ('<a:prstDash val="dash"/>' if dashed else "") + '<a:round/></a:ln></c:spPr>')
    return sppr


def _dlbls_xml(fmt, color, pos="t", size=9, bold=False, show=True):
    if not show:
        return etree.fromstring(f'<c:dLbls xmlns:c="{C_NS}"><c:delete val="1"/></c:dLbls>')
    return etree.fromstring(
        f'<c:dLbls xmlns:c="{C_NS}" xmlns:a="{A_NS}"><c:numFmt formatCode=\'{fmt}\' sourceLinked="0"/>'
        f'<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
        f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{size * 100}" b="{1 if bold else 0}">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:defRPr></a:pPr><a:endParaRPr lang="es-CL"/></a:p></c:txPr>'
        f'<c:dLblPos val="{pos}"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
        f'<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')


def _add_line_overlay(chart, spec):
    """Convierte la ultima serie del grafico de barras en una linea (eje secundario o mismo eje)."""
    plot_area = chart._chartSpace.chart.plotArea
    bar = plot_area.find(qn("c:barChart"))
    ser = bar.findall(qn("c:ser"))[-1]
    bar.remove(ser)
    for tag in ("c:invertIfNegative", "c:dLbls", "c:spPr", "c:dPt", "c:shape", "c:pictureOptions"):
        for e in ser.findall(qn(tag)):
            ser.remove(e)
    color = str(col(spec.get("color"), NAVY))
    tx = ser.find(qn("c:tx"))
    insert_at = list(ser).index(tx) + 1 if tx is not None else 2
    ser.insert(insert_at, _line_sppr(color, spec.get("grosor", 2.25), spec.get("punteada", False)))
    marker = etree.fromstring(
        f'<c:marker xmlns:c="{C_NS}" xmlns:a="{A_NS}"><c:symbol val="{"none" if spec.get("punteada") else "circle"}"/>'
        f'<c:size val="6"/><c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f'<a:ln><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></c:spPr></c:marker>')
    ser.insert(insert_at + 1, marker)
    ser.insert(insert_at + 2, _dlbls_xml(spec.get("formato", "0"), color, "t", 9, True,
                                         show=not spec.get("sin_etiquetas")))
    ser.append(etree.fromstring(f'<c:smooth xmlns:c="{C_NS}" val="0"/>'))
    line = etree.fromstring(f'<c:lineChart xmlns:c="{C_NS}"><c:grouping val="standard"/>'
                            f'<c:varyColors val="0"/></c:lineChart>')
    line.append(ser)
    line.append(etree.fromstring(f'<c:marker xmlns:c="{C_NS}" val="1"/>'))
    bar_ax = [e.get("val") for e in bar.findall(qn("c:axId"))]
    if spec.get("mismo_eje"):
        ids = bar_ax
    else:
        ids = ["50050", "50051"]
    for i in ids:
        line.append(etree.fromstring(f'<c:axId xmlns:c="{C_NS}" val="{i}"/>'))
    bar.addnext(line)
    if not spec.get("mismo_eje"):
        axes = [e for e in plot_area if e.tag in (qn("c:catAx"), qn("c:valAx"), qn("c:dateAx"))]
        scal = '<c:scaling><c:orientation val="minMax"/>'
        if "max" in spec:
            scal += f'<c:max val="{spec["max"]}"/>'
        if "min" in spec:
            scal += f'<c:min val="{spec["min"]}"/>'
        scal += "</c:scaling>"
        # Ojo: en PowerPoint un eje con <c:delete val="1"/> deja de escalar sus series (todas caen
        # en un mismo eje). Por eso el eje secundario queda "vivo" pero invisible.
        noline = f'<c:spPr><a:ln><a:noFill/></a:ln></c:spPr>'
        cat = etree.fromstring(
            f'<c:catAx xmlns:c="{C_NS}" xmlns:a="{A_NS}"><c:axId val="{ids[0]}"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
            f'<c:delete val="1"/><c:axPos val="b"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/>'
            f'<c:tickLblPos val="none"/>{noline}<c:crossAx val="{ids[1]}"/><c:crosses val="autoZero"/>'
            f'<c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>')
        val = etree.fromstring(
            f'<c:valAx xmlns:c="{C_NS}" xmlns:a="{A_NS}"><c:axId val="{ids[1]}"/>{scal}<c:delete val="0"/><c:axPos val="r"/>'
            f'<c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/>'
            f'<c:minorTickMark val="none"/><c:tickLblPos val="none"/>{noline}<c:crossAx val="{ids[0]}"/>'
            f'<c:crosses val="max"/><c:crossBetween val="between"/></c:valAx>')
        axes[-1].addnext(cat)
        cat.addnext(val)


def chart(slide, x, y, w, h, g):
    """Grafico nativo a partir de un dict (ver references/blueprint.md)."""
    x, y, w, h = (int(v) for v in (x, y, w, h))  # el XML del grafico exige enteros (EMU)
    tipo = g.get("tipo", "columnas")
    fmt = g.get("formato", "#,##0")
    series = [list(s) for s in g["series"]]
    lin = g.get("linea_secundaria")
    cagrs = g.get("cagr") or []
    insignias = g.get("insignias") or []
    if cagrs:
        # la flecha de CAGR necesita una escala conocida y espacio arriba de las barras
        vals_all = [v for _, vals in series for v in vals if v is not None]
        g = dict(g)
        g.setdefault("min", 0 if min(vals_all) >= 0 else min(vals_all) * 1.15)
        g.setdefault("max", max(vals_all) * 1.4)
    cd = CategoryChartData(number_format=fmt)
    cd.categories = g["categorias"]
    for name, vals in series:
        cd.add_series(name, vals)
    if lin:
        cd.add_series(lin["nombre"], lin["valores"])
    ch = slide.shapes.add_chart(CHART_TYPES[tipo], x, y, w, h, cd).chart
    ch.font.size = Pt(10)
    ch.font.name = FONT_BODY
    ch.font.color.rgb = DARK_GRAY
    ch.has_title = False
    finales = g.get("etiquetas_finales") and tipo == "lineas"
    legend = (len(series) > 1 or lin) and not finales and g.get("leyenda", True)
    ch.has_legend = bool(legend)
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM if insignias else XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(9.5)
    va, ca = ch.value_axis, ch.category_axis
    va.has_major_gridlines = bool(g.get("grilla", tipo in ("area_apilada",)))
    if va.has_major_gridlines:
        va.major_gridlines.format.line.color.rgb = RGBColor(0xEE, 0xEE, 0xEE)
    # Eje de valores: nunca "eliminado" (rompe los combinados); si no se muestra, va sin etiquetas.
    va.visible = True
    if not g.get("eje_valores", tipo == "area_apilada"):
        va.tick_label_position = XL_TICK_LABEL_POSITION.NONE
        va.major_tick_mark = XL_TICK_MARK.NONE
    va.tick_labels.font.size = Pt(9)
    va.format.line.fill.background()
    if any(v is not None and v < 0 for _, vals in series for v in vals):
        ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW  # etiquetas abajo si hay negativos
    ca.tick_labels.font.size = Pt(9.5)
    ca.format.line.color.rgb = LINE_GRAY
    ca.has_major_gridlines = False
    if "min" in g:
        va.minimum_scale = g["min"]
    if "max" in g:
        va.maximum_scale = g["max"]
    plot = ch.plots[0]
    if tipo in ("columnas", "barras", "columnas_apiladas", "barras_apiladas"):
        plot.gap_width = g.get("gap", 55)
        if "apiladas" in tipo:
            plot.overlap = 100
    show_lbl = g.get("etiquetas", tipo != "area_apilada")
    plot.has_data_labels = bool(show_lbl and not finales)
    if plot.has_data_labels:
        dl = plot.data_labels
        dl.number_format = g.get("formato_etiquetas", fmt)
        dl.number_format_is_linked = False
        dl.font.size = Pt(9)
        dl.font.color.rgb = DARK_GRAY
        if tipo in ("columnas", "barras") and lin and not lin.get("mismo_eje"):
            dl.position = XL_LABEL_POSITION.INSIDE_END    # no choca con las etiquetas de la linea
            dl.font.color.rgb = WHITE
            dl.font.bold = True
        elif tipo in ("columnas", "barras"):
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
        elif tipo == "lineas":
            dl.position = XL_LABEL_POSITION.ABOVE
        else:
            dl.position = XL_LABEL_POSITION.CENTER
            dl.font.color.rgb = col(g.get("color_etiquetas"), WHITE) if g.get("color_etiquetas") else WHITE
            dl.font.bold = True

    # colores por serie: destacar empresa / comparable directo, pares en gris
    resaltar, directo = g.get("resaltar"), g.get("directo")
    colores = g.get("colores")
    pi = 0
    for i, ser in enumerate(list(plot.series)[:len(series)]):
        name = series[i][0]
        if colores:
            c = col(colores[i % len(colores)])
        elif resaltar:
            if name == resaltar:
                c = AZUL
            elif name == directo:
                c = CIAN
            else:
                c = PARES[pi % len(PARES)]
                pi += 1
        else:
            c = DEFAULT[i % len(DEFAULT)]
        hot = resaltar and name == resaltar
        if tipo == "lineas":
            ser.format.line.color.rgb = c
            ser.format.line.width = Pt(3.5 if hot else (2.25 if not resaltar or name == directo else 1.5))
            ser.smooth = False
            ser.marker.style = XL_MARKER_STYLE.CIRCLE
            ser.marker.size = 7 if hot else 5
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = c
            ser.marker.format.line.color.rgb = c
        else:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = c
            if tipo != "area_apilada":
                ser.invert_if_negative = False
        vals = series[i][1]
        # colores por punto
        if tipo != "lineas" and len(series) == 1:
            for j, v in enumerate(vals):
                pc = None
                if g.get("colores_puntos"):
                    pc = col(g["colores_puntos"][j])
                elif g.get("resaltar_categoria"):
                    pc = AZUL if g["categorias"][j] == g["resaltar_categoria"] else GRIS
                if g.get("negativos_rojo") and v is not None and v < 0:
                    pc = ROJO
                if g.get("proyectado_desde") is not None and j >= g["proyectado_desde"]:
                    pc = AZUL_MEDIO
                if pc is not None:
                    pt = ser.points[j]
                    pt.format.fill.solid()
                    pt.format.fill.fore_color.rgb = pc
            # PowerPoint invierte (blanco con borde) los negativos de cada punto salvo que el
            # punto lo desactive explicitamente
            for dpt in ser._element.findall(qn("c:dPt")):
                if dpt.find(qn("c:invertIfNegative")) is None:
                    dpt.find(qn("c:idx")).addnext(
                        etree.fromstring(f'<c:invertIfNegative xmlns:c="{C_NS}" val="0"/>'))
        # etiqueta final con el nombre de la serie (rotulado directo); con "destacadas" solo la
        # empresa y el comparable directo
        if finales and (g.get("etiquetas_finales") != "destacadas" or hot or name == directo):
            last = max((j for j, v in enumerate(vals) if v is not None), default=None)
            if last is not None:
                lbl = ser.points[last].data_label
                tf = lbl.text_frame
                tf.text = f"{name} {fmt_val(vals[last], fmt)}"
                r = tf.paragraphs[0].runs[0]
                r.font.size = Pt(9.5 if hot else 8.5)
                r.font.bold = bool(hot or name == directo)
                r.font.color.rgb = c if (hot or name == directo) else GRIS_OSCURO
                lbl.position = XL_LABEL_POSITION.RIGHT
    # area del grafico: fija cuando hay etiquetas finales, flechas de CAGR o insignias, para
    # poder ubicar sobre el grafico las flechas y dejar espacio a las etiquetas
    L = None
    if finales:
        L = (0.03, 0.14, 0.74, 0.74) if insignias else (0.03, 0.05, 0.74, 0.8)
    elif cagrs or insignias:
        L = (0.04, 0.16, 0.92, 0.72)
    if L:
        _plot_layout(ch, L)
    if finales:
        _espacio_etiquetas(ch, series, g, plot_h=L[3])
    if lin:
        _add_line_overlay(ch, lin)
    for spec in cagrs:
        _flecha_cagr(slide, (x, y, w, h), L, g, series, spec, tipo)
    if insignias:
        _insignias(slide, x + Inches(0.05), y + Inches(0.02), w - Inches(0.1), insignias)
    return ch


def _plot_layout(ch, L):
    lx, ly, lw, lh = L
    pa = ch._chartSpace.chart.plotArea
    old = pa.find(qn("c:layout"))
    if old is not None:
        pa.remove(old)
    pa.insert(0, etree.fromstring(
        f'<c:layout xmlns:c="{C_NS}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/>'
        f'<c:yMode val="edge"/><c:x val="{lx}"/><c:y val="{ly}"/><c:w val="{lw}"/><c:h val="{lh}"/>'
        f'</c:manualLayout></c:layout>'))


def _pastilla(slide, x, y, text, fill=WHITE, line=NAVY, color=NAVY, size=Pt(10), bold=True):
    """Rotulo con bordes redondeados; ancho segun el texto."""
    w = Inches(0.25) + int(Inches(0.078) * len(text) * size.pt / 10)
    h = Inches(0.3)
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, int(x), int(y), int(w), int(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    tf = shp.text_frame
    body = tf._txBody.find(qn("a:bodyPr"))
    for attr in ("lIns", "tIns", "rIns", "bIns"):
        body.set(attr, "0")
    body.set("anchor", "ctr")
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = size
    r.font.bold = bold
    r.font.name = FONT_BODY
    r.font.color.rgb = color
    _clean_shape(shp)
    return w, h


def _insignias(slide, x, y, w, items):
    cx, cy = x, y
    for t in items:
        tw = Inches(0.25) + int(Inches(0.078) * len(t))
        if cx + tw > x + w and cx > x:
            cx, cy = x, cy + Inches(0.36)
        _pastilla(slide, cx, cy, t, fill=AZUL_PALIDO, line=None)
        cx += tw + Inches(0.12)


def _flecha_cagr(slide, box, L, g, series, spec, tipo):
    """Flecha de crecimiento entre dos puntos de una serie, con rotulo 'CAGR +x% anual'."""
    x, y, w, h = box
    lx, ly, lw, lh = L
    vals = series[spec.get("serie", 0)][1]
    i = spec.get("desde", 0)
    j = spec.get("hasta", len(vals) - 1)
    v0, v1 = vals[i], vals[j]
    n = spec.get("periodos", j - i)
    texto = spec.get("texto") or f"{spec.get('etiqueta', 'CAGR')} {((v1 / v0) ** (1 / n) - 1) * 100:+.0f}% anual"
    vmin, vmax = g["min"], g["max"]
    ncat = len(g["categorias"])
    px, pw, py, ph = x + w * lx, w * lw, y + h * ly, h * lh

    def cx(k):
        return px + pw * (k + 0.5) / ncat

    def vy(v):
        return py + ph * (1 - (v - vmin) / (vmax - vmin))
    off = Inches(0.4 if tipo.startswith("columnas") else 0.28)
    x0, y0, x1, y1 = int(cx(i)), int(vy(v0) - off), int(cx(j)), int(vy(v1) - off)
    ff = slide.shapes.build_freeform(x0, y0)
    ff.add_line_segments([(x1, y1)], close=False)
    shp = ff.convert_to_shape()
    shp.fill.background()
    shp.line.color.rgb = NAVY
    shp.line.width = Pt(1.75)
    shp.line._get_or_add_ln().append(
        etree.fromstring(f'<a:tailEnd xmlns:a="{A_NS}" type="triangle" w="med" len="med"/>'))
    _clean_shape(shp)
    tw = Inches(0.25) + int(Inches(0.078) * len(texto) * 1.05)
    _pastilla(slide, (x0 + x1) / 2 - tw / 2, (y0 + y1) / 2 - Inches(0.42), texto, size=Pt(10.5))


def _espacio_etiquetas(ch, series, g, plot_w=0.74, plot_h=0.8):
    """Separa las etiquetas finales que chocan (el area del grafico la fija _plot_layout)."""
    vals_all = [v for _, vals in series for v in vals if v is not None]
    lo = g.get("min", min(vals_all))
    hi = g.get("max", max(vals_all))
    rng = (hi - lo) or 1
    finals = []
    solo = g.get("etiquetas_finales") == "destacadas"
    for i, (name, vals) in enumerate(series):
        if solo and name not in (g.get("resaltar"), g.get("directo")):
            continue
        last = max((j for j, v in enumerate(vals) if v is not None), default=None)
        if last is not None:
            finals.append((vals[last], i, last))
    finals.sort(key=lambda t: -t[0])
    gap = rng * 0.075
    prev = None
    plot = ch.plots[0]
    for v, i, j in finals:
        target = v if prev is None or prev - v >= gap else prev - gap
        shift = (v - target) / rng * plot_h        # fraccion del alto del grafico (positivo = abajo)
        prev = target
        if shift > 1e-4:
            dlbl = plot.series[i].points[j].data_label._get_or_add_dLbl()
            lay = etree.fromstring(f'<c:layout xmlns:c="{C_NS}"><c:manualLayout><c:x val="0"/>'
                                   f'<c:y val="{shift:.4f}"/></c:manualLayout></c:layout>')
            existing = dlbl.find(qn("c:layout"))
            if existing is not None:
                dlbl.remove(existing)
            dlbl.insert(1, lay)


def scatter(slide, x, y, w, h, d):
    """Dispersion con un punto por empresa, rotulado, y recta de referencia opcional."""
    x, y, w, h = (int(v) for v in (x, y, w, h))
    cd = XyChartData()
    for p in d["puntos"]:
        s = cd.add_series(p["nombre"])
        s.add_data_point(p["x"], p["y"])
    xs = [p["x"] for p in d["puntos"]]
    if d.get("recta"):
        lo, hi = min(xs), max(xs)
        s = cd.add_series(d["recta"].get("nombre", "Recta"))
        for xv in (lo, hi):
            s.add_data_point(xv, d["recta"]["m"] * xv + d["recta"]["b"])
    ch = slide.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, x, y, w, h, cd).chart
    ch.has_legend = False
    ch.font.size = Pt(9.5)
    ch.font.name = FONT_BODY
    ch.font.color.rgb = DARK_GRAY
    va, ca = ch.value_axis, ch.category_axis
    for ax, t, f in ((va, d.get("y_titulo"), d.get("y_formato")), (ca, d.get("x_titulo"), d.get("x_formato"))):
        ax.has_major_gridlines = True
        ax.major_gridlines.format.line.color.rgb = RGBColor(0xEE, 0xEE, 0xEE)
        ax.format.line.color.rgb = LINE_GRAY
        ax.tick_labels.font.size = Pt(9)
        if f:
            ax.tick_labels.number_format = f
            ax.tick_labels.number_format_is_linked = False
        if t:
            ax.has_title = True
            ax.axis_title.text_frame.text = t
            r = ax.axis_title.text_frame.paragraphs[0].runs[0]
            r.font.size = Pt(9.5)
            r.font.bold = False
            r.font.color.rgb = GRIS_OSCURO
    for k in ("x_min", "x_max", "y_min", "y_max"):
        if k in d:
            (ca if k[0] == "x" else va).__setattr__("minimum_scale" if k.endswith("min") else "maximum_scale", d[k])
    plot = ch.plots[0]
    pi = 0
    for i, ser in enumerate(plot.series):
        if i >= len(d["puntos"]):  # recta
            ser.format.line.color.rgb = GRIS
            ser.format.line.width = Pt(1.25)
            ser.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            ser.marker.style = XL_MARKER_STYLE.NONE
            continue
        p = d["puntos"][i]
        hot = p["nombre"] == d.get("resaltar")
        c = AZUL if hot else (CIAN if p["nombre"] == d.get("directo") else PARES[pi % len(PARES)])
        if not hot and p["nombre"] != d.get("directo"):
            pi += 1
        ser.format.line.fill.background()
        ser.marker.style = XL_MARKER_STYLE.CIRCLE
        ser.marker.size = 14 if hot else 10
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = c
        ser.marker.format.line.color.rgb = WHITE
        lbl = ser.points[0].data_label
        tf = lbl.text_frame
        tf.text = (f"{p['nombre']}  {fmt_val(p['x'], d.get('x_formato', '0'))} · {fmt_val(p['y'], d.get('y_formato', '0'))}"
                   if hot else p["nombre"])
        r = tf.paragraphs[0].runs[0]
        r.font.size = Pt(10 if hot else 9)
        r.font.bold = hot
        r.font.color.rgb = AZUL if hot else GRIS_OSCURO
        lbl.position = XL_LABEL_POSITION.RIGHT
    return ch


# ─────────────────────────────── motor ───────────────────────────────
class TesisEngine(MckEngine):
    """MckEngine + layouts de tesis de inversion (en español)."""

    def __init__(self, total_slides=25, empresa=""):
        super().__init__(total_slides=total_slides)
        self.empresa = empresa

    # pie comun
    def _footer(self, s, source=None, dark=False):
        if source:
            _txt(s, LM, SOURCE_Y, Inches(9.6), Inches(0.3), source, size=FOOTNOTE_SIZE,
                 color=GRIS if dark else MED_GRAY)
        _txt(s, Inches(10.4), Inches(7.1), Inches(2.13), Inches(0.3), f"{CONF}  ·  {self._page}/{self.total}",
             size=FOOTNOTE_SIZE, color=GRIS if dark else MED_GRAY, align=PP_ALIGN.RIGHT)

    def _tag(self, s, text):
        _txt(s, Inches(8.3), Inches(0.05), Inches(4.23), Inches(0.3), text, size=FOOTNOTE_SIZE,
             color=AZUL, bold=True, align=PP_ALIGN.RIGHT)

    def _content(self, titulo, tag=None):
        s = self._ns()
        add_action_title(s, titulo)
        add_rect(s, 0, Inches(0.3), Inches(0.12), Inches(0.75), AZUL)   # acento lateral del titulo
        if tag:
            self._tag(s, tag)
        return s

    def _subtitulo(self, s, x, y, w, text):
        _txt(s, x, y, w, Inches(0.35), text, size=SMALL_SIZE, color=BLACK, bold=True)
        add_hline(s, x, y + Inches(0.38), w, NAVY, Pt(0.75))
        return y + Inches(0.48)

    def _sowhat(self, s, x, conclusiones, titulo_col="Implicancias para la tesis",
                top=None, bottom=Inches(6.85)):
        top = top or CONTENT_TOP + Inches(0.15)
        _triangle(s, x, top + Inches(0.3), Inches(0.26), bottom - top - Inches(0.6), NAVY)
        cx = x + Inches(0.48)
        cw = LM + CW - cx
        add_rect(s, cx, top, cw, bottom - top, AZUL_PALIDO)
        _txt(s, cx + Inches(0.15), top + Inches(0.1), cw - Inches(0.3), Inches(0.35), titulo_col,
             size=SMALL_SIZE, color=AZUL, bold=True)
        rich(s, cx + Inches(0.12), top + Inches(0.5), cw - Inches(0.24), bottom - top - Inches(0.6),
             conclusiones, size=Pt(11.5), bullet="▪", space=Pt(9), bold_color=NAVY)

    def _barra(self, s, texto, y=Inches(6.3), h=Inches(0.58)):
        """Barra de conclusion al pie del contenido."""
        add_rect(s, LM, y, CW, h, AZUL_PALIDO)
        add_rect(s, LM, y, Inches(0.08), h, AZUL)
        rich(s, LM + Inches(0.2), y, CW - Inches(0.3), h, texto, size=Pt(12), anchor=MSO_ANCHOR.MIDDLE,
             bold_color=NAVY)

    def _callout(self, s, x, y, valor, texto, w=Inches(2.3), color=AZUL):
        add_rect(s, x, y, w, Inches(0.95), WHITE)
        add_rect(s, x, y, Inches(0.06), Inches(0.95), color)
        _txt(s, x + Inches(0.15), y + Inches(0.02), w - Inches(0.2), Inches(0.5), valor, size=Pt(24),
             color=color, bold=True, font=FONT_HEADER)
        _txt(s, x + Inches(0.15), y + Inches(0.5), w - Inches(0.2), Inches(0.45), texto, size=Pt(9.5),
             color=DARK_GRAY)

    # ════════════════════════════ estructura ════════════════════════════
    def portada(self, titulo, subtitulo="", chips=(), fecha="", lineas=()):
        """chips: [(valor, etiqueta)] destacados abajo (precio, capitalizacion, TIR...)."""
        s = self._ns()
        add_rect(s, 0, 0, SW, SH, NAVY)
        add_rect(s, 0, 0, Inches(0.18), SH, AZUL)
        _txt(s, Inches(1), Inches(0.8), Inches(8), Inches(0.35), "TESIS DE INVERSIÓN · COMITÉ",
             size=SMALL_SIZE, color=CIAN, bold=True)
        _txt(s, Inches(1), Inches(1.4), Inches(11), Inches(1.0), titulo, size=Pt(44), color=WHITE,
             bold=True, font=FONT_HEADER)
        if subtitulo:
            rich(s, Inches(1), Inches(2.65), Inches(10.6), Inches(1.4), subtitulo, size=Pt(21),
                 color=RGBColor(0xDD, 0xE3, 0xEE), font=FONT_HEADER)
        add_hline(s, Inches(1), Inches(4.3), Inches(1.6), CIAN, Pt(3))
        n = len(chips)
        if n:
            gap = Inches(0.25)
            cw = min(Inches(3.3), (Inches(11.3) - gap * (n - 1)) / n)
            for i, (v, lab) in enumerate(chips):
                cx = Inches(1) + (cw + gap) * i
                add_rect(s, cx, Inches(4.75), cw, Inches(1.15), RGBColor(0x0E, 0x2C, 0x45))
                _txt(s, cx + Inches(0.2), Inches(4.82), cw - Inches(0.3), Inches(0.6), v, size=Pt(24),
                     color=WHITE, bold=True, font=FONT_HEADER)
                _txt(s, cx + Inches(0.2), Inches(5.4), cw - Inches(0.3), Inches(0.45), lab, size=Pt(10.5),
                     color=RGBColor(0xB8, 0xC4, 0xD6))
        y = Inches(6.1)
        for ln in lineas:
            rich(s, Inches(1), y, Inches(11), Inches(0.35), ln, size=Pt(11), color=GRIS_CLARO,
                 bold_color=WHITE)
            y += Inches(0.35)
        _txt(s, Inches(1), Inches(6.85), Inches(8), Inches(0.35), f"{fecha}{'  ·  ' if fecha else ''}{CONF}",
             size=SMALL_SIZE, color=GRIS)
        return s

    def separador(self, numero, titulo, subtitulo=""):
        s = self._ns()
        add_rect(s, 0, 0, SW, SH, NAVY)
        add_rect(s, 0, 0, Inches(0.18), SH, AZUL)
        _txt(s, Inches(1.2), Inches(1.7), Inches(4), Inches(1.4), numero, size=Pt(80), color=AZUL,
             bold=True, font=FONT_HEADER)
        _txt(s, Inches(1.2), Inches(3.2), Inches(10.5), Inches(1.0), titulo, size=Pt(34), color=WHITE,
             bold=True, font=FONT_HEADER)
        add_hline(s, Inches(1.2), Inches(4.3), Inches(1.6), CIAN, Pt(3))
        if subtitulo:
            rich(s, Inches(1.2), Inches(4.55), Inches(10.5), Inches(1.4), subtitulo, size=Pt(16),
                 color=RGBColor(0xDD, 0xE3, 0xEE))
        self._footer(s, None, dark=True)
        return s

    def indice(self, titulo, secciones, fuente=None):
        s = self._content(titulo)
        y = CONTENT_TOP + Inches(0.3)
        step = min(Inches(1.15), Inches(5.4) / max(len(secciones), 1))
        for num, t, d in secciones:
            add_rect(s, LM, y, Inches(0.9), step - Inches(0.3), NAVY)
            _txt(s, LM, y, Inches(0.9), step - Inches(0.3), str(num), size=Pt(24), color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, font=FONT_HEADER)
            _txt(s, LM + Inches(1.15), y, Inches(4.2), step - Inches(0.3), t, size=Pt(18), color=NAVY,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE, font=FONT_HEADER)
            rich(s, Inches(6.0), y, Inches(6.5), step - Inches(0.3), d, size=Pt(13), anchor=MSO_ANCHOR.MIDDLE)
            y += step
        self._footer(s, fuente)
        return s

    # ════════════════════════════ tesis en una pagina ════════════════════════════
    def una_pagina(self, titulo, tesis, por_que, lectura, riesgos, vigilar, valorizacion, fuente=None):
        """valorizacion: {escenarios:[{nombre, tir, valor, upside, prob}], hurdle, precio,
        ponderado:{tir, valor, upside}, exigida, multiplo}"""
        s = self._content(titulo)
        y0 = CONTENT_TOP + Inches(0.08)
        add_rect(s, LM, y0, CW, Inches(0.72), NAVY)
        rich(s, LM + Inches(0.25), y0, CW - Inches(0.5), Inches(0.72), tesis, size=Pt(13.5), color=WHITE,
             anchor=MSO_ANCHOR.MIDDLE, bold_color=CIAN)
        top = y0 + Inches(0.9)
        gap = Inches(0.22)
        cw = (CW - gap * 2) / 3
        hcol = Inches(3.05)
        for i, (t, pts) in enumerate((("Por qué nos gusta", por_que),
                                      ("Qué vemos distinto al mercado", lectura))):
            x = LM + (cw + gap) * i
            add_rect(s, x, top, cw, Inches(0.05), AZUL)
            _txt(s, x, top + Inches(0.1), cw, Inches(0.35), t, size=Pt(13), color=NAVY, bold=True)
            rich(s, x, top + Inches(0.5), cw, hcol - Inches(0.5), pts, size=Pt(11), bullet="▪", space=Pt(6),
                 bold_color=NAVY)
        # valorizacion
        x = LM + (cw + gap) * 2
        v = valorizacion
        add_rect(s, x, top, cw, Inches(0.05), AZUL)
        _txt(s, x, top + Inches(0.1), cw, Inches(0.35), "Valorización (modelo propio)", size=Pt(13),
             color=NAVY, bold=True)
        _txt(s, x, top + Inches(0.45), cw, Inches(0.3),
             f"TIR comprando hoy a {v['precio']:,.2f} vs. TIR exigida (WACC) y hurdle", size=Pt(9.5),
             color=GRIS_OSCURO)
        ry = top + Inches(0.8)
        lab_w = Inches(1.05)
        bar_w = cw - lab_w - Inches(0.75)
        ex = v.get("exigida", v["hurdle"])
        tirs = [e["tir"] for e in v["escenarios"]] + [v["hurdle"], ex]
        lo, hi = min(0.0, min(tirs)), max(tirs) * 1.1

        def X(t):
            return x + lab_w + int(bar_w * (t - lo) / (hi - lo))
        for e in v["escenarios"]:
            c = AZUL if e["tir"] >= ex else (NAVY if e["tir"] >= v["hurdle"] else ROJO)
            _txt(s, x, ry, lab_w, Inches(0.42), e["nombre"] + (f" {e['prob']:.0%}" if e.get("prob") else ""),
                 size=Pt(10.5), color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
            a, b = sorted((X(0), X(e["tir"])))
            add_rect(s, a, ry + Inches(0.1), max(b - a, Emu(9525)), Inches(0.22), c)
            _txt(s, x + lab_w + bar_w + Inches(0.02), ry, Inches(0.75), Inches(0.42), f"{e['tir']:.1%}",
                 size=Pt(11), color=c, bold=True, anchor=MSO_ANCHOR.MIDDLE)
            ry += Inches(0.45)
        hx = X(v["hurdle"])
        add_rect(s, hx - Emu(9525), top + Inches(0.8), Emu(19050), ry - top - Inches(0.8), GRIS_OSCURO)
        _txt(s, hx - Inches(1.2), ry - Inches(0.02), Inches(1.2), Inches(0.25), f"hurdle {v['hurdle']:.0%}",
             size=Pt(8.5), color=GRIS_OSCURO, align=PP_ALIGN.RIGHT)
        exx = X(ex)
        add_rect(s, exx - Emu(9525), top + Inches(0.8), Emu(19050), ry - top - Inches(0.8), NAVY)
        _txt(s, exx, ry - Inches(0.02), Inches(1.4), Inches(0.25), f"exigida {ex:.0%}",
             size=Pt(8.5), color=NAVY, bold=True)
        ry += Inches(0.3)
        p = v.get("ponderado") or {}
        lines = []
        if p:
            lines.append(f"**Ponderado:** TIR comprando hoy {p['tir']:.1%}")
        base = next((e for e in v["escenarios"] if e["nombre"].lower().startswith("base")), None)
        if base:
            lines.append(f"**Base a TIR exigida {ex:.0%}:** vale {base['valor']:,.2f} ({base['upside']:+.0%}) "
                         f"con salida a {v['multiplo']:g}x FCF")
        rich(s, x, ry, cw, top + hcol - ry, lines, size=Pt(10.5), space=Pt(4), bold_color=NAVY)
        # riesgos / vigilar
        by = top + hcol + Inches(0.12)
        bh = Inches(6.88) - by
        bw = (CW - gap) / 2
        for i, (t, pts, c) in enumerate((("Riesgos clave", riesgos, ROJO), ("Qué vigilamos", vigilar, AZUL))):
            bx = LM + (bw + gap) * i
            add_rect(s, bx, by, bw, bh, BG_GRAY)
            add_rect(s, bx, by, Inches(0.07), bh, c)
            _txt(s, bx + Inches(0.2), by + Inches(0.06), bw - Inches(0.3), Inches(0.32), t, size=Pt(12),
                 color=NAVY, bold=True)
            rich(s, bx + Inches(0.17), by + Inches(0.4), bw - Inches(0.3), bh - Inches(0.45), pts, size=Pt(10.5),
                 bullet="▪", space=Pt(3), bold_color=NAVY, bullet_color=c)
        self._footer(s, fuente)
        return s

    # ════════════════════════════ navegador de pilares ════════════════════════════
    def navegador(self, titulo, pilares, activo=None, fuente=None):
        s = self._content(titulo)
        n = len(pilares)
        gap = Inches(0.18)
        pw = (CW - gap * (n - 1)) / n
        top = CONTENT_TOP + Inches(0.45)
        h = Inches(4.5)
        for i, (letra, nombre, idea) in enumerate(pilares):
            x = LM + (pw + gap) * i
            hot = activo is not None and letra == activo
            dim = activo is not None and not hot
            add_rect(s, x, top, pw, h, NAVY if hot else (BG_GRAY if not dim else RGBColor(0xF7, 0xF7, 0xF7)))
            add_rect(s, x, top, pw, Inches(0.07), AZUL if not dim else GRIS_CLARO)
            add_oval(s, x + pw / 2 - Inches(0.32), top + Inches(0.35), letra, size=Inches(0.64),
                     bg=AZUL if not dim else GRIS, fg=WHITE)
            _txt(s, x + Inches(0.15), top + Inches(1.15), pw - Inches(0.3), Inches(1.0), nombre, size=Pt(15),
                 color=WHITE if hot else (NAVY if not dim else GRIS), bold=True, align=PP_ALIGN.CENTER,
                 font=FONT_HEADER)
            add_hline(s, x + Inches(0.4), top + Inches(2.2), pw - Inches(0.8), WHITE if hot else LINE_GRAY, Pt(1))
            rich(s, x + Inches(0.15), top + Inches(2.35), pw - Inches(0.3), h - Inches(2.45), idea, size=Pt(13),
                 color=WHITE if hot else (DARK_GRAY if not dim else GRIS), align=PP_ALIGN.CENTER,
                 bold_color=CIAN if hot else AZUL)
        self._footer(s, fuente)
        return s

    # ════════════════════════════ graficos ════════════════════════════
    def grafico_sowhat(self, titulo, grafico, conclusiones, fuente=None, tag=None, titulo_grafico="",
                       nota_grafico="", callout=None, intro=None):
        """callout: {valor, texto, color?} destacado sobre el grafico (arriba a la izquierda).
        intro: parrafo breve a todo el ancho bajo el titulo (p. ej. la historia de la compania)."""
        s = self._content(titulo, tag)
        gx, gy, gw = LM, CONTENT_TOP + Inches(0.15), Inches(7.7)
        top_sw = None
        if intro:
            ih = Inches(0.95)
            add_rect(s, LM, CONTENT_TOP + Inches(0.05), CW, ih, BG_GRAY)
            add_rect(s, LM, CONTENT_TOP + Inches(0.05), Inches(0.07), ih, AZUL)
            rich(s, LM + Inches(0.2), CONTENT_TOP + Inches(0.05), CW - Inches(0.3), ih, intro, size=Pt(11),
                 anchor=MSO_ANCHOR.MIDDLE, bold_color=NAVY)
            gy = CONTENT_TOP + Inches(0.05) + ih + Inches(0.15)
            top_sw = gy
        if titulo_grafico:
            gy = self._subtitulo(s, gx, gy, gw, titulo_grafico)
        gh = Inches(6.85) - gy - (Inches(0.35) if nota_grafico else 0)
        chart(s, gx, gy, gw, gh, grafico)
        if callout:
            self._callout(s, gx + Inches(0.1), gy + Inches(0.05), callout["valor"], callout["texto"],
                          color=col(callout.get("color"), AZUL))
        if nota_grafico:
            _txt(s, gx, gy + gh, gw, Inches(0.35), nota_grafico, size=Pt(9), color=MED_GRAY)
        self._sowhat(s, LM + gw + Inches(0.2), conclusiones, top=top_sw)
        self._footer(s, fuente)
        return s

    def grafico_doble(self, titulo, izq, der, conclusion=None, fuente=None, tag=None, proporcion=0.5):
        """izq/der: {titulo, grafico | dispersion, callout?}"""
        s = self._content(titulo, tag)
        gap = Inches(0.4)
        w1 = int((CW - gap) * proporcion)
        w2 = CW - gap - w1
        bottom = Inches(6.15) if conclusion else Inches(6.88)
        for x, w, spec in ((LM, w1, izq), (LM + w1 + gap, w2, der)):
            y = self._subtitulo(s, x, CONTENT_TOP + Inches(0.15), w, spec.get("titulo", ""))
            if "dispersion" in spec:
                scatter(s, x, y, w, bottom - y, spec["dispersion"])
            else:
                chart(s, x, y, w, bottom - y, spec["grafico"])
            if spec.get("callout"):
                c = spec["callout"]
                self._callout(s, x + Inches(0.1), y + Inches(0.05), c["valor"], c["texto"],
                              color=col(c.get("color"), AZUL))
        if conclusion:
            self._barra(s, conclusion)
        self._footer(s, fuente)
        return s

    def panel_cuatro(self, titulo, graficos, conclusion=None, fuente=None, tag=None):
        """graficos: 4 dicts {titulo, grafico}"""
        s = self._content(titulo, tag)
        gap_x, gap_y = Inches(0.4), Inches(0.12)
        bottom = Inches(6.2) if conclusion else Inches(6.88)
        top = CONTENT_TOP + Inches(0.1)
        w = (CW - gap_x) / 2
        h = (bottom - top - gap_y) / 2
        for i, spec in enumerate(graficos[:4]):
            x = LM + (w + gap_x) * (i % 2)
            y = top + (h + gap_y) * (i // 2)
            _txt(s, x, y, w, Inches(0.3), spec.get("titulo", spec["grafico"].get("titulo", "")), size=Pt(11),
                 color=NAVY, bold=True)
            g = dict(spec["grafico"])
            if g.get("etiquetas_finales") is True:
                g["etiquetas_finales"] = "destacadas"   # en graficos chicos, solo empresa y comparable
            chart(s, x, y + Inches(0.3), w, h - Inches(0.3), g)
        if conclusion:
            self._barra(s, conclusion, y=Inches(6.3))
        self._footer(s, fuente)
        return s

    def dispersion_sowhat(self, titulo, datos, conclusiones, fuente=None, tag=None, titulo_grafico=""):
        s = self._content(titulo, tag)
        gx, gy, gw = LM, CONTENT_TOP + Inches(0.15), Inches(7.7)
        if titulo_grafico:
            gy = self._subtitulo(s, gx, gy, gw, titulo_grafico)
        scatter(s, gx, gy, gw, Inches(6.85) - gy, datos)
        self._sowhat(s, LM + gw + Inches(0.2), conclusiones)
        self._footer(s, fuente)
        return s

    # ════════════════════════════ tablas ════════════════════════════
    def _table(self, s, x, y, w, encabezados, filas, anchos=None, max_h=Inches(5.4),
               size=Pt(11), resaltar=None, alinear=None):
        n = len(encabezados)
        anchos = anchos or [1] * n
        tot = sum(anchos)
        cws = [int(w * a / tot) for a in anchos]
        alinear = alinear or (["l"] + ["r"] * (n - 1))
        amap = {"r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER, "l": PP_ALIGN.LEFT}
        hh = Inches(0.42)
        add_rect(s, x, y, w, hh, NAVY)
        cx = x
        for t, cw, al in zip(encabezados, cws, alinear):
            _txt(s, cx + Inches(0.05), y, cw - Inches(0.1), hh, t, size=Pt(10.5), color=WHITE, bold=True,
                 anchor=MSO_ANCHOR.MIDDLE, align=amap[al])
            cx += cw
        rh = min(Inches(0.62), (max_h - hh) / max(len(filas), 1))
        ry = y + hh
        hl = resaltar if isinstance(resaltar, (list, tuple)) else ([resaltar] if resaltar is not None else [])
        for ri, fila in enumerate(filas):
            if ri in hl:
                add_rect(s, x, ry, w, rh, AZUL_PALIDO)
                add_rect(s, x, ry, Inches(0.06), rh, AZUL)
            cx = x
            for val, cw, al in zip(fila, cws, alinear):
                rich(s, cx + Inches(0.04), ry, cw - Inches(0.08), rh, str(val), size=size,
                     anchor=MSO_ANCHOR.MIDDLE, bold_color=NAVY, align=amap[al])
                cx += cw
            ry += rh
            add_hline(s, x, ry, w, LINE_GRAY, Pt(0.5))
        return ry

    def tabla(self, titulo, encabezados, filas, anchos=None, fuente=None, tag=None,
              resaltar=None, alinear=None, size=Pt(11), nota=None):
        s = self._content(titulo, tag)
        end = self._table(s, LM, CONTENT_TOP + Inches(0.2), CW, encabezados, filas, anchos,
                          max_h=Inches(5.3) - (Inches(0.6) if nota else 0), size=size,
                          resaltar=resaltar, alinear=alinear)
        if nota:
            self._barra(s, nota, y=max(end + Inches(0.2), Inches(6.2)))
        self._footer(s, fuente)
        return s

    def tabla_sowhat(self, titulo, encabezados, filas, conclusiones, anchos=None, fuente=None,
                     tag=None, resaltar=None, alinear=None, size=Pt(10.5), titulo_tabla=""):
        s = self._content(titulo, tag)
        w = Inches(7.7)
        y = CONTENT_TOP + Inches(0.15)
        if titulo_tabla:
            y = self._subtitulo(s, LM, y, w, titulo_tabla)
        self._table(s, LM, y, w, encabezados, filas, anchos, max_h=Inches(6.8) - y, size=size,
                    resaltar=resaltar, alinear=alinear)
        self._sowhat(s, LM + w + Inches(0.2), conclusiones)
        self._footer(s, fuente)
        return s

    def tabla_calor(self, titulo, datos, conclusion=None, fuente=None, tag=None, resaltar=None):
        """datos: {filas:[nombres], columnas:[{nombre, valores, mejor_alto, formato}]}.
        Colorea cada columna por ranking: mejor = azul fuerte, peor = rojo palido."""
        s = self._content(titulo, tag)
        filas, cols = datos["filas"], datos["columnas"]
        y = CONTENT_TOP + Inches(0.15)
        lw = Inches(1.55)
        cw = (CW - lw) / len(cols)
        hh = Inches(0.62)
        add_rect(s, LM, y, CW, hh, NAVY)
        for j, c in enumerate(cols):
            _txt(s, LM + lw + cw * j, y, cw, hh, c["nombre"], size=Pt(9.5), color=WHITE, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        y += hh
        bottom = Inches(5.95) if conclusion else Inches(6.6)
        rh = min(Inches(0.62), (bottom - y) / len(filas))
        ranks = []
        for c in cols:
            vals = [v for v in c["valores"] if v is not None]
            orden = sorted(vals, reverse=c.get("mejor_alto", True))
            ranks.append(orden)
        for i, f in enumerate(filas):
            hot = f == resaltar
            if hot:
                add_rect(s, LM, y, CW, rh, AZUL_PALIDO)
            _txt(s, LM + Inches(0.12), y, lw - Inches(0.12), rh, f, size=Pt(11.5 if hot else 10.5),
                 color=AZUL if hot else NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
            for j, c in enumerate(cols):
                v = c["valores"][i]
                cx = LM + lw + cw * j
                if v is None:
                    _txt(s, cx, y, cw, rh, "n.d.", size=Pt(10), color=GRIS, align=PP_ALIGN.CENTER,
                         anchor=MSO_ANCHOR.MIDDLE)
                    continue
                r = ranks[j].index(v)
                n = len(ranks[j])
                if r == 0:
                    bg, fg = AZUL, WHITE
                elif r == 1:
                    bg, fg = AZUL_MEDIO, WHITE
                elif r == n - 1:
                    bg, fg = ROJO_PALIDO, ROJO
                else:
                    bg, fg = (AZUL_PALIDO if hot else WHITE), DARK_GRAY
                add_rect(s, cx + Emu(19050), y + Emu(19050), cw - Emu(38100), rh - Emu(38100), bg)
                _txt(s, cx, y, cw, rh, fmt_val(v, c.get("formato", "0.0")), size=Pt(11 if hot else 10.5),
                     color=fg, bold=hot or r == 0, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            y += rh
            add_hline(s, LM, y, CW, LINE_GRAY, Pt(0.5))
        _txt(s, LM, y + Inches(0.03), CW, Inches(0.25),
             "Azul fuerte = mejor de la columna; azul claro = segundo; rojo = peor. En SBC, EV y P/E, más bajo es mejor.",
             size=Pt(8.5), color=MED_GRAY)
        if conclusion:
            self._barra(s, conclusion, y=Inches(6.3))
        self._footer(s, fuente)
        return s

    def puntos_sowhat(self, titulo, bloques, conclusiones, fuente=None, tag=None, size=Pt(12)):
        s = self._content(titulo, tag)
        w = Inches(7.7)
        y = CONTENT_TOP + Inches(0.15)
        bh = (Inches(6.85) - y) / max(len(bloques), 1)
        for sub, txt in bloques:
            _txt(s, LM, y, w, Inches(0.35), sub, size=Pt(13), color=NAVY, bold=True)
            add_hline(s, LM, y + Inches(0.38), w, LINE_GRAY)
            rich(s, LM, y + Inches(0.45), w, bh - Inches(0.5), txt if isinstance(txt, list) else [txt],
                 size=size, bullet="▪" if isinstance(txt, list) else None, space=Pt(5), bold_color=NAVY)
            y += bh
        self._sowhat(s, LM + w + Inches(0.2), conclusiones)
        self._footer(s, fuente)
        return s

    # ════════════════════════════ scorecard ════════════════════════════
    def scorecard(self, titulo, filas, conclusion=None, fuente=None, tag=None):
        s = self._content(titulo, tag)
        x, y = LM, CONTENT_TOP + Inches(0.15)
        c1, c2 = Inches(2.7), Inches(1.35)
        c3 = CW - c1 - c2
        add_rect(s, x, y, CW, Inches(0.4), NAVY)
        for t, cx, cw, al in (("Criterio", x, c1, PP_ALIGN.LEFT), ("Evaluación", x + c1, c2, PP_ALIGN.CENTER),
                              ("Por qué", x + c1 + c2, c3, PP_ALIGN.LEFT)):
            _txt(s, cx + Inches(0.08), y, cw - Inches(0.16), Inches(0.4), t, size=Pt(10.5), color=WHITE,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE, align=al)
        y += Inches(0.4)
        bottom = Inches(6.25) if conclusion else Inches(6.9)
        rh = min(Inches(0.6), (bottom - y) / len(filas))
        for crit, score, txt in filas:
            if score <= 2:
                add_rect(s, x, y, CW, rh, ROJO_PALIDO)
            _txt(s, x + Inches(0.08), y, c1 - Inches(0.1), rh, crit, size=Pt(11.5), color=NAVY, bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
            bs = min(Inches(0.32), rh - Inches(0.1))
            harvey(s, x + c1 + c2 / 2 - bs / 2, y + (rh - bs) / 2, score, size=bs)
            rich(s, x + c1 + c2 + Inches(0.05), y, c3 - Inches(0.1), rh, txt, size=Pt(10.5),
                 anchor=MSO_ANCHOR.MIDDLE, bold_color=NAVY)
            y += rh
            add_hline(s, x, y, CW, LINE_GRAY, Pt(0.5))
        if conclusion:
            self._barra(s, conclusion, y=Inches(6.33), h=Inches(0.55))
        self._footer(s, fuente)
        return s

    # ════════════════════════════ valorizacion ════════════════════════════
    def cockpit(self, titulo, escenarios, filas, precio, hurdle, ponderado=None, fecha_precio="",
                conclusion=None, fuente=None, tag=None, exigida=None):
        """Para el usuario el WACC del modelo ES su TIR exigida. El cockpit lo muestra con un solo
        concepto, la TIR: la TIR exigida (= WACC del modelo) da el valor por accion, y la TIR comprando
        hoy es el WACC con el que el DCF iguala el precio actual.
        escenarios: [{clave, nombre, prob, tir, valor, upside}] en orden bajista, base, alcista.
        filas: [(grupo|None, etiqueta, [texto por escenario])]"""
        exigida = hurdle if exigida is None else exigida
        s = self._content(titulo, tag)
        top = CONTENT_TOP + Inches(0.1)
        lw = Inches(2.35)
        sw = Inches(1.95)
        tw = lw + sw * len(escenarios)
        colores = {"bajista": ROJO, "base": NAVY, "alcista": AZUL}
        # fondo de la columna base
        for i, e in enumerate(escenarios):
            if e["clave"] == "base":
                add_rect(s, LM + lw + sw * i, top, sw, Inches(6.88) - top, AZUL_PALIDO)
        # encabezados
        hh = Inches(0.5)
        for i, e in enumerate(escenarios):
            cx = LM + lw + sw * i
            add_rect(s, cx + Emu(12700), top, sw - Emu(25400), hh, colores.get(e["clave"], NAVY))
            _txt(s, cx, top, sw, hh, e["nombre"] + (f"  ·  {e['prob']:.0%}" if e.get("prob") else ""),
                 size=Pt(12.5), color=WHITE, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        y = top + hh
        # TIR comprando hoy (= WACC que iguala el DCF con el precio)
        th = Inches(1.12)
        rich(s, LM, y, lw, th, [f"**TIR comprando hoy**", f"WACC con el que el modelo vale {precio:,.2f}"],
             size=Pt(10), color=GRIS_OSCURO, bold_color=NAVY, anchor=MSO_ANCHOR.MIDDLE, space=Pt(2))

        def color_tir(t):
            return AZUL if t >= exigida else (NAVY if t >= hurdle else ROJO)
        for i, e in enumerate(escenarios):
            cx = LM + lw + sw * i
            c = color_tir(e["tir"])
            _txt(s, cx, y + Inches(0.02), sw, Inches(0.55), f"{e['tir']:.1%}", size=Pt(28), color=c, bold=True,
                 align=PP_ALIGN.CENTER, font=FONT_HEADER)
            _txt(s, cx, y + Inches(0.6), sw, Inches(0.25),
                 f"{(e['tir'] - exigida) * 100:+.1f} pp vs exigida", size=Pt(9), color=c,
                 align=PP_ALIGN.CENTER)
            _txt(s, cx, y + Inches(0.82), sw, Inches(0.25),
                 f"{(e['tir'] - hurdle) * 100:+.1f} pp vs hurdle", size=Pt(9), color=GRIS_OSCURO,
                 align=PP_ALIGN.CENTER)
        y += th
        add_hline(s, LM, y, tw, NAVY, Pt(1))
        # valor a la TIR exigida
        vh = Inches(0.45)
        _txt(s, LM, y, lw, vh, f"Valor a TIR exigida ({exigida:.0%})", size=Pt(11), color=NAVY, bold=True,
             anchor=MSO_ANCHOR.MIDDLE)
        for i, e in enumerate(escenarios):
            cx = LM + lw + sw * i
            _txt(s, cx, y, sw, vh, f"{e['valor']:,.2f}  ({e['upside']:+.0%})", size=Pt(12), color=DARK_GRAY,
                 bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        y += vh
        n_rows = len(filas) + sum(1 for f in filas if f[0])
        rh = min(Inches(0.36), (Inches(6.88) - y) / max(n_rows, 1))
        for grupo, etiqueta, textos in filas:
            if grupo:
                _txt(s, LM, y, tw, rh, grupo.upper(), size=Pt(9), color=AZUL, bold=True, anchor=MSO_ANCHOR.BOTTOM)
                y += rh
                add_hline(s, LM, y, tw, AZUL, Pt(0.75))
            _txt(s, LM + Inches(0.05), y, lw, rh, etiqueta, size=Pt(10.5), color=DARK_GRAY,
                 anchor=MSO_ANCHOR.MIDDLE)
            for i, t in enumerate(textos):
                _txt(s, LM + lw + sw * i, y, sw, rh, t, size=Pt(10.5), color=DARK_GRAY,
                     bold=escenarios[i]["clave"] == "base", align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            y += rh
            add_hline(s, LM, y, tw, LINE_GRAY, Pt(0.5))
        # panel derecho: TIR comprando hoy vs TIR exigida + ponderado
        px = LM + tw + Inches(0.35)
        pw = LM + CW - px
        py = self._subtitulo(s, px, top, pw, "TIR comprando hoy vs. TIR exigida")
        nom = {ROJO: "rojo", NAVY: "marino", AZUL: "azul"}
        g = {"tipo": "columnas", "categorias": [e["nombre"] for e in escenarios],
             "series": [["TIR comprando hoy", [e["tir"] * 100 for e in escenarios]]], "formato": '0.0"%"',
             "colores_puntos": [nom[color_tir(e["tir"])] for e in escenarios],
             "negativos_rojo": True, "gap": 70,
             "linea_secundaria": {"nombre": f"TIR exigida {exigida:.0%} (WACC)", "valores": [exigida * 100] * len(escenarios),
                                  "mismo_eje": True, "punteada": True, "sin_etiquetas": True, "color": "gris_oscuro"}}
        tirs = [e["tir"] * 100 for e in escenarios]
        g["min"] = min(0, min(tirs)) - 5
        g["max"] = max(tirs) + 8
        ch_h = Inches(2.3)
        chart(s, px, py, pw, ch_h, g)
        ky = py + ch_h + Inches(0.1)
        if ponderado:
            add_rect(s, px, ky, pw, Inches(1.3), NAVY)
            _txt(s, px + Inches(0.15), ky + Inches(0.04), pw - Inches(0.3), Inches(0.3),
                 "Ponderado: TIR comprando hoy", size=Pt(10), color=CIAN, bold=True)
            _txt(s, px + Inches(0.15), ky + Inches(0.28), pw - Inches(0.3), Inches(0.5),
                 f"{ponderado['tir']:.1%}", size=Pt(22), color=WHITE, bold=True, font=FONT_HEADER)
            _txt(s, px + Inches(0.15), ky + Inches(0.74), pw - Inches(0.3), Inches(0.28),
                 f"{(ponderado['tir'] - exigida) * 100:+.1f} pp vs exigida · {(ponderado['tir'] - hurdle) * 100:+.1f} pp vs hurdle",
                 size=Pt(9.5), color=RGBColor(0xDD, 0xE3, 0xEE))
            _txt(s, px + Inches(0.15), ky + Inches(0.98), pw - Inches(0.3), Inches(0.28),
                 f"Valor a TIR exigida: {ponderado['valor']:,.2f} ({ponderado['upside']:+.0%})", size=Pt(10),
                 color=WHITE)
            ky += Inches(1.38)
        _txt(s, px, ky, pw, Inches(0.3), f"Precio {precio:,.2f}" + (f" ({fecha_precio})" if fecha_precio else ""),
             size=Pt(10), color=GRIS_OSCURO)
        if conclusion:
            rich(s, px, ky + Inches(0.32), pw, Inches(6.9) - ky - Inches(0.32), conclusion, size=Pt(10.5),
                 bold_color=NAVY)
        self._footer(s, fuente)
        return s

    def sensibilidad_triple(self, titulo, grillas, precio, conclusion=None, fuente=None, tag=None,
                            etiqueta_tasa="TIR exigida (WACC)", etiqueta_mult="Múltiplo de salida sobre FCF"):
        """grillas: [{clave, nombre, tir, valor, tasas, multiplos, valores, exigida, multiplo_base, hurdle}]"""
        s = self._content(titulo, tag)
        gap = Inches(0.25)
        gw = (CW - gap * 2) / 3
        top = CONTENT_TOP + Inches(0.1)
        colores = {"bajista": ROJO, "base": NAVY, "alcista": AZUL}
        bottom = Inches(6.1) if conclusion else Inches(6.8)
        for k, gr in enumerate(grillas):
            x0 = LM + (gw + gap) * k
            c = colores.get(gr["clave"], NAVY)
            add_rect(s, x0, top, gw, Inches(0.55), c)
            _txt(s, x0 + Inches(0.1), top, gw - Inches(0.2), Inches(0.55),
                 f"{gr['nombre']}  ·  TIR {gr['tir']:.1%}  ·  modelo {gr['valor']:,.1f}", size=Pt(11.5),
                 color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
            y = top + Inches(0.65)
            lw = Inches(0.8)
            cw = (gw - lw) / len(gr["multiplos"])
            _txt(s, x0 + lw, y, gw - lw, Inches(0.25), etiqueta_mult, size=Pt(8.5), color=MED_GRAY,
                 align=PP_ALIGN.CENTER)
            y += Inches(0.25)
            hh = Inches(0.32)
            _txt(s, x0, y, lw, hh, etiqueta_tasa, size=Pt(8), color=MED_GRAY, anchor=MSO_ANCHOR.MIDDLE)
            for j, m in enumerate(gr["multiplos"]):
                add_rect(s, x0 + lw + cw * j + Emu(6350), y, cw - Emu(12700), hh, BG_GRAY)
                _txt(s, x0 + lw + cw * j, y, cw, hh, f"{m:g}x", size=Pt(9.5), color=NAVY, bold=True,
                     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            y += hh + Emu(12700)
            rh = min(Inches(0.62), (bottom - Inches(0.35) - y) / len(gr["tasas"]))
            for i, r in enumerate(gr["tasas"]):
                is_h = abs(r - gr["hurdle"]) < 1e-9
                is_x = abs(r - gr["exigida"]) < 1e-9
                lab = f"{r * 100:g}%" + (" H" if is_h else (" E" if is_x else ""))
                _txt(s, x0, y, lw, rh, lab, size=Pt(10), color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
                for j, m in enumerate(gr["multiplos"]):
                    v = gr["valores"][i][j]
                    up = v / precio - 1
                    if up >= 0.30:
                        bg, fg = AZUL, WHITE
                    elif up >= 0.10:
                        bg, fg = AZUL_MEDIO, WHITE
                    elif up >= 0:
                        bg, fg = AZUL_PALIDO, NAVY
                    elif up >= -0.10:
                        bg, fg = BG_GRAY, DARK_GRAY
                    else:
                        bg, fg = ROJO_PALIDO, ROJO
                    cx = x0 + lw + cw * j
                    add_rect(s, cx + Emu(6350), y + Emu(6350), cw - Emu(12700), rh - Emu(12700), bg)
                    _txt(s, cx, y, cw, rh, f"{v:,.0f}", size=Pt(10.5), color=fg, bold=True,
                         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
                    if is_x and abs(m - gr["multiplo_base"]) < 1e-9:
                        _outline(s, cx, y, cw, rh, BLACK, Pt(2.25))
                y += rh
        _txt(s, LM, bottom - Inches(0.3), CW, Inches(0.3),
             f"Valor por acción (USD) vs. precio de {precio:,.2f}. Azul: sobre el precio (más intenso = más upside); "
             "rojo: más de 10% bajo el precio. H = hurdle; E = rentabilidad exigida del modelo; recuadro = supuesto del modelo.",
             size=Pt(8.5), color=MED_GRAY)
        if conclusion:
            self._barra(s, conclusion, y=Inches(6.25))
        self._footer(s, fuente)
        return s
