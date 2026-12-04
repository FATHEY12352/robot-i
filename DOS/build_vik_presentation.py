r"""
Build the official VIK 2026/2027 (Отборочный этап) presentation from the official template:
C:\Users\VOIDSTORE\Downloads\shablon-prezentaczii-vik-26-27-otborochnyj-etap.pptx

Outputs TWO official files in D:\projekt\ARM\DOS\:
1. Robo_I_VIK_26_27_Otborochnyj_Etap.pptx
2. Robo_I_VIK_26_27_Otborochnyj_Etap.pdf
"""

import os
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import win32com.client

TEMPLATE_PATH = Path(r"C:\Users\VOIDSTORE\Downloads\shablon-prezentaczii-vik-26-27-otborochnyj-etap.pptx")
OUT_DIR = Path(r"D:\projekt\ARM\DOS")
IMG_DIR = OUT_DIR / "images_authentic"
OUT_PPTX = OUT_DIR / "Robo_I_VIK_26_27_Otborochnyj_Etap.pptx"
OUT_PDF = OUT_DIR / "Robo_I_VIK_26_27_Otborochnyj_Etap.pdf"

FONT_MAIN = "Calibri"
NAVY = RGBColor(0x0B, 0x22, 0x4B)
VIK_BLUE = RGBColor(0x1A, 0x46, 0x8D)
DARK_TEXT = RGBColor(0x1E, 0x29, 0x3B)
MUTED_TEXT = RGBColor(0x47, 0x55, 0x69)
ACCENT_CYAN = RGBColor(0x38, 0xBD, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BG = RGBColor(0xF1, 0xF5, 0xF9)
ALT_ROW = RGBColor(0xE8, 0xEF, 0xFA)
HIGHLIGHT_ROW = RGBColor(0xDB, 0xEA, 0xFE)


def set_box_geometry(shape, left=None, top=None, width=None, height=None):
    if left is not None:
        shape.left = Inches(left)
    if top is not None:
        shape.top = Inches(top)
    if width is not None:
        shape.width = Inches(width)
    if height is not None:
        shape.height = Inches(height)


def clear_text_frame(tf):
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)


def set_single_text(shape, text, size_pt=14, bold=False, color=VIK_BLUE, align=PP_ALIGN.LEFT, font_name=FONT_MAIN):
    tf = shape.text_frame
    clear_text_frame(tf)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color


def add_bullets(shape, items, size_pt=11.0, space_after_pt=5, text_color=DARK_TEXT, bold_color=VIK_BLUE, bullet_char="▪ "):
    """
    items: list of tuples (bold_prefix, rest_text) or plain strings
    """
    tf = shape.text_frame
    clear_text_frame(tf)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(space_after_pt)
        p.line_spacing = 1.12

        if isinstance(item, tuple):
            prefix, body = item
            r0 = p.add_run()
            r0.text = bullet_char + prefix
            r0.font.name = FONT_MAIN
            r0.font.size = Pt(size_pt)
            r0.font.bold = True
            r0.font.color.rgb = bold_color

            if body:
                r1 = p.add_run()
                r1.text = body
                r1.font.name = FONT_MAIN
                r1.font.size = Pt(size_pt)
                r1.font.bold = False
                r1.font.color.rgb = text_color
        else:
            r0 = p.add_run()
            r0.text = bullet_char + item
            r0.font.name = FONT_MAIN
            r0.font.size = Pt(size_pt)
            r0.font.color.rgb = text_color


