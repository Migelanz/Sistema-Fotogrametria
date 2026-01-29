import os
import subprocess
import shutil
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import trimesh # <--- CAMBIO: Usamos el motor robusto
from PIL import Image

app = Flask(__name__)

# --- CONFIGURACION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_ROOT = os.path.join(BASE_DIR, 'proyectos_data')
STATIC_MODELS = os.path.join(BASE_DIR, 'static', 'models')

os.makedirs(DATA_ROOT, exist_ok=True)
os.makedirs(STATIC_MODELS, exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/viewer')
def viewer():
    project_name = request.args.get('project')
    return render_template('viewer.html', project_name=project_name)

# --- SUBIDA (RESIZE AUTOMÁTICO) ---
@app.route('/api/upload', methods=['POST'])
def upload_images():
    try:
        project_name = secure_filename(request.form.get('project_name'))
        images = request.files.getlist('images')
        
        project_path = os.path.join(DATA_ROOT, project_name)
        code_path = os.path.join(project_path, 'code') 
        images_path = os.path.join(code_path, 'images')
        
        if os.path.exists(project_path):
            shutil.rmtree(project_path)
        
        os.makedirs(images_path, exist_ok=True)
        
        print(f"[INFO] Subiendo {len(images)} imagenes...")
        for img in images:
            if img.filename:
                filename = secure_filename(img.filename)
                save_path = os.path.join(images_path, filename)
                # Redimensionar a 2048px (Equilibrio perfecto Calidad/RAM)
                image_obj = Image.open(img)
                image_obj.thumbnail((2048, 2048)) 
                image_obj.save(save_path)
                
        return jsonify({"status": "success", "count": len(images)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- PROCESAMIENTO ---
@app.route('/api/process', methods=['POST'])
def process_project():
    try:
        data = request.json
        project_name = secure_filename(data.get('project_name'))
        print(f"[INFO] Procesando: {project_name}")
        
        is_docker = os.environ.get('DOCKER_MODE', 'false').lower() == 'true'

        if is_docker:
            VOLUME_NAME = 'data_fotogrametria_vol'
            mount_config = ['-v', f'{VOLUME_NAME}:/datasets']
            path_in_odm = f"/datasets/{project_name}"
        else:
            project_path = os.path.join(DATA_ROOT, project_name)
            safe_path = os.path.abspath(project_path).replace('\\', '/')
            mount_config = ['-v', f"{safe_path}:/datasets/project"]
            path_in_odm = "/datasets/project"

        docker_command = [
            'docker', 'run', '--rm',
            *mount_config,
            'opendronemap/odm:latest', 
            '--project-path', path_in_odm,
            '--mesh-size', '100000',
            '--min-num-features', '6000',
            '--feature-quality', 'lowest',
            '--pc-quality', 'lowest',
            '--skip-orthophoto',
            '--skip-report'
        ]

        print(f"[INFO] Ejecutando ODM (Esto puede tardar)...")
        subprocess.run(docker_command, check=True)
        return jsonify({"status": "success"})

    except Exception as e:
        print(f"[ERROR ODM] {e}")
        return jsonify({"error": str(e)}), 500

# --- OPTIMIZACIÓN CON TRIMESH (NUEVO MOTOR) ---
@app.route('/api/optimize', methods=['POST'])
def optimize_model():
    try:
        data = request.json
        project_name = secure_filename(data.get('project_name'))
        
        project_folder = os.path.join(DATA_ROOT, project_name)
        output_filename = f"{project_name}.glb"
        output_path = os.path.join(STATIC_MODELS, output_filename)
        
        # 1. BUSCADOR INTELIGENTE
        input_path = None
        print(f"[INFO] Buscando modelo OBJ en: {project_folder}")
        
        for root, dirs, files in os.walk(project_folder):
            if 'odm_textured_model_geo.obj' in files:
                input_path = os.path.join(root, 'odm_textured_model_geo.obj')
                print(f"[INFO] Encontrado en: {input_path}")
                break
        
        if not input_path:
            print("[ERROR] No se encontró el archivo .obj")
            return jsonify({"error": "Modelo no generado."}), 404

        # 2. CONVERSIÓN CON TRIMESH (Más estable)
        print(f"[INFO] Iniciando conversión Trimesh...")
        try:
            # Cargamos la escena (OBJ + Texturas)
            # 'process=False' evita que Trimesh altere la geometría original
            scene = trimesh.load(input_path, process=False)
            
            # Exportamos a GLB
            scene.export(output_path)
            print(f"[SUCCESS] GLB generado correctamente.")
            
        except Exception as e:
            print(f"[CRITICAL] Falló Trimesh: {e}")
            raise e

        # 3. LIMPIEZA
        try:
            if os.path.exists(project_folder):
                shutil.rmtree(project_folder)
                print(f"[CLEAN] Limpieza completada.")
        except: pass

        return jsonify({"status": "success", "url": f"/viewer?project={project_name}"})

    except Exception as e:
        print(f"[ERROR FINAL] {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/projects')
def list_projects():
    projects = []
    if os.path.exists(STATIC_MODELS):
        for filename in os.listdir(STATIC_MODELS):
            if filename.endswith('.glb'):
                name = filename.replace('.glb', '')
                projects.append({"name": name, "ready": True})
    return jsonify(projects)

if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True, port=5000)