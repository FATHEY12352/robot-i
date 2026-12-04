import zipfile
import xml.etree.ElementTree as ET

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}
with zipfile.ZipFile(r"C:\Users\VOIDSTORE\.gemini\antigravity\brain\8887946a-c901-4101-bc10-71c0f056c3a1\.user_uploaded\media_1796308464943_da104cb2.pptx") as z:
    root = ET.fromstring(z.read("ppt/slides/slide1.xml"))
    for sp in root.findall(".//p:sp", NS):
        cNvPr = sp.find("./p:nvSpPr/p:cNvPr", NS)
        name = cNvPr.attrib.get("name", "") if cNvPr is not None else ""
        if name in ["Подзаголовок", "Описание исследований", "Мониторинг", "Моделирование", "Слоган", "TextBox 76", "Научная основа", "Ключевые направления"]:
            print("===", name)
            print(ET.tostring(sp, encoding="unicode")[:900])
