from pathlib import Path
import subprocess
import qrcode
import qrcode.image.svg
from PIL import Image
import cv2

URL = "https://t.me/fathi_VX"
OUT_DIR = Path(r"d:\projekt\ARM\DOS\press_wall_qr")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def build_qr_matrix():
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

    svg_white_bg = OUT_DIR / "qr_fathi_VX_vector_white_bg.svg"
    svg_trans_black = OUT_DIR / "qr_fathi_VX_vector_black_transparent.svg"
    svg_trans_white = OUT_DIR / "qr_fathi_VX_vector_white_transparent.svg"

    svg_white_bg.write_text(make_svg("#000000", "#FFFFFF"), encoding="utf-8")
    svg_trans_black.write_text(make_svg("#000000", None), encoding="utf-8")
    svg_trans_white.write_text(make_svg("#FFFFFF", None), encoding="utf-8")
    return svg_white_bg, svg_trans_black, svg_trans_white


def save_png_variants(qr: qrcode.QRCode, target_px: int = 3000):
    matrix = qr.get_matrix()
    n = len(matrix)
    cell = max(1, target_px // n)
    img_size = n * cell

    # Black on pure white
    img_white = Image.new("RGB", (img_size, img_size), (255, 255, 255))
    # Black on transparent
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

    png_white = OUT_DIR / "qr_fathi_VX_3000px_white_bg.png"
    png_trans = OUT_DIR / "qr_fathi_VX_3000px_transparent.png"
    img_white.save(png_white, dpi=(300, 300))
    img_trans.save(png_trans, dpi=(300, 300))
    return png_white, png_trans


def build_presswall_card(svg_path: Path):
    svg_inline = svg_path.read_text(encoding="utf-8")
    # Make inline SVG fill its container cleanly
    svg_inline = svg_inline.replace(
        'shape-rendering="crispEdges">',
        'style="width:100%;height:100%;display:block;" shape-rendering="crispEdges">',
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  @page {{ size: 140mm 180mm; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 140mm;
    height: 180mm;
    overflow: hidden;
  }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    background: linear-gradient(155deg, #071226 0%, #0b1d3a 60%, #0f294d 100%);
    color: #ffffff;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    padding: 11mm 11mm 10mm 11mm;
    border: 1.2mm solid #38bdf8;
  }}
  .top-pill {{
    background: rgba(56, 189, 248, 0.14);
    border: 0.5mm solid rgba(56, 189, 248, 0.55);
    color: #7dd3fc;
    font-size: 9.5pt;
    font-weight: 800;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    padding: 2.2mm 5.5mm;
    border-radius: 999px;
  }}
  .qr-frame {{
    width: 108mm;
    height: 108mm;
    background: #ffffff;
    border-radius: 6mm;
    padding: 4mm;
    box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .bottom {{
    text-align: center;
    width: 100%;
  }}
  .tg-row {{
    display: inline-flex;
    align-items: center;
    gap: 2.5mm;
    font-size: 16pt;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: 0.3px;
  }}
  .tg-dot {{
    width: 7mm;
    height: 7mm;
    border-radius: 50%;
    background: #229ED9;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }}
  .sub {{
    margin-top: 2mm;
    font-size: 10pt;
    color: #cbd5e1;
    font-weight: 600;
  }}
  .url {{
    margin-top: 1.2mm;
    font-size: 9pt;
    color: #38bdf8;
    font-weight: 700;
    letter-spacing: 0.3px;
  }}
</style>
</head>
<body>
  <div class="top-pill">ROBO I &bull; TELEGRAM CONTACT</div>
  <div class="qr-frame">
    {svg_inline}
  </div>
  <div class="bottom">
    <div class="tg-row">
      <span class="tg-dot">
        <svg viewBox="0 0 24 24" width="14" height="14" fill="#ffffff">
          <path d="M9.78 18.65l.28-4.23 7.68-6.92c.34-.31-.07-.46-.52-.19L7.74 13.3 3.64 12c-.88-.25-.89-.86.2-1.3l15.97-6.16c.73-.33 1.43.18 1.15 1.3l-2.72 12.81c-.19.91-.74 1.13-1.5.71L12.6 16.3l-1.99 1.93c-.23.23-.42.42-.83.42z"/>
        </svg>
      </span>
      <span>@fathi_VX</span>
    </div>
    <div class="sub">Scan for project materials &amp; live contact</div>
    <div class="url">{URL}</div>
  </div>
</body>
</html>
"""
    html_path = OUT_DIR / "qr_fathi_VX_presswall_badge.html"
    pdf_path = OUT_DIR / "qr_fathi_VX_presswall_badge.pdf"
    png_path = OUT_DIR / "qr_fathi_VX_presswall_badge.png"
    html_path.write_text(html, encoding="utf-8")

    subprocess.run(
        [CHROME, "--headless", "--disable-gpu", "--no-sandbox", f"--print-to-pdf={pdf_path}", "--no-pdf-header-footer", str(html_path)],
        check=True,
    )
    subprocess.run(
        [CHROME, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--window-size=529,680", "--force-device-scale-factor=4", f"--screenshot={png_path}", str(html_path)],
        check=True,
    )
    return pdf_path, png_path


def verify_decode(image_path: Path):
    img = cv2.imread(str(image_path))
    h, w = img.shape[:2]
    if max(h, w) > 900:
        scale = 700.0 / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    detector = cv2.QRCodeDetector()
    data, bbox, _ = detector.detectAndDecode(img)
    print(f"Verify {image_path.name}: decoded={data!r}")
    assert data == URL, f"Decoded mismatch on {image_path}: {data!r} != {URL!r}"


def main():
    qr = build_qr_matrix()
    svgs = save_svg_variants(qr)
    png_w, png_t = save_png_variants(qr, target_px=3000)
    card_pdf, card_png = build_presswall_card(svgs[0])

    verify_decode(png_w)
    verify_decode(card_png)
    print("Generated files:")
    for p in [*svgs, png_w, png_t, card_pdf, card_png]:
        print(f" - {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
