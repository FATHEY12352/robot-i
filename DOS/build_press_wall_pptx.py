import os
import copy
import shutil
import cv2
import numpy as np
from PIL import Image
import win32com.client
import pymupdf
from pptx import Presentation
from pptx.util import Cm, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml

SRC_PPTX = r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\8887946a-c901-4101-bc10-71c0f056c3a1\.user_uploaded\media_1796308464943_da104cb2.pptx"
WORK_DIR = r"d:\projekt\ARM\DOS\press_wall_work"
OUT_PPTX = r"d:\projekt\ARM\DOS\MISIS_PressWall_Robo_I_Aeris_UPDATED.pptx"
OUT_PDF = r"d:\projekt\ARM\DOS\MISIS_PressWall_Robo_I_Aeris_UPDATED.pdf"
HERO_IMG = os.path.join(WORK_DIR, "hero_robo_i_aeris_v1.png")
ROBO_LOGO = os.path.join(WORK_DIR, "robo_i_logo_new.png")
CHIP_ICON = os.path.join(WORK_DIR, "embedded_chip_icon.png")
AERIS_LOGO_RAW = os.path.join(WORK_DIR, "colleague_extract", "s40_Рисунок_78_291549f4.png")
CLUB_LOGO_RAW = os.path.join(WORK_DIR, "colleague_extract", "s41_Рисунок_80_326629e7.png")
FOOTER_CLEAN = os.path.join(WORK_DIR, "footer_wave_clean.png")
QR_NAVY = os.path.join(WORK_DIR, "qr_fathi_Awed_navy_1200px.png")


def trim_logo_tight(src_path: str, dst_path: str) -> tuple[int, int]:
    """Crop transparent margins around visible logo pixels evenly so visual baselines align."""
    im = Image.open(src_path).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    im.save(dst_path)
    return im.size


def remove_shape_shadow(shape):
    """Ensure crisp flat MISIS accent lines/dividers have no default PowerPoint theme drop shadow."""
    shape.shadow.inherit = False
    spPr = shape._element.find(qn("p:spPr"))
    if spPr is not None:
        for child in list(spPr):
            if child.tag.endswith("effectLst") or child.tag.endswith("effectDag"):
                spPr.remove(child)
        spPr.append(parse_xml('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'))
    style = shape._element.find(qn("p:style"))
    if style is not None:
        eff = style.find(qn("a:effectRef"))
        if eff is not None:
            eff.attrib["idx"] = "0"


def remove_shape(shape):
    sp = shape._element
    sp.getparent().remove(sp)


def send_to_back(slide, shape):
    sp = shape._element
    spTree = slide.shapes._spTree
    # First non-grpSpPr index in spTree is typically 2 (nvGrpSpPr, grpSpPr)
    sp.getparent().remove(sp)
    spTree.insert(2, sp)


def bring_to_front(slide, shape):
    sp = shape._element
    spTree = slide.shapes._spTree
    sp.getparent().remove(sp)
    spTree.append(sp)


def replace_picture_blob(slide, old_shape, new_img_path: str, left_cm: float, top_cm: float, width_cm: float, height_cm: float, name: str | None = None):
    """Delete old picture shape and insert new high-res picture at same stacking slot or specified pos."""
    spTree = slide.shapes._spTree
    old_el = old_shape._element
    idx = list(spTree).index(old_el)
    spTree.remove(old_el)
    pic = slide.shapes.add_picture(new_img_path, Cm(left_cm), Cm(top_cm), Cm(width_cm), Cm(height_cm))
    if name:
        pic.name = name
    new_el = pic._element
    spTree.remove(new_el)
    spTree.insert(idx, new_el)
    return pic