def add_framed_image(slide, img_path: Path, box_left, box_top, box_w, box_h, caption=None, caption_pt=9.2):
    """
    Centers image cleanly inside (box_left, box_top, box_w, box_h) preserving aspect ratio,
    draws a subtle frame card, and places caption directly beneath.
    """
    im = Image.open(img_path)
    iw, ih = im.size
    img_area_h = box_h - (0.28 if caption else 0.0)

    scale = min(box_w / iw, img_area_h / ih)
    draw_w = iw * scale
    draw_h = ih * scale
    draw_x = box_left + (box_w - draw_w) / 2.0
    draw_y = box_top + (img_area_h - draw_h) / 2.0

    # Subtle border rectangle behind image
    frame = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(draw_x - 0.02),
        Inches(draw_y - 0.02),
        Inches(draw_w + 0.04),
        Inches(draw_h + 0.04),
    )
    frame.fill.solid()
    frame.fill.fore_color.rgb = RGBColor(0x0D, 0x16, 0x2B)
    frame.line.color.rgb = VIK_BLUE
    frame.line.width = Pt(1.0)

    slide.shapes.add_picture(str(img_path), Inches(draw_x), Inches(draw_y), Inches(draw_w), Inches(draw_h))

    if caption:
        cap_box = slide.shapes.add_textbox(
            Inches(box_left),
            Inches(draw_y + draw_h + 0.04),
            Inches(box_w),
            Inches(0.28),
        )
        tf = cap_box.text_frame
        clear_text_frame(tf)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = caption
        r.font.name = FONT_MAIN
        r.font.size = Pt(caption_pt)
        r.font.italic = True
        r.font.color.rgb = MUTED_TEXT


