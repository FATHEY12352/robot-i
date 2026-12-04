# -*- coding: utf-8 -*-
r"""
Builds a crisp, strictly 3-page A4 PDF document for the VIK 2026/2027 portal field:
"Краткое описание идеи выпускной квалификационной/научной работы/проекта
 с указанием цели работы и выполняемых задач" (не более 3 страниц формата A4, PDF).

Output:
  D:\projekt\ARM\DOS\Robo_I_VIK_26_27_Opisanie_Proekta_A4.pdf
"""

import os
import base64
import subprocess
from pathlib import Path
import pymupdf

DOS_DIR = Path(r"D:\projekt\ARM\DOS")
IMG_DIR = DOS_DIR / "images_authentic"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

OUT_HTML = DOS_DIR / "Robo_I_VIK_26_27_Opisanie_Proekta_A4.html"
OUT_PDF = DOS_DIR / "Robo_I_VIK_26_27_Opisanie_Proekta_A4.pdf"


def b64_img(name: str) -> str:
    p = IMG_DIR / name
    data = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def build_html() -> str:
    img_arm = b64_img("01_real_arm_hero_v3.png")
    img_pcb = b64_img("04_power_pcb_architecture.png")
    img_exp = b64_img("Robo_I_Arm_3D_Exploded_Clean.png")
    img_bench = b64_img("05_leader_follower_3cams.png")
    img_lerobot = b64_img("06_studio_v72_lerobot_tab.png")

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Краткое описание проекта — ВИК 2026/2027</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 9mm 12mm 9mm 12mm;
  }}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  body {{
    font-family: 'Segoe UI', 'Calibri', 'Arial', sans-serif;
    color: #1e293b;
    font-size: 8.9pt;
    line-height: 1.30;
    background: #ffffff;
  }}
  .page {{
    page-break-after: always;
    position: relative;
  }}
  .page:last-child {{
    page-break-after: auto;
  }}

  /* Header Bar */
  .doc-header {{
    background: linear-gradient(135deg, #0b224b 0%, #1a468d 100%);
    color: #ffffff;
    padding: 9px 12px;
    border-radius: 6px;
    margin-bottom: 7px;
  }}
  .doc-badge {{
    font-size: 7.4pt;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    color: #7dd3fc;
    font-weight: 700;
    margin-bottom: 3px;
  }}
  .doc-title {{
    font-size: 11.4pt;
    font-weight: 700;
    line-height: 1.22;
    margin-bottom: 5px;
  }}
  .doc-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 5px 12px;
    font-size: 8.0pt;
    color: #e2e8f0;
    border-top: 1px solid rgba(255,255,255,0.22);
    padding-top: 4px;
  }}
  .doc-meta span strong {{
    color: #ffffff;
  }}

  .page-subhdr {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    border-bottom: 2px solid #1a468d;
    padding-bottom: 3px;
    margin-bottom: 7px;
    font-size: 7.9pt;
    color: #475569;
  }}
  .page-subhdr strong {{
    color: #1a468d;
    font-size: 8.9pt;
  }}
  .page-subhdr span {{
    white-space: nowrap;
  }}

  h2 {{
    font-size: 10.0pt;
    color: #1a468d;
    border-left: 3.5px solid #1a468d;
    padding-left: 7px;
    margin: 7px 0 4px 0;
    font-weight: 700;
  }}
  p {{
    margin-bottom: 4px;
    text-align: justify;
  }}
  ul, ol {{
    margin: 3px 0 5px 16px;
  }}
  li {{
    margin-bottom: 2.5px;
  }}
  li strong {{
    color: #0f172a;
  }}

  .callout {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-left: 4px solid #1a468d;
    border-radius: 4px;
    padding: 5.5px 9px;
    margin: 5px 0;
  }}
  .callout-title {{
    font-weight: 700;
    color: #1a468d;
    font-size: 9.1pt;
    margin-bottom: 2px;
  }}

  .grid-2 {{
    display: flex;
    gap: 8px;
    margin: 5px 0;
  }}
  .col {{
    flex: 1;
  }}
  .card {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 6px 8px;
  }}
  .card h3 {{
    font-size: 9.0pt;
    color: #1a468d;
    margin-bottom: 3px;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0;
    font-size: 8.1pt;
  }}
  th {{
    background: #1a468d;
    color: #ffffff;
    text-align: left;
    padding: 4px 5px;
    font-weight: 600;
  }}
  td {{
    border: 1px solid #cbd5e1;
    padding: 3.5px 5px;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{
    background: #f8fafc;
  }}
  tr.ours td {{
    background: #dbeafe;
    font-weight: 600;
  }}

  .fig-row {{
    display: flex;
    gap: 8px;
    margin-top: 5px;
  }}
  .fig {{
    flex: 1;
    border: 1px solid #94a3b8;
    border-radius: 5px;
    padding: 3px;
    background: #0b1325;
    text-align: center;
  }}
  .fig img {{
    width: 100%;
    height: 106px;
    object-fit: contain;
    display: block;
    margin: 0 auto;
  }}
  .fig-cap {{
    background: #ffffff;
    color: #334155;
    font-size: 7.5pt;
    font-style: italic;
    padding: 2.5px 4px 1px 4px;
    margin-top: 2px;
    border-radius: 3px;
  }}

  .steps-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
    margin: 5px 0;
  }}
  .step-box {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-top: 3px solid #1a468d;
    border-radius: 4px;
    padding: 5px 7px;
  }}
  .step-num {{
    font-weight: 700;
    color: #1a468d;
    font-size: 8.4pt;
    margin-bottom: 2px;
  }}
  .footer-note {{
    margin-top: 5px;
    border-top: 1px solid #cbd5e1;
    padding-top: 3px;
    font-size: 7.8pt;
    color: #475569;
    display: flex;
    justify-content: space-between;
  }}
