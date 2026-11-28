# -*- coding: utf-8 -*-
"""
Executive Market Analysis, Strategic Positioning & Grant Readiness Report
for Foundation for Assistance to Small Innovative Enterprises (ФСИ)
Program: «Студенческий стартап» (1,000,000 RUB) - Wave 8 (2026)
"""

import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register Fonts
FONT_REGULAR = 'Arial'
FONT_BOLD = 'Arial-Bold'
FONT_ITALIC = 'Arial-Italic'
FONT_BOLDITALIC = 'Arial-BoldItalic'

pdfmetrics.registerFont(TTFont(FONT_REGULAR, r'C:\Windows\Fonts\arial.ttf'))
pdfmetrics.registerFont(TTFont(FONT_BOLD, r'C:\Windows\Fonts\arialbd.ttf'))
pdfmetrics.registerFont(TTFont(FONT_ITALIC, r'C:\Windows\Fonts\ariali.ttf'))
pdfmetrics.registerFont(TTFont(FONT_BOLDITALIC, r'C:\Windows\Fonts\arialbi.ttf'))

# Numbered Canvas for Two-Pass Page Numbering
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        
        # Omit header and footer on cover page (Page 1)
        if self._pageNumber > 1:
            # Running Header
            self.setFont(FONT_REGULAR, 8)
            self.setFillColor(colors.HexColor('#4A5568'))
            self.drawString(36, A4[1] - 25, 'ФСИ «Студенческий стартап» | Стратегический отчет и рыночный анализ')
            self.drawRightString(A4[0] - 36, A4[1] - 25, '8-я очередь 2026 г. | Конфиденциально')
            self.setStrokeColor(colors.HexColor('#CBD5E0'))
            self.setLineWidth(0.5)
            self.line(36, A4[1] - 28, A4[0] - 36, A4[1] - 28)
            
            # Running Footer
            self.setFont(FONT_REGULAR, 8)
            self.setFillColor(colors.HexColor('#718096'))
            self.drawString(36, 22, 'Проект: Учебно-лабораторный комплекс робота-манипулятора с локальным ИИ')
            page_text = f'Страница {self._pageNumber} из {page_count}'
            self.drawRightString(A4[0] - 36, 22, page_text)
            self.setStrokeColor(colors.HexColor('#CBD5E0'))
            self.setLineWidth(0.5)
            self.line(36, 32, A4[0] - 36, 32)
            
        self.restoreState()