def build_presentation():
    prs = Presentation(str(TEMPLATE_PATH))

    PROJECT_TITLE = (
        "Создание модульного робототехнического манипулятора и универсальной ИИ-платформы "
        "для инженерного образования и интуитивной автоматизации промышленных задач"
    )
    AUTHOR_NAME = "Авад Фатхи Абделмонем Мохамед Ахмед"
    UNIVERSITY = "НИТУ МИСИС (Институт компьютерных наук)"
    COURSE = "Курс обучения: 4 курс"
    DEGREE = "Уровень образования: бакалавриат"

    # =========================================================================
    # SLIDE 1: ТИТУЛЬНИК
    # =========================================================================
    s1 = prs.slides[0]
    # Shapes: 0=Тема проекта, 1=ФИО, 2=Вуз, 3=Уровень, 4=Курс
    set_box_geometry(s1.shapes[0], left=0.88, top=2.15, width=6.15, height=2.25)
    set_single_text(s1.shapes[0], PROJECT_TITLE, size_pt=20.5, bold=True, color=WHITE)

    # Subtle subtitle pill on Slide 1
    sub1 = s1.shapes.add_textbox(Inches(0.88), Inches(4.58), Inches(7.10), Inches(0.40))
    set_single_text(
        sub1,
        "Робототехнический комплекс «Robo I»  •  ИИ-среда RoboStudio V9  •  УГТ 3–4",
        size_pt=12.5,
        bold=True,
        color=ACCENT_CYAN,
    )

    set_box_geometry(s1.shapes[1], left=0.88, top=5.20, width=6.50, height=0.40)
    set_single_text(s1.shapes[1], AUTHOR_NAME, size_pt=19, bold=True, color=WHITE)

    set_box_geometry(s1.shapes[2], left=0.88, top=5.68, width=6.50, height=0.38)
    set_single_text(s1.shapes[2], UNIVERSITY, size_pt=16.5, bold=False, color=WHITE)

    set_box_geometry(s1.shapes[4], left=0.88, top=6.14, width=6.50, height=0.36)
    set_single_text(s1.shapes[4], COURSE, size_pt=15.5, bold=False, color=WHITE)

    set_box_geometry(s1.shapes[3], left=0.88, top=6.58, width=6.50, height=0.38)
    set_single_text(s1.shapes[3], DEGREE, size_pt=15.5, bold=False, color=WHITE)

    # =========================================================================
    # SLIDE 2: АКТУАЛЬНОСТЬ И ОЖИДАЕМЫЕ РЕЗУЛЬТАТЫ
    # =========================================================================
    s2 = prs.slides[1]
    set_single_text(s2.shapes[4], "Актуальность и ожидаемые результаты", size_pt=23, bold=True, color=WHITE)

    set_box_geometry(s2.shapes[0], left=0.52, top=1.20, width=6.05, height=0.45)
    set_single_text(s2.shapes[0], "Актуальность тематики ВКР (проекта) и ожидаемые результаты", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s2.shapes[2], left=0.52, top=1.68, width=6.05, height=2.45)
    add_bullets(s2.shapes[2], [
        ("Высокий порог входа в вузах и МСП: ", "коммерческие коботы (500 тыс.–2+ млн ₽) и закрытые учебные комплексы (~353 тыс. ₽) недоступны для массовых лабораторий и представляют собой «чёрный ящик»."),
        ("Сложность переналадки: ", "традиционное программирование траекторий требует профильных интеграторов при каждой смене детали."),
        ("Ожидаемый результат: ", "открытый 6-DOF комплекс себестоимостью ~14,5 тыс. ₽ (двурукая ячейка с 3 камерами ~58 тыс. ₽) и ПО RoboStudio V9, сокращающее цикл обучения ИИ-политики до 1 занятия (45 мин)."),
    ], size_pt=10.8, space_after_pt=4)

    set_box_geometry(s2.shapes[1], left=6.80, top=1.20, width=6.00, height=0.45)
    set_single_text(s2.shapes[1], "Соответствие приоритетам СНТР РФ (Указ Президента № 145)", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s2.shapes[3], left=6.80, top=1.68, width=6.00, height=2.45)
    add_bullets(s2.shapes[3], [
        ("Повышение уровня инженерного образования (СНТР РФ): ", "сквозной учебный стенд полного цикла — от CAD и 3D-печати (PETG) до схемотехники KiCad, микроконтроллеров и Physical AI."),
        ("Интеллектуальные автономные системы и технологии ИИ (Указ № 529): ", "локальное имитационное обучение (ACT / Diffusion) и компьютерное зрение без зависимости от зарубежных облаков."),
        ("Технологический суверенитет и импортозамещение: ", "модульная отечественная архитектура для подготовки кадров и гибкой автоматизации малых серий."),
    ], size_pt=10.8, space_after_pt=4)

    add_framed_image(
        s2, IMG_DIR / "01_real_arm_hero_v3.png",
        box_left=0.52, box_top=4.22, box_w=6.05, box_h=2.70,
        caption="Рис. 1. 3D-модель 6-DOF манипулятора Robo I (узлы J1–J6 и рабочий захват)"
    )
    add_framed_image(
        s2, IMG_DIR / "05_leader_follower_3cams.png",
        box_left=6.80, box_top=4.22, box_w=6.00, box_h=2.70,
        caption="Рис. 2. Реальный лабораторный прототип: система Leader–Follower и рабочая зона"
    )

    # =========================================================================
    # SLIDE 3: НОВИЗНА И ПРАКТИЧЕСКАЯ ЗНАЧИМОСТЬ
    # =========================================================================
    s3 = prs.slides[2]
    set_single_text(s3.shapes[4], "Новизна и практическая значимость", size_pt=23, bold=True, color=WHITE)

    set_box_geometry(s3.shapes[0], left=0.52, top=1.20, width=6.05, height=0.45)
    set_single_text(s3.shapes[0], "Новизна планируемых результатов проекта", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s3.shapes[2], left=0.52, top=1.68, width=6.05, height=2.50)
    add_bullets(s3.shapes[2], [
        ("Гибридная схема Leader–Follower: ", "задающий манипулятор на бесконтактных 12-битных магнитных энкодерах AS5600 (ESP32-C3, 100 Гц) без трения и люфта + исполнительный 6-DOF на шине Feetech STS3215 (1 Мбод)."),
        ("Собственная схемотехника и драйвер LeRobot: ", "печатная плата питания и управления V4 (KiCad, ESP32-S3, 5V/8A, LC-фильтры) и плагин lerobot_teleoperator_esp32_leader."),
        ("Адаптивная стабилизация и калибровка: ", "комбинированный фильтр OneEuro + EMA (ограничение шага 45 тиков/цикл) и калибровка относительного нуля в 1 клик."),
    ], size_pt=10.8, space_after_pt=4)

    set_box_geometry(s3.shapes[1], left=6.80, top=1.20, width=6.00, height=0.45)
    set_single_text(s3.shapes[1], "Масштаб и практическая значимость результатов", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s3.shapes[3], left=6.80, top=1.68, width=6.00, height=2.50)
    add_bullets(s3.shapes[3], [
        ("Массовое оснащение вузов и СПО: ", "10 двуруких ИИ-станций по стоимости 1 закрытого промышленного кобота; прозрачный практикум без скрытых проприетарных модулей."),
        ("Индустрия и гибкая переналадка: ", "обучение операциям «показом» без написания кода (No-Code Imitation Learning); удалённое управление через кластер Raspberry Pi в RoboStudio V9."),
        ("Социальная и медицинская сфера: ", "адаптация 6-DOF узла под ассистивные человеко-машинные интерфейсы для реабилитации (подтверждено письмом партнёра)."),
    ], size_pt=10.8, space_after_pt=4)

    add_framed_image(
        s3, IMG_DIR / "03_leader_encoder_macro.png",
        box_left=0.52, box_top=4.24, box_w=6.05, box_h=2.68,
        caption="Рис. 3. Магнитный энкодер AS5600 (12 бит) внутри шарнира задающего манипулятора"
    )
    add_framed_image(
        s3, IMG_DIR / "04_power_pcb_architecture.png",
        box_left=6.80, box_top=4.24, box_w=6.00, box_h=2.68,
        caption="Рис. 4. 3D-модель авторской печатной платы V4 (ESP32-S3 + Buck 5V/8A) в KiCad"
    )

    # =========================================================================
    # SLIDE 4: ОСНОВНАЯ ЧАСТЬ (ИНЖЕНЕРНОЕ РЕШЕНИЕ И СРАВНЕНИЕ С АНАЛОГАМИ)
    # =========================================================================
    s4 = prs.slides[3]
    set_single_text(s4.shapes[1], "Инженерное решение и сравнение с аналогами", size_pt=23, bold=True, color=WHITE)

    set_box_geometry(s4.shapes[0], left=0.52, top=1.18, width=6.25, height=0.42)
    set_single_text(s4.shapes[0], "Суть технического решения (УГТ 3–4) и анализ аналогов", size_pt=14, bold=True, color=VIK_BLUE)

    # Remove old placeholder instruction box (Shape 2) text and reuse its position cleanly
    set_box_geometry(s4.shapes[2], left=0.52, top=1.62, width=6.25, height=2.25)
    add_bullets(s4.shapes[2], [
        ("Проблема и цель: ", "преодолеть дороговизну и закрытость существующих роботов, создав открытый 6-DOF комплекс с локальным ИИ-обучением."),
        ("Механика и электроника: ", "разборные узлы (PETG / CF-PETG), контроллер ESP32-C3 + 6×AS5600, исполнительные сервоприводы STS3215, своя плата V4 (ESP32-S3)."),
        ("Техническое зрение и ПО RoboStudio V9: ", "синхронизация 3 камер (Top / Wrist / Front, MJPG 30 FPS), Zero-Lag телеуправление, ID-программатор, обучение ACT / Diffusion (LeRobot) и удалённый кластер Raspberry Pi."),
    ], size_pt=10.3, space_after_pt=3.5)

    # Comparison Table on bottom-left of Slide 4
    rows, cols = 5, 4
    tbl_shape = s4.shapes.add_table(rows, cols, Inches(0.52), Inches(3.92), Inches(6.25), Inches(2.90))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(1.55)
    tbl.columns[1].width = Inches(1.25)
    tbl.columns[2].width = Inches(0.75)
    tbl.columns[3].width = Inches(2.70)

    table_data = [
        ["Комплекс", "Цена", "Оси", "Архитектура и ИИ"],
        ["Robo I (Наш проект)", "14,5–58 тыс. ₽", "6 DOF", "Полностью открытая (KiCad/CAD) + ACT 3 кам."],
        ["Dobot Magician", "~352,8 тыс. ₽", "4 DOF", "Закрытая («чёрный ящик»), блочное ПО"],
        ["SO-ARM101 (Базовый)", "32–55 тыс. ₽", "6 DOF", "Без авторской платы V4 и кластер-ПО"],
        ["РОББО / R:ED", "65–100 тыс. ₽", "4–5", "Закрытая; нет имитационного ИИ"],
    ]

    for r_idx, row_vals in enumerate(table_data):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = VIK_BLUE
            elif r_idx == 1:
                cell.fill.fore_color.rgb = HIGHLIGHT_ROW
            elif r_idx % 2 == 0:
                cell.fill.fore_color.rgb = SOFT_BG
            else:
                cell.fill.fore_color.rgb = WHITE

            tf = cell.text_frame
            clear_text_frame(tf)
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_idx in (1, 2) else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = val
            run.font.name = FONT_MAIN
            run.font.size = Pt(9.6 if r_idx > 0 else 10.2)
            run.font.bold = (r_idx == 0 or (r_idx == 1 and c_idx == 0))
            run.font.color.rgb = WHITE if r_idx == 0 else (VIK_BLUE if r_idx == 1 else DARK_TEXT)

    # Right column on Slide 4: Exploded 3D + RoboStudio Live UI
    add_framed_image(
        s4, IMG_DIR / "Robo_I_Arm_3D_Exploded_Clean.png",
        box_left=6.95, box_top=1.22, box_w=5.85, box_h=2.78,
        caption="Рис. 5. Разнесённая 3D-конструкция модульного манипулятора и приводов"
    )
    add_framed_image(
        s4, IMG_DIR / "06_studio_v72_real_ui.png",
        box_left=6.95, box_top=4.12, box_w=5.85, box_h=2.78,
        caption="Рис. 6. ПО RoboStudio: 12-бит телеуправление, калибровка и контроль осей"
    )

    # =========================================================================
    # SLIDE 5: ПЛАН-ГРАФИК И ПРИВЛЕКАЕМЫЕ РЕСУРСЫ (3 КОЛОНКИ)
    # =========================================================================
    s5 = prs.slides[4]
    set_single_text(s5.shapes[6], "План-график и привлекаемые ресурсы", size_pt=23, bold=True, color=WHITE)

    set_box_geometry(s5.shapes[0], left=0.48, top=1.22, width=4.00, height=0.45)
    set_single_text(s5.shapes[0], "План-график реализации проекта", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s5.shapes[1], left=0.48, top=1.74, width=4.00, height=5.10)
    add_bullets(s5.shapes[1], [
        ("Этап 1 (дек. 2026 – янв. 2027): ", "финализация кластерного модуля Raspberry Pi в RoboStudio V9, доработка корпуса и ревизии платы V4, запись верифицированного датасета (50+ эпизодов)."),
        ("Этап 2 (фев. – апр. 2027, Полуфинал ВИК): ", "акселерация на базе индустриальных партнёров и преддипломная практика; отработка автономной политики ACT / Diffusion по 3 камерам на целевых деталях (выход на УГТ 5)."),
        ("Этап 3 (май – июнь 2027, Финал ВИК и ВКР): ", "разработка лабораторного практикума для вузов, подача заявки на свидетельство ЭВМ (РИД), защита ВКР и подготовка пилотной партии."),
    ], size_pt=11.0, space_after_pt=8)

    set_box_geometry(s5.shapes[2], left=4.68, top=1.22, width=3.95, height=0.45)
    set_single_text(s5.shapes[2], "Привлекаемые ресурсы", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s5.shapes[3], left=4.68, top=1.74, width=3.95, height=5.10)
    add_bullets(s5.shapes[3], [
        ("Лабораторная база вуза: ", "инфраструктура кафедры ИКТ НИТУ МИСИС (3D-принтеры PETG / CF-PETG, паяльные станции, измерительные приборы)."),
        ("Аппаратный макет (УГТ 3–4): ", "действующий стенд Leader (ESP32-C3 + AS5600) и Follower (6×STS3215), плата V4, 3 камеры, кластер Raspberry Pi."),
        ("Вычисления и ПО: ", "рабочая станция с GPU (CUDA / PyTorch), фреймворк LeRobot, САПР, KiCad, PlatformIO."),
        ("Стартовый задел: ", "результаты гранта прошлого года, сформированная кодовая база и документация."),
    ], size_pt=11.0, space_after_pt=8)

    set_box_geometry(s5.shapes[4], left=8.85, top=1.20, width=4.00, height=0.95)
    set_single_text(
        s5.shapes[4],
        "Организации для акселерации и внедрения проекта",
        size_pt=14, bold=True, color=VIK_BLUE
    )

    set_box_geometry(s5.shapes[5], left=8.85, top=2.15, width=4.00, height=4.70)
    add_bullets(s5.shapes[5], [
        ("ООО «ЭСКПМ ИНЖИНИРИНГ» ", "(г. Санкт-Петербург, ИНН 7813690762) — официальное письмо о заинтересованности: апробация комплекса для автоматизации операций, прототипирования и обучения кадров."),
        ("ООО «АЕРИС» ", "(ИНН 2624037848) — официальное письмо о заинтересованности: испытания манипулятора в составе ассистивных и реабилитационных комплексов."),
        ("НИТУ МИСИС (кафедра ИКТ ИКН): ", "опорная учебно-научная площадка для внедрения лабораторных стендов."),
        ("Отраслевой трек ВИК: ", "готовность к доработке проекта на площадках промышленных партнёров конкурса."),
    ], size_pt=10.8, space_after_pt=7)

    # =========================================================================
    # SLIDE 6: ДОСТИЖЕНИЯ
    # =========================================================================
    s6 = prs.slides[5]
    set_single_text(s6.shapes[2], "Достижения", size_pt=23, bold=True, color=WHITE)

    set_box_geometry(s6.shapes[0], left=0.52, top=1.20, width=6.15, height=0.45)
    set_single_text(s6.shapes[0], "Достижения и научно-технический задел (УГТ 3–4)", size_pt=14, bold=True, color=VIK_BLUE)

    set_box_geometry(s6.shapes[1], left=0.52, top=1.68, width=6.15, height=5.20)
    add_bullets(s6.shapes[1], [
        ("Текущий уровень готовности — УГТ 3–4 (TRL 3–4): ", "создан действующий стенд и подтверждена воспроизводимость телеуправления и автономного захвата."),
        ("Аппаратная реализация: ", "изготовлены 6-DOF манипулятор (Follower) и бесконтактный задающий манипулятор (Leader ESP32-C3 + AS5600); спроектирована плата V4 в KiCad."),
        ("Программный комплекс RoboStudio V9: ", "реализованы 100 Гц телеуправление, ID-программатор, конвейер LeRobot (ACT/Diffusion) и модуль управления Raspberry Pi."),
        ("Грантовая и индустриальная верификация: ", "победа в студенческом грантовом конкурсе прошлого года; получены 2 письма о заинтересованности (ООО «ЭСКПМ ИНЖИНИРИНГ», ООО «АЕРИС») и справка НИТУ МИСИС."),
        ("Интеллектуальная собственность и публикации (статус): ", "патенты, свидетельства на ПО и статьи ВАК в настоящее время отсутствуют; в I–II кв. 2027 г. запланирована регистрация программы для ЭВМ (Роспатент) и публикация результатов ВКР."),
    ], size_pt=10.6, space_after_pt=5.5)

    # Right visuals on Slide 6: LeRobot Tab + Real Top & Wrist Camera Frames
    add_framed_image(
        s6, IMG_DIR / "06_studio_v72_lerobot_tab.png",
        box_left=6.88, box_top=1.22, box_w=5.95, box_h=2.95,
        caption="Рис. 7. Модуль LeRobot в ПО RoboStudio: запись датасета, обучение ACT и запуск политики"
    )
    add_framed_image(
        s6, IMG_DIR / "real_cam_top_cube.png",
        box_left=6.88, box_top=4.32, box_w=2.90, box_h=2.55,
        caption="Рис. 8а. Верхняя камера (Top Cam)"
    )
    add_framed_image(
        s6, IMG_DIR / "real_cam_wrist.png",
        box_left=9.93, box_top=4.32, box_w=2.90, box_h=2.55,
        caption="Рис. 8б. Камера запястья (Wrist Cam)"
    )

    # =========================================================================
    # SLIDE 7: ЗАКЛЮЧЕНИЕ И ВЫВОДЫ
    # =========================================================================
    s7 = prs.slides[6]
    set_single_text(s7.shapes[1], "Заключение и выводы", size_pt=23, bold=True, color=WHITE)

    set_box_geometry(s7.shapes[0], left=0.52, top=1.20, width=6.10, height=0.45)
    set_single_text(s7.shapes[0], "Ключевые выводы и вектор дальнейшего развития", size_pt=14, bold=True, color=VIK_BLUE)

    body7 = s7.shapes.add_textbox(Inches(0.52), Inches(1.74), Inches(6.10), Inches(5.10))
    add_bullets(body7, [
        ("1. Создан целостный аппаратно-программный комплекс (УГТ 3–4): ", "объединены модульная 6-осевая механика, авторская электроника (плата V4 KiCad, энкодеры AS5600) и ПО RoboStudio V9 с поддержкой ИИ (LeRobot ACT/Diffusion) и кластера Raspberry Pi."),
        ("2. Достигнуто снижение стоимости в 6–10 раз: ", "себестоимость комплекса (14,5–58 тыс. ₽) открывает возможность массового оснащения лабораторий вузов, ПИШ и колледжей без привязки к закрытым зарубежным решениям."),
        ("3. Практическая готовность к внедрению: ", "поддержка ООО «ЭСКПМ ИНЖИНИРИНГ» и ООО «АЕРИС» подтверждает востребованность системы как в обучении кадров и автоматизации операций, так и в ассистивной робототехнике."),
        ("4. Перспектива масштабирования (УГТ 5–6): ", "переход к промышленным модификациям (Stepper / BLDC FOC) и комплектам интеллектуального ретрофита (Smart Retrofit) для модернизации действующего оборудования."),
    ], size_pt=11.0, space_after_pt=8)

    add_framed_image(
        s7, IMG_DIR / "Robo_I_Arm_3D_Clean.png",
        box_left=6.82, box_top=1.35, box_w=5.98, box_h=5.35,
        caption="Рис. 9. Итоговая архитектура модульной робототехнической платформы Robo I (6-DOF)"
    )

    # =========================================================================
    # SLIDE 8: ПОСЛЕДНЯЯ СТРАНИЦА
    # =========================================================================
    s8 = prs.slides[7]
    # Shapes: 0='БЛАГОДАРЮ ЗА ВНИМАНИЕ!', 1=Тема, 2=ФИО, 3=Вуз, 4='2026 год', 5='ВИК', 6=Уровень, 7=Курс
    set_box_geometry(s8.shapes[1], left=0.88, top=1.35, width=5.95, height=1.85)
    set_single_text(s8.shapes[1], PROJECT_TITLE, size_pt=16.5, bold=True, color=WHITE)

    set_box_geometry(s8.shapes[2], left=0.88, top=3.45, width=5.95, height=0.42)
    set_single_text(s8.shapes[2], AUTHOR_NAME, size_pt=17, bold=True, color=WHITE)

    set_box_geometry(s8.shapes[3], left=0.88, top=3.95, width=5.95, height=0.40)
    set_single_text(s8.shapes[3], UNIVERSITY, size_pt=15, bold=False, color=WHITE)

    set_box_geometry(s8.shapes[7], left=0.88, top=5.82, width=5.95, height=0.38)
    set_single_text(s8.shapes[7], COURSE, size_pt=15, bold=False, color=WHITE)

    set_box_geometry(s8.shapes[6], left=0.88, top=6.24, width=6.20, height=0.38)
    set_single_text(s8.shapes[6], DEGREE, size_pt=15, bold=False, color=WHITE)

    prs.save(str(OUT_PPTX))
    print(f"Saved PPTX: {OUT_PPTX} ({OUT_PPTX.stat().st_size} bytes)")


def export_pdf_and_preview():
    powerpoint = win32com.client.Dispatch("PowerPoint.Application")
    # Note: Keep Visible = 1 or default without hiding if Office blocks headless Window=0
    presentation = powerpoint.Presentations.Open(str(OUT_PPTX), WithWindow=False)
    try:
        # 32 = ppSaveAsPDF
        presentation.SaveAs(str(OUT_PDF), 32)
        print(f"Saved PDF:  {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")
    finally:
        presentation.Close()
        powerpoint.Quit()


if __name__ == "__main__":
    build_presentation()
    export_pdf_and_preview()
