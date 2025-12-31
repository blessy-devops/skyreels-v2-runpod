"""
SkyReels-V2 RunPod Serverless Handler
Gera vídeos a partir de texto usando o modelo SkyReels-V2

Endpoints:
- /generate: Gera vídeo a partir de prompt de texto
- /health: Health check

Input esperado:
{
    "input": {
        "prompt": "A cat baking a cake in a cozy kitchen",
        "num_frames": 97,           # opcional, default 97 (4 segundos)
        "num_inference_steps": 50,  # opcional, default 50
        "guidance_scale": 6.0,      # opcional, default 6.0
        "height": 544,              # opcional, default 544
        "width": 960,               # opcional, default 960
        "fps": 24,                  # opcional, default 24
        "seed": null                # opcional, random se null
    }
}

Output:
{
    "video_base64": "base64_encoded_video",
    "duration_seconds": 4.04,
    "num_frames": 97,
    "resolution": "960x544"
}
"""

import os
import base64
import tempfile
import time
from io import BytesIO

import runpod
import torch

# Variáveis globais para o modelo (carregado uma vez, reutilizado entre jobs)
pipeline = None
MODEL_ID = os.environ.get("MODEL_ID", "Skywork/SkyReels-V2-T2V-14B-540P-Diffusers")


def load_model():
    """Carrega o modelo uma vez no startup."""
    global pipeline

    if pipeline is not None:
        return pipeline

    print(f"[INFO] Carregando modelo: {MODEL_ID}")
    start_time = time.time()

    from diffusers import SkyReelsV2Pipeline, UniPCMultistepScheduler

    # Carregar pipeline
    pipeline = SkyReelsV2Pipeline.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.bfloat16,
        use_safetensors=True
    )

    # Configurar scheduler otimizado
    pipeline.scheduler = UniPCMultistepScheduler.from_config(
        pipeline.scheduler.config,
        flow_shift=8.0
    )

    # Mover para GPU
    pipeline = pipeline.to("cuda")

    # Otimizações de memória
    pipeline.enable_attention_slicing()

    # Se tiver menos de 40GB VRAM, habilitar offload
    gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
    if gpu_memory < 40:
        print(f"[INFO] GPU com {gpu_memory:.1f}GB - habilitando CPU offload")
        pipeline.enable_model_cpu_offload()

    elapsed = time.time() - start_time
    print(f"[INFO] Modelo carregado em {elapsed:.2f}s")

    return pipeline


def generate_video(job_input: dict) -> dict:
    """Gera um vídeo a partir do input."""
    from diffusers.utils import export_to_video

    # Extrair parâmetros com defaults
    prompt = job_input.get("prompt")
    if not prompt:
        raise ValueError("'prompt' é obrigatório")

    num_frames = job_input.get("num_frames", 97)
    num_inference_steps = job_input.get("num_inference_steps", 50)
    guidance_scale = job_input.get("guidance_scale", 6.0)
    height = job_input.get("height", 544)
    width = job_input.get("width", 960)
    fps = job_input.get("fps", 24)
    seed = job_input.get("seed")

    # Configurar seed para reprodutibilidade
    generator = None
    if seed is not None:
        generator = torch.Generator(device="cuda").manual_seed(seed)

    print(f"[INFO] Gerando vídeo: {num_frames} frames, {width}x{height}")
    print(f"[INFO] Prompt: {prompt[:100]}...")

    start_time = time.time()

    # Carregar modelo se necessário
    pipe = load_model()

    # Gerar vídeo
    with torch.inference_mode():
        output = pipe(
            prompt=prompt,
            num_inference_steps=num_inference_steps,
            num_frames=num_frames,
            height=height,
            width=width,
            guidance_scale=guidance_scale,
            generator=generator,
        )

    frames = output.frames[0]

    # Salvar vídeo temporariamente
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp_file:
        tmp_path = tmp_file.name

    export_to_video(frames, tmp_path, fps=fps, quality=8)

    # Ler vídeo e converter para base64
    with open(tmp_path, "rb") as f:
        video_bytes = f.read()

    video_base64 = base64.b64encode(video_bytes).decode("utf-8")

    # Limpar arquivo temporário
    os.unlink(tmp_path)

    elapsed = time.time() - start_time
    duration_seconds = num_frames / fps

    print(f"[INFO] Vídeo gerado em {elapsed:.2f}s ({duration_seconds:.2f}s de duração)")

    return {
        "video_base64": video_base64,
        "duration_seconds": round(duration_seconds, 2),
        "num_frames": num_frames,
        "resolution": f"{width}x{height}",
        "generation_time_seconds": round(elapsed, 2),
        "seed": seed
    }


def handler(event: dict) -> dict:
    """
    Handler principal do RunPod Serverless.

    Args:
        event: Dicionário com 'input' contendo os parâmetros do job

    Returns:
        Dicionário com o resultado (vídeo em base64) ou erro
    """
    try:
        job_input = event.get("input", {})

        if not job_input:
            return {"error": "Input vazio. Envie um objeto com 'prompt'."}

        result = generate_video(job_input)
        return result

    except Exception as e:
        print(f"[ERROR] {str(e)}")
        return {"error": str(e)}


# Pré-carregar modelo no startup (antes de aceitar jobs)
print("[INFO] Iniciando worker SkyReels-V2...")
load_model()

# Iniciar servidor RunPod
runpod.serverless.start({"handler": handler})
