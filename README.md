# SkyReels-V2 RunPod Serverless Template

Template para deploy do modelo SkyReels-V2 (Text-to-Video) no RunPod Serverless.

## Requisitos de GPU

| Modelo | VRAM | GPU Recomendada | Custo/hora |
|--------|------|-----------------|------------|
| 1.3B (540p) | ~15GB | RTX 4090 24GB | ~$0.69 |
| 14B (540p) | ~43GB | A100 80GB | ~$1.89 |

## Deploy Rápido

### 1. Build da Imagem Docker

```bash
# Fazer login no Docker Hub (ou outro registry)
docker login

# Build da imagem
docker build -t seuusuario/skyreels-v2-runpod:latest .

# Push para o registry
docker push seuusuario/skyreels-v2-runpod:latest
```

### 2. Criar Endpoint no RunPod

1. Acesse [RunPod Console](https://www.runpod.io/console/serverless)
2. Clique em **New Endpoint**
3. Configure:
   - **Container Image**: `seuusuario/skyreels-v2-runpod:latest`
   - **GPU**: A100 80GB (para 14B) ou RTX 4090 (para 1.3B)
   - **Active Workers**: 0 (scale to zero)
   - **Max Workers**: 1-3 (conforme demanda)
   - **Idle Timeout**: 60s
   - **Execution Timeout**: 600s (10 min para vídeos longos)

### 3. Usar o Endpoint

```python
import runpod
import base64

runpod.api_key = "sua_api_key"

# Criar job
job = runpod.run(
    endpoint_id="seu_endpoint_id",
    input={
        "prompt": "A cat baking a cake in a cozy kitchen, cinematic lighting",
        "num_frames": 97,  # ~4 segundos
        "guidance_scale": 6.0
    }
)

# Aguardar resultado
result = runpod.status(job["id"])

# Salvar vídeo
if "video_base64" in result["output"]:
    video_bytes = base64.b64decode(result["output"]["video_base64"])
    with open("output.mp4", "wb") as f:
        f.write(video_bytes)
```

## Parâmetros de Input

| Parâmetro | Tipo | Default | Descrição |
|-----------|------|---------|-----------|
| `prompt` | string | **obrigatório** | Descrição do vídeo |
| `num_frames` | int | 97 | Número de frames (97 = ~4s, 257 = ~10s) |
| `num_inference_steps` | int | 50 | Passos de inferência (mais = melhor qualidade) |
| `guidance_scale` | float | 6.0 | Aderência ao texto (4-8 recomendado) |
| `height` | int | 544 | Altura do vídeo (544 para 540p) |
| `width` | int | 960 | Largura do vídeo (960 para 540p) |
| `fps` | int | 24 | Frames por segundo |
| `seed` | int | null | Seed para reprodutibilidade |

## Output

```json
{
  "video_base64": "base64_encoded_mp4",
  "duration_seconds": 4.04,
  "num_frames": 97,
  "resolution": "960x544",
  "generation_time_seconds": 45.2,
  "seed": 42
}
```

## Variáveis de Ambiente

| Variável | Default | Descrição |
|----------|---------|-----------|
| `MODEL_ID` | `Skywork/SkyReels-V2-T2V-14B-540P-Diffusers` | Modelo a usar |
| `HF_HOME` | `/app/models` | Diretório de cache do Hugging Face |

## Modelos Disponíveis

- `Skywork/SkyReels-V2-T2V-14B-540P-Diffusers` - Text-to-Video 14B (default)
- `Skywork/SkyReels-V2-T2V-14B-720P-Diffusers` - Text-to-Video 14B 720p
- `Skywork/SkyReels-V2-I2V-14B-540P-Diffusers` - Image-to-Video 14B
- `Skywork/SkyReels-V2-DF-14B-540P` - Diffusion Forcing 14B

## Otimizações

### Incluir modelo na imagem (startup mais rápido)

Descomente a linha no Dockerfile:

```dockerfile
RUN python download_model.py
```

Isso aumenta o tamanho da imagem (~30GB) mas elimina o download no startup.

### Usar modelo menor (1.3B)

Altere a variável `MODEL_ID` no Dockerfile ou nas variáveis de ambiente do RunPod:

```
MODEL_ID=Skywork/SkyReels-V2-DF-1.3B-540P
```

## Custos Estimados

| Configuração | Tempo por vídeo (97 frames) | Custo por vídeo |
|--------------|----------------------------|-----------------|
| RTX 4090 + 1.3B | ~30-60s | ~$0.01-0.02 |
| A100 80GB + 14B | ~45-90s | ~$0.02-0.05 |

## Troubleshooting

### Out of Memory (OOM)

- Use modelo 1.3B em vez de 14B
- Reduza `num_frames` para 49 ou 25
- Reduza resolução para 480p (height=480, width=854)

### Timeout

- Aumente `Execution Timeout` no RunPod para 600s ou mais
- Reduza `num_inference_steps` para 30 (qualidade menor, mais rápido)

## Links

- [SkyReels-V2 GitHub](https://github.com/SkyworkAI/SkyReels-V2)
- [Modelos no Hugging Face](https://huggingface.co/Skywork)
- [RunPod Docs](https://docs.runpod.io/serverless)
