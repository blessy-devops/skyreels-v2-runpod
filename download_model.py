"""
Script para pré-baixar o modelo SkyReels-V2.
Usado durante o build do Docker para incluir modelo na imagem.
"""

import os
from huggingface_hub import snapshot_download

MODEL_ID = os.environ.get("MODEL_ID", "Skywork/SkyReels-V2-T2V-14B-540P-Diffusers")
CACHE_DIR = os.environ.get("HF_HOME", "/app/models")

print(f"[INFO] Baixando modelo: {MODEL_ID}")
print(f"[INFO] Cache dir: {CACHE_DIR}")

snapshot_download(
    repo_id=MODEL_ID,
    cache_dir=CACHE_DIR,
    local_dir_use_symlinks=False
)

print("[INFO] Download concluído!")
