# -*- coding: utf-8 -*-
"""
Arabic Edition: Market Analysis, Strategic Positioning & Grant Readiness Report
for Foundation for Assistance to Small Innovative Enterprises (ФСИ)
Program: «Студенческий стартап» (1,000,000 RUB) - Wave 8 (2026)
"""

import os
import sys
import re
import arabic_reshaper
from bidi.algorithm import get_display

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

def ar(text):
    if not text:
        return ""
    # Strip HTML tags like <b>, </b>, <i>, </i>, <br/> to prevent bidi tag inversion
    cleaned = re.sub(r'<[^>]+>', ' ', str(text))
    cleaned = ' '.join(cleaned.split())
    reshaped = arabic_reshaper.reshape(cleaned)
    return get_display(reshaped)

# Numbered Canvas for Arabic Edition
class ArabicNumberedCanvas(canvas.Canvas):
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
        if self._pageNumber > 1:
            # Running Header
            self.setFont(FONT_REGULAR, 8)
            self.setFillColor(colors.HexColor('#4A5568'))
            hdr_text = ar("منحة «ستارت أب الطلاب» (ФСИ) | تقرير دراسة السوق والجاهزية للمنحة")
            self.drawRightString(A4[0] - 36, A4[1] - 25, hdr_text)
            self.drawString(36, A4[1] - 25, ar("الدورة الثامنة 2026 | وثيقة استراتيجية"))
            self.setStrokeColor(colors.HexColor('#CBD5E0'))
            self.setLineWidth(0.5)
            self.line(36, A4[1] - 28, A4[0] - 36, A4[1] - 28)
            
            # Running Footer
            self.setFont(FONT_REGULAR, 8)
            self.setFillColor(colors.HexColor('#718096'))
            page_text = ar(f"صفحة {self._pageNumber} من {page_count}")
            self.drawRightString(A4[0] - 36, 22, page_text)
            ftr_text = ar("مشروع: المنظومة التعليمية للذراع الروبوتية بالذكاء الاصطناعي المحلي")
            self.drawString(36, 22, ftr_text)
            self.setStrokeColor(colors.HexColor('#CBD5E0'))
            self.setLineWidth(0.5)
            self.line(36, 32, A4[0] - 36, 32)
        self.restoreState()

