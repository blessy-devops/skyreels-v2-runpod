# SkyReels-V2 RunPod Serverless Template
# Otimizado para GPU A100 80GB ou RTX 4090 24GB

FROM runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04

WORKDIR /app

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/app/models \
    TRANSFORMERS_CACHE=/app/models \
    MODEL_ID="Skywork/SkyReels-V2-T2V-14B-540P-Diffusers"

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsm6 \
    libxext6 \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements primeiro (cache de layer)
COPY requirements.txt .

# Instalar dependências Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código do handler
COPY handler.py .
COPY download_model.py .

# Baixar modelo durante o build (opcional - pode fazer no startup)
# Descomente a linha abaixo para incluir modelo na imagem (imagem maior, startup mais rápido)
# RUN python download_model.py

# Expor porta para health check
EXPOSE 8000

# Comando de inicialização
CMD ["python", "-u", "handler.py"]