def style_cloned_textbox(template_shape, slide, left_cm: float, top_cm: float, width_cm: float, height_cm: float,
                         lines: list[tuple[str, float, bool, str]], align=PP_ALIGN.LEFT, name: str = "AuthorBlock"):
    """Clone native MISIS TextBox XML styling (inherits TT Norms Pro / clean spacing) with custom runs."""
    new_el = copy.deepcopy(template_shape._element)
    # Give unique cNvPr id
    cNvPr = new_el.find(".//p:cNvPr", {"p": "http://schemas.openxmlformats.org/presentationml/2006/main"})
    if cNvPr is not None:
        max_id = max([int(el.attrib.get("id", "0")) for el in slide.shapes._spTree.findall(".//{http://schemas.openxmlformats.org/presentationml/2006/main}cNvPr")] + [200])
        cNvPr.attrib["id"] = str(max_id + 1)
        cNvPr.attrib["name"] = name

    slide.shapes._spTree.append(new_el)
    # Find the wrapped shape via python-pptx
    sh = slide.shapes[-1]
    sh.left = Cm(left_cm)
    sh.top = Cm(top_cm)
    sh.width = Cm(width_cm)
    sh.height = Cm(height_cm)

    tf = sh.text_frame
    tf.word_wrap = True
    tf.margin_left = Cm(0)
    tf.margin_right = Cm(0)
    tf.margin_top = Cm(0)
    tf.margin_bottom = Cm(0)
    # Clear paragraphs except first
    txBody = tf._txBody
    ps = txBody.findall(qn("a:p"))
    for extra_p in ps[1:]:
        txBody.remove(extra_p)

    # First clear existing runs on first p
    first_p = tf.paragraphs[0]
    first_p.clear()

    for idx, (text, size_pt, bold, hex_color) in enumerate(lines):
        p = first_p if idx == 0 else tf.add_paragraph()
        p.alignment = align
        # Crisp comfortable line spacing
        pPr = p._p.get_or_add_pPr()
        for old_spc in list(pPr):
            if old_spc.tag.endswith(("lnSpc", "spcBef", "spcAft")):
                pPr.remove(old_spc)
        lnSpc = parse_xml(f'<a:lnSpc xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:spcPct val="112000"/></a:lnSpc>')
        pPr.append(lnSpc)
        if idx > 0:
            spcBef = parse_xml(f'<a:spcBef xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:spcPts val="{int(size_pt*14)}"/></a:spcBef>')
            pPr.append(spcBef)

        run = p.add_run()
        run.text = text
        run.font.name = "TT Norms Pro"
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.color.rgb = RGBColor.from_string(hex_color)
    return sh