</style>
</head>
<body>

<!-- ============================ PAGE 1 ============================ -->
<div class="page">
  <div class="doc-header">
    <div class="doc-badge">Всероссийский инженерный конкурс (ВИК 2026/2027) • Отборочный этап • Краткое описание проекта</div>
    <div class="doc-title">Создание модульного робототехнического манипулятора и универсальной ИИ-платформы для инженерного образования и интуитивной автоматизации промышленных задач</div>
    <div class="doc-meta">
      <span><strong>Автор:</strong> Авад Фатхи Абделмонем Мохамед Ахмед</span>
      <span><strong>Вуз:</strong> НИТУ МИСИС (ИКН, кафедра ИКТ), 4 курс, бакалавриат</span>
      <span><strong>Направление:</strong> Машиностроение, мехатроника, приборостроение</span>
      <span><strong>Статус:</strong> УГТ 3–4 (действующий прототип)</span>
    </div>
  </div>

  <h2>1. Актуальность и решаемая инженерная проблема</h2>
  <p>
    Современная промышленность и система высшего инженерного образования сталкиваются с двойным технологическим барьером. С одной стороны, на рынке промышленной и учебной робототехники доминируют дорогостоящие закрытые решения (коботы стоимостью <strong>0,5–2+ млн ₽</strong>, закрытые учебные стенды уровня <em>Dobot Magician</em> от <strong>350 тыс. ₽</strong>), которые работают по принципу «чёрного ящика»: ни студент, ни инженер на предприятии не имеют доступа к схемотехнике, шинам датчиков и алгоритмам управления. С другой стороны, на российских заводах и малых предприятиях эксплуатируются тысячи действующих станков, конвейеров и жёстко запрограммированных манипуляторов, которые умеют повторять только фиксированные координаты и не способны адаптироваться к смещению деталей без дорогостоящей переналадки программистом.
  </p>

  <div class="callout">
    <div class="callout-title">Цель работы</div>
    Разработать доступный модульный 6-осевой робототехнический комплекс (<strong>«Robo I»</strong>) и открытую локальную ИИ-платформу управления и имитационного обучения (<strong>«RoboStudio V9»</strong>), позволяющие за минимальное время превращать как новые учебные ячейки, так и <em>уже существующее промышленное оборудование</em> в интеллектуальные системы, обучаемые демонстрацией без программирования и без зависимости от зарубежных облачных сервисов.
  </div>

  <h2>2. Выполняемые задачи проекта</h2>
  <ol>
    <li><strong>Механическое проектирование и 3D-печать:</strong> разработка разборной 6-DOF конструкции манипулятора (<code>PETG / CF-PETG</code>) с модульными шарнирами, быстрой заменой приводов и полной ремонтопригодностью.</li>
    <li><strong>Бесконтактный задающий манипулятор (Leader):</strong> реализация системы телеуправления на микроконтроллере <code>ESP32-C3</code> и 6 абсолютных 12-битных магнитных энкодерах <code>AS5600</code> (опрос 100 Гц) без трения и люфта редукторов.</li>
    <li><strong>Собственная электроника управления и питания:</strong> проектирование печатной платы <code>V4</code> (<code>KiCad</code>, <code>ESP32-S3</code>, силовой преобразователь <code>5V/8A</code>, LC-фильтрация, защита шины <code>UART 1 Мбод</code> для сервоприводов <code>STS3215</code>).</li>
    <li><strong>Алгоритмы стабилизации и калибровки:</strong> внедрение адаптивной фильтрации <code>OneEuroFilter + EMA</code> (ограничение шага 45 тиков/цикл), относительной калибровки нуля в один клик и собственного драйвера <code>lerobot_teleoperator_esp32_leader</code>.</li>
    <li><strong>ИИ-платформа RoboStudio V9 и техническое зрение:</strong> синхронизация до 3 камер (<code>Top</code>, <code>Wrist</code>, <code>Front</code>, 640×480 @ 30 FPS), запись датасетов и локальное обучение нейросетей <code>ACT / Diffusion</code> (фреймворк <code>LeRobot</code>), поддержка распределённого управления на кластере <code>Raspberry Pi</code>.</li>
    <li><strong>Апробация в индустрии и вузах:</strong> валидация сценариев модернизации промышленных узлов (ретрофит), ассистивной робототехники и создание лабораторного практикума на базе НИТУ МИСИС и предприятий-партнёров.</li>
  </ol>

  <h2>3. Сравнение ключевых параметров с аналогами</h2>
  <table>
    <thead>
      <tr>
        <th style="width:22%;">Система</th>
        <th style="width:17%;">Себестоимость / цена</th>
        <th style="width:10%;">Степени свободы</th>
        <th style="width:23%;">Открытость электроники и CAD</th>
        <th style="width:28%;">ИИ-обучение и переналадка</th>
      </tr>
    </thead>
    <tbody>
      <tr class="ours">
        <td>Robo I + RoboStudio V9</td>
        <td>14,5–58 тыс. ₽</td>
        <td>6 DOF</td>
        <td>100% открыто (KiCad V4, STL, прошивки)</td>
        <td>Локальное ACT/Diffusion (3 кам., без кода)</td>
      </tr>
      <tr>
        <td>Dobot Magician</td>
        <td>~352,8 тыс. ₽</td>
        <td>4 DOF</td>
        <td>Закрытая проприетарная плата</td>
        <td>Только блочное/координатное программирование</td>
      </tr>
      <tr>
        <td>SO-ARM101 (Базовый)</td>
        <td>32–55 тыс. ₽</td>
        <td>6 DOF</td>
        <td>Нет собственной платы V4 и фильтров питания</td>
        <td>Требует ручной настройки CLI, нет RPi-кластера</td>
      </tr>
      <tr>
        <td>РОББО / R:ED</td>
        <td>65–100 тыс. ₽</td>
        <td>4–5 DOF</td>
        <td>Закрытая архитектура</td>
        <td>Нет имитационного нейросетевого обучения</td>
      </tr>
    </tbody>
  </table>

  <div class="footer-note">
    <span>Авад Фатхи Абделмонем Мохамед Ахмед — НИТУ МИСИС</span>
    <span>Страница 1 из 3</span>
  </div>
