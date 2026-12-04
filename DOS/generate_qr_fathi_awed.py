from pathlib import Path
import subprocess
import qrcode
from PIL import Image
import cv2

URL = "https://t.me/fathi_Awed"
OUT_DIR = Path(r"d:\projekt\ARM\DOS\press_wall_qr")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def build_qr_matrix() -> qrcode.QRCode:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=4,
    )
    qr.add_data(URL)
    qr.make(fit=True)
    return qr


def save_svg_variants(qr: qrcode.QRCode):
    matrix = qr.get_matrix()
    n = len(matrix)
    cell = 20
    size = n * cell

    def make_svg(fg: str, bg: str | None) -> str:
        rects = []
        if bg is not None:
            rects.append(f'<rect width="{size}" height="{size}" fill="{bg}"/>')
        for r_idx, row in enumerate(matrix):
            for c_idx, val in enumerate(row):
                if val:
                    x = c_idx * cell
                    y = r_idx * cell
                    rects.append(
                        f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fg}"/>'
                    )
        body = "\n  ".join(rects)
        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
            f'width="{size}" height="{size}" shape-rendering="crispEdges">\n'
            f'  {body}\n'
            f'</svg>\n'
        )

    svg_white_bg = OUT_DIR / "qr_fathi_Awed_vector_white_bg.svg"
    svg_trans_black = OUT_DIR / "qr_fathi_Awed_vector_black_transparent.svg"
    svg_trans_white = OUT_DIR / "qr_fathi_Awed_vector_white_transparent.svg"

    svg_white_bg.write_text(make_svg("#000000", "#FFFFFF"), encoding="utf-8")
    svg_trans_black.write_text(make_svg("#000000", None), encoding="utf-8")
    svg_trans_white.write_text(make_svg("#FFFFFF", None), encoding="utf-8")
    return svg_white_bg, svg_trans_black, svg_trans_white


def save_png_variants(qr: qrcode.QRCode, target_px: int = 3000):
    matrix = qr.get_matrix()
    n = len(matrix)
    cell = max(1, target_px // n)
    img_size = n * cell

    img_white = Image.new("RGB", (img_size, img_size), (255, 255, 255))
    img_trans = Image.new("RGBA", (img_size, img_size), (0, 0, 0, 0))

    px_w = img_white.load()
    px_t = img_trans.load()
    for r_idx, row in enumerate(matrix):
        for c_idx, val in enumerate(row):
            if val:
                y0, y1 = r_idx * cell, (r_idx + 1) * cell
                x0, x1 = c_idx * cell, (c_idx + 1) * cell
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        px_w[x, y] = (0, 0, 0)
                        px_t[x, y] = (0, 0, 0, 255)

    png_white = OUT_DIR / "qr_fathi_Awed_3000px_white_bg.png"
    png_trans = OUT_DIR / "qr_fathi_Awed_3000px_transparent.png"
    img_white.save(png_white, dpi=(300, 300))
    img_trans.save(png_trans, dpi=(300, 300))
    return png_white, png_trans


def build_a4_stand_sheet(svg_path: Path):
    svg_inline = svg_path.read_text(encoding="utf-8").replace(
        'shape-rendering="crispEdges">',
        'style="width:100%;height:100%;display:block;" shape-rendering="crispEdges">',
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 210mm;
    height: 297mm;
    background: #ffffff;
    font-family: 'Segoe UI', Arial, sans-serif;
    overflow: hidden;
  }}
  body {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 16mm;
    padding: 15mm;
  }}
  .cut-box {{
    border: 0.35mm dashed #94a3b8;
    background: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
  }}
  .size-120 {{
    width: 120mm;
    height: 120mm;
    padding: 3mm;
  }}
  .size-100 {{
    width: 100mm;
    height: 100mm;
    padding: 3mm;
  }}
  .cut-note {{
    position: absolute;
    top: -5.5mm;
    left: 0;
    font-size: 8pt;
    color: #64748b;
  }}
</style>
</head>
<body>
  <div class="cut-box size-120">
    <span class="cut-note">120 &times; 120 mm (cut along dashed line)</span>
    {svg_inline}
  </div>
  <div class="cut-box size-100">
    <span class="cut-note">100 &times; 100 mm (cut along dashed line)</span>
    {svg_inline}
  </div>
</body>
</html>
"""
    html_path = OUT_DIR / "qr_fathi_Awed_A4_3D_Stand_Print.html"
    pdf_path = OUT_DIR / "qr_fathi_Awed_A4_3D_Stand_Print.pdf"
    html_path.write_text(html, encoding="utf-8")

    subprocess.run(
        [
            CHROME,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            f"--print-to-pdf={pdf_path}",
            "--no-pdf-header-footer",
            str(html_path),
        ],
        check=True,
    )
    return pdf_path


def verify_decode(image_path: Path):
    img = cv2.imread(str(image_path))
    h, w = img.shape[:2]
    if max(h, w) > 900:
        scale = 700.0 / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(img)
    print(f"Verify {image_path.name}: decoded={data!r}")
    assert data == URL, f"Decoded mismatch on {image_path}: {data!r} != {URL!r}"


def main():
    qr = build_qr_matrix()
    svgs = save_svg_variants(qr)
    png_w, png_t = save_png_variants(qr, target_px=3000)
    a4_pdf = build_a4_stand_sheet(svgs[0])

    verify_decode(png_w)
    print("Generated files:")
    for p in [*svgs, png_w, png_t, a4_pdf]:
        print(f" - {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