def build_press_wall():
    os.makedirs(WORK_DIR, exist_ok=True)
    club_trimmed = os.path.join(WORK_DIR, "club_logo_trimmed.png")
    aeris_trimmed = os.path.join(WORK_DIR, "aeris_logo_trimmed.png")
    robo_trimmed = os.path.join(WORK_DIR, "robo_i_logo_trimmed.png")

    cw, ch = trim_logo_tight(CLUB_LOGO_RAW, club_trimmed)
    aw, ah = trim_logo_tight(AERIS_LOGO_RAW, aeris_trimmed)
    rw, rh = trim_logo_tight(ROBO_LOGO, robo_trimmed)

    prs = Presentation(SRC_PPTX)
    slide = prs.slides[0]

    # Map shapes by (index / name + unique text snippet)
    by_name = {}
    for sh in slide.shapes:
        by_name.setdefault(sh.name, []).append(sh)

    # 1. Remove redundant / broken clutter shapes:
    #    - 'Мозг и визуализация нейроданных' (hidden 7MB brain image behind hero)
    #    - duplicate 'model' shape sitting beneath 'Рисунок 90' (L > 30)
    #    - 'Рисунок 102' (stray two dead grey dot artifact at L=2.29, T=91.71)
    to_remove = []
    for sh in slide.shapes:
        if sh.name == "Мозг и визуализация нейроданных":
            to_remove.append(sh)
        elif sh.name == "model" and sh.left.cm > 30.0:
            to_remove.append(sh)
        elif sh.name == "Рисунок 102":
            to_remove.append(sh)
    for sh in to_remove:
        remove_shape(sh)

    # 2. Restore official MISIS light-blue sloped band ('Голубая плашка научной основы')
    #    covering BOTH 'Научная основа' (T=70.8+) AND the lower attribution zone smoothly down to 100.88 cm!
    band = by_name["Голубая плашка научной основы"][0]
    band.left = Cm(0.0)
    band.top = Cm(70.90)
    band.width = Cm(40.00)
    band.height = Cm(29.98)
    # Edit path slope to clean gentle 2.1 cm drop across width (prevents cutting Col 4 chip icon!)
    spPr = band._element.find(qn("p:spPr"))
    path_el = spPr.find(".//a:path", {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"})
    if path_el is not None:
        path_el.attrib["w"] = "14400000"
        path_el.attrib["h"] = "10792800"
        pts = path_el.findall(".//a:pt", {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"})
        if len(pts) == 4:
            pts[0].attrib.update({"x": "0", "y": "0"})
            pts[1].attrib.update({"x": "14400000", "y": "760000"})
            pts[2].attrib.update({"x": "14400000", "y": "10792800"})
            pts[3].attrib.update({"x": "0", "y": "10792800"})

    # Replace 'Нижняя фирменная графика' with cleaned speckled-removed wave at T=91.67..101.03
    footer_gfx = replace_picture_blob(
        slide, by_name["Нижняя фирменная графика"][0], FOOTER_CLEAN,
        left_cm=0.0, top_cm=91.67, width_cm=40.00, height_cm=9.36,
        name="Нижняя фирменная графика"
    )

    # 3. Ensure Subtitle sits crisp above diagonal Hero image (no tight contact)
    sub = by_name["Подзаголовок"][0]
    sub.left = Cm(2.87)
    sub.top = Cm(19.25)
    sub.width = Cm(24.00)

    # 4. Replace blurry/inaccurate AI hero picture ('Рисунок 92') with 3072x1912 authentic Robo I + Aeris artwork
    hero_old = by_name["Рисунок 92"][0]
    replace_picture_blob(
        slide, hero_old, HERO_IMG,
        left_cm=0.00, top_cm=21.18, width_cm=40.00, height_cm=24.90,
        name="Robo_I_and_Aeris_Hero"
    )

    # 5. Polish Research Callout strip slightly below diagonal margin for generous whitespace
    bar = by_name["Акцентный штрих"][0]
    bar.left = Cm(2.76)
    bar.top = Cm(42.55)
    bar.width = Cm(0.42)
    bar.height = Cm(5.45)
    remove_shape_shadow(bar)

    desc = by_name["Описание исследований"][0]
    desc.left = Cm(3.68)
    desc.top = Cm(42.52)
    desc.width = Cm(26.50)
    desc.height = Cm(5.55)

    # 6. Snap 'Ключевые направления' heading + 2x3 grid to crisp razor alignment
    kn_title = by_name["Ключевые направления"][0]
    kn_title.left = Cm(2.76)
    kn_title.top = Cm(48.85)

    # Left column: x_icon_center=4.45, text_L=7.45, text_W=12.40
    # Right column: x_icon_center=22.75, text_L=25.65, text_W=13.25 (eliminates orphan Гц) and ИИ wraps!)
    row_ys = [52.65, 59.15, 65.65]
    # Icons Left col
    for nm, ry in [("monitor", row_ys[0]), ("brain_icon", row_ys[1]), ("validity", row_ys[2])]:
        sh = by_name[nm][0]
        sh.left = Cm(4.45 - sh.width.cm / 2.0)
        sh.top = Cm(ry + (3.8 - sh.height.cm) / 2.0)
    # Icons Right col
    for nm, ry in [("platform", row_ys[0]), ("speech", row_ys[1]), ("reading", row_ys[2])]:
        sh = by_name[nm][0]
        sh.left = Cm(22.75 - sh.width.cm / 2.0)
        sh.top = Cm(ry + (3.8 - sh.height.cm) / 2.0)

    # Texts Left col (keep 28.0 pt uniform across all 6 bullets so zero single-word orphans wrap!)
    for nm, ry in [("Мониторинг", row_ys[0] - 0.15), ("Прогнозирование", row_ys[1] - 0.15), ("Коррекция чтения", row_ys[2] - 0.15)]:
        sh = by_name[nm][0]
        sh.left = Cm(7.45)
        sh.top = Cm(ry)
        sh.width = Cm(12.55)
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(28.0)
    # Texts Right col
    # Replace awkward calque 'Низкозадержечное управление (< 10 мс)... (40 Гц)' with clean native Russian without extra numbers
    rp = by_name["Речевое профилирование"][0]
    first_rp_p = rp.text_frame.paragraphs[0]
    first_rp_p.clear()
    r_rp = first_rp_p.add_run()
    r_rp.text = "Управление с минимальной задержкой, цифровая фильтрация сигналов и цифровые двойники"
    r_rp.font.name = "TT Norms Pro"
    r_rp.font.color.rgb = RGBColor(0x0A, 0x1E, 0x64)

    for nm, ry in [("Платформы", row_ys[0] - 0.15), ("Речевое профилирование", row_ys[1] - 0.15), ("TextBox 43", row_ys[2] - 0.15)]:
        sh = by_name[nm][0]
        sh.left = Cm(25.55)
        sh.top = Cm(ry)
        sh.width = Cm(13.35)
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(28.0)

    # 7. Align 'Научная основа' 4-column showcase cleanly inside #E4F4FC band
    no_title = by_name["Научная основа"][0]
    no_title.left = Cm(2.76)
    no_title.top = Cm(71.85)

    # Dividers evenly at 10.65, 20.15, 30.05 (flat MISIS look, zero drop shadows)
    div_xs = [10.65, 20.15, 30.05]
    for nm, dx in zip(["Разделитель 1", "Разделитель 2", "Разделитель 3"], div_xs):
        sh = by_name[nm][0]
        sh.left = Cm(dx)
        sh.top = Cm(74.85)
        sh.width = Cm(0.05)
        sh.height = Cm(6.75)
        remove_shape_shadow(sh)

    # Column centers: 5.75, 15.40, 25.10, 34.75
    col_centers = [5.75, 15.40, 25.10, 34.75]
    # First 3 scientific icons
    for nm, cx in zip(["data", "dna", "model"], col_centers[:3]):
        sh = by_name[nm][0]
        sh.left = Cm(cx - sh.width.cm / 2.0)
        sh.top = Cm(74.90 + (2.90 - sh.height.cm) / 2.0)
    # 4th scientific icon: replace white JPG 'Рисунок 90' with crisp transparent gradient chip icon
    chip_old = by_name["Рисунок 90"][0]
    replace_picture_blob(
        slide, chip_old, CHIP_ICON,
        left_cm=col_centers[3] - 1.45, top_cm=74.90, width_cm=2.90, height_cm=2.90,
        name="EmbeddedSystemsChipIcon"
    )

    # Align all 4 scientific text captions symmetrically centered below icons (Col 3 wide enough for clean wrap!)
    interps = sorted(by_name["Интерпретируемость"], key=lambda s: s.left.cm)
    cap_shapes = [
        (by_name["Моделирование"][0], col_centers[0], 8.6),
        (by_name["Биологическая валидность"][0], col_centers[1], 8.4),
        (interps[0], col_centers[2], 9.3),
        (interps[1], col_centers[3], 8.4),
    ]
    for sh, cx, w_cm in cap_shapes:
        sh.left = Cm(cx - w_cm / 2.0)
        sh.top = Cm(78.30)
        sh.width = Cm(w_cm)
        sh.height = Cm(3.40)

    # 8. Thin flat horizontal divider cleanly BELOW all 4 columns (no shadow, generous buffer!)
    sep = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(2.76), Cm(83.00), Cm(34.80), Cm(0.04))
    sep.name = "SectionDividerFooter"
    sep.fill.solid()
    sep.fill.fore_color.rgb = RGBColor(0xB3, 0xD9, 0xEE)
    sep.line.fill.background()
    remove_shape_shadow(sep)

    # 9. Bottom Row A (T = 83.55 .. 88.20 cm): 3 balanced Logos + QR card
    y_mid = 85.85
    club_h = 4.25
    club_w = club_h * (cw / ch)
    replace_picture_blob(
        slide, by_name["Рисунок 80"][0], club_trimmed,
        left_cm=2.45, top_cm=y_mid - club_h / 2.0, width_cm=club_w, height_cm=club_h,
        name="Club_MISIS_Logo"
    )

    robo_h = 4.55
    robo_w = robo_h * (rw / rh)
    replace_picture_blob(
        slide, by_name["Picture 50"][0], robo_trimmed,
        left_cm=12.15, top_cm=y_mid - robo_h / 2.0, width_cm=robo_w, height_cm=robo_h,
        name="Robo_I_New_Logo"
    )

    aeris_h = 4.25
    aeris_w = aeris_h * (aw / ah)
    replace_picture_blob(
        slide, by_name["Рисунок 78"][0], aeris_trimmed,
        left_cm=20.75, top_cm=y_mid - aeris_h / 2.0, width_cm=aeris_w, height_cm=aeris_h,
        name="Aeris_Logo"
    )

    # Verified Telegram QR badge card on right (L=30.45..37.60, T=83.60..90.85 -- pure QR + 'Контакты')
    qr_card = by_name["Rounded Rectangle 53"][0]
    qr_card.left = Cm(30.45)
    qr_card.top = Cm(83.60)
    qr_card.width = Cm(7.15)
    qr_card.height = Cm(7.25)
    qr_card.adjustments[0] = 0.08
    qr_card.fill.solid()
    qr_card.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    qr_card.line.color.rgb = RGBColor(0xB3, 0xD9, 0xEE)
    qr_card.line.width = Pt(1.2)
    remove_shape_shadow(qr_card)

    replace_picture_blob(
        slide, by_name["Picture 54"][0], QR_NAVY,
        left_cm=31.60, top_cm=83.95, width_cm=4.85, height_cm=4.85,
        name="QR_Telegram_fathi_Awed"
    )

    # Repurpose 'TextBox 76' cleanly as ONLY 'Контакты'
    kont = by_name["TextBox 76"][0]
    style_cloned_textbox(
        kont, slide,
        left_cm=30.55, top_cm=89.18, width_cm=6.95, height_cm=1.15,
        lines=[
            ("Контакты", 23.0, True, "0A1E64"),
        ],
        align=PP_ALIGN.CENTER,
        name="TelegramContactsLabel"
    )
    remove_shape(kont)

    # 10. Sleek MISIS Exhibition Badge Card for Project Authors / Leads (T=88.75..92.00 cm)
    #     Matches qr_card white-glass surface & rounded corners seamlessly!
    auth_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(2.76), Cm(88.75), Cm(26.35), Cm(3.25))
    auth_card.name = "AuthorCardBG"
    auth_card.adjustments[0] = 0.16
    auth_card.fill.solid()
    auth_card.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    auth_card.line.color.rgb = RGBColor(0xB3, 0xD9, 0xEE)
    auth_card.line.width = Pt(1.2)
    remove_shape_shadow(auth_card)

    # Vertical cobalt-to-cyan gradient accent pill inside left margin of card
    auth_bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(3.26), Cm(89.22), Cm(0.24), Cm(2.30))
    auth_bar.name = "AuthorAccentBar"
    auth_bar.adjustments[0] = 0.5
    auth_bar.fill.solid()
    auth_bar.line.fill.background()
    remove_shape_shadow(auth_bar)
    # Replace solidFill in-place (preserving exact OpenXML order: xfrm -> prstGeom -> gradFill -> ln!)
    bar_spPr = auth_bar._element.find(qn("p:spPr"))
    grad_xml = parse_xml(
        '<a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:gsLst>'
        '<a:gs pos="0"><a:srgbClr val="00D9FF"/></a:gs>'
        '<a:gs pos="50000"><a:srgbClr val="0088FF"/></a:gs>'
        '<a:gs pos="100000"><a:srgbClr val="0541F0"/></a:gs>'
        '</a:gsLst>'
        '<a:lin ang="5400000" scaled="1"/>'
        '</a:gradFill>'
    )
    solid_idx = None
    for idx, ch in enumerate(list(bar_spPr)):
        if ch.tag.endswith(("solidFill", "noFill", "gradFill")):
            solid_idx = idx
            bar_spPr.remove(ch)
            break
    if solid_idx is not None:
        bar_spPr.insert(solid_idx, grad_xml)
    else:
        bar_spPr.append(grad_xml)

    # Top-left Eyebrow label inside card
    style_cloned_textbox(
        by_name["Описание исследований"][0], slide,
        left_cm=3.92, top_cm=89.22, width_cm=17.50, height_cm=0.90,
        lines=[
            ("АВТОРЫ И РУКОВОДИТЕЛИ ПРОЕКТА", 17.0, True, "0541F0"),
        ],
        align=PP_ALIGN.LEFT,
        name="AuthorEyebrow"
    )

    # Top-right rounded status pill inside card: 'Студенты МИСИС'
    status_pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(22.15), Cm(89.14), Cm(6.38), Cm(0.92))
    status_pill.name = "StudentsMisisPill"
    status_pill.adjustments[0] = 0.5
    status_pill.fill.solid()
    status_pill.fill.fore_color.rgb = RGBColor(0xE8, 0xF5, 0xFE)
    status_pill.line.color.rgb = RGBColor(0x9E, 0xD9, 0xFA)
    status_pill.line.width = Pt(0.85)
    remove_shape_shadow(status_pill)
    tf_pill = status_pill.text_frame
    tf_pill.word_wrap = False
    tf_pill.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_pill.margin_left = Cm(0.1)
    tf_pill.margin_right = Cm(0.1)
    tf_pill.margin_top = Cm(0.02)
    tf_pill.margin_bottom = Cm(0.02)
    p_pill = tf_pill.paragraphs[0]
    p_pill.alignment = PP_ALIGN.CENTER
    r_pill = p_pill.add_run()
    r_pill.text = "Студенты МИСИС"
    r_pill.font.name = "TT Norms Pro"
    r_pill.font.size = Pt(16.5)
    r_pill.font.bold = True
    r_pill.font.color.rgb = RGBColor(0x0A, 0x1E, 0x64)

    # Hero Author Names Row inside card with delicate cyan divider bar
    names_box = style_cloned_textbox(
        by_name["Описание исследований"][0], slide,
        left_cm=3.92, top_cm=90.30, width_cm=24.60, height_cm=1.35,
        lines=[("Авад Фатхи", 30.0, True, "0A1E64")],
        align=PP_ALIGN.LEFT,
        name="AuthorNamesRow"
    )
    p_names = names_box.text_frame.paragraphs[0]
    r_sep = p_names.add_run()
    r_sep.text = "    |    "
    r_sep.font.name = "TT Norms Pro"
    r_sep.font.size = Pt(27.0)
    r_sep.font.bold = False
    r_sep.font.color.rgb = RGBColor(0x28, 0xC8, 0xFF)
    r_alina = p_names.add_run()
    r_alina.text = "Нечаева Алина"
    r_alina.font.name = "TT Norms Pro"
    r_alina.font.size = Pt(30.0)
    r_alina.font.bold = True
    r_alina.font.color.rgb = RGBColor(0x0A, 0x1E, 0x64)

    # Keep bottom slogan crisp inside dark bottom navy wave
    bar_bot = by_name["Нижний акцентный штрих"][0]
    bar_bot.left = Cm(2.76)
    bar_bot.top = Cm(96.35)
    slogan = by_name["Слоган"][0]
    slogan.left = Cm(3.70)
    slogan.top = Cm(96.55)

    # Ensure background light-blue band stays at index 0 (very back), footer gfx stays above band!
    send_to_back(slide, band)
    # Keep bottom dark wave behind any elements overlapping? No shapes extend past T=92.9 except slogan & bar_bot!
    bring_to_front(slide, bar_bot)
    bring_to_front(slide, slogan)

    prs.save(OUT_PPTX)
    print("Saved updated PPTX:", OUT_PPTX)

    # 11. Export PDF through real Microsoft PowerPoint 16.0 COM
    app = win32com.client.Dispatch("PowerPoint.Application")
    app.Visible = 1
    pres = app.Presentations.Open(OUT_PPTX, WithWindow=False)
    pres.SaveAs(OUT_PDF, 32)  # ppSaveAsPDF
    pres.Close()
    app.Quit()
    print("Exported updated PDF via PowerPoint COM:", OUT_PDF)

    # 12. Render high-res preview images + zoomed crops & verify embedded QR scans strictly!
    doc = pymupdf.open(OUT_PDF)
    page = doc[0]
    pix = page.get_pixmap(dpi=160)
    full_png = os.path.join(WORK_DIR, "final_render_page_1.png")
    pix.save(full_png)
    print("Rendered full preview PNG:", full_png, pix.width, pix.height)

    # Also render cropped zoom views (hero band & lower logos/author/QR) for micro-inspection
    w_pt, h_pt = page.rect.width, page.rect.height
    for crop_name, y0_frac, y1_frac in [
        ("final_zoom_top_hero.png", 0.00, 0.49),
        ("final_zoom_mid_grid.png", 0.42, 0.74),
        ("final_zoom_bottom_author_qr.png", 0.70, 1.00),
    ]:
        clip = pymupdf.Rect(0, h_pt * y0_frac, w_pt, h_pt * y1_frac)
        p2 = page.get_pixmap(dpi=220, clip=clip)
        cp = os.path.join(WORK_DIR, crop_name)
        p2.save(cp)
        print("Saved zoom crop:", cp, p2.width, p2.height)

    # Verify QR code directly inside rendered bottom zoom!
    im_qr = cv2.imread(os.path.join(WORK_DIR, "final_zoom_bottom_author_qr.png"))
    det = cv2.QRCodeDetector()
    val, _, _ = det.detectAndDecode(im_qr)
    print("VERIFIED QR IN RENDERED PDF:", repr(val))
    assert val == "https://t.me/fathi_Awed", f"Rendered QR verification failed: {val!r}"


if __name__ == "__main__":
    build_press_wall()
