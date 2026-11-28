# -*- coding: utf-8 -*-
"""
Robo I Flagship Presentation PDF Generator (Landscape 16:9 Modern Presentation)
Designed for teachers, evaluators, and educational showcases.
Includes high-tech exploded views, encoder deep-dive, Robo_I Studio V7.2, and AI training.
"""

import os
import sys
import re
import arabic_reshaper
from bidi.algorithm import get_display

from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Image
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
    # Strip HTML tags before bidi transformation
    cleaned = re.sub(r'<[^>]+>', ' ', str(text))
    cleaned = ' '.join(cleaned.split())
    reshaped = arabic_reshaper.reshape(cleaned)
    return get_display(reshaped)

class SlidePresentationCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_slides = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_slide_decorations(total_slides)
            super().showPage()
        super().save()

    def draw_slide_decorations(self, total_slides):
        self.saveState()
        w, h = 841.89, 595.27
        
        # 1. Background dark slate / navy
        self.setFillColor(colors.HexColor('#0B132B'))
        self.rect(0, 0, w, h, fill=1, stroke=0)
        
        # 2. Subtle grid or ambient top/bottom panels
        self.setFillColor(colors.HexColor('#1C2541'))
        self.rect(0, h - 42, w, 42, fill=1, stroke=0)
        self.rect(0, 0, w, 32, fill=1, stroke=0)
        
        # 3. Top accent neon gradient lines
        self.setStrokeColor(colors.HexColor('#06B6D4')) # Cyan
        self.setLineWidth(2.5)
        self.line(0, h - 42, w, h - 42)
        
        self.setStrokeColor(colors.HexColor('#3B82F6')) # Electric blue line
        self.setLineWidth(0.8)
        self.line(0, h - 45, w, h - 45)
        
        # Top banner text
        self.setFont(FONT_BOLD, 10)
        self.setFillColor(colors.HexColor('#38BDF8'))
        self.drawRightString(w - 28, h - 26, ar("مشروع Robo I — المنظومة الروبوتية المتقدمة للتعليم والصناعة بالذكاء الاصطناعي"))
        
        self.setFont(FONT_REGULAR, 8.5)
        self.setFillColor(colors.HexColor('#94A3B8'))
        self.drawString(28, h - 26, "ROBO I PLATFORM | STUDIO V7.2 | IN-HOUSE TECH")
        
        # 4. Bottom footer line & text
        self.setStrokeColor(colors.HexColor('#3A506B'))
        self.setLineWidth(1)
        self.line(28, 32, w - 28, 32)
        
        self.setFont(FONT_REGULAR, 8.5)
        self.setFillColor(colors.HexColor('#94A3B8'))
        page_str = ar(f"الشريحة {self._pageNumber} من {total_slides}")
        self.drawString(28, 14, page_str)
        
        footer_badge = ar("تطوير محلي مستقل 100% | تصميم الدوائر والميكانيكا والبرمجيات ملكية خاصة بالكامل")
        self.drawRightString(w - 28, 14, footer_badge)
        
        self.restoreState()

