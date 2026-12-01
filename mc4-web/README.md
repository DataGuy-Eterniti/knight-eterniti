<p align="center"><img src="assets/banner.svg" alt="Knight Eterniti — VeriTrace AI" width="100%"></p>

<h1 align="center">VeriTrace AI</h1>
<p align="center"><strong>Intelligent Web Information Retrieval · AMD AI League Match 4</strong></p>
<p align="center">
  <img src="https://img.shields.io/badge/AMD-ROCm-ED1C24?style=for-the-badge&logo=amd&logoColor=white" alt="AMD ROCm">
  <img src="https://img.shields.io/badge/Qwen3-0.6B-7C3AED?style=for-the-badge" alt="Qwen3-0.6B">
  <img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white" alt="PyTorch">
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Local_tests-23%2F23-16a34a?style=for-the-badge" alt="23 of 23 local tests passed">
</p>
<p align="center"><a href="#-architecture">Architecture</a> · <a href="#-evaluation-contract">Contract</a> · <a href="#-validation">Validation</a> · <a href="#-quick-start">Quick start</a> · <a href="../README.md">Portfolio</a></p>

## 🎯 Problem and solution

Generic web summaries are often too broad for questions that require a specific date, price, name, contact or software version. VeriTrace navigates websites and returns the requested value with its supporting source URL, or an empty answer if reliable evidence is unavailable. It uses an AMD ROCm-powered Qwen3 model and evidence-grounded retrieval instead of relying on model knowledge alone.

## 🧠 Architecture

<img src="assets/architecture.svg" alt="Request, navigation, BM25 retrieval, ROCm inference, verification and exact JSON output" width="100%">

| Layer | Implementation |
|:--|:--|
| 🌐 Navigation | Bounded same-site link traversal; optional best-effort public search |
| 📄 Parsing | Static HTML, tables, basic JSON-LD, plain text and saved HTML |
| 🔎 Ranking | BM25, contextual passage ranking and typed extraction |
| ⚡ Inference | Resident Qwen3-0.6B (BF16), AMD ROCm, Unix socket client |
| 🛡️ Verification | Evidence checks, source attribution, abstention and deterministic fallback |
| 📦 Delivery | Prescribed ROCm PyTorch container; weights included in the image |

The original `Dockerfile` supports Qwen3-4B-Instruct-2507; `Dockerfile.fast` uses the smaller Qwen3-0.6B submission candidate. Direct official invocation attempts to start the model server when packaged weights exist. The legacy diagnostic CLI is retained.

## 📋 Evaluation contract

The official Match 4 submission form specifies the following exact invocation and output contract:

```bash
python3 /app/app.py --find-id find_03 --description "What is the support email?" --url http://example.org
```

Output: `/app/output/find_03_output.json`.

```json
{
  "answer": "help@example.org",
  "source_urls": ["http://example.org/support"]
}
```

The URL and answer above are illustrative, not a claim about a real website. When no answer is supported, the output is:

```json
{"answer": "", "source_urls": []}
```

The official mode writes exactly these two keys; legacy `--query-id` mode instead preserves `citations` and `confidence` for diagnostics. Base image: `rocm/pytorch:rocm10.0_ubuntu26.04_py3.14_pytorch_release_2.13.0`.

## ✅ Validation

| Check | Recorded result |
|:--|:--|
| Original software suite | 22/22 passed (Windows and AMD Linux) |
| Corrected contract suite | 23/23 local tests passed |
| Hardware | AMD Radeon PRO W7900D (48 GB VRAM) |
| Notebook ROCm | 7.2.26015 |
| Previous resident model smoke request | 2.60 s |
| Separate retrieval smoke test | 0.41 s |
| Previous remote container build | Passed and published |
| Corrected v2 container | Build and GPU validation pending |

### AMD GPU startup evidence

<img src="assets/gpu-startup.png" alt="Actual AMD notebook terminal reporting ROCm resident model ready" width="100%">