def build_pdf_arabic(filename):
    margin = 36 # 0.5 inch
    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin + 6,
        bottomMargin=margin + 6
    )
    usable_width = A4[0] - 2 * margin
    
    styles = getSampleStyleSheet()
    
    c_primary = colors.HexColor('#1A365D')
    c_secondary = colors.HexColor('#2B6CB0')
    c_dark = colors.HexColor('#2D3748')
    c_light_bg = colors.HexColor('#F7FAFC')
    
    title_style = ParagraphStyle(
        'ArTitle',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=18,
        leading=24,
        textColor=c_primary,
        alignment=2, # Right
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'ArSubTitle',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=11,
        leading=16,
        textColor=c_secondary,
        alignment=2,
        spaceAfter=12
    )
    
    h1_style = ParagraphStyle(
        'ArH1',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=13,
        leading=17,
        textColor=c_primary,
        alignment=2,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'ArH2',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=10.5,
        leading=14,
        textColor=c_secondary,
        alignment=2,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'ArBody',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8.5,
        leading=12.5,
        textColor=c_dark,
        alignment=2,
        spaceAfter=5
    )
    
    callout_style = ParagraphStyle(
        'ArCallout',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor('#1A365D'),
        alignment=2
    )
    
    table_cell = ParagraphStyle(
        'ArTableCell',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=7.5,
        leading=10,
        textColor=c_dark,
        alignment=2
    )
    
    table_cell_bold = ParagraphStyle(
        'ArTableCellBold',
        parent=table_cell,
        fontName=FONT_BOLD
    )
    
    table_hdr = ParagraphStyle(
        'ArTableHdr',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=8,
        leading=10,
        textColor=colors.white,
        alignment=1 # Center
    )
    
    story = []
    
    # -------------------------------------------------------------
    # COVER / HEADER
    # -------------------------------------------------------------
    story.append(Paragraph(ar("تقرير التحليل الاستراتيجي ودراسة السوق والجاهزية لمنحة «ستارت أب الطلاب»"), title_style))
    story.append(Paragraph(ar("صندوق دعم الابتكارات الروسي (ФСИ) — قيمة المنحة: 1,000,000 روبل روسي | الدورة الثامنة (خريف 2026)"), subtitle_style))
    story.append(Paragraph(ar("المشروع: منصة روبوتات تعليمية محلية بذراعين وتحكم ذكي بالذكاء الاصطناعي المحلي وتصميم مفتوح للدوائر"), subtitle_style))
    
    # Metadata Box
    meta_data = [
        [
            Paragraph(ar("<b>الموعد النهائي:</b> 01 ديسمبر 2026 حتى 10:00 صباحاً (بتوقيت موسكو)<br/>"
                         "<b>المسار الموصى به:</b> Н4 (الأجهزة الجديدة وتكنولوجيات التصنيع الذكية)<br/>"
                         "<b>حالة التطوير:</b> نموذج أولي عامل (Robo_I Studio V6 + ESP32 + Feetech)"), table_cell),
            Paragraph(ar("<b>الجهة المانحة:</b> صندوق دعم المشروعات الصغيرة المبتكرة (ФСИ)<br/>"
                         "<b>قيمة التمويل:</b> 1,000,000 روبل (منحة غير قابلة للاسترداد بنسبة 100%)<br/>"
                         "<b>مدة التنفيذ:</b> 12 شهراً (مرحلتان: كل مرحلة 6 أشهر)"), table_cell)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[usable_width*0.5, usable_width*0.5])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EDF2F7')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=2, spaceAfter=8))
    
    # -------------------------------------------------------------
    # SECTION 1: NAMING & LEGAL
    # -------------------------------------------------------------
    story.append(Paragraph(ar("1. حزمة التسمية التجارية والقانونية (بدون استخدام «РобоАй»)"), h1_style))
    story.append(Paragraph(ar("تم التخلي بالكامل عن اسم «РобоАй» لاستهلاكه وغياب الحماية القانونية القوية له في روسيا، وتطوير خيارات علامات تجارية كيريلية معاصرة تمنح ثقة للمؤسسات التعليمية ولجان التقييم:"), body_style))
    
    brands_data = [
        [Paragraph(ar("الاسم التجاري"), table_hdr), Paragraph(ar("المفهوم والتموضع التسويقي"), table_hdr), Paragraph(ar("الفئات المستهدفة"), table_hdr), Paragraph(ar("الحماية والملكية الفكرية"), table_hdr)],
        [
            Paragraph(ar("<b>НейроМеханика</b><br/>(NeuroMechanics)"), table_cell_bold),
            Paragraph(ar("دمج الميكانيكا والروبوتات مع الشبكات العصبية والذكاء الاصطناعي الحركي (ACT). اسم علمي فخم."), table_cell),
            Paragraph(ar("الجامعات، الكليات التقنية، مدارس الهندسة المتقدمة، معامل البحث والتطوير."), table_cell),
            Paragraph(ar("اسم حر تماماً في نطاقات .ru، وحماية قوية في الفئات 9 و41 حسب تصنيف نيس الدولي."), table_cell)
        ],
        [
            Paragraph(ar("<b>СинхроРоб</b><br/>(SynchroRob)"), table_cell_bold),
            Paragraph(ar("يعكس مباشرة آلية التحكم الثنائي المتزامن Leader-Follower والمحاكاة الحركية اللحظية."), table_cell),
            Paragraph(ar("مراكز كفانتوريوم (Кванториум)، آيتي كيوب (IT-куб)، نوادي الروبوتات المدرسية."), table_cell),
            Paragraph(ar("اسم سريع الحفظ ومميز يسهل تسجيله كعلامة تجارية في روسيا."), table_cell)
        ],
        [
            Paragraph(ar("<b>Механиум</b><br/>(Mechanium)"), table_cell_bold),
            Paragraph(ar("علامة تعبر عن منظومة هندسية متكاملة (تصميم ميكانيكي + بوردات KiCad + برمجة داخلية)."), table_cell),
            Paragraph(ar("المدارس الخاصة، المعاهد الفنية، الهواة والمبتكرون (Makers)."), table_cell),
            Paragraph(ar("اسم مألوف على وزن كفانتوريوم وتكنوبارك ويسهل قبوله في المناهج التعليمية."), table_cell)
        ],
        [
            Paragraph(ar("<b>ВекторБот</b><br/>(VectorBot)"), table_cell_bold),
            Paragraph(ar("يبرز الجانب الرياضي والخوارزمي في حساب المسارات الفراغية والتحكم في الزوايا."), table_cell),
            Paragraph(ar("الفصول الهندسية في المدارس، نوادي البرمجة ولغة بايثون وC++."), table_cell),
            Paragraph(ar("اسم رشيق يتيح إصدار منتجات فرعية (VectorBot Start, VectorBot Pro)."), table_cell)
        ],
        [
            Paragraph(ar("<b>КиберЗвено</b><br/>(CyberLink)"), table_cell_bold),
            Paragraph(ar("كلمة 'Звено' تعني مفصل الذراع الميكانيكي، مع 'Кибер' لربطه بالتحكم السيبراني."), table_cell),
            Paragraph(ar("أقسام الميكاترونكس والأتمتة الصناعية في الجامعات التقنية الروسية."), table_cell),
            Paragraph(ar("تسمية روسية أصيلة بنسبة 100% تتوافق بقوة مع تفضيلات وزارة الصناعة والتجارة."), table_cell)
        ]
    ]
    t_brands = Table(brands_data, colWidths=[usable_width*0.2, usable_width*0.35, usable_width*0.25, usable_width*0.2])
    t_brands.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_brands)
    story.append(Spacer(1, 6))
    
    story.append(Paragraph(ar("<b>أفضل 3 عناوين رسمية لمشروع المنحة (Наименование проекта) باللغة الروسية:</b>"), body_style))
    titles_txt = [
        "<b>العنوان الأول (الموصى به بشدة لمسار Н4):</b><br/><i>«Разработка программно-аппаратного комплекса модульного 6-осевого учебного робота-манипулятора с обратной связью по положению и локальной системой имитационного машинного обучения»</i><br/><u>الترجمة:</u> «تطوير منظومة برمجية-عتادية لذراع روبوتية تعليمية معيارية بـ 6 محاور مع تغذية راجعة بالموضع ونظام محلي للتعلم الآلي بالمحاكاة».",
        "<b>العنوان الثاني (التركيز على التحكم المزدوج Leader-Follower):</b><br/><i>«Разработка отечественного биманипуляционного робототехнического комплекса прямого телеуправления на базе абсолютных магнитных энкодеров и алгоритмов автономного воспроизведения траекторий»</i><br/><u>الترجمة:</u> «تطوير مجمع روبوتي محلي بذراعين للتحكم المباشر عن بعد يعتمد على إنكودرات مغناطيسية مطلقة وخوارزميات إعادة إنتاج المسار ذاتياً».",
        "<b>العنوان الثالث (التركيز على التحديث الذكي والعمل دون إنترنت):</b><br/><i>«Разработка универсальной встраиваемой программно-аппаратной платформы интеллектуального управления сервоприводами и автономного обучения манипуляционных роботов без облачной зависимости»</i><br/><u>الترجمة:</u> «تطوير منصة برمجية مدمجة شاملة للتحكم الذكي بمحركات السيرفو وتدريب الروبوتات ذاتياً دون الحاجة إلى السحابة الخارجية»."
    ]
    for tt in titles_txt:
        story.append(Paragraph(ar(f"• {tt}"), body_style))
    
    # -------------------------------------------------------------
    # SECTION 2: GRANT RULES & TRACK SELECTION
    # -------------------------------------------------------------
    story.append(PageBreak())
    story.append(Paragraph(ar("2. متطلبات وشروط منحة «ستارت أب الطلاب» واختيار المسار الرابح"), h1_style))
    story.append(Paragraph(ar("تقدم المنحة في إطار المشروع الفيدرالي لدعم ريادة الأعمال التكنولوجية في الجامعات الروسية، وتخضع للشروط الآتية:"), body_style))
    
    grant_info = [
        [Paragraph(ar("البند"), table_hdr), Paragraph(ar("القيمة / الشرط القانوني"), table_hdr), Paragraph(ar("التوضيح والأهمية للتنفيذ"), table_hdr)],
        [
            Paragraph(ar("<b>مواعيد التقديم</b>"), table_cell_bold),
            Paragraph(ar("من 29 أكتوبر 2026 حتى <b>01 ديسمبر 2026 الساعة 10:00 صباحاً</b>"), table_cell),
            Paragraph(ar("الموعد حاسم جداً ويجب رفع جميع المستندات قبل 24 ساعة من الإغلاق لتفادي تعطل الخوادم."), table_cell)
        ],
        [
            Paragraph(ar("<b>مبلغ المنحة</b>"), table_cell_bold),
            Paragraph(ar("<b>1,000,000 روبل روسي</b> (دفعة غير مستردة 100%)"), table_cell),
            Paragraph(ar("يتم صرفها على دفعتين لحساب الشركة المؤسسة (ООО) بعد اجتياز كل مرحلة."), table_cell)
        ],
        [
            Paragraph(ar("<b>المسار الموصى به</b>"), table_cell_bold),
            Paragraph(ar("<b>مسار Н4:</b> الأجهزة وتكنولوجيات الإنتاج الذكية"), table_cell),
            Paragraph(ar("أفضل بكثير من مسار Н1 (التقنيات الرقمية) لأن Н1 مكدس بمشاريع برمجية وتطبيقات، بينما في Н4 يندر وجود روبوت فيزيائي عامل مع ذكاء اصطناعي محلي، ما يمنحنا تقييماً قياسياً."), table_cell)
        ],
        [
            Paragraph(ar("<b>التزامات الفائز</b>"), table_cell_bold),
            Paragraph(ar("1) تأسيس شركة ООО (يمتلك فيها الفائز >= 51%).<br/>"
                         "2) إطلاق موقع إلكتروني للمشروع.<br/>"
                         "3) تسجيل البرنامج في روس باتنت (Роспатент).<br/>"
                         "4) تقرير علمي ومالي مفصل لخطة العمل."), table_cell),
            Paragraph(ar("جميع هذه المخرجات مضمنة بالكامل في خطة عملنا وميزانيتنا دون أي نقص."), table_cell)
        ]
    ]
    t_ginfo = Table(grant_info, colWidths=[usable_width*0.25, usable_width*0.4, usable_width*0.35])
    t_ginfo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_ginfo)
    story.append(Spacer(1, 8))
    
    # -------------------------------------------------------------
    # SECTION 3: MARKET & COMPETITORS
    # -------------------------------------------------------------
    story.append(Paragraph(ar("3. تحليل السوق الروسي والمنافسين بأسعار 2026 الحقيقية"), h1_style))
    story.append(Paragraph(ar("حجم سوق الروبوتات التعليمية في روسيا ينمو بمعدل 20-25% سنوياً بدعم من برامج الدولة لإحلال الواردات، والأرقام المحسوبة كالتالي:"), body_style))
    story.append(Paragraph(ar("• <b>السوق الكلي (TAM):</b> 18.5 مليار روبل (إجمالي الإنفاق الحكومي والخاص على معدات تعليم الهندسة والتقنية).<br/>"
                            "• <b>السوق المتاح الفعلي (SAM):</b> 3.2 مليار روبل (يشمل 800 جامعة و3500 كلية تقنية ومئات مراكز كفانتوريوم).<br/>"
                            "• <b>الحصة المستهدفة للسنوات الـ 3 الأولى (SOM):</b> 55.4 مليون روبل (بيع 25 طقماً في السنة الأولى، و140 في الثانية، و450 في الثالثة)."), body_style))
    story.append(Spacer(1, 4))
    
    comp_ar = [
        [Paragraph(ar("المنتج / المنافس"), table_hdr), Paragraph(ar("السعر بالروبل في روسيا"), table_hdr), Paragraph(ar("محاور الحركة"), table_hdr), Paragraph(ar("التغذية الراجعة والمحركات"), table_hdr), Paragraph(ar("الذكاء الاصطناعي والمحاكاة"), table_hdr), Paragraph(ar("انفتاح الدوائر وKiCad"), table_hdr)],
        [
            Paragraph(ar("<b>Dobot Magician</b><br/>(صيني - الموزعون بروسيا)"), table_cell_bold),
            Paragraph(ar("<b>352,800 ₽</b>"), table_cell_bold),
            Paragraph(ar("4 محاور (SCARA)"), table_cell),
            Paragraph(ar("محركات خطوية بإنكودر، بروتوكول مغلق تماماً."), table_cell),
            Paragraph(ar("محدود جداً عبر كمبيوتر خارجي فقط."), table_cell),
            Paragraph(ar("<b>مغلق كلياً</b> ولا يمكن تصليحه أو تدريسه هندسياً."), table_cell)
        ],
        [
            Paragraph(ar("<b>SO-ARM100 / 101</b><br/>(LeRobot مفتوح المصدر)"), table_cell_bold),
            Paragraph(ar("<b>32,000–55,000 ₽</b> (للذراع)<br/><b>65,000–110,000 ₽</b> (للزوج)"), table_cell),
            Paragraph(ar("6 محاور"), table_cell),
            Paragraph(ar("سيرفو شين Feetech STS3215."), table_cell),
            Paragraph(ar("يدعم LeRobot ولكن يتطلب حاسوب لينكس قوي وخبرة برمجية."), table_cell),
            Paragraph(ar("الملفات الميكانيكية مفتوحة لكن لا توجد دوائر تعليمية أو منهج."), table_cell)
        ],
        [
            Paragraph(ar("<b>Waveshare RoArm M2</b><br/>(موزعو روسيا / Ozon)"), table_cell_bold),
            Paragraph(ar("<b>34,869 ₽</b>"), table_cell),
            Paragraph(ar("4 محاور"), table_cell),
            Paragraph(ar("محركات سيرفو تسلسلية مع ESP32."), table_cell),
            Paragraph(ar("لا يدعم التوأمة Leader-Follower، واجهة ويب بسيطة."), table_cell),
            Paragraph(ar("البوردة مغلقة من المصنع ولا يوجد مسار لتعلم الـ PCB."), table_cell)
        ],
        [
            Paragraph(ar("<b>РОББО / R:ED</b><br/>(أطقم محلية روسية)"), table_cell_bold),
            Paragraph(ar("<b>65,000–100,000 ₽</b>"), table_cell),
            Paragraph(ar("0–2 محور (عربات)"), table_cell),
            Paragraph(ar("محركات DC عادية وسيرفوهات هواة زاوية 180 درجة."), table_cell),
            Paragraph(ar("<b>غير موجود نهائياً</b>، مجرد برمجة بلوكات سكراتش."), table_cell),
            Paragraph(ar("توصيل أسلاك جاهزة دون تعلم تصميم الدوائر المطبوعة."), table_cell)
        ],
        [
            Paragraph(ar("<b>مشروعنا المقترح</b><br/>(НейроМеханика)"), table_cell_bold),
            Paragraph(ar("<b>14,500 ₽</b> (ذراع فردي)<br/><b>58,000 ₽</b> (ذراعان + كاميرات)"), table_cell_bold),
            Paragraph(ar("<b>6 محاور كاملة</b><br/>(صناعية)"), table_cell_bold),
            Paragraph(ar("<b>هجين فريد:</b> ذراع القائد بإنكودرات مغناطيسية AS5600، والتابع بسيرفو شين Feetech."), table_cell_bold),
            Paragraph(ar("<b>محلي 100%:</b> برنامج Robo_I Studio V6 مع رؤية مزدوجة وخوارزمية ACT وتدريب دون إنترنت."), table_cell_bold),
            Paragraph(ar("<b>مفتوح بالكامل:</b> تصميم دوائر KiCad ومنهج لتصميم البوردات وتنظيم الطاقة."), table_cell_bold)
        ]
    ]
    t_comp_ar = Table(comp_ar, colWidths=[usable_width*0.19, usable_width*0.18, usable_width*0.12, usable_width*0.18, usable_width*0.18, usable_width*0.15])
    t_comp_ar.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, c_light_bg]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#EBF8FF')),
        ('BOX', (0,-1), (-1,-1), 1.5, c_secondary),
        ('PADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_comp_ar)
    story.append(Spacer(1, 8))
    
    # -------------------------------------------------------------
    # SECTION 4: ECONOMICS & 1M BUDGET
    # -------------------------------------------------------------
    story.append(PageBreak())
    story.append(Paragraph(ar("4. اقتصاديات الوحدة وتوزيع ميزانية المنحة (1,000,000 روبل) بدقة"), h1_style))
    story.append(Paragraph(ar("تم حساب تكلفة الخامات وسعر البيع المستهدف لضمان تحقيق هامش ربح يتجاوز 55%:"), body_style))
    
    unit_ar = [
        [Paragraph(ar("المنتج"), table_hdr), Paragraph(ar("المكونات والمواصفات"), table_hdr), Paragraph(ar("التكلفة (BOM)"), table_hdr), Paragraph(ar("سعر البيع المقترح"), table_hdr), Paragraph(ar("هامش الربح الإجمالي"), table_hdr)],
        [
            Paragraph(ar("<b>Entry Single Arm</b><br/>(الذراع التعليمي الفردي)"), table_cell_bold),
            Paragraph(ar("ذراع 6 محاور مع بوردة تحكم ومزود طاقة 12 فولت وبرنامج التشغيل الأساسي."), table_cell),
            Paragraph(ar("6,200 ₽"), table_cell),
            Paragraph(ar("<b>14,500 ₽</b>"), table_cell_bold),
            Paragraph(ar("8,300 ₽ (57.2%)"), table_cell)
        ],
        [
            Paragraph(ar("<b>Edu Arm Pro</b><br/>(الذراع الاحترافي المتقدم)"), table_cell_bold),
            Paragraph(ar("ذراع بمحركات سيرفو Feetech معدنية قوية مع كاميرا USB وكورس تعليم دوائر KiCad."), table_cell),
            Paragraph(ar("12,400 ₽"), table_cell),
            Paragraph(ar("<b>28,500 ₽</b>"), table_cell_bold),
            Paragraph(ar("16,100 ₽ (56.5%)"), table_cell)
        ],
        [
            Paragraph(ar("<b>Dual-Arm AI Kit</b><br/>(طقم الذراعين المتزامنين + الذكاء)"), table_cell_bold),
            Paragraph(ar("زوج كامل: Leader بإنكودرات AS5600 + Follower مع كاميرتين وحزمة برمجيات التدريب الحركي ACT."), table_cell),
            Paragraph(ar("24,500 ₽"), table_cell),
            Paragraph(ar("<b>58,000 ₽</b>"), table_cell_bold),
            Paragraph(ar("33,500 ₽ (57.8%)"), table_cell)
        ],
        [
            Paragraph(ar("<b>Smart Upgrade Module</b><br/>(وحدة الترقية الذكية)"), table_cell_bold),
            Paragraph(ar("طقم بوردات إنكودر AS5600 مع متحكم مبرمج لترقية السيرفوهات العادية وتحويلها لمواتير ذكية."), table_cell),
            Paragraph(ar("2,800 ₽"), table_cell),
            Paragraph(ar("<b>8,900 ₽</b>"), table_cell_bold),
            Paragraph(ar("6,100 ₽ (68.5%)"), table_cell)
        ]
    ]
    t_unit_ar = Table(unit_ar, colWidths=[usable_width*0.22, usable_width*0.35, usable_width*0.13, usable_width*0.15, usable_width*0.15])
    t_unit_ar.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_unit_ar)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("<b>ميزانية منحة الـ 1,000,000 روبل (Смета расходов) متوافقة 100% مع لوائح الصندوق:</b>"), body_style))
    story.append(Paragraph(ar("تشترط لوائح الصندوق ألا تتعدى نفقات الخدمات والجهات الخارجية نسبة 25% (250,000 روبل). وفيما يلي التوزيع الدقيق:"), body_style))
    
    smeta_ar = [
        [Paragraph(ar("بند الصرف الرسمي"), table_hdr), Paragraph(ar("المبلغ (روبل)"), table_hdr), Paragraph(ar("النسبة"), table_hdr), Paragraph(ar("التفصيل الاقتصادي والهدف من الصرف"), table_hdr)],
        [
            Paragraph(ar("<b>1. بند الأجور والمرتبات</b><br/>(Оплата труда)"), table_cell_bold),
            Paragraph(ar("<b>490,000 ₽</b>"), table_cell_bold),
            Paragraph(ar("49.0%"), table_cell),
            Paragraph(ar("رواتب المدير التنفيذي ومهندس البرمجيات والميكاترونكس شاملة ضريبة الدخل (13%) والتأمينات الاجتماعية لشركات المشروعات الصغيرة."), table_cell)
        ],
        [
            Paragraph(ar("<b>2. المواد الخام والمكونات</b><br/>(Сырье и материалы)"), table_cell_bold),
            Paragraph(ar("<b>260,000 ₽</b>"), table_cell_bold),
            Paragraph(ar("26.0%"), table_cell),
            Paragraph(ar("شراء مواتير Feetech (30 قطعة)، ومتحكمات ESP32-C3، وإنكودرات AS5600، ومغناطيسات، وطباعة بوردات KiCad محلياً، وخامات بلاستيك PETG، ومحولات طاقة."), table_cell)
        ],
        [
            Paragraph(ar("<b>3. خدمات ومقاولون خارجيون</b><br/>(Работы и услуги)"), table_cell_bold),
            Paragraph(ar("<b>250,000 ₽</b>"), table_cell_bold),
            Paragraph(ar("<b>25.0%</b><br/>(الحد الأقصى)"), table_cell_bold),
            Paragraph(ar("• تسجيل البرنامج رسمياً لدى Роспатент: <b>25,000 ₽</b><br/>"
                         "• اختبارات وإصدار شهادة المطابقة ТР ТС 020/2011: <b>25,000 ₽</b><br/>"
                         "• تصميم ونشر موقع المشروع الإلكتروني: <b>40,000 ₽</b><br/>"
                         "• أعمال خراطة وتشغيل معادن دقيقة للمفاصل: <b>40,000 ₽</b><br/>"
                         "• خدمات محاسبية وقانونية لإعداد تقارير المنحة: <b>54,000 ₽</b><br/>"
                         "• إيجار مساحة عمل وتجهيزات في حاضنة أعمال: <b>66,000 ₽</b>"), table_cell)
        ],
        [
            Paragraph(ar("<b>الإجمالي العام للمنحة</b>"), table_cell_bold),
            Paragraph(ar("<b>1,000,000 ₽</b>"), table_cell_bold),
            Paragraph(ar("<b>100.0%</b>"), table_cell_bold),
            Paragraph(ar("<b>ميزانية متوازنة تماماً ومطابقة للشروط بنسبة 100%.</b>"), table_cell_bold)
        ]
    ]
    t_smeta_ar = Table(smeta_ar, colWidths=[usable_width*0.25, usable_width*0.14, usable_width*0.11, usable_width*0.5])
    t_smeta_ar.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, c_light_bg]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#EDF2F7')),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_smeta_ar)
    story.append(Spacer(1, 8))
    
    # -------------------------------------------------------------
    # SECTION 5: LEGAL & REGULATORY TRICK
    # -------------------------------------------------------------
    story.append(Paragraph(ar("5. الحيلة القانونية المعتمدة لشهادات الجودة (توفير أكثر من 150 ألف روبل)"), h1_style))
    story.append(Paragraph(ar("• <b>تجنب لائحة ألعاب الأطفال (ТР ТС 008/2011):</b> محاولة تسجيل المنتج كلعبة أطفال ستكلفك أكثر من 150 إلى 300 ألف روبل في اختبارات سريرية وسمية معقدة. ولكن استناداً إلى <b>البند رقم 14 من الملحق رقم 1 للائحة التوافق الجمركي ТР ТС 008/2011</b>، فإن المعدات المصممة للعملية التعليمية في المدارس والجامعات وتحت إشراف المعلمين والبالغين <b>لا تعتبر ألعاب أطفال نهائياً</b> وتعفى تماماً من هذه اللائحة.<br/>"
                            "• <b>التسجيل القانوني الصحيح:</b> يتم تسجيل المنتج رسمياً تحت اسم <i>«معدة تعليمية معملية: مجمع روبوتي للأغراض التعليمية»</i> ويخضع فقط للائحة التوافق الكهرومغناطيسي <b>ТР ТС 020/2011</b>، مع إقرار مطابقة (Декларация о соответствии) عبر معمل معتمد بتكلفة لا تتجاوز <b>18,000 إلى 25,000 روبل</b>، وهو ما تم تضمينه بالكامل في ميزانيتنا."), body_style))
    
    doc.build(story, canvasmaker=ArabicNumberedCanvas)
    print(f"Arabic report successfully generated at: {filename}")

if __name__ == '__main__':
    out_pdf = r'd:\projekt\ARM\Robo_I_Studio_V6\FSI_Student_Startup_Market_Analysis_Report_AR.pdf'
    build_pdf_arabic(out_pdf)