def build_presentation(pdf_path, img_dir):
    w, h = 841.89, 595.27
    margin = 28
    usable_w = w - 2 * margin # 785.89 pt
    usable_h = h - 45 - 32 - 10 # ~508 pt
    
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=52,
        bottomMargin=36
    )
    
    styles = getSampleStyleSheet()
    
    c_cyan = colors.HexColor('#06B6D4')
    c_amber = colors.HexColor('#F59E0B')
    c_green = colors.HexColor('#10B981')
    c_white = colors.HexColor('#FFFFFF')
    c_text = colors.HexColor('#F1F5F9')
    c_muted = colors.HexColor('#94A3B8')
    c_panel_bg = colors.HexColor('#1C2541')
    c_card_bg = colors.HexColor('#162032')
    c_border = colors.HexColor('#3A506B')
    
    # Custom Typography Styles
    hero_title = ParagraphStyle(
        'HeroTitle',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=24,
        leading=30,
        textColor=c_white,
        alignment=2, # Right
        spaceAfter=6
    )
    
    hero_subtitle = ParagraphStyle(
        'HeroSub',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=12,
        leading=17,
        textColor=c_cyan,
        alignment=2,
        spaceAfter=14
    )
    
    slide_title = ParagraphStyle(
        'SlideTitle',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=16,
        leading=21,
        textColor=c_white,
        alignment=2,
        spaceAfter=4
    )
    
    slide_subtitle = ParagraphStyle(
        'SlideSub',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=9.5,
        leading=13,
        textColor=c_cyan,
        alignment=2,
        spaceAfter=10
    )
    
    card_title = ParagraphStyle(
        'CardTitle',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=10,
        leading=13,
        textColor=c_amber,
        alignment=2,
        spaceAfter=4
    )
    
    card_body = ParagraphStyle(
        'CardBody',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=8,
        leading=11.5,
        textColor=c_text,
        alignment=2,
        spaceAfter=3
    )
    
    badge_style = ParagraphStyle(
        'BadgeText',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=8,
        leading=10,
        textColor=c_green,
        alignment=1 # Center
    )
    
    table_cell = ParagraphStyle(
        'TCell',
        parent=styles['Normal'],
        fontName=FONT_REGULAR,
        fontSize=7.5,
        leading=10,
        textColor=c_text,
        alignment=2
    )
    
    table_cell_bold = ParagraphStyle(
        'TCellB',
        parent=table_cell,
        fontName=FONT_BOLD,
        textColor=c_cyan
    )
    
    table_hdr = ParagraphStyle(
        'THdr',
        parent=styles['Normal'],
        fontName=FONT_BOLD,
        fontSize=8,
        leading=10,
        textColor=c_white,
        alignment=1
    )
    
    def get_img(img_name, target_w=370, target_h=240):
        full_p = os.path.join(img_dir, img_name)
        if not os.path.exists(full_p):
            base_n, ext = os.path.splitext(img_name)
            alt_ext = '.jpg' if ext.lower() == '.png' else '.png'
            full_p = os.path.join(img_dir, base_n + alt_ext)
        if os.path.exists(full_p):
            try:
                img = Image(full_p, width=target_w, height=target_h)
                # Wrap in a styled table to give a sleek neon border
                t = Table([[img]], colWidths=[target_w])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#0F172A')),
                    ('BOX', (0,0), (-1,-1), 1.5, c_cyan),
                    ('PADDING', (0,0), (-1,-1), 2),
                ]))
                return t
            except Exception as e:
                print(f"Error loading {img_name}: {e}")
        # Fallback card if image missing
        fb_txt = ar(f"[ معاينة بصرية ثلاثية الأبعاد: {img_name} ]\nمحاكاة التصميم الهندسي والتشريح الداخلي")
        t = Table([[Paragraph(fb_txt, card_body)]], colWidths=[target_w], rowHeights=[target_h])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#162032')),
            ('BOX', (0,0), (-1,-1), 1, c_border),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        return t

    story = []
    
    # =========================================================================
    # SLIDE 1: HERO / TITLE SLIDE
    # =========================================================================
    story.append(Paragraph(ar("مشروع Robo I — المنظومة الروبوتية المتقدمة للتعليم والصناعة بالذكاء الاصطناعي"), hero_title))
    story.append(Paragraph(ar("Robo I Intelligent 6-DOF Robotic Manipulator Platform & Robo_I Studio V7.2"), hero_subtitle))
    
    # 4 Key Badges
    badges_data = [
        [
            Paragraph(ar("تطوير محلي مستقل 100%\n(Proprietary In-House)"), badge_style),
            Paragraph(ar("إنكودرات مغناطيسية مطلقة 12 بت\n(AS5600 4096 Steps)"), badge_style),
            Paragraph(ar("ذكاء اصطناعي محلي أوفلاين\n(LeRobot / ACT Local)"), badge_style),
            Paragraph(ar("دوائر وميكانيكا مفتوحة للتعليم\n(Open KiCad & 3D CAD)"), badge_style)
        ]
    ]
    t_badges = Table(badges_data, colWidths=[usable_w*0.25]*4)
    t_badges.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#1C2541')),
        ('BOX', (0,0), (-1,-1), 1, c_cyan),
        ('GRID', (0,0), (-1,-1), 0.5, c_border),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_badges)
    story.append(Spacer(1, 14))
    
    # 2-Column Hero layout
    hero_img = get_img("robo_i_full_overview.png", target_w=380, target_h=230)
    
    hero_text = (
        "<b>رسالة المشروع والجاهزية للعرض الحي:</b><br/>"
        "تم تصميم وتطوير وبرمجة منصة <b>Robo I</b> بالكامل داخل معاملنا الوطنية لسد الفجوة القاتلة بين الروبوتات التعليمية الهزيلة (التي تقتصر على ألعاب بلاستيكية بسيطة) وبين الروبوتات الصناعية الباهظة المعقدة.<br/><br/>"
        "<b>لماذا يعتبر Robo I طفرة حقيقية؟</b><br/>"
        "• <b>هندسة مكشوفة بالكامل:</b> يتعلم الطالب أو المهندس دورة التصنيع كاملة من تصميم الشاسيه بالطباعة ثلاثية الأبعاد، وتصميم البوردات في KiCad، إلى برمجة الميكروكنترولر وبرمجيات بايثون.<br/>"
        "• <b>استقلالية تامة عن السحابة:</b> التدريب والتحكم والرؤية الحاسوبية تعمل محلياً 100% دون الحاجة إلى أي اتصال بالإنترنت أو الاعتماد على شركات أجنبية.<br/>"
        "• <b>سهولة فائقة لغير المبرمجين:</b> نظام تدريب الذكاء الاصطناعي بالمحاكاة (Imitation Learning) يتيح لأي معلم أو طالب تدريب الروبوت بمجرد تحريكه باليد!"
    )
    t_hero_text = Table([[Paragraph(ar(hero_text), card_body)]], colWidths=[usable_w - 395])
    t_hero_text.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_hero_layout = Table([[hero_img, t_hero_text]], colWidths=[390, usable_w - 390])
    t_hero_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_hero_layout)
    
    # =========================================================================
    # SLIDE 2: THE PROBLEM VS OUR PROPRIETARY SOLUTION
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("الرؤية الهندسية: لماذا قمنا بتطوير منظومة Robo I من الصفر محلياً؟"), slide_title))
    story.append(Paragraph(ar("المقارنة الحاسمة بين مشاكل السوق الحالية والحل الجذري المبتكر في Robo I"), slide_subtitle))
    
    p_prob = (
        "<b>المشكلة الحالية في السوق الروسي والعالمي:</b><br/>"
        "1. <b>الروبوتات المستوردة باهظة ومغلقة:</b> أجهزة مثل Dobot Magician الصيني تباع في روسيا بأكثر من <b>350 ألف روبل</b>، وتأتي ببوردات إلكترونية مصبوبة ومقفلة كلياً يستحيل صيانتها أو تعليم الطلاب كيفية عملها.<br/>"
        "2. <b>الأطقم التعليمية الشائعة مجرد ألعاب:</b> الشركات الروسية (مثل РОББО) تبيع عربات صغيرة ذات عجلات بسعر يتجاوز 65 ألف روبل، ولا تملك أذرعاً صناعية متعددة المحاور ولا تدعم تدريب الذكاء الاصطناعي الحركي.<br/>"
        "3. <b>التعقيد البرمجي في الحلول المفتوحة (LeRobot/ROS):</b> المشروعات المفتوحة العالمية (مثل SO-ARM100) تحتاج حاسوب لينكس خارجي ومعرفة معقدة بـ Git و Python وتفتقر لأي منهج دوائر كهربائية أو واجهة سهلة للطلاب."
    )
    
    p_sol = (
        "<b>حل Robo I المبتكر — ملكية وتطوير محلي 100%:</b><br/>"
        "1. <b>تصميم عتادي وطني كامل:</b> الميكانيكا، البوردات الإلكترونية (KiCad)، وبرمجيات المتحكمات (ESP32-C3) تم تصميمها بالكامل بواسطة فريقنا ولا نعتمد على أي تصميم خارجي.<br/>"
        "2. <b>سلسلة هندسية متكاملة ومكشوفة:</b> الطالب يرى المكونات الداخلية، يفهم كيفية تنظيم الطاقة، يدرس عمل الإنكودرات المغناطيسية، ويشاهد كيفية معالجة الإشارات اللحظية.<br/>"
        "3. <b>برنامج Robo_I Studio V7.2 المتكامل:</b> واجهة تشغيل واحدة تعمل على ويندوز مباشرة دون تعقيد، تدير المنافذ التسلسلية والكاميرات وتدرب الذكاء الاصطناعي بنقرة زر واحدة.<br/>"
        "4. <b>كسر حاجز السعر:</b> نقدم الطقم المزدوج مع الكاميرات والذكاء بسعر <b>58,000 روبل فقط</b>، أي أرخص بـ 6 أضعاف من المستورد!"
    )
    
    t_prob = Table([[Paragraph(ar(p_prob), card_body)]], colWidths=[usable_w*0.48])
    t_prob.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#2A1515')), # subtle dark red
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#EF4444')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_sol = Table([[Paragraph(ar(p_sol), card_body)]], colWidths=[usable_w*0.48])
    t_sol.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#132A22')), # subtle dark green
        ('BOX', (0,0), (-1,-1), 1.5, colors.HexColor('#10B981')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_compare = Table([[t_prob, t_sol]], colWidths=[usable_w*0.5, usable_w*0.5])
    t_compare.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_compare)
    
    # =========================================================================
    # SLIDE 3: 6-DOF ANATOMY & PHYSICAL LINKAGES
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("التشريح الميكانيكي العام لذراع Robo I (6 درجات حرية صناعية)"), slide_title))
    story.append(Paragraph(ar("محاكاة دقيقة لكينماتيكا روبوتات المصانع مع متانة فائقة وقبضة متوازية ذكية"), slide_subtitle))
    
    img_anat = get_img("robo_i_full_overview.png", target_w=370, target_h=240)
    
    anat_txt = (
        "<b>المواصفات الكينماتيكية والهندسية:</b><br/>"
        "• <b>6 محاور دورانية كاملة (6-DOF):</b><br/>"
        "  - <b>المحور 1 (القاعدة Base):</b> دوران أفقي كامل 360 درجة لمسح كامل بيئة العمل.<br/>"
        "  - <b>المحور 2 (الكتف Shoulder):</b> مفصل عزم جبار لرفع الذراع بدقة تحت الأحمال.<br/>"
        "  - <b>المحور 3 (المرفق Elbow):</b> حركة انثناء وارتفاع بنطاق زاوي فسيح 0..4095.<br/>"
        "  - <b>المحور 4 (المعصم الرأسي Wrist Pitch):</b> توجيه زاوية القبضة للأعلى والأسفل.<br/>"
        "  - <b>المحور 5 (المعصم الدوار Wrist Roll):</b> دوران القبضة لضبط زاوية التقاط الأجسام.<br/>"
        "  - <b>المحور 6 (القبضة الذكية Gripper):</b> فكوك متوازية بإحكام إمساك ديناميكي.<br/><br/>"
        "• <b>الخامات الميكانيكية والهيكل:</b><br/>"
        "  تم تصنيع الشاسيه بالكامل باستخدام بلاستيك <b>PETG عالي المتانة</b> مطعم بألياف الكربون في نقاط الإجهاد، مع تدعيم المفاصل بمحامل كريات معدنية (Deep-Groove Ball Bearings) لضمان حركة سلسة جداً وعمر افتراضي طويل بدون أي بوش (Backlash)."
    )
    t_anat_txt = Table([[Paragraph(ar(anat_txt), card_body)]], colWidths=[usable_w - 385])
    t_anat_txt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_anat_layout = Table([[img_anat, t_anat_txt]], colWidths=[380, usable_w - 380])
    t_anat_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_anat_layout)
    
    # =========================================================================
    # SLIDE 4: EXPLODED LATERAL VIEW & INTERNAL MECHATRONICS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("التفكيك الهندسي الداخلي (Exploded View): ماذا يوجد داخل مفاصل الذراع؟"), slide_title))
    story.append(Paragraph(ar("الذراع ينفتح جانبياً ليكشف المكونات الحساسة وعزل مسارات القدرة عن الإشارات"), slide_subtitle))
    
    img_exp = get_img("robo_i_exploded_lateral_view.png", target_w=370, target_h=240)
    
    exp_txt = (
        "<b>التشريح التفكيكي الداخلي للذراع:</b><br/>"
        "عند فتح الأغطية الجانبية للذراع (Lateral Cutaway)، تنكشف الهندسة الداخلية الدقيقة التي تميز <b>Robo I</b>:<br/><br/>"
        "1. <b>العزل الكهرومغناطيسي للأسلاك (Cable Routing):</b><br/>"
        "توجد قنوات داخلية مزدوجة معزولة؛ القناة الأولى مخصصة لكابلات التيار العالي لمواتير السيرفو (5V/8A)، بينما القناة الثانية مخصصة لإشارات الإنكودر المغناطيسي الحساسة (I2C) لمنع أي تداخل أو تشويش.<br/><br/>"
        "2. <b>تثبيت السيرفوهات الذكية (Feetech Bus Servos):</b><br/>"
        "تجلس محركات السيرفو داخل غرف ميكانيكية مفرغة تتيح تدفق الهواء للتبريد الذاتي، مع تثبيت مباشر لمحاور التروس على رولمانات بلي صلبة لامتصاص العزوم الجانبية.<br/><br/>"
        "3. <b>حجيرات الحساسات المغناطيسية (AS5600 Mounts):</b><br/>"
        "يتم تثبيت بوردة الإنكودر المغناطيسي الدائرية عمودياً فوق المحور الدوار بدقة هندسية تثبت المسافة الهوائية عند 1.5 مم بالضبط فوق المغناطيس، مما يضمن قراءة مستقرة لا تلامسية."
    )
    t_exp_txt = Table([[Paragraph(ar(exp_txt), card_body)]], colWidths=[usable_w - 385])
    t_exp_txt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_exp_layout = Table([[img_exp, t_exp_txt]], colWidths=[380, usable_w - 380])
    t_exp_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_exp_layout)
    
    # =========================================================================
    # SLIDE 5: ENCODER DEEP DIVE & AS5600 + 1€ FILTER
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("سر الدقة المتناهية: الإنكودر المغناطيسي AS5600 وفلتر 1€ التكيفي"), slide_title))
    story.append(Paragraph(ar("قياس لا تلامسي بدقة 12 بت (4096 خطوة/دورة) مع استقرار حركي مطلق وتشخيص المغناطيس"), slide_subtitle))
    
    img_enc = get_img("robo_i_joint_encoder_macro.png", target_w=370, target_h=240)
    
    enc_txt = (
        "<b>تكنولوجيا القياس الحركي فائق الدقة:</b><br/>"
        "• <b>القياس اللا تلامسي (Contactless Hall Sensing):</b><br/>"
        "على عكس المقاومات المتغيرة القديمة (Potentiometers) التي تبلى وتتلف وتتغير قراءاتها بالحرارة، يعتمد ذراع القائد في Robo I على شريحة <b>AS5600</b> التي تقرأ خطوط المجال المغناطيسي المنبعثة من مغناطيس نيوديميوم يدور مع المفصل عبر فجوة هوائية 1.5 مم، مما يعني احتكاكاً صفرياً وعمراً تشغيلياً لا نهائياً.<br/><br/>"
        "• <b>دقة 12 بت كاملة (0..4095 خطوة لكل دورة):</b><br/>"
        "تتيح تمييز الحركة بزاوية <b>0.087 درجة</b> لكل خطوة، مما يمنح الذراع قدرة على التقاط أدق لمسات حركة يد الإنسان.<br/><br/>"
        "• <b>خوارزميات الفيرموير المبتكرة على ESP32-C3:</b><br/>"
        "  1. <b>فك التفاف الزوايا المستمر (Continuous Unwrapping):</b> دوران مستمر 360 درجة دون توقف أو قفزات مفاجئة عند عبور الحد 0 و 4095.<br/>"
        "  2. <b>فلتر التنعيم المتكيف 1€ (One-Euro Filter):</b> فلتر خوارزمي مدمج يقضي على أي نويز في السرعات البطيئة ويوفر استجابة فورية بلا تأخير في السرعات السريعة.<br/>"
        "  3. <b>تشخيص حالة المغناطيس بالعربية:</b> فحص قوة المجال وعرض التنبيه (ممتازة / محتاج يتقرب / بعيد جداً) في الواجهة فورياً."
    )
    t_enc_txt = Table([[Paragraph(ar(enc_txt), card_body)]], colWidths=[usable_w - 385])
    t_enc_txt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_enc_layout = Table([[img_enc, t_enc_txt]], colWidths=[380, usable_w - 380])
    t_enc_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_enc_layout)
    
    # =========================================================================
    # SLIDE 6: POWER ELECTRONICS & OPEN KICAD PCB
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("معمارية إلكترونيات القوى: تصميم بوردة KiCad مفتوحة المصدر"), slide_title))
    story.append(Paragraph(ar("تنظيم الجهد النبضي، فلاتر LC لمنع التشويش، وتأريض النجمة لحماية دوائر التحكم"), slide_subtitle))
    
    p_pcb_1 = (
        "<b>1. مدخل الطاقة وتنظيم الجهد (DC 8–12V):</b><br/>"
        "تقبل البوردة تغذية من محول خارجي أو بطاريات 2S/3S Li-ion (8–12 فولت).<br/>"
        "• <b>محول الخفض النبضي عالي الكفاءة (Buck Converter):</b> يحول الجهد إلى 5 فولت مخصصة لمواتير السيرفو بتيار يصل إلى <b>8 أمبير ذروة</b> دون ارتفاع في الحرارة.<br/>"
        "• <b>منظم الجهد المنطقي المستقل (LDO 3.3V):</b> يغذي متحكم ESP32 وحساسات الإنكودر بعيداً عن خط المواتير."
    )
    p_pcb_2 = (
        "<b>2. فلتر تنقية الضوضاء النبضية (LC / Pi Filter):</b><br/>"
        "عند تحرك المواتير الستة فجأة، يحدث سحب تيار هائل يشبه الصدمة، مما قد يؤدي لإعادة تشغيل المتحكم (Brown-out reset).<br/>"
        "قمنا بإضافة ملف خنق (Inductor) ومكثف كيميائي ضخم <b>2200 ميكروفاراد</b> مع مكثف سيراميكي <b>0.1 ميكروفاراد</b>، لامتصاص النبضات الحادة وضمان استقرار تام للجهد."
    )
    p_pcb_3 = (
        "<b>3. استراتيجية تأريض النجمة (Star Grounding):</b><br/>"
        "فصل كامل بين أرضي القوى (Power GND) الخاص بالمحركات وأرضي الإشارات التماثلية والرقمية (Signal GND). تلتقي الأرضيات في نقطة وحيدة عند مدخل الباور لمنع سريان تيارات المواتير في مسارات الحساسات الحساسة."
    )
    p_pcb_4 = (
        "<b>4. القيمة التعليمية في المدارس والجامعات:</b><br/>"
        "المشروع يوفر ملفات التصميم الكاملة في برنامج <b>KiCad</b> مفتوح المصدر؛ يتعلم الطالب كيفية حساب سماكة مسارات التيار (Trace Width)، واختيار الملفات والمكثفات، وتوزيع المكونات لتقليل الانبعاث الكهرومغناطيسي."
    )
    
    t_pcb_1 = Table([[Paragraph(ar(p_pcb_1), card_body)]], colWidths=[usable_w*0.48])
    t_pcb_1.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_pcb_2 = Table([[Paragraph(ar(p_pcb_2), card_body)]], colWidths=[usable_w*0.48])
    t_pcb_2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_pcb_3 = Table([[Paragraph(ar(p_pcb_3), card_body)]], colWidths=[usable_w*0.48])
    t_pcb_3.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_pcb_4 = Table([[Paragraph(ar(p_pcb_4), card_body)]], colWidths=[usable_w*0.48])
    t_pcb_4.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_pcb_grid = Table([[t_pcb_1, t_pcb_2], [t_pcb_3, t_pcb_4]], colWidths=[usable_w*0.5, usable_w*0.5])
    t_pcb_grid.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_pcb_grid)
    
    # =========================================================================
    # SLIDE 7: DUAL-ARM LEADER-FOLLOWER TELEOPERATION
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("التوأمة الحركية المتزامنة: التحكم اللحظي بلا تأخير (Leader-Follower)"), slide_title))
    story.append(Paragraph(ar("المحاكاة الفيزيائية الفورية: ذراع القائد يوجه والتابع يكرر بدقة في أجزاء من الثانية"), slide_subtitle))
    
    img_dual = get_img("robo_i_dual_arm_workspace.png", target_w=370, target_h=240)
    
    dual_txt = (
        "<b>منظومة التوأمة الحركية ثنائية الأذرع:</b><br/>"
        "• <b>ذراع القائد (Leader Arm):</b><br/>"
        "ذراع خفيف للغاية ومحرر من أي مقاومة (Zero Resistance)، مجهز بـ 6 إنكودرات مغناطيسية مطلقة متصلة بمتحكم ESP32-C3 يبث البيانات بسرعة 115,200 باود بمعدل 100 هرتز.<br/><br/>"
        "• <b>ذراع التابع (Follower Arm):</b><br/>"
        "ذراع صناعي قوي مجهز بمحركات Feetech STS3215 بعزم 30 كجم·سم، يتصل بناقل تسلسلي عالي السرعة (1,000,000 باود)، يستقبل أوامر الحركة المتزامنة (Sync Write) بزمن استجابة أقل من 10 مللي ثانية، لتبدو الحركة كمرآة حية ليد الإنسان.<br/><br/>"
        "• <b>المعايرة النسبية الذكية بضغطة زر واحدة (Calibrate Zero):</b><br/>"
        "لا يحتاج المستخدم لفك التروس أو ضبط مواضع المواتير بدقة ميكانيكية معقدة؛ يضع المستخدم الذراعين في أي وضعية متطابقة باليد، ويضغط زر <b>Calibrate Zero</b> في الواجهة، فيقوم البرنامج بحساب وحفظ فروق الأوفست لجميع المفاصل الستة فورياً!"
    )
    t_dual_txt = Table([[Paragraph(ar(dual_txt), card_body)]], colWidths=[usable_w - 385])
    t_dual_txt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_dual_layout = Table([[img_dual, t_dual_txt]], colWidths=[380, usable_w - 380])
    t_dual_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_dual_layout)
    
    # =========================================================================
    # SLIDE 8: DUAL-CAMERA VISION & TARGET TRACKING
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("منظومة الرؤية الحاسوبية المزدوجة (Dual-Camera Vision System)"), slide_title))
    story.append(Paragraph(ar("رؤية محيطية لمسرح العمليات + رؤية مجهرية عند القبضة لمحاذاة مليمترية متناهية الدقة"), slide_subtitle))
    
    cam_top_txt = (
        "<b>1. كاميرا الرؤية العلوية (Top Camera):</b><br/>"
        "• <b>الموقع:</b> مثبتة أعلى بيئة العمل بزاوية رأسية تطل على طاولة العمليات كاملة.<br/>"
        "• <b>الدور الوظيفي:</b> توفر للموديل الذكي السياق العام للمشهد (Global Scene Context)؛ ترصد مواقع الأجسام، وحاويات الفرز، والعوائق الثابتة والمتحركة في بيئة العمل ثلاثية الأبعاد."
    )
    cam_wrist_txt = (
        "<b>2. كاميرا المعصم المجهرية (Wrist Camera):</b><br/>"
        "• <b>الموقع:</b> مدمجة مباشرة فوق فكوك القبضة وتتحرك معها خطوة بخطوة.<br/>"
        "• <b>الدور الوظيفي:</b> توفر سياق الالتقاط الدقيق (Close-Up Grasp Context)؛ تمنح الذراع رؤية مباشرة للمجسم أثناء الاقتراب النهائي، مما يعوض أي خطأ طفيف في المحاذاة حتى مستوى المليمتر الواحد."
    )
    cam_modes_txt = (
        "<b>3. أوضاع المعاينة والتتبع المبتكرة في البرنامج:</b><br/>"
        "• <b>معاينة القناع اللوني (HSV Mask):</b> شاشة مقسومة (Split Screen) تتيح للمستخدم رؤية الصورة الأصلية بجانب القناع الثنائي لضبط عتبات الألوان بدقة.<br/>"
        "• <b>تتبع الحركة (Motion / Contour):</b> الاعتماد على طرح الخلفية (MOG2) لتتبع الأجسام المتحركة دون التأثر باختلاف الإضاءة المحيطة.<br/>"
        "• <b>كشف الكائنات بالذكاء الاصطناعي (YOLOv8n):</b> كشف وتصنيف آلي للأجسام الشائعة بنقرة واحدة."
    )
    
    t_ct = Table([[Paragraph(ar(cam_top_txt), card_body)]], colWidths=[usable_w*0.31])
    t_ct.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_cw = Table([[Paragraph(ar(cam_wrist_txt), card_body)]], colWidths=[usable_w*0.31])
    t_cw.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_cm = Table([[Paragraph(ar(cam_modes_txt), card_body)]], colWidths=[usable_w*0.31])
    t_cm.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1, c_border), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_cam_grid = Table([[t_ct, t_cw, t_cm]], colWidths=[usable_w*0.33, usable_w*0.33, usable_w*0.33])
    t_cam_grid.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('PADDING', (0,0), (-1,-1), 4)]))
    story.append(t_cam_grid)
    
    # =========================================================================
    # SLIDE 9: ROBO_I STUDIO V7.2 SOFTWARE SUITE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("استوديو التحكم المتكامل Robo_I Studio V7.2: واجهة المستقبل"), slide_title))
    story.append(Paragraph(ar("تحكم فوري، شاشة تيليميتري حية، مبرمج مواتير مدمج، وتسليم آمن للمنافذ"), slide_subtitle))
    
    img_soft = get_img("robo_i_studio_software_ui.png", target_w=370, target_h=240)
    
    soft_txt = (
        "<b>الإمكانيات الجبارة في إصدار Robo_I Studio V7.2:</b><br/>"
        "• <b>التصميم الفحمي الهادئ (Charcoal Theme):</b> واجهة داكنة مريحة للعين تم بناؤها بواسطة CustomTkinter لتناسب بيئات التدريب الطويلة.<br/>"
        "• <b>إدارة المنافذ المتعددة على السيريال الحقيقي:</b> ربط متزامن لمنافذ COM41 (الإنكودرز) و COM42 و COM43 (المواتير) مع مؤشر سرعة التردد اللحظي (Hz) وزر إيقاف طوارئ فوري (E-STOP).<br/>"
        "• <b>مراقبة حية لسلامة المواتير (Real-time Telemetry):</b> قراءة مستمرة لمواقع الزوايا (0..4095)، وعزم الحمل، والتيار بالمللي أمبير، والحرارة، وجهد التشغيل لكل موتور على حدة لمنع أي سخونة أو احتراق.<br/>"
        "• <b>مبرمج السيرفوهات المدمج (Servo ID Programmer):</b> أداة متطورة لفحص الناقل تلقائياً، وفك قفل الـ EEPROM، وكتابة المعرف (ID) الجديد للموتور والتحقق منه فورياً دون برامج خارجية.<br/>"
        "• <b>التسليم الآمن للمنافذ (Safe Port Handoff):</b> فصل المنافذ والكاميرات تلقائياً قبل إطلاق أوامر تدريب الذكاء الاصطناعي لمنع أخطاء تعارض المنافذ."
    )
    t_soft_txt = Table([[Paragraph(ar(soft_txt), card_body)]], colWidths=[usable_w - 385])
    t_soft_txt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_soft_layout = Table([[img_soft, t_soft_txt]], colWidths=[380, usable_w - 380])
    t_soft_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_soft_layout)
    
    # =========================================================================
    # SLIDE 10: EFFORTLESS AI TRAINING (IMITATION LEARNING / ACT)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("ثورة تدريب الذكاء الاصطناعي: سهل لأي شخص دون كتابة سطر كود واحد!"), slide_title))
    story.append(Paragraph(ar("كيف يستطيع أي طالب أو معلم تدريب الروبوت على مهام معقدة بمجرد تحريكه باليد؟"), slide_subtitle))
    
    step1_txt = (
        "<b>المرحلة 1: المحاكاة باليد\n(Teleoperation & Recording)</b><br/>"
        "يمسك الطالب أو المعلم ذراع القائد باليد ويؤدي المهمة (مثل التقاط مكعب وفرزه). يتحرك ذراع التابع فوراً، ويقوم مسجل البرنامج بحفظ حركات المفاصل وصور الكاميرتين (Top + Wrist) بمعدل 30 إطاراً في الثانية تلقائياً."
    )
    step2_txt = (
        "<b>المرحلة 2: التدريب التلقائي المحلي\n(Local AI Training)</b><br/>"
        "بضغطة زر واحدة داخل البرنامج، تبدأ خوارزمية <b>Action Chunking with Transformers (ACT)</b> أو <b>Diffusion Policy</b> بتدريب شبكة عصبية عميقة على الحاسوب محلياً دون إرسال أي بيانات لخوادم أجنبية في غضون دقائق معدودة."
    )
    step3_txt = (
        "<b>المرحلة 3: التشغيل الذاتي المستقل\n(Autonomous Rollout)</b><br/>"
        "يتم فصل ذراع القائد، ويبدأ ذراع التابع بمشاهدة طاولة العمليات عبر الكاميرتين وتنفيذ نفس المهمة المعقدة ذاتياً وبتكرار متناهي الدقة وبدون أي تدخل بشري، مع التكيف الذاتي حتى لو تغير موضع القطعة!"
    )
    
    t_s1 = Table([[Paragraph(ar(step1_txt), card_body)]], colWidths=[usable_w*0.31])
    t_s1.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_cyan), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_s2 = Table([[Paragraph(ar(step2_txt), card_body)]], colWidths=[usable_w*0.31])
    t_s2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_amber), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_s3 = Table([[Paragraph(ar(step3_txt), card_body)]], colWidths=[usable_w*0.31])
    t_s3.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_green), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_steps = Table([[t_s1, t_s2, t_s3]], colWidths=[usable_w*0.33, usable_w*0.33, usable_w*0.33])
    t_steps.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('PADDING', (0,0), (-1,-1), 4)]))
    story.append(t_steps)
    story.append(Spacer(1, 10))
    
    ai_bottom_card = (
        "<b>القيمة الثورية للتعليم:</b> في السابق، كان تدريب الروبوتات على الرؤية يتطلب دكتوراه في الذكاء الاصطناعي وخبرات معقدة في الرياضيات العكسية (Inverse Kinematics). الآن مع <b>Robo I</b>، حتى طالب المرحلة الإعدادية أو الثانوية يستطيع تعليم الروبوت مهمة صناعية معقدة في حصة دراسية واحدة مدتها 45 دقيقة فقط!"
    )
    t_ai_b = Table([[Paragraph(ar(ai_bottom_card), card_body)]], colWidths=[usable_w])
    t_ai_b.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#132A22')), ('BOX', (0,0), (-1,-1), 1, c_green), ('PADDING', (0,0), (-1,-1), 6)]))
    story.append(t_ai_b)
    
    # =========================================================================
    # SLIDE 11: REAL-WORLD APPLICATIONS (EDUCATION & INDUSTRY)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("التطبيقات الواقعية: منصة واحدة تخدم التعليم المتقدم والصناعة الذكية"), slide_title))
    story.append(Paragraph(ar("من الفصول الدراسية ومعامل الجامعات إلى خطوط الفرز والتجميع الآلية في المصانع"), slide_subtitle))
    
    img_ind = get_img("robo_i_industry_and_education.png", target_w=370, target_h=240)
    
    ind_txt = (
        "<b>تعدد الاستخدامات وعوائد الاستثمار:</b><br/>"
        "• <b>في قطاع التعليم الهندسي والجامعات (STEM & Higher Ed):</b><br/>"
        "  - <b>مدارس المتفوقين ومراكز الابتكار (Кванториум / IT-куб):</b> تدريس دورة الهندسة الكاملة وتأهيل الطلاب للمسابقات العالمية ومسابقات مهارات المستقبل.<br/>"
        "  - <b>الجامعات والمعاهد التقنية (СПО):</b> تدريس خوارزميات الذكاء الاصطناعي الحركي، والرؤية الحاسوبية، وتصميم البوردات في كليات الهندسة والميكاترونكس.<br/><br/>"
        "• <b>في الصناعات الخفيفة والأتمتة الذكية (Smart Manufacturing):</b><br/>"
        "  - <b>خطوط التجميع واللحام الدقيق:</b> تجميع البوردات الإلكترونية والقطع الصغيرة بدقة مليمترية وسرعة استجابة عالية.<br/>"
        "  - <b>الفرز وفحص الجودة البصري:</b> فحص المنتجات عبر الكاميرا المزدوجة وفرز القطع المعيبة ذاتياً دون إرهاق بشري.<br/>"
        "  - <b>أتمتة المعامل والتحاليل الطبية:</b> نقل الأنابيب والعينات الكيميائية بأمان تام وبأقل تكلفة رأسمالية ممكنة."
    )
    t_ind_txt = Table([[Paragraph(ar(ind_txt), card_body)]], colWidths=[usable_w - 385])
    t_ind_txt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_card_bg),
        ('BOX', (0,0), (-1,-1), 1, c_border),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    
    t_ind_layout = Table([[img_ind, t_ind_txt]], colWidths=[380, usable_w - 380])
    t_ind_layout.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('PADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_ind_layout)
    
    # =========================================================================
    # SLIDE 12: FUTURE ROADMAP & TECHNOLOGY SCALING
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("الآفاق المستقبلية: نحو روبوتات تفهم الأوامر الصوتية وتتكيف ذاتياً"), slide_title))
    story.append(Paragraph(ar("خارطة الطريق التقنية لتوسيع المنظومة وتطوير أطقم الترقية الذكية"), slide_subtitle))
    
    f1_txt = (
        "<b>1. التوجيه بالأوامر الصوتية أوفلاين\n(Offline Voice AI Routing)</b><br/>"
        "دمج نماذج معالجة لغة طبيعية خفيفة تعمل محلياً على الحاسوب، لتمكين المستخدم من مخاطبة الروبوت صوتياً (مثل: 'التقط القطعة الحمراء وضعها في الصندوق الأيمن') ليقوم الروبوت بتفسير الأمر وتنفيذه ذاتياً دون إنترنت."
    )
    f2_txt = (
        "<b>2. النماذج البصرية-اللغوية-الحركية\n(Vision-Language-Action - VLA)</b><br/>"
        "دمج نماذج VLA الحديثة لتمكين الروبوت من التعميم (Zero-Shot Generalization) والتصرف في بيئات عمل جديدة ومفاجئة لم يسبق له التدرب عليها، مثل تفادي العوائق وتغيير مسار الالتقاط ديناميكياً."
    )
    f3_txt = (
        "<b>3. أطقم التحديث الذكية للمصانع\n(Smart Industrial Retrofit Kits)</b><br/>"
        "إطلاق بوردات الترقية الذكية كمنتج تجاري مستقل، يتيح للشركات والمصانع تحويل أي ذراع ميكانيكي قديم إلى ذراع مدعوم بالذكاء الاصطناعي وبأقل من 10% من تكلفة شراء روبوت جديد."
    )
    
    t_f1 = Table([[Paragraph(ar(f1_txt), card_body)]], colWidths=[usable_w*0.31])
    t_f1.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_cyan), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_f2 = Table([[Paragraph(ar(f2_txt), card_body)]], colWidths=[usable_w*0.31])
    t_f2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_amber), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_f3 = Table([[Paragraph(ar(f3_txt), card_body)]], colWidths=[usable_w*0.31])
    t_f3.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_green), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_f_grid = Table([[t_f1, t_f2, t_f3]], colWidths=[usable_w*0.33, usable_w*0.33, usable_w*0.33])
    t_f_grid.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('PADDING', (0,0), (-1,-1), 4)]))
    story.append(t_f_grid)
    
    # =========================================================================
    # SLIDE 13: MONDAY DEMO & SUMMARY
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph(ar("ملخص المنظومة والجاهزية الكاملة للعرض الحي يوم الإثنين"), slide_title))
    story.append(Paragraph(ar("كل ما تم عرضه حقيقة ملموسة وشغالة بالفعل ومختبرة في المختبر"), slide_subtitle))
    
    sum_1 = (
        "<b>1. كل شيء ملكية خاصة ومطور محلياً 100%:</b><br/>"
        "لا توجد أي تراخيص أجنبية محتكرة؛ التصميم الميكانيكي، وبوردات KiCad، وكود ESP32-C3، واستوديو Robo_I Studio V7.2 بالكامل من تطوير فريقنا الهندسي."
    )
    sum_2 = (
        "<b>2. المنظومة جاهزة للعرض الحي أمام المعلمين والزوار:</b><br/>"
        "الذراعان متصلان، والمعايرة تعمل بضغطة زر، والرؤية الحاسوبية المزدوجة شغالة، ونظام التدريب الحركي جاهز لتقديم عرض مبهر لا ينسى."
    )
    sum_3 = (
        "<b>3. أثر تعليمي وتجاري هائل:</b><br/>"
        "نقدم منصة تكسر احتكار الأجهزة الصينية باهظة الثمن، وتمنح المدارس والجامعات قدرة على تدريس الذكاء الاصطناعي وهندسة الروبوتات عملياً بأقل تكلفة ممكنة."
    )
    
    t_sum_1 = Table([[Paragraph(ar(sum_1), card_body)]], colWidths=[usable_w*0.31])
    t_sum_1.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_green), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_sum_2 = Table([[Paragraph(ar(sum_2), card_body)]], colWidths=[usable_w*0.31])
    t_sum_2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_cyan), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_sum_3 = Table([[Paragraph(ar(sum_3), card_body)]], colWidths=[usable_w*0.31])
    t_sum_3.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), c_card_bg), ('BOX', (0,0), (-1,-1), 1.5, c_amber), ('PADDING', (0,0), (-1,-1), 8)]))
    
    t_sum_grid = Table([[t_sum_1, t_sum_2, t_sum_3]], colWidths=[usable_w*0.33, usable_w*0.33, usable_w*0.33])
    t_sum_grid.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('PADDING', (0,0), (-1,-1), 4)]))
    story.append(t_sum_grid)
    story.append(Spacer(1, 14))
    
    final_card = (
        "<b>شكر وتقدير:</b> نرحب بجميع المعلمين والمشرفين والشركاء في العرض التفاعلي الحي لمنظومة <b>Robo I</b>، ومستعدون للإجابة عن كافة التساؤلات الفنية والتقنية واستعراض التجربة العملية المشوقة!"
    )
    t_fc = Table([[Paragraph(ar(final_card), card_title)]], colWidths=[usable_w])
    t_fc.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#1C2541')),
        ('BOX', (0,0), (-1,-1), 1.5, c_cyan),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_fc)
    
    # Build Document
    doc.build(story, canvasmaker=SlidePresentationCanvas)
    print(f"Presentation generated successfully at: {pdf_path}")

if __name__ == '__main__':
    out_pdf = r'd:\projekt\ARM\DOS\Robo_I_Presentation_Monday_Showcase.pdf'
    images_dir = r'd:\projekt\ARM\DOS\images'
    build_presentation(out_pdf, images_dir)
