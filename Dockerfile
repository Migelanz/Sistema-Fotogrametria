# Usamos la versión COMPLETA (no slim) para evitar errores de librerías faltantes
FROM python:3.10

# Instalamos Docker CLI (Necesario para llamar a ODM)
RUN apt-get update && apt-get install -y \
    docker.io \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Instalamos dependencias (Trimesh, Scipy, Flask...)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el código
COPY . .

# Directorios
RUN mkdir -p proyectos_data static/models

CMD ["python", "app.py"]