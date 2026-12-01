# Deadline contingency

The original Dockerfile remains unchanged. Dockerfile.fast changes the bundled checkpoint to Qwen/Qwen3-0.6B (about 1.2 GB BF16 weights). The smaller model may reduce semantic accuracy. Neither its inference nor the resulting image has been validated yet. The original Match 4 contract remains unconfirmed. Do not claim an official score or successful AMD model execution unless independently measured.

The manual GitHub Actions workflow builds and publishes a candidate using a CPU runner. Create a private Docker Hub repository named knight-eterniti-mc4, and add GitHub Actions repository secrets DOCKERHUB_USERNAME and DOCKERHUB_TOKEN (limited write token). Check plan limits and billing first. Run the workflow manually only when authorized. Hosted runner storage and the large ROCm base image can still cause failure. Do not change repository visibility or publish credentials.

For a zero-model local demonstration use `python app/app.py --no-model --query ... --url ... --output-dir demo-output --query-id demo`. This uses deterministic retrieval only. A GPU availability check is not model inference. The CPU-built container is unvalidated on AMD until tested with real model inference and the official harness.
