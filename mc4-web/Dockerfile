# Prior League base, pending official Match 4 contract confirmation.
FROM rocm/pytorch:rocm10.0_ubuntu26.04_py3.14_pytorch_release_2.13.0
ENV PYTHONUNBUFFERED=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false WEB_MODEL=/models/qwen3-4b WEB_SOCKET=/tmp/knight-web.sock
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN python3 -c 'import importlib.metadata as m; w={"torch","torchvision","torchaudio","triton","pytorch-triton-rocm"}; print("\n".join(sorted({d.metadata["Name"]+"=="+d.version for d in m.distributions() if (d.metadata["Name"] or "").lower() in w})))' > /tmp/rocm-pins.txt && \
    python3 -m pip install --no-cache-dir -c /tmp/rocm-pins.txt -r /app/requirements.txt && \
    python3 -c 'import torch; assert torch.version.hip, torch.__version__; print(torch.__version__, torch.version.hip)'
RUN python3 -c 'from huggingface_hub import snapshot_download; snapshot_download("Qwen/Qwen3-4B-Instruct-2507",local_dir="/models/qwen3-4b",allow_patterns=["*.json","*.safetensors","*.txt","*.jinja","*.model","*.tiktoken"])'
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
COPY app/ /app/
COPY tools/selfcheck.py /app/selfcheck.py
RUN mkdir -p /app/output
CMD ["sh","-c","while true; do python3 /app/server.py; echo '[mc4] server exited'; sleep 2; done"]