The following recorded terminal output comes from the earlier AMD notebook smoke test. Its JSON uses the earlier diagnostic schema, not the official evaluator schema:

```text
GPU: AMD Radeon Graphics HIP: 7.2.26015
Resident model response: {'answer': 'help@example.org', 'blocks': [0]} seconds: 2.6
{"answer": "help@example.org", "citations": ["support.html"], "confidence": 0.85}
End-to-end seconds: 0.41
GPU SMOKE PASS
```

See [local test results](TEST_RESULTS.txt). Synthetic and mocked tests are not hidden competition scores. Actual model inference was demonstrated before the contract correction on ROCm 7.2; the corrected ROCm 10.0 image is not yet GPU-tested. Timings above describe separate tests, not combined latency.

## 🚀 Quick start

From the repository's `mc4-web` directory on Windows or Linux:

```bash
python -m pip install -r requirements-local.txt
python -m unittest discover -s tests -v
python -m compileall -q app tools
```

Run a local diagnostic without downloading model weights:

```bash
python app/app.py --find-id demo01 --description "What is the support email?" --url https://example.org --no-model --output-dir output
```

The example may abstain when evidence is unavailable. The official container uses the default `/app/output` directory. Saved HTML can be used in diagnostic mode with `--corpus`, `--offline` and `--query-id`. `--index` remembers the corpus location; it does not create embeddings.

### Docker on an AMD GPU host

```bash
docker build -f Dockerfile.fast -t veritrace-local .
docker run -d --name veritrace --device=/dev/kfd --device=/dev/dri --group-add video --ipc=host veritrace-local
docker logs --tail 50 veritrace
docker exec veritrace python3 /app/selfcheck.py
```

Run the official CLI inside the container and inspect `/app/output/`. Confirm hardware permissions and the required runtime limits before evaluation. Do not provision paid GPU resources without checking cost and available credits.

### CI and publication

The manually triggered [GitHub Actions workflow](../.github/workflows/mc4-fast-build.yml) runs the tests, builds the lightweight container and publishes it using repository secrets. Docker Hub credentials must be configured as `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`. Never commit credentials or publish the competition-specific image reference in source documentation. Verify public pull access and submit the reference only in the prescribed competition field.

## 🗂️ Repository layout

```text
mc4-web/
├── app/                  # CLI, retrieval and model server
├── assets/               # Local README images
├── tests/                # Software and official contract tests
├── tools/selfcheck.py    # GPU diagnostic
├── Dockerfile            # Original 4B option
├── Dockerfile.fast       # Lightweight 0.6B candidate
├── requirements.txt
├── requirements-local.txt
└── TEST_RESULTS.txt
```

## ⚠️ Limitations and responsible operation

- Static web parsing cannot reliably handle JavaScript-only or bot-protected pages.
- Difficult semantic and multi-hop questions may fail or abstain; the small model trades capacity for deployment efficiency.
- The default cooperative request budget is 24 seconds; adverse network conditions can exceed it.
- Private network URLs are blocked by default outside the official CLI. In official grading mode, the explicitly supplied HTTP(S) origin can be an internal fixture server; other private origins and link-local addresses remain blocked. DNS rebinding is not comprehensively prevented. Use in an isolated evaluator, not as an unrestricted public browsing service.
- Source-page content is untrusted; no hidden benchmark results are claimed. The exact corrected container still needs runtime GPU validation.

## 🤝 Credits

Developed by Knight Eterniti (Elijah Adeniji) for the AMD AI League. ChatGPT was used as a planning, implementation and debugging tool. The human participant owns and controls the project, reviews the results, and performs commits and submission.

### V3 network compatibility

V3 tests the official CLI without the private-network override, restricts private navigation to the grader-supplied origin, and adds a CPU fixture smoke check at Docker build time. The cause of the earlier 0/10 has not been confirmed by grader logs.
