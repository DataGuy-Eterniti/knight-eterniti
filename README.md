<p align="center"><img src="mc4-web/assets/banner.svg" alt="Knight Eterniti — AMD AI League portfolio" width="100%"></p>

<p align="center">
  <img alt="AMD ROCm" src="https://img.shields.io/badge/AMD-ROCm-ED1C24?style=for-the-badge&logo=amd&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white">
</p>

<p align="center"><b>OCR • Retrieval-Augmented Generation • Intelligent Web Information Retrieval</b></p>

<p align="center"><a href="mc2-ocr/">Match 2</a> · <a href="mc3-rag/">Match 3</a> · <a href="mc4-web/">Match 4</a> · <a href="https://lablab.build/ai-hackathons/amd-lablab-ai-academy-challenge">AMD AI League</a></p>

## 🏁 Overview

Knight Eterniti is a solo AMD AI League 2026 engineering portfolio. The three modules combine efficient model inference, deterministic processing and evidence-aware output on AMD hardware. They use the prescribed ROCm PyTorch base image and package model weights in their containers. Match 4 requires web access for live retrieval; its inference weights do not require runtime downloads.

| Module | Task | Recorded validation |
|:--|:--|:--|
| [**02 · OCR**](mc2-ocr/) | Licence plates and road signs | 10/10 public samples (200/200) |
| [**03 · RAG**](mc3-rag/) | Mixed-document QA with exact file citations | 10/10 public samples (200/200) |
| [**04 · VeriTrace AI**](mc4-web/) | Exact web answers with source URLs | 23/23 local tests on corrected interface; prior GPU smoke test passed |

## 🔍 Match 4 — VeriTrace AI

<img src="mc4-web/assets/architecture.svg" alt="VeriTrace evidence-first retrieval architecture" width="100%">

VeriTrace navigates websites, ranks passages, extracts requested values and checks citations. It combines BM25, structured HTML extraction and a resident Qwen3-0.6B inference server with an abstention mechanism. The corrected evaluation interface emits `answer` and `source_urls`.

| Validation | Result |
|:--|:--|
| Original software tests | 22/22 on Windows and AMD Linux |
| Corrected contract regression suite | 23/23 locally |
| AMD GPU | Radeon PRO W7900D, 48 GB |
| Previous GPU smoke test | PASS (ROCm 7.2) |
| Resident model request | 2.60 s |
| Separate retrieval test | 0.41 s |
| Previous ROCm 10.0 container | Built and published |
| Corrected v2 container | Build and GPU execution not yet verified |

[**Explore Match 4 documentation →**](mc4-web/README.md)

## 👁️ Match 2 — Optical Character Recognition

Qwen3-VL-8B-Instruct reads US and Chinese plates and signs from PNG, JPEG and TIFF. Task-specific transcription and deterministic post-processing remove unrelated banners and normalize characters. ROCm dependencies are pinned to preserve GPU support.

| Recorded MI300X / ROCm 10.0 results | Value |
|:--|:--|
| Public samples | 10/10 |
| Per image | 0.26–0.46 s |
| Peak VRAM | 18.8 GB |
| Uncompressed image | 45.7 GiB |

## 📚 Match 3 — Retrieval-Augmented Generation

The RAG system handles PDF, DOCX, XLSX, CSV, logs, source code and images. Isolated parsing workers tolerate unreadable files; identifier-aware BM25 and bge-small embeddings support retrieval across documents. Citation pruning retains only the files necessary to substantiate an answer.

| Recorded MI300X / ROCm 10.0 results | Value |
|:--|:--|
| Public samples | 10/10, exact citation sets |
| Startup | ~12 s |
| Per question | 1.0–1.9 s |
| Peak VRAM | 20.0 GB |
| Uncompressed image | 45.8 GiB |

## 🧰 Shared engineering principles

- Resident model processes avoid reloading weights for every request where supported.
- Lightweight clients and deterministic fallbacks provide predictable outputs.
- Reproducible Docker packaging and independent tests support deployment.
- Secrets and competition-specific image references stay out of public source documentation.

## 📌 Reproducibility and disclosures

Match 2 and 3 measurements are the repository's recorded public-sample results, not hidden evaluation scores. Match 4 GPU timings were recorded on the previous revision in a ROCm 7.2 notebook; neither that run nor the local contract tests establish GPU compatibility of the corrected ROCm 10.0 container. See the module READMEs for build and execution instructions.

Maintained by Elijah Adeniji (Knight Eterniti). ChatGPT was used as a planning, implementation and debugging tool; the human participant controls commits, deployment and submission.