</div>

<!-- ============================ PAGE 2 ============================ -->
<div class="page">
  <div class="page-subhdr">
    <strong>2. Промышленное влияние и концепция интеллектуального ретрофита (Smart Retrofit)</strong>
    <span>Проект «Robo I + RoboStudio V9»</span>
  </div>

  <h2>4. Как проект меняет промышленность: превращение существующих машин в ИИ-ячейки</h2>
  <p>
    Главная промышленная ценность разрабатываемой платформы заключается не только в создании недорогого 6-осевого робота, но и в <strong>универсальной концепции интеллектуальной модернизации (Smart Retrofit) уже работающего на заводах оборудования</strong>. На российских производственных предприятиях, сборочных цехах и в складской логистике установлены тысячи работоспособных манипуляторов, линейных порталов, погрузчиков деталей в станки ЧПУ и сортировочных механизмов прошлых поколений. Их механика и двигатели полностью исправны, но сами машины «слепы» и «глупы» — они не распознают смещённую заготовку и требуют остановки линии и вызова интегратора при любом изменении номенклатуры изделий.
  </p>

  <div class="callout">
    <div class="callout-title">Простая идея с кратным экономическим эффектом (экономия >80–85% капитальных затрат)</div>
    Вместо списания действующего оборудования и покупки нового закрытого робота за 1,5–2 млн ₽, на существующую машину устанавливается наш компактный модульный комплект дооснащения: <strong>интерфейсная плата V4 (ESP32-S3) + бесконтактные энкодеры AS5600 + USB-камеры + локальный узел RoboStudio V9</strong>. Механика остаётся прежней, но машина получает «зрение» и нейросетевой «мозг».
  </div>

  <div class="steps-grid">
    <div class="step-box">
      <div class="step-num">Шаг 1. Снятие обратной связи и сопряжение</div>
      На шарниры или оси существующей машины ставятся компактные датчики положения (магнитные энкодеры <code>AS5600</code> с разрешением 12 бит) и плата сопряжения <code>V4</code>. Наша архитектура аппаратно-независима: управляющий протокол легко переводится с шинных сервоприводов <code>STS3215</code> на промышленные драйверы <code>Stepper / BLDC (CAN / RS485)</code>.
    </div>
    <div class="step-box">
      <div class="step-num">Шаг 2. Установка 2–3 камер технического зрения</div>
      Над рабочей зоной размещается обзорная камера (<code>Top Cam</code>), а на рабочем инструменте — камера ближнего наведения (<code>Wrist Cam</code>). Синхронизация видеопотока с углами осей происходит внутри <code>RoboStudio V9</code> в едином временном окне.
    </div>
    <div class="step-box">
      <div class="step-num">Шаг 3. Обучение «показом» за 15–30 минут</div>
      Оператор цеха без знания Python или ПЛК берёт лёгкий задающий манипулятор (Leader) и 30–50 раз показывает машине нужную операцию: взятие детали разной формы, укладку, подачу в оснастку или отбраковку.
    </div>
    <div class="step-box">
      <div class="step-num">Шаг 4. Локальный запуск ИИ-политики на линии</div>
      Обученная на видеопотоках и траекториях модель <code>ACT / Diffusion</code> запускается локально (на цеховом ПК или кластере <code>Raspberry Pi</code>). Если деталь сместилась на столе, машина сама корректирует траекторию в реальном времени.
    </div>
  </div>

  <h2>5. Практические промышленные и прикладные сценарии внедрения</h2>
  <div class="grid-2">
    <div class="col card">
      <h3>Мелкосерийное производство и сортировка</h3>
      <ul>
        <li>Быстрая переналадка сборочно-упаковочных постов при смене партии изделий без переписывания кода ПЛК.</li>
        <li>Автоматизированная загрузка/выгрузка лёгких деталей и контроль качества по камере запястья.</li>
        <li>Подтверждённый интерес <strong>ООО «ЭСКПМ ИНЖИНИРИНГ»</strong> для прототипирования операций и отработки задач автоматизации.</li>
      </ul>
    </div>
    <div class="col card">
      <h3>Ассистивная робототехника и распределённые ячейки</h3>
      <ul>
        <li>Архитектура удалённого кластера <code>Raspberry Pi</code> в <strong>RoboStudio V9</strong> позволяет контролировать и координировать несколько постов с одного рабочего места.</li>
        <li>Подтверждённый интерес <strong>ООО «АЕРИС»</strong> для интеграции манипулятора в ассистивные комплексы реабилитации (сопряжение с ЧМИ-контроллерами).</li>
      </ul>
    </div>
  </div>

  <div class="fig-row">
    <div class="fig">
      <img src="{img_exp}" alt="Exploded 3D CAD">
      <div class="fig-cap">Рис. 1. Модульная разборная 3D-конструкция 6-DOF манипулятора Robo I и расположение приводов</div>
    </div>
    <div class="fig">
      <img src="{img_pcb}" alt="KiCad V4 PCB">
      <div class="fig-cap">Рис. 2. Авторская 4-слойная плата питания и интерфейса V4 (ESP32-S3, Buck 5V/8A, LC-фильтры) в KiCad</div>
    </div>
  </div>

  <div class="footer-note">
    <span>Интеллектуальная модернизация оборудования и открытая архитектура</span>
    <span>Страница 2 из 3</span>
  </div>
