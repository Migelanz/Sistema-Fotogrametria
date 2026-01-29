import os
import requests

# Configuracion de rutas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
JS_DIR = os.path.join(STATIC_DIR, 'js')
UTILS_DIR = os.path.join(STATIC_DIR, 'utils') # <--- NUEVA CARPETA NECESARIA
TEXTURE_DIR = os.path.join(STATIC_DIR, 'textures')

# Creamos las carpetas si no existen
os.makedirs(JS_DIR, exist_ok=True)
os.makedirs(UTILS_DIR, exist_ok=True)
os.makedirs(TEXTURE_DIR, exist_ok=True)

# Mapeo de descargas: (URL, Carpeta de Destino)
downloads = {
    # Core y Loaders
    "three.module.js": ("https://unpkg.com/three@0.160.0/build/three.module.js", JS_DIR),
    "OrbitControls.js": ("https://unpkg.com/three@0.160.0/examples/jsm/controls/OrbitControls.js", JS_DIR),
    "GLTFLoader.js": ("https://unpkg.com/three@0.160.0/examples/jsm/loaders/GLTFLoader.js", JS_DIR),
    "RGBELoader.js": ("https://unpkg.com/three@0.160.0/examples/jsm/loaders/RGBELoader.js", JS_DIR),
    "lil-gui.esm.min.js": ("https://unpkg.com/lil-gui@0.19.1/dist/lil-gui.esm.min.js", JS_DIR),
    
    # --- EL ARCHIVO QUE FALTABA (La causa del error 404) ---
    "BufferGeometryUtils.js": ("https://unpkg.com/three@0.160.0/examples/jsm/utils/BufferGeometryUtils.js", UTILS_DIR)
}

print("[INIT] Iniciando descarga de recursos...")

for name, (url, dest_folder) in downloads.items():
    print(f"Descargando: {name}...", end=" ")
    try:
        r = requests.get(url)
        with open(os.path.join(dest_folder, name), 'wb') as f:
            f.write(r.content)
        print("OK")
    except Exception as e:
        print(f"ERROR: {e}")

# Textura HDRI
hdri_path = os.path.join(TEXTURE_DIR, "royal_esplanade_1k.hdr")
if not os.path.exists(hdri_path):
    print("Descargando: HDRI Environment...", end=" ")
    try:
        r = requests.get("https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/royal_esplanade_1k.hdr")
        with open(hdri_path, 'wb') as f:
            f.write(r.content)
        print("OK")
    except Exception as e:
        print(f"ERROR: {e}")
else:
    print("HDRI ya existe.")

print("\n[EXIT] Recursos actualizados. Ahora reconstruye la imagen Docker.")