def build_pdf(filename):
    margin = 36 # 0.5 inch
    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin + 6,
        bottomMargin=margin + 6
    )
    
    usable_width = A4[0] - 2 * margin # 523.27 pt
    
    # Styles
    styles = getSampleStyleSheet()
    
    c_primary = colors.HexColor('#1A365D')    # Navy
    c_secondary = colors.HexColor('#2B6CB0')  # Slate Blue
    c_accent = colors.HexColor('#2C7A7B')     # Teal
    c_dark = colors.HexColor('#2D3748')       # Charcoal text
    c_light_bg = colors.HexColor('#F7FAFC')
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=20,
        leading=24,
        textColor=c_primary,
        alignment=0, # Left
        spaceAfter=8
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=12,
        leading=16,
        textColor=c_secondary,
        alignment=0,
        spaceAfter=15
    )
    
    meta_style = ParagraphStyle(
        'DocMeta',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#4A5568')
    )
    
    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=14,
        leading=18,
        textColor=c_primary,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=11,
        leading=15,
        textColor=c_secondary,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=9,
        leading=13,
        textColor=c_dark,
        spaceAfter=6
    )
    
    body_bold = ParagraphStyle(
        'BodyDarkBold',
        parent=body_style,
        fontName=FONT_BOLD
    )
    
    bullet_style = ParagraphStyle(
        'BulletDark',
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=3
    )
    
    callout_style = ParagraphStyle(
        'CalloutText',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#1A365D')
    )
    
    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8,
        leading=10.5,
        textColor=c_dark
    )
    
    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=table_cell,
        fontName=FONT_BOLD
    )
    
    table_hdr = ParagraphStyle(
        'TableHdr',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=8,
        leading=10.5,
        textColor=colors.white,
        alignment=1 # Center
    )
    
    story = []
    
    # =========================================================================
    # COVER / HEADER BLOCK
    # =========================================================================
    story.append(Paragraph("КОМПЛЕКСНЫЙ АНАЛИТИЧЕСКИЙ ОТЧЕТ И СТРАТЕГИЯ ПОДАЧИ ЗАЯВКИ", title_style))
    story.append(Paragraph("<b>Программа «Студенческий стартап» (Фонд содействия инновациям — ФСИ, 1 000 000 руб.)</b><br/>"
                           "Проект: Отечественная образовательная робототехническая платформа манипуляционного типа "
                           "с локальным искусственным интеллектом, телеуправлением и открытой схемотехникой", subtitle_style))
    
    # Meta Box
    meta_table_data = [
        [
            Paragraph("<b>Целевой грант:</b> ФСИ «Студенческий стартап» (8-я очередь, 2026 г.)<br/>"
                      "<b>Объем финансирования:</b> 1 000 000 рублей (100% безвозмездный грант)<br/>"
                      "<b>Срок реализации НИОКР:</b> 12 месяцев (2 этапа по 6 мес.)", meta_style),
            Paragraph("<b>Крайний срок подачи:</b> 01 декабря 2026 г. до 10:00 (МСК)<br/>"
                      "<b>Рекомендуемое направление:</b> Н4 (Новые приборы и технологии)<br/>"
                      "<b>Статус разработки:</b> Действующий MVP (Robo_I Studio V6 + ESP32/STS3215)", meta_style)
        ]
    ]
    meta_table = Table(meta_table_data, colWidths=[usable_width*0.5, usable_width*0.5])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EDF2F7')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=4, spaceAfter=10))
    
    # =========================================================================
    # EXECUTIVE SUMMARY & CONTEXT
    # =========================================================================
    story.append(Paragraph("Вводная справка и единый источник правды (Single Source of Truth)", h1_style))
    story.append(Paragraph(
        "Настоящий отчет консолидирует результаты актуальных кабинетных и натурных исследований рынка "
        "образовательной робототехники Российской Федерации, нормативно-правовой базы программ Фонда содействия "
        "инновациям (ФСИ) и реального инженерно-технического состояния программно-аппаратного комплекса "
        "манипулятора. Все ранее составленные черновые материалы, содержащие устаревшие или противоречивые "
        "сведения (включая использование контроллеров RP2040 вместо ESP32-C3, 5-осевые конфигурации вместо 6 DOF, "
        "а также завышенные финансовые гипотезы первого года), <b>официально аннулированы и заменены</b> на "
        "проверенную архитектуру, реализованную в физическом стенде и управляющем ПО <b>Robo_I Studio V6</b>.",
        body_style
    ))
    story.append(Paragraph(
        "<b>Ключевое позиционирование:</b> В отличие от закрытых коммерческих конструкторов (РОББО, R:ED) или "
        "дорогостоящих импортных манипуляторов (Dobot Magician за 350+ тыс. руб.), проект предлагает "
        "<b>прозрачный отечественный учебно-лабораторный комплекс полного инженерного цикла</b>. "
        "Учащийся осваивает сквозную цепочку: от 3D-моделирования звеньев и трассировки схемотехники питания "
        "в KiCad до низкоуровневого программирования шины сервоприводов и локального обучения нейросетевых "
        "политик (Imitation Learning / ACT) без использования зарубежных облачных сервисов.",
        body_style
    ))
    
    # Callout Box: Reality check
    callout_data = [[
        Paragraph("<b>Инженерный факт разработки (Status Quo):</b><br/>"
                  "• <b>Аппаратная часть:</b> Биманипуляционная пара Master-Follower. Ведущий манипулятор (Leader) "
                  "построен на микроконтроллере <b>ESP32-C3</b> с 6 магнитными энкодерами <b>AS5600</b> (12-битное разрешение 0..4095, "
                  "бесконечный анвраппинг фазы, адаптивный фильтр 1€, диагностика магнитов по COM-порту). "
                  "Ведомый манипулятор (Follower) оснащен высокоточечными шинными сервоприводами <b>Feetech STS3215</b> (1 Мбод) "
                  "с аппаратным контролем температуры, тока и перегрузки.<br/>"
                  "• <b>Программная часть (Robo_I Studio V6):</b> Полностью локальное ПО на Python/CustomTkinter. Поддержка "
                  "до 4 манипуляторов одновременно, относительная калибровка смещений без сброса энкодеров, двухкамерная "
                  "система технического зрения (Top + Wrist камеры), запись датасетов телеуправления и инференс легковесных моделей ACT.", callout_style)
    ]]
    callout_table = Table(callout_data, colWidths=[usable_width])
    callout_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EBF8FF')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#3182CE')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(callout_table)
    story.append(Spacer(1, 10))
    
    # =========================================================================
    # SECTION 1: NAMING & LEGAL REGISTRATION
    # =========================================================================
    story.append(Paragraph("1. Пакет коммерческого нейминга и официальной регистрации", h1_style))
    story.append(Paragraph(
        "В соответствии с техническим заданием произведен полный отказ от использования брендов «РобоАй» и «ROBOI» "
        "как основного наименования. Сформирован пакет современных, охраноспособных кириллических брендов, "
        "соответствующих требованиям патентной чистоты, психологии восприятия в сфере EdTech/Robotics, "
        "а также правилам ст. 1473 Гражданского кодекса РФ.",
        body_style
    ))
    
    story.append(Paragraph("1.1. Пять вариантов коммерческого бренда линейки продуктов", h2_style))
    
    brands_data = [
        [Paragraph("Бренд", table_hdr), Paragraph("Смысловое позиционирование", table_hdr), Paragraph("Целевые сегменты", table_hdr), Paragraph("Патентно-доменная стратегия", table_hdr)],
        [
            Paragraph("<b>НейроМеханика</b><br/>(NeuroMechanics)", table_cell_bold),
            Paragraph("Синтез физической робототехники, классической мехатроники и локальных нейросетей (ACT/Imitation Learning). Звучит академично, солидно и высокотехнологично.", table_cell),
            Paragraph("ВУЗы, колледжи (СПО), научно-исследовательские лаборатории, передовые инж. школы (ПИШ).", table_cell),
            Paragraph("Свободны доменные вариации в зонах .ru / .рф. Отличная охраноспособность по 9 и 41 классам МКТУ.", table_cell)
        ],
        [
            Paragraph("<b>СинхроРоб</b><br/>(SynchroRob)", table_cell_bold),
            Paragraph("Прямое отражение биманипуляционной кинематики Leader-Follower (синхронное зеркалирование движений оператора и ведомой руки).", table_cell),
            Paragraph("Детские технопарки «Кванториум», центры «IT-куб», школы робототехники.", table_cell),
            Paragraph("Лаконичное, легко запоминающееся имя. Высокая различительная способность для товарного знака.", table_cell)
        ],
        [
            Paragraph("<b>Механиум</b><br/>(Mechanium)", table_cell_bold),
            Paragraph("Образовательный бренд полного инженерного цикла (механика + схемотехника + код). Формирует восприятие надежного 'конструкторского пространства'.", table_cell),
            Paragraph("Школьные кружки, кванториумы, частные образовательные франшизы, DIY-мейкеры.", table_cell),
            Paragraph("Нейтральное международно понятное звучание с легкой кириллической адаптацией.", table_cell)
        ],
        [
            Paragraph("<b>ВекторБот</b><br/>(VectorBot)", table_cell_bold),
            Paragraph("Динамичное имя, подчеркивающее математический базис: траекторное управление, векторное пространство и алгоритмическую строгость.", table_cell),
            Paragraph("Школьные инженерные классы, олимпиадная робототехника, курсы программирования Python/C++.", table_cell),
            Paragraph("Удобно для создания линеек: ВекторБот Старт, ВекторБот Про, ВекторБот Дуо.", table_cell)
        ],
        [
            Paragraph("<b>КиберЗвено</b><br/>(CyberLink)", table_cell_bold),
            Paragraph("Исконно русское инженерное слово 'звено' (кинематическая пара звеньев робота) в сочетании с цифровой обратной связью (link).", table_cell),
            Paragraph("ВУЗы, приборостроительные направления, факультеты мехатроники и автоматизации.", table_cell),
            Paragraph("100% отечественная лексическая основа, идеальная для включения в реестры Минпромторга.", table_cell)
        ]
    ]
    t_brands = Table(brands_data, colWidths=[usable_width*0.18, usable_width*0.35, usable_width*0.25, usable_width*0.22])
    t_brands.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_brands)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("1.2. Три официальных наименования проекта для ФСИ («Наименование проекта»)", h2_style))
    story.append(Paragraph(
        "Наименование проекта в заявке на грант ФСИ подчиняется строгим канонам научно-технического стиля. "
        "Оно не должно содержать рекламных лозунгов, метафор или абстракций. Ниже представлены три канонических варианта:",
        body_style
    ))
    
    titles_p = [
        "<b>Вариант 1 (Рекомендуемый, направление Н4 — фокус на программно-аппаратный комплекс и ИИ):</b><br/>"
        "<i>«Разработка программно-аппаратного комплекса модульного 6-осевого учебного робота-манипулятора с обратной связью по положению и локальной системой имитационного машинного обучения»</i>.<br/>"
        "<u>Обоснование:</u> Отражает полную структуру проекта (железо + софт), фиксирует кинематику (6 осей), обратную связь (энкодеры AS5600 + телеметрия STS3215) и главную научно-техническую новизну (локальный ИИ / Imitation Learning).",
        
        "<b>Вариант 2 (Направление Н4 — фокус на биманипуляционную кинематику и прямое телеуправление):</b><br/>"
        "<i>«Разработка отечественного биманипуляционного робототехнического комплекса прямого телеуправления на базе абсолютных магнитных энкодеров и алгоритмов автономного воспроизведения траекторий»</i>.<br/>"
        "<u>Обоснование:</u> Делает сильный акцент на физическом взаимодействии Leader-Follower, импортозамещении и аппаратной точности энкодерного тракта.",
        
        "<b>Вариант 3 (Направление Н1/Н4 — фокус на универсальную платформу и модернизацию сторонних роботов):</b><br/>"
        "<i>«Разработка универсальной встраиваемой программно-аппаратной платформы интеллектуального управления сервоприводами и автономного обучения манипуляционных роботов без облачной зависимости»</i>.<br/>"
        "<u>Обоснование:</u> Подчеркивает масштабируемость технологии Smart Upgrade Module (модернизация дешевых сервоприводов) и полную независимость от зарубежной облачной инфраструктуры."
    ]
    for p_txt in titles_p:
        story.append(Paragraph(f"• {p_txt}", bullet_style))
        story.append(Spacer(1, 3))
        
    story.append(Paragraph("1.3. Пять юридически чистых наименований создаваемого ООО (ст. 1473 ГК РФ)", h2_style))
    story.append(Paragraph(
        "По правилам программы грантополучатель обязан зарегистрировать юридическое лицо (ООО) в течение 1 этапа. "
        "В соответствии со <b>ст. 1473 ГК РФ</b>, фирменное наименование должно быть на русском языке, не может "
        "содержать слова «Россия», «Российская Федерация» и производные от них (без спецраспоряжения Правительства РФ), "
        "а также наименования госорганов. Разработаны 5 юридически безупречных вариантов:",
        body_style
    ))
    
    ooo_data = [
        [Paragraph("Наименование ООО", table_hdr), Paragraph("Правовое обоснование и чистота по ст. 1473 ГК РФ", table_hdr), Paragraph("Имидж для контрагентов и ВУЗов", table_hdr)],
        [
            Paragraph("<b>ООО «Нейромеханика»</b>", table_cell_bold),
            Paragraph("Словосложение общеупотребимых терминов. Нет ограничений по ст. 1473 ГК РФ. Полная охраноспособность.", table_cell),
            Paragraph("Премиальный DeepTech-имидж. Идеально для участия в грантах, акселераторах и привлечения соинвестиций.", table_cell)
        ],
        [
            Paragraph("<b>ООО «Синхророботикс»</b>", table_cell_bold),
            Paragraph("Транслитерация признанного инженерного термина. Нет признаков монополизации чужих брендов.", table_cell),
            Paragraph("Современный технологический стартап международного уровня.", table_cell)
        ],
        [
            Paragraph("<b>ООО «Интеллектуальные Манипуляторы»</b>", table_cell_bold),
            Paragraph("Описательное словосочетание в строгом соответствии с нормами русского языка. Чистота по ст. 1473.", table_cell),
            Paragraph("Максимально прозрачно для бухгалтерии школ, колледжей и госзаказчиков по 44-ФЗ и 223-ФЗ.", table_cell)
        ],
        [
            Paragraph("<b>ООО «Киберзвено»</b>", table_cell_bold),
            Paragraph("Оригинальное лексическое сочетание. Нулевой риск совпадения с существующими товарными знаками.", table_cell),
            Paragraph("Лаконичное отечественное инженерное имя. Отлично подходит для включения в реестр Минпромторга.", table_cell)
        ],
        [
            Paragraph("<b>ООО «Мехатронные Обучающие Системы»</b><br/>(ООО «МОС»)", table_cell_bold),
            Paragraph("Классическое конструкторско-производственное наименование. Полная юридическая чистота.", table_cell),
            Paragraph("Традиционное академическое звучание. Вызывает максимальное доверие тендерных комитетов ВУЗов.", table_cell)
        ]
    ]
    t_ooo = Table(ooo_data, colWidths=[usable_width*0.25, usable_width*0.42, usable_width*0.33])
    t_ooo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_ooo)
    story.append(Spacer(1, 10))
    
    # =========================================================================
    # SECTION 2: FSI COMPETITION ANALYSIS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("2. Экспертиза требований конкурса «Студенческий стартап» (8-я очередь)", h1_style))
    story.append(Paragraph(
        "Конкурс «Студенческий стартап» реализуется Фондом содействия инновациям в рамках федерального проекта "
        "«Платформа университетского технологического предпринимательства». По состоянию на <b>ноябрь 2026 года</b> "
        "проводится <b>8-я очередь</b> отбора заявок.",
        body_style
    ))
    
    # Key Rules Grid
    rules_data = [
        [Paragraph("Параметр конкурса", table_hdr), Paragraph("Регламентное значение / Требование ФСИ", table_hdr), Paragraph("Практический комментарий для заявителя", table_hdr)],
        [
            Paragraph("<b>Сроки приема заявок</b>", table_cell_bold),
            Paragraph("С 29 октября 2026 г. до <b>10:00 (МСК) 01 декабря 2026 г.</b>", table_cell),
            Paragraph("Критический дедлайн. Сервер online.fasie.ru перегружен за 48 часов до закрытия. Подавать заявку строго заранее.", table_cell)
        ],
        [
            Paragraph("<b>Размер гранта</b>", table_cell_bold),
            Paragraph("<b>1 000 000 рублей</b> (безвозмездная субсидия)", table_cell),
            Paragraph("Выделяется на 12 месяцев. Средства перечисляются траншами на расчетный счет открытого заявителем ООО.", table_cell)
        ],
        [
            Paragraph("<b>Требования к заявителю</b>", table_cell_bold),
            Paragraph("Студент (бакалавриат, специалитет, магистратура, аспирантура) вуза РФ.", table_cell),
            Paragraph("Заявитель обязан быть гражданином РФ, не иметь незакрытых договоров гранта ФСИ и владеть >= 51% долей в ООО.", table_cell)
        ],
        [
            Paragraph("<b>Обязательства победителя</b>", table_cell_bold),
            Paragraph("1) Регистрация ООО (заявитель — гендиректор и владелец >50%).<br/>"
                      "2) Разработка сайта стартапа.<br/>"
                      "3) Регистрация РИД в Роспатенте (ПО для ЭВМ).<br/>"
                      "4) Научно-технический и финансовый отчеты.<br/>"
                      "5) Разработка бизнес-плана развития проекта.", table_cell),
            Paragraph("Все обязательства жестко регламентированы договором гранта. Невыполнение любого пункта влечет требование возврата средств.", table_cell)
        ]
    ]
    t_rules = Table(rules_data, colWidths=[usable_width*0.25, usable_width*0.4, usable_width*0.35])
    t_rules.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_rules)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("2.1. Сравнительный анализ направлений: Н1 («Цифровые технологии») vs Н4 («Новые приборы»)", h2_style))
    story.append(Paragraph(
        "Правильный выбор тематического лота определяет вероятность победы более чем на 40%. "
        "В таблице ниже приведено глубокое экспертное сопоставление двух релевантных направлений:",
        body_style
    ))
    
    lots_data = [
        [Paragraph("Критерий сравнения", table_hdr), Paragraph("Лот Н1: Цифровые технологии", table_hdr), Paragraph("Лот Н4: Новые приборы и инт. пр-во (РЕКОМЕНДУЕТСЯ)", table_hdr)],
        [
            Paragraph("<b>Специфика направления</b>", table_cell_bold),
            Paragraph("Чистое программное обеспечение, веб-платформы, мобильные приложения, облачные сервисы, алгоритмы ИИ.", table_cell),
            Paragraph("Аппаратные комплексы, мехатроника, приборостроение, роботы, сенсорика, станки и встраиваемые системы.", table_cell)
        ],
        [
            Paragraph("<b>Плотность конкуренции</b>", table_cell_bold),
            Paragraph("<b>Экстремально высокая (35–42% всех заявок в РФ).</b> Огромное число шаблонных мобильных приложений и чат-ботов.", table_cell),
            Paragraph("<b>Умеренная (15–20% заявок).</b> Барьер входа существенно выше из-за необходимости инженерных компетенций и схемотехники.", table_cell)
        ],
        [
            Paragraph("<b>Профиль экспертов ФСИ</b>", table_cell_bold),
            Paragraph("IT-специалисты, венчурные аналитики цифрового бизнеса. Очень придирчивы к архитектуре ПО и метрикам MAU/DAU.", table_cell),
            Paragraph("Главные конструкторы, профессора технических кафедр, специалисты по приборостроению и производству.", table_cell)
        ],
        [
            Paragraph("<b>Восприятие нашего проекта</b>", table_cell_bold),
            Paragraph("Проект воспринимается как 'очередной интерфейс управления'. Железная часть игнорируется или считается вторичной.", table_cell),
            Paragraph("<b>Эффект лидера:</b> Наличие готового железа (ESP32, Feetech, KiCad PCB, энкодеры AS5600) + собственный софт с ИИ ставит проект в топ-10%.", table_cell)
        ],
        [
            Paragraph("<b>Итоговый вердикт</b>", table_cell_bold),
            Paragraph("Рискованно. Риск утонуть среди сотен студенческих IT-проектов.", table_cell),
            Paragraph("<b>Однозначная рекомендация подавать по лоту Н4.</b> Максимальный проходной балл за научно-технический задел.", table_cell)
        ]
    ]
    t_lots = Table(lots_data, colWidths=[usable_width*0.22, usable_width*0.39, usable_width*0.39])
    t_lots.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_lots)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("2.2. Критерии оценки экспертами ФСИ и методика набора максимального балла", h2_style))
    story.append(Paragraph(
        "Каждая заявка проходит слепую экспертизу минимум двумя независимыми экспертами по шкале от 0 до 10 баллов по 3 блокам:",
        body_style
    ))
    
    crit_p = [
        "<b>1. Научно-технический уровень и новизна (Вес 0.35):</b> Эксперты оценивают, является ли продукт копией или "
        "обладает новизной. В нашей заявке новизна доказывается: (а) внедрением адаптивной фильтрации 1€ и фазового анвраппинга "
        "для магнитных энкодеров AS5600 на ESP32-C3; (б) архитектурой локального ACT (Action Chunking with Transformers) "
        "имитационного обучения на базе двухкамерного зрения без обращения к зарубежным API; (в) модульной открытой схемотехникой с LC-фильтрацией выбросов сервоприводов.",
        
        "<b>2. Перспективы коммерциализации (Вес 0.35):</b> Оценивается реалистичность бизнес-модели. "
        "Категорически запрещено указывать в плане 1-го года продажи сотен или тысяч роботов (типичная причина отказа 'нереалистичность бизнес-плана'). "
        "Мы заявляем <b>консервативный и обоснованный пилотный выпуск 25 комплектов</b> в 1-й год (пилотные внедрения в кружки и ВУЗы), "
        "что на 100% соответствует ресурсам студенческого гранта.",
        
        "<b>3. Квалификация команды и жизнеспособность плана (Вес 0.30):</b> Подтверждается наличием компетенций в САПР (3D CAD), "
        "трассировке печатных плат (KiCad), микроконтроллерах (C++/ESP-IDF) и машинном обучении (Python/PyTorch). "
        "Наличие рабочего ПО Robo_I Studio V6 дает максимальный балл за предварительный задел."
    ]
    for cp in crit_p:
        story.append(Paragraph(f"• {cp}", bullet_style))
        story.append(Spacer(1, 3))
        
    # =========================================================================
    # SECTION 3: MARKET & COMPETITOR ANALYSIS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("3. Анализ рынка образовательной робототехники РФ и конкурентной среды", h1_style))
    story.append(Paragraph(
        "Российский рынок образовательного оборудования переживает фундаментальную структурную перестройку, "
        "вызванную уходом западных вендоров (LEGO Education, Fischertechnik, VEX) и государственной директивой "
        "по достижению технологического суверенитета в области станкостроения и робототехники.",
        body_style
    ))
    
    story.append(Paragraph("3.1. Оценка объема целевого рынка (TAM / SAM / SOM) в Российской Федерации", h2_style))
    
    tam_data = [
        [Paragraph("Метрика", table_hdr), Paragraph("Объем (млн руб.)", table_hdr), Paragraph("Натуральный объем (ед.)", table_hdr), Paragraph("Методика расчета и источники данных", table_hdr)],
        [
            Paragraph("<b>TAM</b><br/>(Total Addressable Market)", table_cell_bold),
            Paragraph("<b>18 500 млн ₽</b><br/>(18.5 млрд руб.)", table_cell),
            Paragraph("≈ 120 000 образовательных наборов / мест", table_cell),
            Paragraph("Общий рынок оборудования для школьного и дополнительного инженерного образования в РФ (нацпроект 'Образование', оснащение 'Точек роста', 'Кванториумов' и инженерных классов).", table_cell)
        ],
        [
            Paragraph("<b>SAM</b><br/>(Serviceable Available Market)", table_cell_bold),
            Paragraph("<b>3 200 млн ₽</b><br/>(3.2 млрд руб.)", table_cell),
            Paragraph("≈ 35 000 манипуляторов и стендов", table_cell),
            Paragraph("Сегмент настольных роботов-манипуляторов, учебных роботизированных ячеек и стендов для ВУЗов (800+), колледжей СПО (3 500+), детских технопарков и сети частных школ робототехники.", table_cell)
        ],
        [
            Paragraph("<b>SOM (3 года)</b><br/>(Serviceable Obtainable Market)", table_cell_bold),
            Paragraph("<b>55.4 млн ₽</b><br/>(1.7% от SAM)", table_cell),
            Paragraph("≈ 615 комплектов суммарно за 3 года", table_cell),
            Paragraph("Реалистичная доля рынка компании: 25 комплектов (Год 1) + 140 комплектов (Год 2) + 450 комплектов (Год 3) при прямых и дистрибьюторских продажах в коммерческие и вузовские лаборатории.", table_cell)
        ]
    ]
    t_tam = Table(tam_data, colWidths=[usable_width*0.2, usable_width*0.2, usable_width*0.22, usable_width*0.38])
    t_tam.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_tam)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("3.2. Сравнительная матрица конкурентов на рынке РФ (с реальными ценами 2026 г.)", h2_style))
    story.append(Paragraph(
        "На основе актуального мониторинга российских дилеров, каталогов госзакупок и маркетплейсов "
        "составлена таблица сопоставления ключевых игроков сегмента манипуляционной робототехники:",
        body_style
    ))
    
    comp_data = [
        [Paragraph("Решение / Продукт", table_hdr), Paragraph("Розничная цена (РФ)", table_hdr), Paragraph("Степени свободы", table_hdr), Paragraph("Обратная связь / Сервоприводы", table_hdr), Paragraph("Имитационное обучение / ИИ", table_hdr), Paragraph("Открытость KiCad / Схемотехника", table_hdr)],
        [
            Paragraph("<b>Dobot Magician (EDU)</b><br/>(Китай, поставки в РФ)", table_cell_bold),
            Paragraph("352 800 ₽<br/>(через дилеров)", table_cell),
            Paragraph("4 DOF (SCARA-кинематика)", table_cell),
            Paragraph("Шаговые двигатели с энкодерами. Закрытый протокол.", table_cell),
            Paragraph("Ограниченно (только классическое зрение через сторонний ПК).", table_cell),
            Paragraph("<b>Полностью закрыто.</b> Литая плата, ремонт невозможен.", table_cell)
        ],
        [
            Paragraph("<b>SO-ARM100 / 101</b><br/>(LeRobot DIY / HuggingFace)", table_cell_bold),
            Paragraph("32 000–55 000 ₽ (1 шт)<br/>65 000–110 000 ₽ (пара)", table_cell),
            Paragraph("6 DOF", table_cell),
            Paragraph("Шинные сервоприводы STS3215. Высокая точность.", table_cell),
            Paragraph("Поддерживается LeRobot (требует мощный Linux-ПК и знание Git).", table_cell),
            Paragraph("Открытые 3D-модели, но нет учебной схемотехники и методичек.", table_cell)
        ],
        [
            Paragraph("<b>Waveshare RoArm-M2-S</b><br/>(Китай / Ozon / Supereyes)", table_cell_bold),
            Paragraph("34 869 ₽<br/>(в магазинах РФ)", table_cell),
            Paragraph("4 DOF", table_cell),
            Paragraph("Шинные сервоприводы ST3215, ESP32.", table_cell),
            Paragraph("Нет прямого Leader-Follower. Только веб-интерфейс и базовый ROS2.", table_cell),
            Paragraph("Схемотехника закрыта производителем, нет учебного курса KiCad.", table_cell)
        ],
        [
            Paragraph("<b>РОББО / R:ED</b><br/>(Отечественные наборы)", table_cell_bold),
            Paragraph("65 000–100 000 ₽<br/>(за базовый набор)", table_cell),
            Paragraph("0–2 DOF (колесные платформы)", table_cell),
            Paragraph("Обычные DC-моторы или простые аналоговые сервоприводы 180°.", table_cell),
            Paragraph("<b>Отсутствует.</b> Блочное программирование Scratch/Arduino.", table_cell),
            Paragraph("Модули расширения на готовых штырях, трассировка плат не изучается.", table_cell)
        ],
        [
            Paragraph("<b>НАШ ПРОЕКТ</b><br/>(НейроМеханика / СинхроРоб)", table_cell_bold),
            Paragraph("<b>14 500 ₽ (Single)</b><br/><b>58 000 ₽ (Dual-Arm AI)</b>", table_cell_bold),
            Paragraph("<b>6 DOF</b><br/>(промышленная кинематика)", table_cell_bold),
            Paragraph("<b>Гибрид:</b> Leader на магнитных AS5600 (12 бит), Follower на шине Feetech STS3215.", table_cell_bold),
            Paragraph("<b>100% локальное:</b> Robo_I Studio V6, двухкамерное зрение, автономный ACT-инференс.", table_cell_bold),
            Paragraph("<b>Полностью открыто:</b> учебные проекты KiCad, LC-фильтрация, доступная компонентная база РФ.", table_cell_bold)
        ]
    ]
    t_comp = Table(comp_data, colWidths=[usable_width*0.19, usable_width*0.17, usable_width*0.13, usable_width*0.18, usable_width*0.18, usable_width*0.15])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, c_light_bg]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#EBF8FF')), # Highlight our row
        ('BOX', (0,-1), (-1,-1), 1.5, colors.HexColor('#2B6CB0')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("3.3. Ключевые конкурентные преимущества и защита от копирования", h2_style))
    adv_points = [
        "<b>Ценовой барьер:</b> Стоимость базового манипулятора (14 500 руб.) в 2.5 раза ниже китайских аналогов и в 20+ раз ниже промышленных учебных роботов (Dobot).",
        "<b>Абсолютная автономность:</b> ПО Robo_I Studio V6 функционирует на 100% офлайн на стандартных ПК учащихся без необходимости доступа к серверам Hugging Face, OpenAI или облачным GPU.",
        "<b>Сквозное инженерное образование:</b> Студент видит реальные электрические схемы в KiCad, рассчитывает силовую шину питания (LM2596/MP1584), изучает помехоподавляющие LC-фильтры и настраивает регистры EEPROM сервоприводов.",
        "<b>Технологический ров (Moat):</b> Разработанная прошивка ESP32-C3 с 1€ адаптивным фильтром, устраняющим джиттер энкодеров AS5600, и относительная калибровка в студии обеспечивают прецизионное повторение движений оператора."
    ]
    for ap in adv_points:
        story.append(Paragraph(f"• {ap}", bullet_style))
        story.append(Spacer(1, 2))
        
    # =========================================================================
    # SECTION 4: TECHNICAL ARCHITECTURE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("4. Актуализированная техническая архитектура комплекса", h1_style))
    story.append(Paragraph(
        "На основе реального физического стенда и исходных кодов Robo_I Studio V6 зафиксирована "
        "двухуровневая программно-аппаратная архитектура комплекса:",
        body_style
    ))
    
    # Architecture table
    arch_data = [
        [Paragraph("Подсистема", table_hdr), Paragraph("Аппаратная реализация", table_hdr), Paragraph("Программный стек и алгоритмы", table_hdr), Paragraph("Образовательная ценность", table_hdr)],
        [
            Paragraph("<b>Ведущий манипулятор<br/>(Leader Arm)</b>", table_cell_bold),
            Paragraph("Облегченный кинематический каркас 6 DOF.<br/>"
                      "Микроконтроллер <b>ESP32-C3</b> (COM41).<br/>"
                      "6× магнитных энкодеров <b>AS5600</b> (I2C шина / опрос 115200 бод). Неодимовые магниты с контролем зазора.", table_cell),
            Paragraph("Прошивка на C++ (ESP-IDF/Arduino).<br/>"
                      "Адаптивный фильтр первого порядка (1€ Filter).<br/>"
                      "Непрерывный анвраппинг фазы (Continuous Angle Unwrapping) без упоров.<br/>"
                      "Диагностика поля (магниты: Норма / Далеко / Близко).", table_cell),
            Paragraph("Изучение магнитометрии, интерфейса I2C, подавления шумов измерений и обработки сигналов в реальном времени.", table_cell)
        ],
        [
            Paragraph("<b>Ведомый манипулятор<br/>(Follower Arm)</b>", table_cell_bold),
            Paragraph("Силовой каркас 6 DOF из ударопрочного PETG/ABS.<br/>"
                      "6× шинных сервоприводов <b>Feetech STS3215</b> (30 кг·см, металл. редуктор).<br/>"
                      "Линия полудуплексного UART (1 000 000 бод, COM42/COM43).", table_cell),
            Paragraph("Прямой протокол обмена FeetechBus.<br/>"
                      "Чтение телеметрии: позиция, нагрузка, скорость, температура, напряжение.<br/>"
                      "Аппаратное программирование угловых лимитов в EEPROM (защита от заклинивания).", table_cell),
            Paragraph("Изучение промышленной полудуплексной связи, силовой мехатроники, контуров ПИД-регулирования и тепловых защит.", table_cell)
        ],
        [
            Paragraph("<b>Силовая плата и питание<br/>(Power PCB)</b>", table_cell_bold),
            Paragraph("Входное напряжение: DC 8–12 В.<br/>"
                      "ШИМ-стабилизатор питания сервоприводов 5В (до 8А пикового тока).<br/>"
                      "LDO-стабилизатор 3.3В для логики.<br/>"
                      "LC-фильтр (дроссель + электролит 2200 мкФ + керамика 0.1 мкФ).<br/>"
                      "Топология 'звезда' для цепей GND.", table_cell),
            Paragraph("Аппаратная развязка силовых и логических цепей.<br/>"
                      "Предотвращение перезагрузок ESP32 при резком броске тока сервоприводов (Brown-out protection).<br/>"
                      "Защита от переполюсовки на MOSFET.", table_cell),
            Paragraph("Изучение проектирования печатных плат в KiCad, силовой электроники, импульсных преобразователей и подавления ЭМП.", table_cell)
        ],
        [
            Paragraph("<b>Студия управления<br/>(Robo_I Studio V6)</b>", table_cell_bold),
            Paragraph("Локальный ПК учащегося (Windows/Linux).<br/>"
                      "2× USB-камеры (Top Camera + Wrist Camera).<br/>"
                      "USB-UART адаптеры для шин сервоприводов и энкодеров.", table_cell),
            Paragraph("Стек Python 3.10+, CustomTkinter, OpenCV, PyTorch.<br/>"
                      "Относительная калибровка смещений (Relative Calibration).<br/>"
                      "Детекция целей: HSV Mask + Motion Contour + YOLO.<br/>"
                      "Политика ACT (Action Chunking with Transformers).<br/>"
                      "Встроенный программатор Servo ID Programmer.", table_cell),
            Paragraph("Изучение архитектуры десктопного ПО, многопоточности, компьютерного зрения, сбора датасетов и глубокого обучения.", table_cell)
        ]
    ]
    t_arch = Table(arch_data, colWidths=[usable_width*0.2, usable_width*0.27, usable_width*0.28, usable_width*0.25])
    t_arch.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_arch)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("4.1. Снятие противоречий с предыдущими проектными драфтами", h2_style))
    story.append(Paragraph(
        "В заявку ФСИ вносятся следующие строгие формулировки, исключающие замечания экспертов:<br/>"
        "1. <b>Отказ от RP2040 в пользу ESP32-C3:</b> ESP32-C3 обеспечивает превосходную тактовую частоту (160 МГц), "
        "аппаратную поддержку Wi-Fi/BLE (для будущей беспроводной телеметрии) и встроенный USB-Serial JTAG контроллер, "
        "что упрощает перепрошивку студентами без внешних программаторов.<br/>"
        "2. <b>Фиксация 6 степеней свободы:</b> В отличие от примитивных 4-DOF конструкций, только 6 DOF позволяют реализовать "
        "полный тензор ориентации схвата в трехмерном пространстве (X, Y, Z, Roll, Pitch, Yaw), что критически важно "
        "для обучения студентов индустриальным стандартам манипуляторов.<br/>"
        "3. <b>Отказ от облачного обучения:</b> Все модели машинного обучения обучаются локально на CPU/GPU компьютера школы, "
        "что гарантирует соответствие Федеральному закону № 152-ФЗ «О персональных данных» и исключает риски блокировок.",
        body_style
    ))
    
    # =========================================================================
    # SECTION 5: REGULATORY & GTM ROADMAP
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("5. Стратегия выхода на рынок (GTM) и нормативно-правовая база", h1_style))
    story.append(Paragraph(
        "Выход на рынок образовательного оборудования в РФ сопряжен с регуляторными барьерами. "
        "Ошибочная стратегия сертификации может привести к кассовому разрыву стартапа на первом году жизни. "
        "Ниже представлена юридически выверенная стратегия:",
        body_style
    ))
    
    story.append(Paragraph("5.1. Юридический статус: Обоснование неприменимости ТР ТС 008/2011 («О безопасности игрушек»)", h2_style))
    story.append(Paragraph(
        "Сертификация по 'детскому' техническому регламенту ТР ТС 008/2011 требует дорогостоящих токсикологических "
        "и клинических испытаний (от 150 000 до 300 000 руб. на каждую модель), что фатально для бюджета гранта в 1 млн руб.<br/>"
        "<b>Законное решение:</b> В соответствии с <b>пунктом 14 Приложения №1 к ТР ТС 008/2011</b>, изделия, "
        "предназначенные для использования в образовательном процессе под наблюдением взрослых в учебных заведениях, "
        "<b>не рассматриваются в качестве игрушек</b>, и действие данного регламента на них <b>НЕ распространяется</b>.",
        body_style
    ))
    
    story.append(Paragraph("5.2. Легальная схема подтверждения соответствия (ТР ТС 020/2011 + ТР ЕАЭС 037/2016)", h2_style))
    story.append(Paragraph(
        "Продукция выводится на рынок под наименованием: <i>«Оборудование учебно-лабораторное: робототехнический "
        "обучающий комплекс манипуляционного типа с программным управлением»</i>.<br/>"
        "• <b>Низковольтное оборудование (ТР ТС 004/2011):</b> Не применяется, так как рабочее напряжение комплекса составляет "
        "DC 12 В (регламент 004/2011 действует только при напряжении свыше 75 В постоянного тока). Комплектный адаптер питания "
        "220В->12В закупается у сертифицированных производителей с готовым сертификатом ЕАС.<br/>"
        "• <b>Электромагнитная совместимость (ТР ТС 020/2011) и RoHS (ТР ЕАЭС 037/2016):</b> Оформляется <b>Декларация "
        "о соответствии (ДС ЕАС)</b> на основании протокола испытаний аккредитованной лаборатории по схеме 1д/3д. "
        "Стоимость процедуры составляет всего <b>18 000 – 25 000 рублей</b>, что полностью укладывается в смету гранта.",
        body_style
    ))
    
    story.append(Paragraph("5.3. Поэтапная стратегия коммерциализации (GTM Roadmap)", h2_style))
    
    gtm_data = [
        [Paragraph("Этап / Период", table_hdr), Paragraph("Целевая аудитория и канал продаж", table_hdr), Paragraph("Правовой механизм закупки", table_hdr), Paragraph("Ключевые целевые метрики", table_hdr)],
        [
            Paragraph("<b>Этап 1: Пилотный<br/>(Месяцы 1–12)</b><br/>Период гранта ФСИ", table_cell_bold),
            Paragraph("Частные клубы робототехники, ЦМИТы, кафедры робототехники партнерских ВУЗов, преподаватели-энтузиасты.", table_cell),
            Paragraph("Прямые договоры купли-продажи с юрлицами и физлицами (B2B / B2C). Без тендерных ограничений.", table_cell),
            Paragraph("<b>25 комплектов</b> пилотной серии.<br/>CustDev-интервью, доработка методичек, получение 5 отзывов от ВУЗов.", table_cell)
        ],
        [
            Paragraph("<b>Этап 2: Университетский<br/>(Месяцы 13–24)</b><br/>Масштабирование", table_cell_bold),
            Paragraph("Инженерные факультеты ВУЗов, колледжи СПО, центры 'IT-куб', частные школы.", table_cell),
            Paragraph("Прямые малые закупки до 600 тыс. руб. по <b>п. 4 ч. 1 ст. 93 44-ФЗ</b> и договоры по 223-ФЗ без открытых аукционов.", table_cell),
            Paragraph("<b>140 комплектов</b>.<br/>Регистрация в Реестре отечественного ПО Минцифры (для софта Robo_I Studio).", table_cell)
        ],
        [
            Paragraph("<b>Этап 3: Институциональный<br/>(Месяцы 25–36)</b><br/>Госзаказ B2G", table_cell_bold),
            Paragraph("Муниципальные общеобразовательные школы, технопарки 'Кванториум', оснащение по нацпроектам.", table_cell),
            Paragraph("Открытые электронные аукционы по 44-ФЗ. Оснащение по Приказу Минпросвещения № 804.", table_cell),
            Paragraph("<b>450 комплектов/год</b>.<br/>Включение в Реестр российской промышленной продукции Минпромторга (ПП РФ № 719).", table_cell)
        ]
    ]
    t_gtm = Table(gtm_data, colWidths=[usable_width*0.22, usable_width*0.3, usable_width*0.28, usable_width*0.2])
    t_gtm.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_gtm)
    story.append(Spacer(1, 8))
    
    # =========================================================================
    # SECTION 6: UNIT ECONOMICS & 1M BUDGET
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("6. Юнит-экономика, финансовый план и смета гранта 1 000 000 руб.", h1_style))
    story.append(Paragraph(
        "В основу финансовой модели заложен принцип жесткого контроля себестоимости и высокой добавленной стоимости "
        "за счет собственного программного обеспечения и сквозных учебно-методических материалов.",
        body_style
    ))
    
    story.append(Paragraph("6.1. Юнит-экономика продуктовой линейки (Себестоимость BOM vs Розничная цена)", h2_style))
    
    unit_data = [
        [Paragraph("Продукт линейки", table_hdr), Paragraph("Комплектация и назначение", table_hdr), Paragraph("Себестоимость BOM (₽)", table_hdr), Paragraph("Целевая цена продажи (₽)", table_hdr), Paragraph("Валовая маржа (₽ / %)", table_hdr)],
        [
            Paragraph("<b>Entry Single Arm</b><br/>(Базовый манипулятор)", table_cell_bold),
            Paragraph("1 манипулятор 6-DOF, плата управления, блок питания 12В, базовое ПО.", table_cell),
            Paragraph("6 200 ₽", table_cell),
            Paragraph("<b>14 500 ₽</b>", table_cell_bold),
            Paragraph("8 300 ₽<br/><b>(57.2%)</b>", table_cell)
        ],
        [
            Paragraph("<b>Edu Arm Pro</b><br/>(Учебный Про 6-DOF)", table_cell_bold),
            Paragraph("1 манипулятор с усиленными сервоприводами Feetech, USB-камера, курс KiCad.", table_cell),
            Paragraph("12 400 ₽", table_cell),
            Paragraph("<b>28 500 ₽</b>", table_cell_bold),
            Paragraph("16 100 ₽<br/><b>(56.5%)</b>", table_cell)
        ],
        [
            Paragraph("<b>Dual-Arm AI Kit</b><br/>(Биманипулятор + ИИ)", table_cell_bold),
            Paragraph("Пара: Leader (ESP32+AS5600) + Follower (Feetech), 2 камеры, ПО с ACT-политикой.", table_cell),
            Paragraph("24 500 ₽", table_cell),
            Paragraph("<b>58 000 ₽</b>", table_cell_bold),
            Paragraph("33 500 ₽<br/><b>(57.8%)</b>", table_cell)
        ],
        [
            Paragraph("<b>Smart Upgrade Module</b><br/>(Модуль модернизации)", table_cell_bold),
            Paragraph("Комплект плат энкодеров AS5600 + контроллер + лицензия Robo_I Studio V6.", table_cell),
            Paragraph("2 800 ₽", table_cell),
            Paragraph("<b>8 900 ₽</b>", table_cell_bold),
            Paragraph("6 100 ₽<br/><b>(68.5%)</b>", table_cell)
        ]
    ]
    t_unit = Table(unit_data, colWidths=[usable_width*0.22, usable_width*0.32, usable_width*0.16, usable_width*0.16, usable_width*0.14])
    t_unit.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_unit)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("6.2. Консервативный трехлетний прогноз продаж и денежных потоков", h2_style))
    
    fin3_data = [
        [Paragraph("Показатель деятельности", table_hdr), Paragraph("Год 1 (Грант ФСИ)", table_hdr), Paragraph("Год 2 (Масштабирование)", table_hdr), Paragraph("Год 3 (Серийный выпуск)", table_hdr)],
        [
            Paragraph("<b>Продажи: Entry Single Arm (шт)</b>", table_cell_bold),
            Paragraph("10 шт (145 000 ₽)", table_cell),
            Paragraph("50 шт (725 000 ₽)", table_cell),
            Paragraph("150 шт (2 175 000 ₽)", table_cell)
        ],
        [
            Paragraph("<b>Продажи: Edu Arm Pro (шт)</b>", table_cell_bold),
            Paragraph("10 шт (285 000 ₽)", table_cell),
            Paragraph("50 шт (1 425 000 ₽)", table_cell),
            Paragraph("150 шт (4 275 000 ₽)", table_cell)
        ],
        [
            Paragraph("<b>Продажи: Dual-Arm AI Kit (шт)</b>", table_cell_bold),
            Paragraph("5 шт (290 000 ₽)", table_cell),
            Paragraph("30 шт (1 740 000 ₽)", table_cell),
            Paragraph("100 шт (5 800 000 ₽)", table_cell)
        ],
        [
            Paragraph("<b>Продажи: Smart Upgrade Module (шт)</b>", table_cell_bold),
            Paragraph("0 шт (R&D стадия)", table_cell),
            Paragraph("10 шт (89 000 ₽)", table_cell),
            Paragraph("50 шт (445 000 ₽)", table_cell)
        ],
        [
            Paragraph("<b>ИТОГО объем выпуска (шт)</b>", table_cell_bold),
            Paragraph("<b>25 комплектов</b>", table_cell_bold),
            Paragraph("<b>140 комплектов</b>", table_cell_bold),
            Paragraph("<b>450 комплектов</b>", table_cell_bold)
        ],
        [
            Paragraph("<b>Выручка от реализации</b>", table_cell_bold),
            Paragraph("<b>720 000 ₽</b>", table_cell),
            Paragraph("<b>3 979 000 ₽</b>", table_cell),
            Paragraph("<b>12 695 000 ₽</b>", table_cell)
        ],
        [
            Paragraph("<b>Грантовое финансирование ФСИ</b>", table_cell_bold),
            Paragraph("1 000 000 ₽", table_cell),
            Paragraph("0 ₽ (или Старт-1: 4 млн ₽)", table_cell),
            Paragraph("0 ₽ (коммерческий оборот)", table_cell)
        ],
        [
            Paragraph("<b>СУММАРНЫЙ ПРИТОК ДС</b>", table_cell_bold),
            Paragraph("<b>1 720 000 ₽</b>", table_cell_bold),
            Paragraph("<b>3 979 000 ₽</b>", table_cell_bold),
            Paragraph("<b>12 695 000 ₽</b>", table_cell_bold)
        ],
        [
            Paragraph("<b>Себестоимость продукции (BOM)</b>", table_cell_bold),
            Paragraph("308 500 ₽", table_cell),
            Paragraph("1 718 000 ₽", table_cell),
            Paragraph("5 435 000 ₽", table_cell)
        ],
        [
            Paragraph("<b>Операционные расходы (OPEX)</b>", table_cell_bold),
            Paragraph("940 000 ₽ (с учетом гранта)", table_cell),
            Paragraph("1 450 000 ₽", table_cell),
            Paragraph("3 800 000 ₽", table_cell)
        ],
        [
            Paragraph("<b>Чистая прибыль (EAT)</b>", table_cell_bold),
            Paragraph("<b>+471 500 ₽</b>", table_cell_bold),
            Paragraph("<b>+811 000 ₽</b>", table_cell_bold),
            Paragraph("<b>+3 460 000 ₽</b>", table_cell_bold)
        ]
    ]
    t_fin3 = Table(fin3_data, colWidths=[usable_width*0.35, usable_width*0.21, usable_width*0.22, usable_width*0.22])
    t_fin3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_fin3)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("6.3. Смета расходов средств гранта (1 000 000 руб.) в строгом соответствии с лимитами ФСИ", h2_style))
    story.append(Paragraph(
        "В соответствии с Положением о конкурсе «Студенческий стартап», расходы на привлечение сторонних организаций "
        "и соисполнителей (договоры подряда/услуг с юрлицами и ИП) <b>не могут превышать 25% (250 000 руб.)</b>. "
        "Смета составлена с соблюдением всех нормативов:",
        body_style
    ))
    
    smeta_data = [
        [Paragraph("Статья затрат по гранту ФСИ", table_hdr), Paragraph("Сумма (₽)", table_hdr), Paragraph("Доля (%)", table_hdr), Paragraph("Детальная расшифровка и экономическое обоснование", table_hdr)],
        [
            Paragraph("<b>1. Оплата труда</b><br/>(включая страховые взносы и НДФЛ)", table_cell_bold),
            Paragraph("<b>490 000 ₽</b>", table_cell_bold),
            Paragraph("49.0%", table_cell),
            Paragraph("Зарплата генерального директора / ведущего инженера и инженера-программиста за 12 месяцев. Налоги: НДФЛ 13% + страховые взносы по льготному тарифу для МСП (15% с суммы свыше МРОТ).", table_cell)
        ],
        [
            Paragraph("<b>2. Сырье, материалы и комплектующие</b>", table_cell_bold),
            Paragraph("<b>260 000 ₽</b>", table_cell_bold),
            Paragraph("26.0%", table_cell),
            Paragraph("Закупка сервоприводов Feetech STS3215 (30 шт), контроллеров ESP32-C3, энкодеров AS5600, магнитов, заказ печатных плат (KiCad) в РФ, конструкционный пластик PETG/ABS (15 кг), крепеж М3/М4, БП 12В.", table_cell)
        ],
        [
            Paragraph("<b>3. Оплата работ и услуг сторонних организаций</b><br/><i>(Лимит ФСИ: ровно 25%)</i>", table_cell_bold),
            Paragraph("<b>250 000 ₽</b>", table_cell_bold),
            Paragraph("<b>25.0%</b><br/>(макс.)", table_cell_bold),
            Paragraph("Строго в пределах лимита 250 тыс. руб.:<br/>"
                      "• Регистрация программы для ЭВМ в Роспатенте (пошлины + патентный поверенный): <b>25 000 ₽</b><br/>"
                      "• Сертификационные испытания и регистрация ДС ТР ТС 020/2011: <b>25 000 ₽</b><br/>"
                      "• Разработка и публикация сайта стартапа: <b>40 000 ₽</b><br/>"
                      "• Услуги точной металлообработки / фрезеровки осей: <b>40 000 ₽</b><br/>"
                      "• Бухгалтерское и юр. сопровождение сдачи отчетности в ФСИ: <b>54 000 ₽</b><br/>"
                      "• Аренда стендов и рабочего места в ЦМИТ/технопарке: <b>66 000 ₽</b>", table_cell)
        ],
        [
            Paragraph("<b>ИТОГО ПО СМЕТЕ ГРАНТА</b>", table_cell_bold),
            Paragraph("<b>1 000 000 ₽</b>", table_cell_bold),
            Paragraph("<b>100.0%</b>", table_cell_bold),
            Paragraph("<b>Полная сбалансированность. Все лимиты и нормативы ФСИ соблюдены на 100%.</b>", table_cell_bold)
        ]
    ]
    t_smeta = Table(smeta_data, colWidths=[usable_width*0.27, usable_width*0.13, usable_width*0.12, usable_width*0.48])
    t_smeta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, c_light_bg]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#EDF2F7')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_smeta)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("6.4. Календарный план выполнения НИОКР (Этап 1 и Этап 2)", h2_style))
    
    cal_data = [
        [Paragraph("Этап / Сроки", table_hdr), Paragraph("Содержание выполняемых работ (НИОКР)", table_hdr), Paragraph("Отчетные результаты этапа", table_hdr)],
        [
            Paragraph("<b>Этап 1<br/>(Месяцы 1–6)</b>", table_cell_bold),
            Paragraph("1. Создание юридического лица (ООО) и открытие р/с.<br/>"
                      "2. Разработка конструкторской документации на 6-DOF механику.<br/>"
                      "3. Трассировка финальной ревизии силовой платы питания в KiCad.<br/>"
                      "4. Разработка микропрограммы ESP32-C3 с адаптивной фильтрацией 1€.<br/>"
                      "5. Сборка и стендовые испытания опытного образца биманипулятора.<br/>"
                      "6. Запуск официального сайта стартапа в сети Интернет.", table_cell),
            Paragraph("• Выписка из ЕГРЮЛ на созданное ООО.<br/>"
                      "• Комплект КД и схемотехники KiCad.<br/>"
                      "• Действующий лабораторный образец.<br/>"
                      "• Акт стендовых испытаний.<br/>"
                      "• Действующий сайт в зоне .ru.<br/>"
                      "• Промежуточный научно-технический отчет.<br/>"
                      "<b>Результат: Получение 2-го транша гранта.</b>", table_cell)
        ],
        [
            Paragraph("<b>Этап 2<br/>(Месяцы 7–12)</b>", table_cell_bold),
            Paragraph("1. Реализация двухкамерного модуля зрения (Top+Wrist) в ПО.<br/>"
                      "2. Интеграция легковесной модели ACT (Action Chunking) для имитационного обучения офлайн.<br/>"
                      "3. Государственная регистрация программы для ЭВМ в Роспатенте.<br/>"
                      "4. Проведение декларирования соответствия ТР ТС 020/2011.<br/>"
                      "5. Изготовление пилотной серии комплектов (25 шт.).<br/>"
                      "6. Проведение опытной апробации в дружественных клубах и ВУЗах.<br/>"
                      "7. Разработка коммерческого бизнес-плана развития проекта.", table_cell),
            Paragraph("• Свидетельство Роспатента на программу для ЭВМ.<br/>"
                      "• Зарегистрированная Декларация ТР ТС 020/2011.<br/>"
                      "• Протоколы пилотной апробации (3 акта).<br/>"
                      "• Готовый утвержденный Бизнес-план.<br/>"
                      "• Итоговый научно-технический отчет.<br/>"
                      "• Итоговый финансовый отчет о целевом расходовании 1 млн руб.<br/>"
                      "<b>Результат: Успешное закрытие договора с ФСИ.</b>", table_cell)
        ]
    ]
    t_cal = Table(cal_data, colWidths=[usable_width*0.2, usable_width*0.45, usable_width*0.35])
    t_cal.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cal)
    story.append(Spacer(1, 8))
    
    # =========================================================================
    # SECTION 7: CHECKLIST & LETTER TEMPLATES
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("7. Практическое руководство по подаче заявки и шаблоны документов", h1_style))
    story.append(Paragraph(
        "Для гарантированного прохождения формального контроля и набора высокого балла "
        "разработан пошаговый регламент действий:",
        body_style
    ))
    
    story.append(Paragraph("7.1. Чек-лист подачи заявки в АС «Фонд-М» (online.fasie.ru)", h2_style))
    chk_items = [
        "<b>Справка об обучении:</b> Свежая официальная справка из деканата/отдела аспирантуры с круглой печатью вуза (датированная не ранее октября 2026 г.). Проверить точное совпадение ФИО.",
        "<b>Анкета заявителя:</b> Заполнение всех полей профиля. Заявитель не должен являться учредителем или руководителем действующих юрлиц с неисполненными обязательствами.",
        "<b>Презентация проекта (PDF до 10 Мб):</b> 10–12 слайдов (Проблема -> Решение -> Технология -> Сравнение с Dobot/LeRobot -> Рынок -> Бизнес-модель -> Команда -> Задел).",
        "<b>Видеоролик о проекте (до 3 минут):</b> Ссылка на Яндекс.Диск/Rutube/VK Видео (доступ по ссылке, без пароля). Демонстрация живой работы стенда ESP32 + Feetech + интерфейс ПО.",
        "<b>Письма поддержки (минимум 2–3 шт):</b> От дружественных кафедр вуза, центров молодежного инновационного творчества (ЦМИТ) или частных школ робототехники.",
        "<b>Смета и Календарный план:</b> Точный перенос цифр из раздела 6 настоящего отчета с соблюдением лимита 25% на сторонние услуги."
    ]
    for ci in chk_items:
        story.append(Paragraph(f"[  ] {ci}", bullet_style))
        story.append(Spacer(1, 2))
        
    story.append(Paragraph("7.2. Шаблон официального письма поддержки (Письмо заинтересованности)", h2_style))
    story.append(Paragraph(
        "Письмо печатается на официальном бланке организации-партнера (ВУЗ, технопарк, школа робототехники) "
        "за подписью руководителя и заверяется печатью:",
        body_style
    ))
    
    letter_text = (
        "<b>Дирекции Фонда содействия инновациям</b><br/>"
        "<b>ПИСЬМО ПОДДЕРЖКИ ИННОВАЦИОННОГО ПРОЕКТА</b><br/><br/>"
        "Настоящим [Наименование организации: например, ФГБОУ ВО «...» / АНО ДО «Школа робототехники...»] "
        "подтверждает высокую актуальность и практическую значимость научно-технического проекта "
        "<i>«Разработка программно-аппаратного комплекса модульного 6-осевого учебного робота-манипулятора "
        "с обратной связью по положению и локальной системой имитационного машинного обучения»</i>, "
        "выполняемого [ФИО Заявителя].<br/><br/>"
        "В настоящее время отечественная система инженерного образования испытывает острый дефицит "
        "в доступном учебно-лабораторном оборудовании, позволяющем комплексно изучать схемотехнику, "
        "микроконтроллерное управление и современные алгоритмы локального искусственного интеллекта.<br/><br/>"
        "В случае победы проекта в конкурсе «Студенческий стартап» наша организация выражает готовность:<br/>"
        "1. Предоставить научно-лабораторную базу для проведения стендовых испытаний и калибровки опытных образцов.<br/>"
        "2. Выступить площадкой опытной апробации пилотной партии манипуляторов в учебном процессе в [2026/2027] уч. году.<br/>"
        "3. Рассмотреть вопрос приобретения коммерческой партии учебных комплексов для оснащения лабораторий мехатроники.<br/><br/>"
        "[Должность руководителя организации] ____________ / [ФИО] / (М.П.)"
    )
    letter_box = Table([[Paragraph(letter_text, callout_style)]], colWidths=[usable_width])
    letter_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F7FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#4A5568')),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(letter_box)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("7.3. Матрица рисков проекта и стратегия их нейтрализации", h2_style))
    
    risk_data = [
        [Paragraph("Категория риска", table_hdr), Paragraph("Фактор риска и возможное последствие", table_hdr), Paragraph("Стратегия минимизации и компенсации", table_hdr)],
        [
            Paragraph("<b>Технологический</b>", table_cell_bold),
            Paragraph("Шум и джиттер магнитных энкодеров AS5600 при вибрациях сервоприводов.", table_cell),
            Paragraph("Применение адаптивного фильтра 1€ в прошивке ESP32, программный гистерезис и непрерывный анвраппинг фазы. Механическая виброразвязка.", table_cell)
        ],
        [
            Paragraph("<b>Поставочный</b>", table_cell_bold),
            Paragraph("Увеличение сроков доставки шинных сервоприводов Feetech из-за логистики.", table_cell),
            Paragraph("Формирование складского резерва комплектующих на 25 пилотных роботов сразу после получения 1-го транша гранта через проверенных дистрибьюторов в РФ.", table_cell)
        ],
        [
            Paragraph("<b>Регуляторный</b>", table_cell_bold),
            Paragraph("Попытка классификации учебного комплекса как детской игрушки.", table_cell),
            Paragraph("Четкая фиксация в ТУ, паспорте и руководстве статуса 'Учебно-лабораторное оборудование для лиц старше 14 лет' со ссылкой на п. 14 Приложения 1 ТР ТС 008/2011.", table_cell)
        ],
        [
            Paragraph("<b>Рыночный</b>", table_cell_bold),
            Paragraph("Длительный цикл согласования госзакупок по 44-ФЗ в муниципальных школах.", table_cell),
            Paragraph("Фокус 1-го и 2-го года исключительно на прямых продажах коммерческим кружкам и малых закупках ВУЗов по п. 4 ч. 1 ст. 93 44-ФЗ (до 600 тыс. руб. без аукциона).", table_cell)
        ]
    ]
    t_risk = Table(risk_data, colWidths=[usable_width*0.22, usable_width*0.38, usable_width*0.4])
    t_risk.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_risk)
    story.append(Spacer(1, 8))
    
    # =========================================================================
    # REFERENCES / SOURCES
    # =========================================================================
    story.append(Paragraph("8. Список нормативных документов и верифицированных источников", h1_style))
    refs = [
        "1. Положение о конкурсе «Студенческий стартап» федерального проекта «Платформа университетского технологического предпринимательства» (Фонд содействия инновациям, редакция 2026 г., сайт fasie.ru).",
        "2. Гражданский кодекс Российской Федерации (часть четвертая) от 18.12.2006 № 230-ФЗ (ред. 2026 г.), Статья 1473 «Фирменное наименование».",
        "3. Технический регламент Таможенного союза «О безопасности игрушек» (ТР ТС 008/2011), утвержден Решением КТС от 23.09.2011 № 798 (Приложение 1, пункт 14).",
        "4. Технический регламент Таможенного союза «Электромагнитная совместимость технических средств» (ТР ТС 020/2011), утвержден Решением КТС от 09.12.2011 № 879.",
        "5. Федеральный закон «О контрактной системе в сфере закупок товаров, работ, услуг для обеспечения государственных и муниципальных нужд» от 05.04.2013 № 44-ФЗ (Статья 93 «Осуществление закупки у единственного поставщика»).",
        "6. Приказ Минпросвещения России № 804 (ранее № 590) «Об утверждении перечня средств обучения и воспитания...».",
        "7. Аналитический отчет ассоциации НАУРР (Национальная Ассоциация Участников Рынка Робототехники): «Российский рынок образовательной и промышленной робототехники 2024–2025 гг.»."
    ]
    for r in refs:
        story.append(Paragraph(r, bullet_style))
        story.append(Spacer(1, 1.5))
        
    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Отчет составлен:</b> Экспертно-аналитическая группа по сопровождению DeepTech-проектов<br/>"
                           "<b>Дата актуализации:</b> 26 ноября 2026 года | г. Москва", meta_style))
    
    # Build Document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Report successfully generated at: {filename}")

if __name__ == '__main__':
    out_pdf = r'd:\projekt\ARM\Robo_I_Studio_V6\FSI_Student_Startup_Market_Analysis_Report_RU.pdf'
    build_pdf(out_pdf)
