# Knight Eterniti — Match 4: VeriTrace AI

Evidence-first web information retrieval for the AMD AI League. Accepts a question and optional start URL or saved local HTML corpus. Returns a compact answer and exact supporting source(s), or an empty answer when insufficient evidence is available.

## Status and contract

The official Match 4 problem statement is public, but its detailed grader contract was not available at implementation time. The Docker base, entry point, output filename and fields below follow this repository's earlier matches; **they are compatibility assumptions, not confirmed Match 4 requirements**. Replace them if the organizer provides a different contract. No official hidden scores are claimed.

- Base: `rocm/pytorch:rocm10.0_ubuntu26.04_py3.14_pytorch_release_2.13.0` (same as MC3).
- Entry point: `python3 /app/app.py --query QUESTION --query-id ID`.
- Output: `/app/output/ID_output.json`: `answer` (string), `citations` (list), `confidence` (heuristic, not calibrated).
- Local documents cite corpus-relative paths; live retrieval cites page URLs. `WEB_EXTENDED_OUTPUT=1` includes evidence quotes and source_url.
- Model: Qwen/Qwen3-4B-Instruct-2507, BF16, loaded once on AMD ROCm. Model weights baked into Docker; no model API or runtime model downloads. The model server checks `torch.version.hip` and GPU visibility.
- Retrieval: BM25 + page context, typed extractors, bounded same-site link traversal, optional public search discovery, source-text validation. Source page content is untrusted. The deterministic fallback is used if the model is absent or invalid, except an explicit model abstention is respected.
- Supported static HTML, basic JSON-LD, tables, plain text and saved HTML directories. JavaScript-only websites and bot-protected websites may fail; no browser renderer. Public search discovery is best effort, not guaranteed. Private network URLs blocked by default (DNS rebinding is not comprehensively prevented); use `WEB_ALLOW_PRIVATE=1` only in trusted isolated test environments or if the official harness requires internal sites.
- Heuristic fallback is strongest for explicit dates, prices, names, versions, email, phone and durations; difficult semantic or multi-hop questions need model inference. It can return incorrect answers or abstain despite an answer being present. No guarantee on hidden benchmarks.

## Local validation (Windows or Linux, no model downloads)

```sh
python -m pip install -r requirements-local.txt
python -m unittest discover -s tests -v
python -m compileall -q app tools
```

Tests use original synthetic HTML, a localhost HTTP fixture and mocked model responses. These do NOT validate GPU inference or competition compliance. The included selfcheck validates the actual resident model after deployment.

## AMD cloud build (Linux shell)

**Check current credits, billing and machine price before provisioning.** The previous credits reportedly expired on Nov 2, 2026. Do not assume free access.

From the repository root on an AMD GPU instance with Docker:

```sh
cd mc4-web
sudo docker build -t knight-mc4:local .
sudo docker run -d --name knight-mc4 --device=/dev/kfd --device=/dev/dri --group-add video --ipc=host knight-mc4:local
sudo docker logs --tail 50 knight-mc4
sudo docker exec knight-mc4 python3 /app/selfcheck.py
```

The build downloads the base image and model weights on the cloud instance, not on the laptop. If GPU permissions fail, inspect `/dev/kfd`, `/dev/dri` and the instance's container setup. Do not publish until the real smoke test passes. Inspect image size with `sudo docker image inspect knight-mc4:local --format '{{.Size}}'` and check the actual Match 4 limits. If the organizer requires offline evaluation, test with `--network none` and mounted fixtures; live web access cannot work with networking disabled.

### Query examples

```sh
sudo docker exec knight-mc4 python3 /app/app.py --query 'What is the support email?' --url https://example.org --query-id demo
sudo docker exec knight-mc4 cat /app/output/demo_output.json
```

The example URL is illustrative; no answer is guaranteed. For saved HTML, mount a trusted corpus when creating the container (`-v /absolute/path/to/corpus:/app/corpus:ro`) and use:

```sh
sudo docker exec knight-mc4 python3 /app/app.py --index /app/corpus
sudo docker exec knight-mc4 python3 /app/app.py --query 'What is the support email?' --query-id offline01 --offline
```

Also supports `--question`, `--id`, `--input` (JSON record/list), `--corpus`, `--output-dir`, `--no-model`. `--index` remembers a corpus path; it does not precompute embeddings. Requests default to a 24-second cooperative budget; network DNS/read behavior may exceed it in adverse environments. Measure the actual target harness timing.

## Publish only after user approval and successful validation

Use the user's own Docker Hub account and a private repository if required by the competition. No secrets in Git. Tag/push from the GPU machine:

```sh
sudo docker login
sudo docker tag knight-mc4:local YOUR_DOCKERHUB_USERNAME/knight-eterniti-mc4:v1
sudo docker push YOUR_DOCKERHUB_USERNAME/knight-eterniti-mc4:v1
```

Verify the digest and required submission fields. Destroy paid GPU resources only after the build is safely pushed and evidence saved. A stopped GPU may still incur charges depending on the provider.

## AI assistance

Developed with ChatGPT as an AI-assisted planning and implementation tool. Human participant owns and controls the project, reviews results, and makes repository commits and submissions. No AI co-author trailers are required.
