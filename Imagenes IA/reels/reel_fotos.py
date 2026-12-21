"""Arma un reel 9:16 (1080x1920) a partir de fotos: cortes rápidos con zoom suave
y un gancho de texto arriba. Sin música: el audio en tendencia se agrega en Instagram.
Uso: python reel_fotos.py salida.mp4 "Texto gancho" seg_por_foto foto1 foto2 ...
"""
import subprocess, sys, tempfile, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def abrir(p):
    if p.lower().endswith(".heic"):
        import pillow_heif; pillow_heif.register_heif_opener()
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB")

def cuadro(img, z, texto):
    s = max(W / img.width, H / img.height) * z
    im = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H))
    if texto:
        d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 74)
        lineas = textwrap.wrap(texto, 20); yy = 260
        for l in lineas:
            w = d.textlength(l, font=f)
            d.text(((W - w) / 2, yy), l, font=f, fill="white", stroke_width=8, stroke_fill="black")
            yy += 92
    return im

def main(out, texto, seg, fotos):
    seg = float(seg); n = int(seg * FPS)
    with tempfile.TemporaryDirectory() as tmp:
        k = 0
        for p in fotos:
            img = abrir(p)
            for i in range(n):
                cuadro(img, 1.0 + 0.06 * i / n, texto).save(f"{tmp}/{k:05d}.jpg", quality=92); k += 1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