</div>

<!-- ============================ PAGE 3 ============================ -->
<div class="page">
  <div class="page-subhdr">
    <strong>3. Вклад в инженерное образование, сквозное обучение ИИ и статус реализации</strong>
    <span>Проект «Robo I + RoboStudio V9»</span>
  </div>

  <h2>6. Как платформа помогает студентам изучать и обучать ИИ на реальном «железе»</h2>
  <p>
    В большинстве университетов и колледжей (СПО) более 80–90% лабораторных работ по робототехнике и искусственному интеллекту ограничиваются компьютерными симуляторами из-за высокой цены и хрупкости коммерческих манипуляторов. В результате выпускники не понимают, как реальные шумы энкодеров, просадки питания сервоприводов, блики камер и люфт механики влияют на поведение нейросети. Платформа <strong>Robo I + RoboStudio V9</strong> переводит обучение студентов в формат <em>Physical AI</em> — от идеи до реальной автономной работы за одно учебное занятие:
  </p>

  <table>
    <thead>
      <tr>
        <th style="width:24%;">Образовательный модуль</th>
        <th style="width:46%;">Что студент делает руками на стенде Robo I</th>
        <th style="width:30%;">Осваиваемые компетенции (СК / ПК)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Практикум за 45 минут (Быстрый старт с ИИ)</strong></td>
        <td>Калибрует ноль в 1 клик, записывает через Leader-руку собственный датасет (20–30 циклов перекладывания) и в интерфейсе RoboStudio запускает обучение модели <code>ACT</code> на GPU с проверкой автономного захвата.</td>
        <td>Сбор мультимодальных датасетов, imitation learning, валидация моделей на реальном объекте.</td>
      </tr>
      <tr>
        <td><strong>2. Сенсорика и встраиваемое ПО</strong></td>
        <td>Изучает работу бесконтактных магнитных энкодеров <code>AS5600</code>, диагностирует зазор магнита (AGC), модифицирует прошивку <code>ESP32-C3/S3</code> (100 Гц) и настраивает ID/EEPROM шинных сервоприводов.</td>
        <td>Шины UART / I2C, микроконтроллеры, калибровка датчиков, обработка сигналов (<code>OneEuro + EMA</code>).</td>
      </tr>
      <tr>
        <td><strong>3. Схемотехника и CAD</strong></td>
        <td>Разбирает открытый проект платы <code>V4</code> в <code>KiCad</code> (импульсное питание 5V/8A, защита от обратных токов) и печатает/собирает звенья из <code>PETG</code> — любой узел чинится за 15 минут.</td>
        <td>Проектирование РЭА в KiCad, 3D-моделирование, мехатронная сборка и диагностика.</td>
      </tr>
      <tr>
        <td><strong>4. Промышленные кластеры ИИ</strong></td>
        <td>Разворачивает распределённую архитектуру управления на <code>Raspberry Pi</code> внутри RoboStudio V9 для телеуправления и автономной работы по 3 синхронным камерам.</td>
        <td>Распределённые системы, сетевая телеметрия, компьютерное зрение в реальном времени.</td>
      </tr>
    </tbody>
  </table>

  <div class="callout">
    <div class="callout-title">Масштабируемость для университетов (НИТУ МИСИС, ПИШ, СПО)</div>
    Благодаря себестоимости комплекта <strong>~14,5–58 тыс. ₽</strong> вуз может развернуть <strong>полный класс из 10 двуруких ИИ-станций</strong> по цене одного импортного или закрытого промышленного робота. Студенты изучают единый открытый стек, с которым затем выходят на реальные предприятия.
  </div>

  <h2>7. Текущие результаты (УГТ 3–4), индустриальная поддержка и план развития</h2>
  <ul>
    <li><strong>Достигнутый статус (УГТ 3–4):</strong> собран и отлажен действующий биманипуляционный стенд, реализован и протестирован программный комплекс <strong>RoboStudio V9</strong> (включая плагин <code>lerobot_teleoperator_esp32_leader</code> и модуль <code>Raspberry Pi</code>), проведены успешные циклы записи датасета и автономного захвата объектов по 3 камерам.</li>
    <li><strong>Грантовый и партнёрский задел:</strong> проект опирается на опыт победы в студенческом грантовом конкурсе прошлого года; получены официальные письма о заинтересованности от <strong>ООО «ЭСКПМ ИНЖИНИРИНГ»</strong> и <strong>ООО «АЕРИС»</strong>, а также поддержка <strong>кафедры ИКТ НИТУ МИСИС</strong>.</li>
    <li><strong>Дорожная карта на полуфинал/финал ВИК (2027 г.):</strong> тестирование сценариев модернизации промышленного узла (ретрофит) совместно с партнёрами, доведение комплекса до <strong>УГТ 5</strong>, регистрация программы для ЭВМ в Роспатенте, публикация результатов и защита ВКР.</li>
  </ul>

  <div class="fig-row">
    <div class="fig">
      <img src="{img_bench}" alt="Dual-arm workbench">
      <div class="fig-cap">Рис. 3. Действующий прототип на испытательном стенде: захват объекта и 3 камеры</div>
    </div>
    <div class="fig">
      <img src="{img_lerobot}" alt="RoboStudio LeRobot workflow">
      <div class="fig-cap">Рис. 4. Интерфейс обучения ИИ (LeRobot ACT/Diffusion) в ПО RoboStudio без программирования</div>
    </div>
    <div class="fig">
      <img src="{img_arm}" alt="Robo I 3D Arm">
      <div class="fig-cap">Рис. 5. 3D-модель 6-DOF манипулятора Robo I (J1–J6)</div>
    </div>
  </div>

  <div class="footer-note">
    <span>Итоговый документ для отборочного этапа ВИК 2026/2027</span>
    <span>Страница 3 из 3</span>
  </div>
</div>

</body>
</html>
"""


def main():
    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote HTML: {OUT_HTML}")

    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        str(OUT_HTML.resolve().as_uri()),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        print("Chrome stderr:", res.stderr)
        raise RuntimeError(f"Chrome failed with code {res.returncode}")

    doc = pymupdf.open(str(OUT_PDF))
    print(f"Generated PDF: {OUT_PDF} | Pages: {len(doc)} | Size: {OUT_PDF.stat().st_size} bytes")
    if len(doc) > 3:
        print("WARNING: PDF exceeds 3 pages! Check spacing.")


if __name__ == "__main__":
    main()
