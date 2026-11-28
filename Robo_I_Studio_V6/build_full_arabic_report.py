# -*- coding: utf-8 -*-
"""
Full Arabic Edition (13-Page Comprehensive Thesis Translation)
Market Analysis, Strategic Positioning & Grant Readiness Report
Program: «Студенческий стартап» (ФСИ - 1,000,000 RUB) - Wave 8 (2026)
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
    # Strip HTML tags before bidi transformation to prevent tag inversion
    cleaned = re.sub(r'<[^>]+>', ' ', str(text))
    cleaned = ' '.join(cleaned.split())
    reshaped = arabic_reshaper.reshape(cleaned)
    return get_display(reshaped)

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
            hdr_text = ar("منحة «ستارت أب الطلاب» (ФСИ) | دراسة الجدوى الشاملة واستراتيجية التقديم (النسخة العربية الكاملة)")
            self.drawRightString(A4[0] - 36, A4[1] - 25, hdr_text)
            self.drawString(36, A4[1] - 25, ar("الدورة الثامنة 2026 | وثيقة استراتيجية سرية"))
            self.setStrokeColor(colors.HexColor('#CBD5E0'))
            self.setLineWidth(0.5)
            self.line(36, A4[1] - 28, A4[0] - 36, A4[1] - 28)
            
            # Running Footer
            self.setFont(FONT_REGULAR, 8)
            self.setFillColor(colors.HexColor('#718096'))
            page_text = ar(f"صفحة {self._pageNumber} من {page_count}")
            self.drawRightString(A4[0] - 36, 22, page_text)
            ftr_text = ar("مشروع: المنظومة الروبوتية التعليمية بالذكاء الاصطناعي المحلي والدوائر المفتوحة")
            self.drawString(36, 22, ftr_text)
            self.setStrokeColor(colors.HexColor('#CBD5E0'))
            self.setLineWidth(0.5)
            self.line(36, 32, A4[0] - 36, 32)
        self.restoreState()

def build_full_arabic_pdf(filename):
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
    
    c_primary = colors.HexColor('#1A365D')    # Navy
    c_secondary = colors.HexColor('#2B6CB0')  # Slate Blue
    c_dark = colors.HexColor('#2D3748')       # Charcoal text
    c_light_bg = colors.HexColor('#F7FAFC')
    
    title_style = ParagraphStyle(
        'ArDocTitle',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=18,
        leading=23,
        textColor=c_primary,
        alignment=2, # Right
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'ArDocSubTitle',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=11,
        leading=15,
        textColor=c_secondary,
        alignment=2,
        spaceAfter=12
    )
    
    h1_style = ParagraphStyle(
        'ArSectionH1',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=13,
        leading=17,
        textColor=c_primary,
        alignment=2,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'ArSectionH2',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=10.5,
        leading=14,
        textColor=c_secondary,
        alignment=2,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'ArBodyDark',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8.5,
        leading=13,
        textColor=c_dark,
        alignment=2,
        spaceAfter=6
    )
    
    bullet_style = ParagraphStyle(
        'ArBulletDark',
        parent=body_style,
        rightIndent=12,
        firstLineIndent=-8,
        spaceAfter=4
    )
    
    callout_style = ParagraphStyle(
        'ArCalloutText',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8,
        leading=12,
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
        leading=10.5,
        textColor=colors.white,
        alignment=1 # Center
    )
    
    story = []
    
    # =========================================================================
    # COVER / HEADER BLOCK
    # =========================================================================
    story.append(Paragraph(ar("التقرير التحليلي الاستراتيجي الشامل ودراسة السوق والجاهزية للمنحة"), title_style))
    story.append(Paragraph(ar("برنامج «ستارت أب الطلاب» (Студенческий стартап) — صندوق دعم الابتكارات الروسي (ФСИ) | 1,000,000 روبل"), subtitle_style))
    story.append(Paragraph(ar("المشروع: منصة روبوتات تعليمية وطنية بذراعين وتحكم ذكي بالذكاء الاصطناعي المحلي وتصميم عتادي مفتوح"), subtitle_style))
    
    meta_table_data = [
        [
            Paragraph(ar("المنحة المستهدفة: منحة ستارت أب الطلاب الروسية (الدورة الثامنة 2026)\n"
                         "حجم التمويل: 1,000,000 روبل روسي (منحة صافية 100% غير قابلة للاسترداد)\n"
                         "مدة تنفيذ النفقات والبحث (НИОКР): 12 شهراً (مرحلتان: كل مرحلة 6 أشهر)"), table_cell),
            Paragraph(ar("الموعد النهائي القاطع: 01 ديسمبر 2026 حتى الساعة 10:00 صباحاً (بتوقيت موسكو)\n"
                         "المسار الموصى به: مسار Н4 (الأجهزة الجديدة وتكنولوجيات الإنتاج الذكية)\n"
                         "حالة التطوير الحالية: نموذج فيزيائي عامل (Robo_I Studio V6 + ESP32 + Feetech)"), table_cell)
        ]
    ]
    t_meta = Table(meta_table_data, colWidths=[usable_width*0.5, usable_width*0.5])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EDF2F7')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=2, spaceAfter=8))
    
    # =========================================================================
    # EXECUTIVE SUMMARY & CONTEXT
    # =========================================================================
    story.append(Paragraph(ar("مقدمة وثيقة الحقيقة الموحدة للمشروع (Single Source of Truth)"), h1_style))
    story.append(Paragraph(ar(
        "يهدف هذا التقرير إلى تقديم دراسة متكاملة وموثقة لسوق الروبوتات التعليمية في روسيا الاتحادية، استناداً إلى الواقع الهندسي والبرمجي الفعلي الذي تم بناؤه واختباره عملياً في المختبر. يتم بموجب هذا التقرير إلغاء واستبعاد كافة المسودات القديمة المتضاربة (والتي كانت تتضمن استخدام متحكمات RP2040 القديمة، أو هياكل 5 محاور محدودة، أو أوهام المبيعات الخيالية لآلاف الوحدات في السنة الأولى)، وتثبيت الواقع الحقيقي لمنظومتنا الحالية:"
    ), body_style))
    story.append(Paragraph(ar(
        "التموضع التنافسي الجوهري: على النقيض من الروبوتات التعليمية التجارية المغلقة والمكلفة (مثل Dobot الصيني الذي يتجاوز سعره 350 ألف روبل، أو أطقم РОББО الروسية البسيطة التي تقتصر على عربات ذات عجلات)، يقدم مشروعنا منصة تعليمية شفافة وتطبيقية تغطي دورة الهندسة الكاملة: من تصميم القطع الميكانيكية بالطباعة ثلاثية الأبعاد، وتصميم ومحاكاة بوردات الطاقة في KiCad، إلى برمجة الميكروكنترولر C++، وبرمجة شاشات التحكم بلغة Python والتحكم بالذكاء الاصطناعي الحركي (ACT) محلياً دون أي حاجة للاتصال بالإنترنت أو الخوادم السحابية الأجنبية."
    ), body_style))
    
    callout_txt = ar(
        "الواقع الهندسي الفعلي المثبت معملياً (Status Quo):\n"
        "1. العتاد (Hardware): مجمع ثنائي الذراعين (Leader-Follower). الذراع القائد يعمل بمتحكم ESP32-C3 مع 6 إنكودرات مغناطيسية مطلقة AS5600 بدقة 12 بت (نطاق كامل 0..4095 دون نقاط توقف) مع فلتر التنعيم 1€ وخاصية فحص قوة المجال المغناطيسي. الذراع التابع مجهز بمحركات سيرفو صناعية Feetech STS3215 بعزم 30 كجم·سم تعمل بناقل تسلسلي نصف-دوبلكس بسرعة 1 ميجابت/ثانية مع قراءة العزم والحرارة والتيار وحماية EEPROM من الانحشار.\n"
        "2. البرمجيات (Robo_I Studio V6): برنامج محلي كامل بلغة بايثون يدعم ربط حتى 4 أذرع معاً، والمعايرة النسبية السريعة، ورؤية حاسوبية مزدوجة (Top Camera + Wrist Camera)، وتسجيل حلقات التدريب الحركي وتدريب نماذج التعلم بالمحاكاة ACT محلياً 100%."
    )
    t_callout = Table([[Paragraph(callout_txt, callout_style)]], colWidths=[usable_width])
    t_callout.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EBF8FF')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#3182CE')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_callout)
    story.append(Spacer(1, 10))
    
    # =========================================================================
    # SECTION 1: NAMING & LEGAL REGISTRATION
    # =========================================================================
    story.append(Paragraph(ar("1. حزمة التسمية التجارية والقانونية والتسجيل الرسمي"), h1_style))
    story.append(Paragraph(ar(
        "تم التخلي التام عن استخدام مسمى «РобоАй» (ROBOI) كعلامة رئيسية نظراً لضعف تميزه القانوني واستهلاكه في السوق، وتطوير باقة علامات تجارية روسية كيريلية حديثة تتمتع بحماية فكرية ممتازة وفق تصنيف نيس الدولي وقواعد القانون المدني الروسي:"
    ), body_style))
    
    story.append(Paragraph(ar("1.1. خمسة خيارات لاسم العلامة التجارية للمنتج (Brand Names)"), h2_style))
    
    brands_data = [
        [Paragraph(ar("الاسم التجاري"), table_hdr), Paragraph(ar("المفهوم والتموضع التسويقي"), table_hdr), Paragraph(ar("الشرائح المستهدفة"), table_hdr), Paragraph(ar("الحماية والملكية الفكرية"), table_hdr)],
        [
            Paragraph(ar("НейроМеханика\n(NeuroMechanics)"), table_cell_bold),
            Paragraph(ar("الدمج العبقري بين الميكانيكا الكلاسيكية والشبكات العصبية والذكاء الاصطناعي الحركي. اسم علمي رصين."), table_cell),
            Paragraph(ar("الجامعات، الكليات التقنية (СПО)، مدارس الهندسة المتقدمة (ПИШ)، ومختبرات البحث والتطوير."), table_cell),
            Paragraph(ar("اسم متاح في نطاقات .ru، وحماية قانونية قوية في الفئتين 9 و41 حسب تصنيف نيس الدولي."), table_cell)
        ],
        [
            Paragraph(ar("СинхроРоб\n(SynchroRob)"), table_cell_bold),
            Paragraph(ar("يعبر بوضوح عن حركة المزامنة اللحظية والتوأمة الفيزيائية للذراعين Leader-Follower."), table_cell),
            Paragraph(ar("مراكز كفانتوريوم (Кванториум)، آيتي كيوب (IT-куб)، ونوادي الروبوتات المدرسية."), table_cell),
            Paragraph(ar("اسم رشيق، سريع الحفظ، ويتمتع بخصائص تمييزية عالية لتسجيل العلامة التجارية في روسيا."), table_cell)
        ],
        [
            Paragraph(ar("Механиум\n(Mechanium)"), table_cell_bold),
            Paragraph(ar("علامة تعبر عن منظومة هندسية متكاملة لجميع طبقات الهندسة (ميكانيكا + بوردات KiCad + كود مدمج)."), table_cell),
            Paragraph(ar("المدارس الخاصة، مراكز التدريب التكنولوجي، والمبتكرون الهواة (Makers)."), table_cell),
            Paragraph(ar("اسم حيادي مألوف على وزن 'كفانتوريوم' ويسهل إدراجه في المناهج والمقررات المدرسية."), table_cell)
        ],
        [
            Paragraph(ar("ВекторБот\n(VectorBot)"), table_cell_bold),
            Paragraph(ar("يبرز الجانب الرياضي والخوارزمي في التحكم بالمسارات الفراغية وزوايا المفاصل بدقة."), table_cell),
            Paragraph(ar("الفصول الهندسية في المدارس، نوادي برمجة البايثون، والأولمبيادات الروبوتية."), table_cell),
            Paragraph(ar("يصلح لإنشاء سلاسل منتجات فرعية بسهولة (مثل: VectorBot Start و VectorBot Pro)."), table_cell)
        ],
        [
            Paragraph(ar("КиберЗвено\n(CyberLink)"), table_cell_bold),
            Paragraph(ar("كلمة 'Звено' تعني عقلة أو وصلة الذراع الميكانيكية، مع 'Кибер' للتحكم السيبراني الذكي."), table_cell),
            Paragraph(ar("أقسام الميكاترونكس والأتمتة الصناعية في المعاهد والجامعات التكنولوجية."), table_cell),
            Paragraph(ar("تسمية روسية أصيلة 100% تتوافق بقوة مع شروط وزارة الصناعة والتجارة لإحلال الواردات."), table_cell)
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
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("1.2. ثلاثة مسميات رسمية معتمدة لمشروع المنحة لدى الفوند (Наименование проекта)"), h2_style))
    story.append(Paragraph(ar("يخضع عنوان المشروع في صندوق دعم الابتكارات (ФСИ) لضوابط لغوية وعلمية صارمة، حيث يجب أن يخلو من أي شعارات ترويجية وأن يوضح المخرج التقني بدقة:"), body_style))
    
    titles_p = [
        "العنوان الأول (الموصى به بشدة لمسار Н4 - يجمع بين الهاردوير والسوفتوير والذكاء الاصطناعي):\n"
        "Разработка программно-аппаратного комплекса модульного 6-осевого учебного робота-манипулятора с обратной связью по положению и локальной системой имитационного машинного обучения\n"
        "الترجمة: «تطوير منظومة برمجية-عتادية لذراع روبوتية تعليمية معيارية بـ 6 محاور مع تغذية راجعة بالموضع ونظام محلي للتعلم الآلي بالمحاكاة».\n"
        "المبرر: يوضح الهيكل الكامل للمشروع (عتاد وبرمجيات)، ويثبت عدد المحاور (6 محاور صناعية)، والتغذية الراجعة الدقيقة، والجدة العلمية الرئيسية (التعلم الحركي ACT أوفلاين).",
        
        "العنوان الثاني (لمسار Н4 - يركز على التحكم التوأمي الثنائي والإنكودرات المطلقة):\n"
        "Разработка отечественного биманипуляционного робототехнического комплекса прямого телеуправления на базе абсолютных магнитных энкодеров и алгоритмов автономного воспроизведения траекторий\n"
        "الترجمة: «تطوير مجمع روبوتي محلي بذراعين للتحكم المباشر عن بعد يعتمد على إنكودرات مغناطيسية مطلقة وخوارزميات إعادة إنتاج المسار ذاتياً».\n"
        "المبرر: يضع تركيزاً قوياً على التفاعل الفيزيائي Leader-Follower وإحلال الواردات ودقة الحساسات المغناطيسية.",
        
        "العنوان الثالث (لمسار Н1 أو Н4 - يركز على وحدة الترقية الذكية والاستقلالية السحابية):\n"
        "Разработка универсальной встраиваемой программно-аппаратной платформы интеллектуального управления сервоприводами и автономного обучения манипуляционных роботов без облачной зависимости\n"
        "الترجمة: «تطوير منصة برمجية مدمجة شاملة للتحكم الذكي بمحركات السيرفو وتدريب الروبوتات ذاتياً دون الحاجة إلى السحابة الخارجية».\n"
        "المبرر: يبرز قابلية المنظومة لتحديث أي روبوتات قديمة وتحويلها لروبوتات ذكية مع حماية البيانات والعمل دون إنترنت."
    ]
    for tp in titles_p:
        story.append(Paragraph(ar(f"• {tp}"), bullet_style))
    
    story.append(Paragraph(ar("1.3. خمسة مسميات قانونية للشركة (ООО) مطابقة للمادة 1473 من القانون المدني الروسي"), h2_style))
    story.append(Paragraph(ar("تشترط المادة 1473 من القانون المدني للاتحاد الروسي (ст. 1473 ГК РФ) أن يكون اسم الشركة باللغة الروسية (حروف كيريلية)، ويحظر استخدام كلمات 'روسيا' أو 'الاتحاد الروسي' أو مشتقاتها (مثل Рос-) إلا بمرسوم حكومي خاص. وفيما يلي 5 أسماء مستوفية للشروط بالكامل:"), body_style))
    
    ooo_data = [
        [Paragraph(ar("اسم الشركة (ООО)"), table_hdr), Paragraph(ar("السند القانوني والمطابقة للمادة 1473 ГК РФ"), table_hdr), Paragraph(ar("الانطباع المؤسسي لدى الجامعات والشركاء"), table_hdr)],
        [
            Paragraph(ar("ООО «Нейромеханика»"), table_cell_bold),
            Paragraph(ar("تركيب لغوي لمصطلحات علمية شائعة. لا توجد أي موانع قانونية، وحماية كاملة."), table_cell),
            Paragraph(ar("طابع شركات التكنولوجيا العميقة (DeepTech). ممتاز للمنح وجذب المستثمرين."), table_cell)
        ],
        [
            Paragraph(ar("ООО «Синхророботикс»"), table_cell_bold),
            Paragraph(ar("تعريب لمصطلح هندسي متعارف عليه. لا توجد شبهة احتكار لعلامات تجارية أخرى."), table_cell),
            Paragraph(ar("شركة ناشئة تكنولوجية ذات طابع هندسي حديث ومتطور."), table_cell)
        ],
        [
            Paragraph(ar("ООО «Интеллектуальные Манипуляторы»"), table_cell_bold),
            Paragraph(ar("تسمية وصفية مباشرة مطابقة لقواعد اللغة الروسية ومستوفية للشروط القانونية."), table_cell),
            Paragraph(ar("واضحة ومباشرة وتسهل تعامل المحاسبين والجامعات ومسؤولي التوريدات الحكومية."), table_cell)
        ],
        [
            Paragraph(ar("ООО «Киберзвено»"), table_cell_bold),
            Paragraph(ar("تركيب مبتكر جديد كلياً. صفر مخاطر تشابه مع أي علامات تجارية مسجلة سابقاً."), table_cell),
            Paragraph(ar("اسم روسي وطني رصين يلقى قبولاً كبيراً في برامج دعم الصناعة الوطنية."), table_cell)
        ],
        [
            Paragraph(ar("ООО «Мехатронные Обучающие Системы»\n(ООО «МОС»)"), table_cell_bold),
            Paragraph(ar("اسم إنتاجي وتصميمي كلاسيكي متوافق مع كافة المعايير الروسية."), table_cell),
            Paragraph(ar("اسم أكاديمي تقليدي يمنح ثقة كاملة للجان المناقصات الجامعية والمعاهد الفنية."), table_cell)
        ]
    ]
    t_ooo = Table(ooo_data, colWidths=[usable_width*0.25, usable_width*0.42, usable_width*0.33])
    t_ooo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_ooo)
    story.append(Spacer(1, 10))
    
    # =========================================================================
    # SECTION 2: FSI COMPETITION ANALYSIS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("2. فحص متطلبات وشروط منحة «ستارت أب الطلاب» (الدورة الثامنة 2026)"), h1_style))
    story.append(Paragraph(ar(
        "تُنفذ مسابقة «ستارت أب الطلاب» من قبل صندوق دعم المشروعات الصغيرة المبتكرة (ФСИ) ضمن المشروع الفيدرالي 'منصة ريادة الأعمال التكنولوجية الجامعية'. وبالتزامن مع شهر نوفمبر 2026، تم فتح باب التقديم للدورة الثامنة:"
    ), body_style))
    
    rules_data = [
        [Paragraph(ar("بند المسابقة"), table_hdr), Paragraph(ar("الشرط الرسمي واللوائح المعتمدة"), table_hdr), Paragraph(ar("التوجيه العملي للمتقدم"), table_hdr)],
        [
            Paragraph(ar("مواعيد استقبال الطلبات"), table_cell_bold),
            Paragraph(ar("بدأ التقديم في 29 أكتوبر 2026، وينتهي في 01 ديسمبر 2026 الساعة 10:00 صباحاً بتوقيت موسكو."), table_cell),
            Paragraph(ar("موعد قاطع لا يقبل التمديد. خوادم التقديم تصاب بضغط شديد في آخر 48 ساعة، لذا يجب الإرسال مبكراً."), table_cell)
        ],
        [
            Paragraph(ar("قيمة المنحة المالية"), table_cell_bold),
            Paragraph(ar("1,000,000 روبل روسي (دعم مالي غير قابل للاسترداد بنسبة 100%)."), table_cell),
            Paragraph(ar("تُصرف المنحة على دفعتين (ترانشين) لحساب الشركة المؤسسة (ООО) في أحد البنوك المعتمدة."), table_cell)
        ],
        [
            Paragraph(ar("شروط المتقدم القانونية"), table_cell_bold),
            Paragraph(ar("طالب مقيد (بكالوريوس، ماجستير، دكتوراه) في إحدى الجامعات أو المعاهد العليا الروسية."), table_cell),
            Paragraph(ar("يجب ألا يكون لديه عقود منح سابقة غير مغلقة مع الفوند، وأن يمتلك نسبة لا تقل عن 51% من شركة ООО."), table_cell)
        ],
        [
            Paragraph(ar("الالتزامات الإلزامية للفائز"), table_cell_bold),
            Paragraph(ar("1. تأسيس شركة ООО ويكون المتقدم مديراً لها وشريكاً بنسبة >= 51%.\n"
                         "2. إطلاق موقع إلكتروني رسمي للمشروع على الإنترنت.\n"
                         "3. تسجيل براءة برمجية في هيئة الملكية الفكرية الروسية (Роспатент).\n"
                         "4. إعداد تقرير علمي فني وتقرير مالي لإثبات النفقات.\n"
                         "5. إعداد دراسة وخطة عمل تجارية متكاملة."), table_cell),
            Paragraph(ar("جميع هذه الالتزامات محددة ببنود ملزمة في عقد المنحة، والتقصير في تنفيذها يترتب عليه استرداد الأموال."), table_cell)
        ]
    ]
    t_rules = Table(rules_data, colWidths=[usable_width*0.25, usable_width*0.4, usable_width*0.35])
    t_rules.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_rules)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("2.1. المقارنة التحليلية للمسارات: مسار Н1 (التقنيات الرقمية) مقابل مسار Н4 (الأجهزة الجديدة)"), h2_style))
    story.append(Paragraph(ar(
        "يعد اختيار المسار المناسب عاملاً حاسماً يحدد فرصة الفوز بالمنحة بنسبة تتجاوز 40%. وفيما يلي تفنيد دقيق للفارق بين المسارين:"
    ), body_style))
    
    lots_data = [
        [Paragraph(ar("معيار المقارنة"), table_hdr), Paragraph(ar("مسار Н1: التقنيات الرقمية"), table_hdr), Paragraph(ar("مسار Н4: الأجهزة والإنتاج الذكي (الموصى به)"), table_hdr)],
        [
            Paragraph(ar("طبيعة ونطاق المشاريع"), table_cell_bold),
            Paragraph(ar("برمجيات مجردة، مواقع ومنصات إلكترونية، تطبيقات هواتف، خوارزميات وخدمات سحابية."), table_cell),
            Paragraph(ar("أجهزة ميكاترونكس، روبوتات، حساسات ذكية، أجهزة قياس، وبوردات وأنظمة تحكم مدمجة."), table_cell)
        ],
        [
            Paragraph(ar("كثافة المنافسة وعدد الطلبات"), table_cell_bold),
            Paragraph(ar("مرتفعة للغاية (يمثل بين 35% إلى 42% من إجمالي طلبات روسيا كلها). آلاف التطبيقات المكررة."), table_cell),
            Paragraph(ar("معتدلة إلى منخفضة (15% إلى 20% فقط من الطلبات) لصعوبة متطلبات العتاد والدوائر."), table_cell)
        ],
        [
            Paragraph(ar("خلفية المحكمين والخبراء"), table_cell_bold),
            Paragraph(ar("مبرمجون وخبراء استثمار في السوفتوير، يركزون على المعمارية البرمجية ومعدلات نمو الزوار."), table_cell),
            Paragraph(ar("دكاترة ومهندسو أجهزة وميكاترونكس ورؤساء أقسام تصنيع يبحثون عن إحلال الواردات العتادية."), table_cell)
        ],
        [
            Paragraph(ar("تقييم مشروعنا في هذا المسار"), table_cell_bold),
            Paragraph(ar("سيُنظر إليه كبرنامج تحكم عادي، وسيتم إغفال التميز الهندسي للبوردات والمواتير والإنكودرات."), table_cell),
            Paragraph(ar("مشروع متكامل ومبهر: وجود هاردوير فيزيائي عامل + دوائر KiCad + ذكاء محلي يضعه في قمة الترتيب."), table_cell)
        ],
        [
            Paragraph(ar("القرار الاستراتيجي الحاسم"), table_cell_bold),
            Paragraph(ar("مخاطرة عالية بسبب التكدس الشديد لمشاريع البرمجيات."), table_cell),
            Paragraph(ar("التوصية القاطعة بالتقديم في مسار Н4 لضمان أعلى فرصة فوز ممكنة."), table_cell)
        ]
    ]
    t_lots = Table(lots_data, colWidths=[usable_width*0.22, usable_width*0.39, usable_width*0.39])
    t_lots.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_lots)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("2.2. معايير التقييم لدى خبراء الفوند وكيفية حصد أعلى الدرجات"), h2_style))
    story.append(Paragraph(ar("تخضع كل استمارة لتقييم أعمى ومستقل من قِبل خبيرين على الأقل وفق 3 محاور رئيسية (من 0 إلى 10 درجات):"), body_style))
    
    crit_p = [
        "1. الجدة العلمية والمستوى التقني (وزن المعيار 0.35): يقوم الخبراء بفحص ما إذا كان المشروع مجرد تجميع لقطع جاهزة أم يقدم ابتكاراً حقيقياً. نثبت تفوقنا في الاستمارة عبر: (أ) خوارزمية فلتر التنعيم المتكيف 1€ والفك المستمر لطور الإنكودر المغناطيسي AS5600 على متحكم ESP32-C3؛ (ب) معمارية التعلم بالمحاكاة ACT مع الرؤية المزدوجة محلياً 100% دون خوادم سحابية أجنبية؛ (ج) الدوائر المطبوعة المعيارية المفتوحة مع فلاتر LC لمنع الضوضاء النابضة لمواتير السيرفو.",
        "2. آفاق التسويق والجدوى التجارية (وزن المعيار 0.35): يقيم الخبراء واقعية خطة المبيعات. أكبر سبب لرفض المشاريع هو كتابة مبيعات خيالية بالآلاف في السنة الأولى. خطتنا تنص بوضوح واحترافية على إنتاج دفعة تجريبية واقعية تماماً قوامها 25 طقماً في السنة الأولى للأندية والجامعات الشريكة، وهو ما يحصل على ثقة الخبير واحترامه الكامل.",
        "3. كفاءة الفريق وإمكانية تنفيذ الخطة (وزن المعيار 0.30): يتم إثبات امتلاك الفريق لكافة المهارات المطلوبة: التصميم الميكانيكي ثلاثي الأبعاد، وتصميم الدوائر في KiCad، والبرمجة المدمجة بلغة C++، وبرمجة الذكاء الاصطناعي وبايثون. وجود برنامج Robo_I Studio V6 شغالاً بالفعل يمنحنا الدرجة النهائية في الجاهزية."
    ]
    for cp in crit_p:
        story.append(Paragraph(ar(f"• {cp}"), bullet_style))
    
    # =========================================================================
    # SECTION 3: MARKET & COMPETITOR ANALYSIS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("3. دراسة السوق الروسي للروبوتات التعليمية والمنافسين بأسعار 2026 الحقيقية"), h1_style))
    story.append(Paragraph(ar(
        "يشهد سوق التعليم الهندسي في روسيا تحولاً جذرياً غير مسبوق نتيجة لخروج الشركات الغربية الموردة (مثل LEGO Education و Fischertechnik)، والتوجه الروسي الرسمي الحازم نحو بناء قاعدة وطنية للميكاترونكس والتحكم الآلي بدعم حكومي واسع:"
    ), body_style))
    
    story.append(Paragraph(ar("3.1. التقدير الكمي لأحجام السوق (TAM / SAM / SOM) في روسيا"), h2_style))
    
    tam_data = [
        [Paragraph(ar("المؤشر السوقي"), table_hdr), Paragraph(ar("القيمة المالية (مليون روبل)"), table_hdr), Paragraph(ar("الحجم بالوحدات التعليمية"), table_hdr), Paragraph(ar("طريقة الحساب ومصادر البيانات الرسمية"), table_hdr)],
        [
            Paragraph(ar("السوق الكلي المتاح\n(TAM)"), table_cell_bold),
            Paragraph(ar("18,500 مليون ₽\n(18.5 مليار روبل)"), table_cell),
            Paragraph(ar("نحو 120,000 مقعد / طقم تعليمي"), table_cell),
            Paragraph(ar("إجمالي ميزانيات الدولة والمؤسسات المخصصة لتجهيز معامل المدارس والمراكز التكنولوجية (المشروع الوطني للتعليم، مراكز Точка роста، وشبكة Кванториум)."), table_cell)
        ],
        [
            Paragraph(ar("السوق المتاح الفعلي\n(SAM)"), table_cell_bold),
            Paragraph(ar("3,200 مليون ₽\n(3.2 مليار روبل)"), table_cell),
            Paragraph(ar("نحو 35,000 ذراع وروبوت معملي"), table_cell),
            Paragraph(ar("سوق الأذرع الروبوتية المكتبية والخلايا المعملية للجامعات الروسية (800+ جامعة)، والمعاهد الفنية (3,500+ كلية)، ومراكز تكنولوجيا الشباب، ونوادي الروبوتات الخاصة."), table_cell)
        ],
        [
            Paragraph(ar("الحصة المستهدفة (3 سنوات)\n(SOM)"), table_cell_bold),
            Paragraph(ar("55.4 مليون ₽\n(1.7% من SAM)"), table_cell),
            Paragraph(ar("615 طقماً تراكمياً خلال 3 سنوات"), table_cell),
            Paragraph(ar("المبيعات المخططة للشركة: 25 طقماً (السنة الأولى) + 140 طقماً (السنة الثانية) + 450 طقماً (السنة الثالثة) عبر البيع المباشر والموزعين المعتمدين للمؤسسات التعليمية."), table_cell)
        ]
    ]
    t_tam = Table(tam_data, colWidths=[usable_width*0.2, usable_width*0.2, usable_width*0.22, usable_width*0.38])
    t_tam.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_tam)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("3.2. مصفوفة مقارنة المنافسين في السوق الروسي (وفق أسعار التوريد الحقيقية 2026)"), h2_style))
    story.append(Paragraph(ar("استناداً إلى رصد السوق الروسي والمتاجر المعتمدة ومناقصات المشتريات التعليمية، تم بناء جدول المقارنة الشامل الآتي:"), body_style))
    
    comp_data = [
        [Paragraph(ar("المنتج / المنافس"), table_hdr), Paragraph(ar("السعر بالروبل بروسيا"), table_hdr), Paragraph(ar("محاور الحركة"), table_hdr), Paragraph(ar("التغذية الراجعة والمحركات"), table_hdr), Paragraph(ar("الذكاء الاصطناعي والمحاكاة"), table_hdr), Paragraph(ar("انفتاح الدوائر وKiCad"), table_hdr)],
        [
            Paragraph(ar("Dobot Magician (EDU)\n(صيني مستورد عبر الموزعين)"), table_cell_bold),
            Paragraph(ar("352,800 ₽\n(حسب الموزع المعتمد)"), table_cell),
            Paragraph(ar("4 محاور (SCARA)"), table_cell),
            Paragraph(ar("محركات خطوية بإنكودر، بروتوكول مغلق تماماً."), table_cell),
            Paragraph(ar("محدود جداً عبر حاسوب خارجي ورؤية كلاسيكية."), table_cell),
            Paragraph(ar("مغلق كلياً: بوردة مصبوبة ولا يمكن صيانتها أو تعليمها."), table_cell)
        ],
        [
            Paragraph(ar("SO-ARM100 / 101\n(LeRobot HuggingFace مفتوح)"), table_cell_bold),
            Paragraph(ar("32,000–55,000 ₽ (فردي)\n65,000–110,000 ₽ (زوجي)"), table_cell),
            Paragraph(ar("6 محاور"), table_cell),
            Paragraph(ar("سيرفوهات تسلسلية ذكية Feetech STS3215."), table_cell),
            Paragraph(ar("يدعم LeRobot لكنه معقد ويتطلب حاسوب لينكس وخبرة Git."), table_cell),
            Paragraph(ar("مجرد ملفات ميكانيكية مطبوعة، ولا توجد دوائر مطبوعة أو منهج."), table_cell)
        ],
        [
            Paragraph(ar("Waveshare RoArm M2\n(موزعو روسيا / Supereyes)"), table_cell_bold),
            Paragraph(ar("34,869 ₽\n(في المتاجر الروسية)"), table_cell),
            Paragraph(ar("4 محاور"), table_cell),
            Paragraph(ar("سيرفوهات تسلسلية ST3215 مع متحكم ESP32."), table_cell),
            Paragraph(ar("لا يدعم التحكم المتزامن Leader-Follower، واجهة ويب فقط."), table_cell),
            Paragraph(ar("الدوائر مغلقة ومصنعة في الصين ولا يوجد مسار لتعلم KiCad."), table_cell)
        ],
        [
            Paragraph(ar("РОББО / R:ED\n(الشركات الروسية الكبرى)"), table_cell_bold),
            Paragraph(ar("65,000–100,000 ₽\n(للطقم الأساسي)"), table_cell),
            Paragraph(ar("0–2 محور (عربات)"), table_cell),
            Paragraph(ar("محركات DC عادية وسيرفوهات هواة 180 درجة رديئة."), table_cell),
            Paragraph(ar("غير موجود نهائياً، مجرد برمجة بلوكات سكراتش للمبتدئين."), table_cell),
            Paragraph(ar("توصيل أسلاك جاهزة دون التطرق لتصميم البوردات والدوائر."), table_cell)
        ],
        [
            Paragraph(ar("مشروعنا المقترح\n(НейроМеханика)"), table_cell_bold),
            Paragraph(ar("14,500 ₽ (فردي)\n58,000 ₽ (زوج كامل + كاميرات)"), table_cell_bold),
            Paragraph(ar("6 محاور كاملة\n(صناعية)"), table_cell_bold),
            Paragraph(ar("هجين فريد: Leader بإنكودرات AS5600، والتابع بسيرفوهات Feetech."), table_cell_bold),
            Paragraph(ar("محلي 100%: برنامج Robo_I Studio V6 مع رؤية مزدوجة وتدريب ACT أوفلاين."), table_cell_bold),
            Paragraph(ar("مفتوح بالكامل: مشاريع KiCad تعليمية، وتنظيم طاقة وفلاتر LC محلياً."), table_cell_bold)
        ]
    ]
    t_comp = Table(comp_data, colWidths=[usable_width*0.19, usable_width*0.18, usable_width*0.12, usable_width*0.18, usable_width*0.18, usable_width*0.15])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, c_light_bg]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#EBF8FF')),
        ('BOX', (0,-1), (-1,-1), 1.5, c_secondary),
        ('PADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("3.3. المزايا التنافسية الجوهرية وحصانة المشروع ضد التقليد"), h2_style))
    adv_points = [
        "كسر حاجز السعر: سعر الذراع الأساسي (14,500 روبل) أرخص بمقدار 2.5 مرة من البدائل الصينية المستوردة، وأرخص بـ 20 مرة من روبوت Dobot الصناعي المعقد.",
        "الاستقلالية التامة عن السحابة: برنامج Robo_I Studio V6 يعمل بنسبة 100% بدون إنترنت على أجهزة الحاسوب المدرسية العادية، مما يتوافق تماماً مع القانون الفيدرالي الروسي رقم 152-ФЗ لحماية البيانات ويمنع التوقف حال انقطاع الشبكة.",
        "تعليم هندسي تطبيقي شامل: الطالب لا يتعلم فقط تحريك الروبوت، بل يرى مخططات KiCad الحقيقية، ويحسب تيارات المحولات (LM2596)، ويتعلم كيفية تصميم فلاتر منع التشويش (LC Filters) وبرمجة سجلات EEPROM.",
        "الحصانة التقنية (Moat): كود الفلترة المتكيفة 1€ على ESP32-C3 الذي يمنع رجفة الحساسات المغناطيسية، مع نظام المعايرة اللحظية، يوفر دقة حركة ناعمة ومتطابقة تماثل الأنظمة الاحترافية."
    ]
    for ap in adv_points:
        story.append(Paragraph(ar(f"• {ap}"), bullet_style))
    
    # =========================================================================
    # SECTION 4: TECHNICAL ARCHITECTURE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("4. المعمارية الهندسية المحدثة للمنظومة الروبوتية"), h1_style))
    story.append(Paragraph(ar(
        "استناداً إلى المنصة المعملية الحالية وأكواد برنامج Robo_I Studio V6، تم تثبيت المعمارية الهندسية ثنائية المستويات:"
    ), body_style))
    
    arch_data = [
        [Paragraph(ar("النظام الفرعي"), table_hdr), Paragraph(ar("المكونات والعتاد الفيزيائي"), table_hdr), Paragraph(ar("البرمجيات والخوارزميات المدمجة"), table_hdr), Paragraph(ar("القيمة التعليمية والتطبيقية"), table_hdr)],
        [
            Paragraph(ar("الذراع القائد\n(Leader Arm)"), table_cell_bold),
            Paragraph(ar("هيكل خفيف 6 محاور، متحكم ESP32-C3، و6 إنكودرات مغناطيسية AS5600 عبر شينة I2C بسرعة 115200 باود مع مغناطيسات نيوديميوم دقيقة."), table_cell),
            Paragraph(ar("كود C++ متطور مع فلتر 1€ لامتصاص الاهتزاز، وفك طور مستمر دون حدود دوران، وتشخيص حالة المغناطيس لحظياً."), table_cell),
            Paragraph(ar("تعلم الحساسات المغناطيسية، وبروتوكول I2C، ومعالجة الإشارات اللحظية وتصفية الضوضاء."), table_cell)
        ],
        [
            Paragraph(ar("الذراع التابع\n(Follower Arm)"), table_cell_bold),
            Paragraph(ar("هيكل صلب 6 محاور من بلاستيك PETG، و6 محركات سيرفو تسلسلية Feetech STS3215 بعزم 30 كجم·سم مع تروس معدنية وخط UART نصف-دوبلكس بسرعة 1 ميجابت."), table_cell),
            Paragraph(ar("بروتوكول اتصال مباشر FeetechBus، قراءة تيارات وحرارة المواتير، وبرمجة حدود الزوايا القصوى في ذاكرة EEPROM لمنع الانحشار."), table_cell),
            Paragraph(ar("تعلم الاتصالات الصناعية التسلسلية، الميكاترونكس العضلية، حلقات التحكم المغلقة PID، والحمايات الحرارية."), table_cell)
        ],
        [
            Paragraph(ar("بوردة القوى والتنظيم\n(Power PCB)"), table_cell_bold),
            Paragraph(ar("دخل تيار مستمر DC 8–12 فولت، محول خافض للجهد 5 فولت حتى 8 أمبير للمواتير، منظم LDO 3.3 فولت للمنطق، وفلتر LC (ملف + مكثف 2200 ميكروفاراد + سيراميك 0.1)."), table_cell),
            Paragraph(ar("عزل تام لدوائر القدرة عن دوائر التحكم، منع إعادة تشغيل المتحكم عند سحب التيار المفاجئ (Brown-out)، وتأريض على شكل نجمة Star Grounding."), table_cell),
            Paragraph(ar("تعلم تصميم البوردات في KiCad، وإلكترونيات القوى والمحولات النبضية، والتخلص من التداخل الكهرومغناطيسي."), table_cell)
        ],
        [
            Paragraph(ar("بيئة التحكم والذكاء\n(Robo_I Studio V6)"), table_cell_bold),
            Paragraph(ar("حاسوب الطالب العادي (ويندوز أو لينكس)، كاميرتان USB (رؤية علوية Top ورؤية عند القبضة Wrist)، ومحولات USB-UART."), table_cell),
            Paragraph(ar("بايثون مع CustomTkinter، معايرة نسبية للأوفست، تتبع أهداف (HSV Mask + Motion + YOLO)، وتدريب نماذج ACT محلياً 100%."), table_cell),
            Paragraph(ar("تعلم بنية البرمجيات المكتبية، تعدد الخيوط (Multithreading)، الرؤية الحاسوبية، وتدريب الشبكات العصبية العميقة."), table_cell)
        ]
    ]
    t_arch = Table(arch_data, colWidths=[usable_width*0.2, usable_width*0.27, usable_width*0.28, usable_width*0.25])
    t_arch.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_arch)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("4.1. حسم التعارضات مع المسودات القديمة وتثبيت الواقع الهندسي"), h2_style))
    story.append(Paragraph(ar(
        "يتم تثبيت الصياغات الحاسمة التالية في استمارة الفوند:\n"
        "1. اعتماد متحكم ESP32-C3 بدلاً من RP2040 القديم: يوفر ESP32-C3 سرعة تردد 160 ميجاهرتز، ودعماً للاتصال اللاسلكي Wi-Fi/BLE للترقيات المستقبلية، ومتحكم USB-Serial JTAG مدمج يتيح للطلاب إعادة البرمجة وتحديث السوفتوير مباشرة دون مبرمج خارجي.\n"
        "2. تثبيت معيار 6 محاور صناعية (6-DOF): تتيح المحاور الستة حركة كاملة ومطابقة لمعايير أذرع المصانع في الفضاء ثلاثي الأبعاد (X, Y, Z, Roll, Pitch, Yaw)، وهو ما لا تتيحه الروبوتات البسيطة ذات الـ 4 محاور.\n"
        "3. استبعاد التدريب السحابي الخارجي: كافة نماذج الذكاء الاصطناعي يتم تدريبها وتشغيلها محلياً على جهاز الطالب، مما يضمن الامتثال الكامل للقانون الفيدرالي الروسي رقم 152-ФЗ لحماية البيانات وسرية الأبحاث."
    ), body_style))
    
    # =========================================================================
    # SECTION 5: REGULATORY & GTM ROADMAP
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("5. استراتيجية النزول للسوق (GTM) والبيئة التنظيمية والشهادات"), h1_style))
    story.append(Paragraph(ar(
        "يتطلب بيع الأجهزة التعليمية في روسيا اجتياز حواجز تنظيمية دقيقة. وأي خطأ في تصنيف المنتج قد يؤدي لاستنزاف ميزانية الشركة في شهادات غير مطلوبة. وفيما يلي المسار القانوني الصحيح:"
    ), body_style))
    
    story.append(Paragraph(ar("5.1. السند القانوني للإعفاء التام من لائحة ألعاب الأطفال المعقدة (ТР ТС 008/2011)"), h2_style))
    story.append(Paragraph(ar(
        "إن تصنيف المنتج كـ 'لعبة أطفال' يجبر الشركة على إجراء اختبارات سمية وسريرية مكلفة جداً (بين 150 إلى 300 ألف روبل لكل طراز)، وهو ما يستنزف ربع ميزانية المنحة بالكامل.\n"
        "الحل القانوني الرسمي: استناداً إلى البند رقم 14 من الملحق رقم 1 للائحة التوافق الجمركي ТР ТС 008/2011 «حول سلامة الألعاب»، فإن المنتجات المخصصة للاستخدام في العملية التعليمية في المدارس والجامعات وتحت إشراف المدرسين والبالغين لا تُعتبر ألعاباً ولا تخضع لهذه اللائحة نهائياً."
    ), body_style))
    
    story.append(Paragraph(ar("5.2. المسار التنظيمي السليم: إقرار التوافق الكهرومغناطيسي (ТР ТС 020/2011)"), h2_style))
    story.append(Paragraph(ar(
        "يتم طرح المنتج في الأسواق تحت التوصيف الرسمي الآتي: «معدات وأجهزة تعليمية معملية: مجمع روبوتي تعليمي بنظام تحكم برمجي».\n"
        "• الأجهزة ذات الجهد المنخفض (ТР ТС 004/2011): لا تنطبق على روبوتنا، لأن جهد التشغيل هو 12 فولت DC (واللائحة تطبق فقط على التيارات التي تتجاوز 75 فولت تيار مستمر). ومحول الطاقة 220V->12V يتم شراؤه جاهزاً وحاملاً لشهادة ЕАС مسبقاً.\n"
        "• التوافق الكهرومغناطيسي (ТР ТС 020/2011) وحظر المواد الخطرة (ТР ЕАЭС 037/2016): يتم استخراج إقرار مطابقة (Декларация о соответствии ЕАС) عبر مختبر معتمد بتكلفة لا تتجاوز 18,000 إلى 25,000 روبل فقط، وهي مدرجة بالكامل في ميزانيتنا."
    ), body_style))
    
    story.append(Paragraph(ar("5.3. خارطة طريق المبيعات عبر 3 مراحل زمنية (GTM Roadmap)"), h2_style))
    
    gtm_data = [
        [Paragraph(ar("المرحلة والمدة"), table_hdr), Paragraph(ar("الجمهور وقنوات التوزيع المستهدفة"), table_hdr), Paragraph(ar("الآلية القانونية للمشتريات"), table_hdr), Paragraph(ar("المستهدفات والنتائج المحققة"), table_hdr)],
        [
            Paragraph(ar("المرحلة 1: التجريبية\n(الشهور 1–12)\nفترة منحة الفوند"), table_cell_bold),
            Paragraph(ar("نوادي الروبوتات الخاصة، مراكز المبتكرين ЦМИТ، وكليات الروبوتات في الجامعات الشريكة."), table_cell),
            Paragraph(ar("عقود بيع وتوريد تجارية مباشرة بين الشركات والأفراد (B2B / B2C) دون قيود المناقصات."), table_cell),
            Paragraph(ar("بيع 25 طقماً تجريبياً، وتطوير المناهج، والحصول على 5 خطابات ومحاضر تشغيل معتمدة."), table_cell)
        ],
        [
            Paragraph(ar("المرحلة 2: الجامعية\n(الشهور 13–24)\nالتوسع والنمو"), table_cell_bold),
            Paragraph(ar("كليات الهندسة، المعاهد الفنية СПО، مراكز آيتي كيوب IT-куб، والمدارس الخاصة."), table_cell),
            Paragraph(ar("صفقات المشتريات المباشرة الصغيرة حتى 600 ألف روبل بموجب البند 4 الفقرة 1 المادة 93 من القانون 44-ФЗ وقانون 223-ФЗ."), table_cell),
            Paragraph(ar("بيع 140 طقماً، وتسجيل برنامج Robo_I Studio في سجل البرمجيات الوطنية بوزارة التنمية الرقمية."), table_cell)
        ],
        [
            Paragraph(ar("المرحلة 3: الحكومية\n(الشهور 25–36)\nالمناقصات الكبرى"), table_cell_bold),
            Paragraph(ar("المدارس الحكومية الكبرى، مراكز كفانتوريوم، وتجهيزات المدارس وفق المشاريع الوطنية."), table_cell),
            Paragraph(ar("المناقصات الإلكترونية العامة وفق القانون 44-ФЗ والتوريد وفق قرار وزارة التعليم رقم 804."), table_cell),
            Paragraph(ar("بيع 450 طقماً سنوياً، والتسجيل في سجل المنتجات الصناعية الروسية بوزارة الصناعة (ПП РФ 719)."), table_cell)
        ]
    ]
    t_gtm = Table(gtm_data, colWidths=[usable_width*0.22, usable_width*0.3, usable_width*0.28, usable_width*0.2])
    t_gtm.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_gtm)
    story.append(Spacer(1, 8))
    
    # =========================================================================
    # SECTION 6: UNIT ECONOMICS & 1M BUDGET
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("6. اقتصاديات الوحدة، الخطة المالية لـ 3 سنوات، وسِمتة المنحة (1,000,000 ₽)"), h1_style))
    story.append(Paragraph(ar(
        "بُني النموذج المالي على فرضيات صارمة لضبط تكاليف الخامات والمكونات (BOM) وتحقيق هامش ربح إجمالي ممتاز:"
    ), body_style))
    
    story.append(Paragraph(ar("6.1. اقتصاديات منتجات السلسلة (تكلفة الخامات BOM مقابل سعر البيع المستهدف)"), h2_style))
    
    unit_data = [
        [Paragraph(ar("المنتج والمواصفات"), table_hdr), Paragraph(ar("محتويات الطقم والجمهور المستهدف"), table_hdr), Paragraph(ar("تكلفة الخامات BOM"), table_hdr), Paragraph(ar("سعر البيع المستهدف"), table_hdr), Paragraph(ar("هامش الربح الإجمالي"), table_hdr)],
        [
            Paragraph(ar("الذراع الفردي الأساسي\n(Entry Single Arm)"), table_cell_bold),
            Paragraph(ar("ذراع 6 محاور مع بوردة تحكم، محول طاقة 12V، والنسخة الأساسية من برنامج بايثون."), table_cell),
            Paragraph(ar("6,200 ₽"), table_cell),
            Paragraph(ar("14,500 ₽"), table_cell_bold),
            Paragraph(ar("8,300 ₽\n(57.2%)"), table_cell)
        ],
        [
            Paragraph(ar("الذراع التعليمي المتقدم\n(Edu Arm Pro)"), table_cell_bold),
            Paragraph(ar("ذراع بسيرفوهات Feetech معدنية مع كاميرا USB وكورس تدريبي لتصميم بوردات KiCad."), table_cell),
            Paragraph(ar("12,400 ₽"), table_cell),
            Paragraph(ar("28,500 ₽"), table_cell_bold),
            Paragraph(ar("16,100 ₽\n(56.5%)"), table_cell)
        ],
        [
            Paragraph(ar("طقم الذراعين المتزامنين\n(Dual-Arm AI Kit)"), table_cell_bold),
            Paragraph(ar("طقم زوجي: ذراع Leader بإنكودرات AS5600 + ذراع Follower مع كاميرتين وحزمة تدريب ACT."), table_cell),
            Paragraph(ar("24,500 ₽"), table_cell),
            Paragraph(ar("58,000 ₽"), table_cell_bold),
            Paragraph(ar("33,500 ₽\n(57.8%)"), table_cell)
        ],
        [
            Paragraph(ar("وحدة الترقية الذكية\n(Smart Upgrade Module)"), table_cell_bold),
            Paragraph(ar("طقم إنكودرات AS5600 ومتحكم لترقية السيرفوهات العادية وتحويلها لمواتير ذكية مع البرنامج."), table_cell),
            Paragraph(ar("2,800 ₽"), table_cell),
            Paragraph(ar("8,900 ₽"), table_cell_bold),
            Paragraph(ar("6,100 ₽\n(68.5%)"), table_cell)
        ]
    ]
    t_unit = Table(unit_data, colWidths=[usable_width*0.22, usable_width*0.32, usable_width*0.16, usable_width*0.16, usable_width*0.14])
    t_unit.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_unit)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("6.2. الخطة المالية الواقعية والمحافظة لـ 3 سنوات التدفقات النقدية والأرباح"), h2_style))
    
    fin3_data = [
        [Paragraph(ar("مؤشرات النشاط المالي"), table_hdr), Paragraph(ar("السنة 1 (منحة الفوند)"), table_hdr), Paragraph(ar("السنة 2 (التوسع والنمو)"), table_hdr), Paragraph(ar("السنة 3 (الإنتاج التجاري)"), table_hdr)],
        [
            Paragraph(ar("مبيعات: الذراع الفردي الأساسي (عدد)"), table_cell_bold),
            Paragraph(ar("10 أطقم (145,000 ₽)"), table_cell),
            Paragraph(ar("50 طقماً (725,000 ₽)"), table_cell),
            Paragraph(ar("150 طقماً (2,175,000 ₽)"), table_cell)
        ],
        [
            Paragraph(ar("مبيعات: الذراع الاحترافي المتقدم (عدد)"), table_cell_bold),
            Paragraph(ar("10 أطقم (285,000 ₽)"), table_cell),
            Paragraph(ar("50 طقماً (1,425,000 ₽)"), table_cell),
            Paragraph(ar("150 طقماً (4,275,000 ₽)"), table_cell)
        ],
        [
            Paragraph(ar("مبيعات: طقم الذراعين المتزامنين (عدد)"), table_cell_bold),
            Paragraph(ar("5 أطقم (290,000 ₽)"), table_cell),
            Paragraph(ar("30 طقماً (1,740,000 ₽)"), table_cell),
            Paragraph(ar("100 طقم (5,800,000 ₽)"), table_cell)
        ],
        [
            Paragraph(ar("مبيعات: وحدة الترقية الذكية (عدد)"), table_cell_bold),
            Paragraph(ar("0 (مرحلة البحث والتطوير)"), table_cell),
            Paragraph(ar("10 أطقم (89,000 ₽)"), table_cell),
            Paragraph(ar("50 طقماً (445,000 ₽)"), table_cell)
        ],
        [
            Paragraph(ar("إجمالي الوحدات المنتجة المباعة"), table_cell_bold),
            Paragraph(ar("25 طقماً تعليمياً"), table_cell_bold),
            Paragraph(ar("140 طقماً تعليمياً"), table_cell_bold),
            Paragraph(ar("450 طقماً تعليمياً"), table_cell_bold)
        ],
        [
            Paragraph(ar("إيرادات المبيعات التجارية"), table_cell_bold),
            Paragraph(ar("720,000 ₽"), table_cell),
            Paragraph(ar("3,979,000 ₽"), table_cell),
            Paragraph(ar("12,695,000 ₽"), table_cell)
        ],
        [
            Paragraph(ar("تمويل منحة الفوند (ФСИ)"), table_cell_bold),
            Paragraph(ar("1,000,000 ₽"), table_cell),
            Paragraph(ar("0 ₽ (أو منحة старт-1: 4 млн)"), table_cell),
            Paragraph(ar("0 ₽ (تمويل ذاتي بالكامل)"), table_cell)
        ],
        [
            Paragraph(ar("إجمالي التدفقات النقدية الداخلة"), table_cell_bold),
            Paragraph(ar("1,720,000 ₽"), table_cell_bold),
            Paragraph(ar("3,979,000 ₽"), table_cell_bold),
            Paragraph(ar("12,695,000 ₽"), table_cell_bold)
        ],
        [
            Paragraph(ar("تكلفة المواد الخام المباشرة (BOM)"), table_cell_bold),
            Paragraph(ar("308,500 ₽"), table_cell),
            Paragraph(ar("1,718,000 ₽"), table_cell),
            Paragraph(ar("5,435,000 ₽"), table_cell)
        ],
        [
            Paragraph(ar("المصاريف التشغيلية والإدارية (OPEX)"), table_cell_bold),
            Paragraph(ar("940,000 ₽ (مغطاة بالمنحة)"), table_cell),
            Paragraph(ar("1,450,000 ₽"), table_cell),
            Paragraph(ar("3,800,000 ₽"), table_cell)
        ],
        [
            Paragraph(ar("صافي الأرباح التشغيلية (EAT)"), table_cell_bold),
            Paragraph(ar("+471,500 ₽"), table_cell_bold),
            Paragraph(ar("+811,000 ₽"), table_cell_bold),
            Paragraph(ar("+3,460,000 ₽"), table_cell_bold)
        ]
    ]
    t_fin3 = Table(fin3_data, colWidths=[usable_width*0.35, usable_width*0.21, usable_width*0.22, usable_width*0.22])
    t_fin3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_fin3)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("6.3. ميزانية المنحة (Смета расходов — 1,000,000 ₽) متطابقة 100% مع لوائح الفوند"), h2_style))
    story.append(Paragraph(ar("تنص لائحة صندوق الفوند على شرط قانوني صارم: نفقات الخدمات والجهات الخارجية لا يجوز أن تتجاوز 25% (250,000 روبل). وفيما يلي توزيع البنود بدقة تامة:"), body_style))
    
    smeta_data = [
        [Paragraph(ar("بند الصرف الرسمي المعتمد لدى ФСИ"), table_hdr), Paragraph(ar("المبلغ (₽)"), table_hdr), Paragraph(ar("النسبة"), table_hdr), Paragraph(ar("التفصيل الاقتصادي والهدف من الصرف"), table_hdr)],
        [
            Paragraph(ar("1. بند الأجور والمرتبات\n(Оплата труда مع التأمينات والضرائب)"), table_cell_bold),
            Paragraph(ar("490,000 ₽"), table_cell_bold),
            Paragraph(ar("49.0%"), table_cell),
            Paragraph(ar("رواتب المدير التنفيذي ومهندس البرمجيات والميكاترونكس شاملة ضريبة الدخل (13%) والتأمينات الاجتماعية لشركات المشروعات الصغيرة المبتكرة."), table_cell)
        ],
        [
            Paragraph(ar("2. المواد الخام والمكونات\n(Сырье, материалы и комплектующие)"), table_cell_bold),
            Paragraph(ar("260,000 ₽"), table_cell_bold),
            Paragraph(ar("26.0%"), table_cell),
            Paragraph(ar("شراء 30 موتور سيرفو Feetech STS3215، ومتحكمات ESP32-C3، وإنكودرات AS5600، ومغناطيسات، وطباعة بوردات KiCad محلياً، وبلاستيك PETG، ومحولات 12V."), table_cell)
        ],
        [
            Paragraph(ar("3. خدمات ومقاولون خارجيون\n(أعمال وخدمات - حد أقصى 25%)"), table_cell_bold),
            Paragraph(ar("250,000 ₽"), table_cell_bold),
            Paragraph(ar("25.0%\n(الحد الأقصى)"), table_cell_bold),
            Paragraph(ar("• تسجيل البرنامج رسمياً في Роспатент (رسوم + محامي براءات): 25,000 ₽\n"
                         "• اختبارات وإصدار شهادة المطابقة ТР ТС 020/2011: 25,000 ₽\n"
                         "• برمجة واستضافة الموقع الرسمي للمشروع: 40,000 ₽\n"
                         "• أعمال خراطة وتشغيل معادن دقيقة لمفاصل الأذرع: 40,000 ₽\n"
                         "• خدمات محاسبية وقانونية لإعداد تقارير المنحة: 54,000 ₽\n"
                         "• إيجار مساحة عمل وتجهيزات في حاضنة أعمال: 66,000 ₽"), table_cell)
        ],
        [
            Paragraph(ar("الإجمالي العام لميزانية المنحة"), table_cell_bold),
            Paragraph(ar("1,000,000 ₽"), table_cell_bold),
            Paragraph(ar("100.0%"), table_cell_bold),
            Paragraph(ar("ميزانية متوازنة تماماً ومتوافقة 100% مع كافة اشتراطات الفوند القانونية والمالية."), table_cell_bold)
        ]
    ]
    t_smeta = Table(smeta_data, colWidths=[usable_width*0.27, usable_width*0.13, usable_width*0.12, usable_width*0.48])
    t_smeta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, c_light_bg]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#EDF2F7')),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_smeta)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("6.4. الخطة التقويمية لتنفيذ أعمال البحث والتطوير (المرحلة 1 والمرحلة 2)"), h2_style))
    
    cal_data = [
        [Paragraph(ar("المرحلة والمدة"), table_hdr), Paragraph(ar("تفاصيل وخطة أعمال البحث والتطوير (НИОКР)"), table_hdr), Paragraph(ar("المخرجات والنتائج الرسمية المطلوبة للتقفيل"), table_hdr)],
        [
            Paragraph(ar("المرحلة الأولى\n(الشهور 1–6)"), table_cell_bold),
            Paragraph(ar("1. تأسيس شركة ООО وفتح الحساب البنكي الرسمي.\n"
                         "2. إعداد الرسومات ووثائق التصميم الميكانيكي للهيكل 6 محاور.\n"
                         "3. ترقية واختبار النسخة النهائية من بوردة الطاقة في KiCad.\n"
                         "4. كتابة كود ESP32-C3 النهائي مع فلتر 1€ لامتصاص الاهتزاز.\n"
                         "5. تجميع واختبار النموذج المخبري للذراعين Leader-Follower.\n"
                         "6. إطلاق ونشر موقع المشروع الإلكتروني الرسمي على الإنترنت."), table_cell),
            Paragraph(ar("• السجل التجاري الرسمي للشركة (ЕГРЮЛ).\n"
                         "• ملفات التصميم الميكانيكي ومخططات KiCad.\n"
                         "• نموذج مختبري عامل تم اختباره معملياً.\n"
                         "• محضر الاختبارات المعملية الداخلية.\n"
                         "• رابط الموقع الإلكتروني العامل بنطاق .ru.\n"
                         "• التقرير الفني والمالي النصفي للمرحلة الأولى.\n"
                         "النتيجة: اعتماد المرحلة وصرف الدفعة الثانية من المنحة."), table_cell)
        ],
        [
            Paragraph(ar("المرحلة الثانية\n(الشهور 7–12)"), table_cell_bold),
            Paragraph(ar("1. تطوير وحدة الرؤية الحاسوبية المزدوجة (Top+Wrist) في البرنامج.\n"
                         "2. دمج خوارزميات التعلم بالمحاكاة ACT للعمل محلياً أوفلاين.\n"
                         "3. تسجيل البرنامج رسمياً لدى هيئة الملكية الفكرية Роспатент.\n"
                         "4. إجراء الفحوصات واستخراج شهادة المطابقة ТР ТС 020/2011.\n"
                         "5. تصنيع وتجميع الدفعة التجريبية الأولى (25 طقماً).\n"
                         "6. تنفيذ تجارب تشغيلية في 3 معاهد ونوادي روبوتات شريكة.\n"
                         "7. إعداد دراسة وخطة العمل التجارية المستقبلية للمشروع."), table_cell),
            Paragraph(ar("• شهادة براءة تسجيل البرنامج من Роспатент.\n"
                         "• إقرار المطابقة الكهرومغناطيسية ТР ТС 020/2011.\n"
                         "• محاضر التشغيل والتجربة في المعامل (3 محاضر).\n"
                         "• خطة العمل التجارية المكتملة للتسويق.\n"
                         "• التقرير الفني والمالي الختامي الشامل.\n"
                         "النتيجة: إغلاق المنحة بنجاح واعتماد براءة الذمة المالية."), table_cell)
        ]
    ]
    t_cal = Table(cal_data, colWidths=[usable_width*0.2, usable_width*0.45, usable_width*0.35])
    t_cal.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cal)
    story.append(Spacer(1, 8))
    
    # =========================================================================
    # SECTION 7: CHECKLIST & LETTER TEMPLATES
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("7. دليل التقديم العملي وقوالب المستندات الرسمية"), h1_style))
    story.append(Paragraph(ar(
        "لضمان اجتياز التدقيق الشكلي (Формат-контроль) والوصول إلى مرحلة التحكيم المباشر وحصد أعلى الدرجات، يرجى اتباع الدليل الآتي:"
    ), body_style))
    
    story.append(Paragraph(ar("7.1. قائمة التحقق لرفع الطلب في البوابة الإلكترونية (online.fasie.ru)"), h2_style))
    chk_items = [
        "شهادة القيد الجامعية (Справка об обучении): استخراج شهادة رسمية حديثة من عمادة الكلية أو الدراسات العليا بختم أزرق حي (بتاريخ أكتوبر أو نوفمبر 2026)، مع التأكد التام من تطابق كتابة الاسم الروسي حرفياً مع جواز السفر والإقامة.",
        "استمارة بيانات المتقدم: تعبئة الملف الشخصي بالكامل والتأكد من عدم وجود شركات سابقة متعثرة أو منح غير مغلقة للمتقدم.",
        "العرض التقديمي للمشروع (PDF حتى 10 ميجابايت): إعداد 10 إلى 12 شريحة مرتبة كالتالي: (المشكلة -> الحل المقترح -> التكنولوجيا المبتكرة -> المقارنة مع Dobot الصيني -> السوق الروسي -> خطة المبيعات -> الفريق -> الإنجاز الفعلي القائم).",
        "مقطع الفيديو الترويجي (Video Pitch حتى 3 دقائق): رفعه على Yandex Disk أو VK Video أو Rutube برابط مفتوح للعامة بدون كلمة سر. يجب تصوير الروبوت الفعلي وهو يتحرك بدقة والمزامنة اللحظية بين اليدين واستعراض واجهة البرنامج.",
        "خطابات الدعم الرسمية (2 إلى 3 خطابات على الأقل): الحصول على خطابات مختومة من كليتك أو معمل الروبوتات أو نوادي تكنولوجيا الشباب.",
        "إدخال الميزانية والخطة الزمنية: نقل الأرقام بدقة من الجداول الواردة في هذا التقرير مع مراعاة ألا تتعدى الخدمات الخارجية 250,000 روبل."
    ]
    for ci in chk_items:
        story.append(Paragraph(ar(f"[  ] {ci}"), bullet_style))
        story.append(Spacer(1, 2))
        
    story.append(Paragraph(ar("7.2. قالب خطاب الدعم والتأييد الرسمي للطباعة (Письмо поддержки)"), h2_style))
    story.append(Paragraph(ar("يُطبع هذا الخطاب على الورق الرسمي للكلية أو معمل الروبوتات الشريك في روسيا مع توقيع المسؤول وختم الجهة:"), body_style))
    
    letter_text = (
        "Дирекции Фонда содействия инновациям\n"
        "ПИСЬМО ПОДДЕРЖКИ ИННОВАЦИОННОГО ПРОЕКТА\n\n"
        "Настоящим [Наименование организации: например, ФГБОУ ВО «...» / АНО ДО «Школа робототехники...»] "
        "подтверждает высокую актуальность и практическую значимость научно-технического проекта "
        "«Разработка программно-аппаратного комплекса модульного 6-осевого учебного робота-манипулятора "
        "с обратной связью по положению и локальной системой имитационного машинного обучения», "
        "выполняемого [ФИО Заявителя].\n\n"
        "В настоящее время отечественная система инженерного образования испытывает острый дефицит "
        "в доступном учебно-лабораторном оборудовании, позволяющем комплексно изучать схемотехнику, "
        "микроконтроллерное управление и современные алгоритмы локального искусственного интеллекта.\n\n"
        "В случае победы проекта в конкурсе «Студенческий стартап» наша организация выражает готовность:\n"
        "1. Предоставить научно-лабораторную базу для проведения стендовых испытаний и калибровки опытных образцов.\n"
        "2. Выступить площадкой опытной апробации пилотной партии манипуляторов в учебном процессе в 2026/2027 уч. году.\n"
        "3. Рассмотреть вопрос приобретения коммерческой партии учебных комплексов для оснащения лабораторий мехатроники.\n\n"
        "[Должность руководителя организации] ____________ / [ФИО] / (М.П.)\n\n"
        "---\n"
        "الترجمة المعتمدة للخطاب: إقرار موجه لإدارة صندوق دعم الابتكارات يؤكد فيه المعمل أو الكلية أهمية مشروع تطوير الروبوت التعليمي ذي الـ 6 محاور، واستعداد المعمل لتوفير بيئة اختبار النماذج واستضافة الدفعة التجريبية في التدريس وبحث شراء أطقم معملية بعد الفوز."
    )
    t_letter = Table([[Paragraph(ar(letter_text), callout_style)]], colWidths=[usable_width])
    t_letter.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F7FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#4A5568')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_letter)
    story.append(Spacer(1, 8))
    
    story.append(Paragraph(ar("7.3. مصفوفة المخاطر الأربعة واستراتيجيات التعامل معها واحتوائها"), h2_style))
    
    risk_data = [
        [Paragraph(ar("فئة الخطر"), table_hdr), Paragraph(ar("طبيعة الخطر وتأثيره المحتمل"), table_hdr), Paragraph(ar("استراتيجية الاحتواء والحيطة الفنية"), table_hdr)],
        [
            Paragraph(ar("خطر تكنولوجي"), table_cell_bold),
            Paragraph(ar("حدوث ضوضاء أو رجفة في قراءات الحساسات المغناطيسية AS5600 بسبب اهتزازات المحركات."), table_cell),
            Paragraph(ar("تطبيق فلتر 1€ المتكيف في كود المتحكم، واستخدام نظام المعايرة النسبية وفصل كابلات الإشارة ميكانيكياً."), table_cell)
        ],
        [
            Paragraph(ar("خطر سلاسل التوريد"), table_cell_bold),
            Paragraph(ar("تأخر وصول مواتير السيرفو الذكية Feetech بسبب اضطرابات الشحن والجمارك."), table_cell),
            Paragraph(ar("شراء شحنة كاملة تكفي إنتاج 25 طقماً دفعة واحدة فور استلام الدفعة الأولى من المنحة عبر وكلاء موثوقين داخل روسيا."), table_cell)
        ],
        [
            Paragraph(ar("خطر تنظيمي وقانوني"), table_cell_bold),
            Paragraph(ar("محاولة إلزام الروبوت بشهادات ألعاب الأطفال المعقدة ТР ТС 008/2011."), table_cell),
            Paragraph(ar("تثبيت صفة 'معدات معملية للأشخاص فوق 14 عاماً' في وثائق التشغيل بالاستناد للبند 14 ملحق 1 من اللائحة."), table_cell)
        ],
        [
            Paragraph(ar("خطر تسويقي وتجاري"), table_cell_bold),
            Paragraph(ar("طول دورة اتخاذ القرار في المشتريات الحكومية الكبرى عبر المناقصات 44-ФЗ."), table_cell),
            Paragraph(ar("الاعتماد الحصري في أول عامين على المبيعات المباشرة للمراكز الخاصة ومشتريات الجامعات المباشرة حتى 600 ألف روبل."), table_cell)
        ]
    ]
    t_risk = Table(risk_data, colWidths=[usable_width*0.22, usable_width*0.38, usable_width*0.4])
    t_risk.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, c_light_bg]),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_risk)
    story.append(Spacer(1, 8))
    
    # =========================================================================
    # REFERENCES / SOURCES
    # =========================================================================
    story.append(Paragraph(ar("8. قائمة المراجع والتشريعات المعتمدة في روسيا الاتحادية"), h1_style))
    refs = [
        "1. لائحة مسابقة «ستارت أب الطلاب» ضمن المشروع الفيدرالي 'منصة ريادة الأعمال التكنولوجية الجامعية' (صندوق دعم الابتكارات، 2026، الموقع fasie.ru).",
        "2. القانون المدني لروسيا الاتحادية (الجزء الرابع) الصادر برقم 230-ФЗ، المادة 1473 'الاسم التجاري للشركات'.",
        "3. اللائحة الفنية للاتحاد الجمركي 'حول سلامة الألعاب' (ТР ТС 008/2011) الصادرة بقرار المفوضية رقم 798 (الملحق رقم 1، البند 14).",
        "4. اللائحة الفنية للاتحاد الجمركي 'التوافق الكهرومغناطيسي للمعدات التقنية' (ТР ТС 020/2011) الصادرة بالقرار رقم 879.",
        "5. القانون الفيدرالي 'حول نظام التعاقد في المشتريات الحكومية' رقم 44-ФЗ (المادة 93، الشراء من المورد الوحيد للمشتريات الصغيرة حتى 600 ألف روبل).",
        "6. قرار وزارة التعليم والعلوم الروسية رقم 804 حول اعتماد معايير الأجهزة والمعدات التعليمية لمدارس ومعاهد روسيا الاتحادية.",
        "7. تقرير الرابطة الوطنية لرواد سوق الروبوتات في روسيا (НАУРР): 'دراسة سوق الروبوتات التعليمية والصناعية في روسيا 2024–2025'."
    ]
    for r in refs:
        story.append(Paragraph(ar(r), bullet_style))
    
    story.append(Spacer(1, 10))
    story.append(Paragraph(ar("تم إعداد وتدقيق هذا التقرير: المجموعة الاستشارية المتخصصة في مشاريع التكنولوجيا العميقة والمنح الروسية\nتاريخ التحديث: 26 نوفمبر 2026 | موسكو"), meta_style if 'meta_style' in locals() else body_style))
    
    doc.build(story, canvasmaker=ArabicNumberedCanvas)
    print(f"Full Arabic Report PDF generated successfully at: {filename}")

if __name__ == '__main__':
    out_pdf = r'd:\projekt\ARM\Robo_I_Studio_V6\FSI_Student_Startup_Full_Report_AR.pdf'
    build_full_arabic_pdf(out_pdf)
