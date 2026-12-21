"""Genera imágenes para Instagram con Nano Banana (Gemini API), usando fotos de referencia.

Uso:  python generar.py [nombre ...]      (sin argumentos genera las 4)
La API key se lee del entorno / .env (GEMINI_API_KEY). Nunca se imprime.
"""
import base64, json, mimetypes, os, sys, time
from pathlib import Path
from google import genai

BASE = Path(__file__).parent
REFS = BASE / "referencias"
MODEL_ID = os.environ.get("NANO_BANANA_MODEL", "gemini-nano-banana-3")
VARIANTES = 2
COMUN = ("Photorealistic, vertical 4:5 composition. Absolutely no text, letters, "
         "numbers, logos or watermarks anywhere in the image. Leave generous empty "
         "negative space in the upper third for adding text later. Reproduce the "
         "product from the reference photo faithfully: exact colors, fabric, cut and shape.")

IMAGENES = {
    "ultima-serie-salchicha": (["calza"],
        "Studio photo of a brown dachshund lying down, looking straight at the camera with "
        "a guilty face, holding a plain grey credit card in its mouth. Next to it, the "
        "leggings from the reference photo, neatly folded. Plain smooth cream background, soft light."),
    "ultima-serie-chihuahua": (["conjunto"],
        "Photo of a chihuahua wearing a Santa Claus hat, sitting next to the outfit from the "
        "reference photo, which hangs on wooden hangers. Plain light grey background, natural light."),
    "ultima-serie-mono": (["top", "short"],
        "Studio photo of a capuchin monkey with a small lilac bow on its head, standing, holding "
        "the top from the first reference photo in one hand and the shorts from the second "
        "reference photo in the other, with a serious but funny expression. Plain cream background."),
    "sucamalu-golden": (["colectivo"],
        "Photo of a golden retriever wearing sunglasses and a straw hat, sitting on the platform "
        "of a bus terminal next to a light blue suitcase, holding a paper ticket in its mouth. "
        "In the background, out of focus, the bus from the reference photo. Summer light."),
}

def cargar_env():
    env = BASE / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

def ref(nombre):
    for p in sorted(REFS.glob(nombre + ".*")):
        mime = mimetypes.guess_type(p.name)[0] or "image/jpeg"
        return {"type": "image", "mime_type": mime,
                "data": base64.b64encode(p.read_bytes()).decode()}
    sys.exit(f"Falta la foto de referencia '{nombre}' en {REFS}")

def bytes_imagen(it):
    img = getattr(it, "output_image", None)
    if img and getattr(img, "data", None):
        d = img.data
        return base64.b64decode(d) if isinstance(d, str) else bytes(d)
    for o in getattr(it, "outputs", None) or []:
        if getattr(o, "type", None) == "image" and getattr(o, "data", None):
            d = o.data
            return base64.b64decode(d) if isinstance(d, str) else bytes(d)
    return None

def main():
    cargar_env()
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    pedidos = sys.argv[1:] or list(IMAGENES)
    gasto = []
    for nombre in pedidos:
        refs, prompt = IMAGENES[nombre]
        entrada = [ref(r) for r in refs] + [{"type": "text", "text": prompt + " " + COMUN}]
        for v in range(1, VARIANTES + 1):
            print(f"Generando {nombre} v{v} ...", flush=True)
            try:
                it = client.interactions.create(
                    model=MODEL_ID, input=entrada,
                    response_format={"type": "image", "mime_type": "image/png",
                                     "aspect_ratio": "4:5", "image_size": "2K"},
                    timeout=300)
            except Exception as e:  # billing, cuota, modelo inexistente, etc.
                print(f"\nERROR en {nombre} v{v}: {type(e).__name__}: {str(e)[:600]}")
                print("Frenado. No se generó nada más.")
                break_all = True
                json.dump(gasto, open(BASE / "uso.json", "w"), indent=1, default=str)
                sys.exit(2)
            data = bytes_imagen(it)
            if not data:
                print(f"\nLa API no devolvió imagen para {nombre} v{v}. Frenado.")
                sys.exit(3)
            out = BASE / f"{nombre}-v{v}.png"
            out.write_bytes(data)
            uso = getattr(it, "usage", None) or getattr(it, "usage_metadata", None)
            gasto.append({"archivo": out.name, "uso": uso.model_dump() if hasattr(uso, "model_dump") else uso})
            print(f"  ok -> {out.name}  uso: {gasto[-1]['uso']}")
            time.sleep(1)
    json.dump(gasto, open(BASE / "uso.json", "w"), indent=1, default=str)
    print("\nListo.")

if __name__ == "__main__":
    main()
