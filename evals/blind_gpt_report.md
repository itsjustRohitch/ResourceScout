# ResourceScout 2.0 — Benchmark Evaluation Report

**Run Timestamp:** 2026-12-02 11:36:54  
**Cases Evaluated:** 10 (8 full scouts + 2 edge cases)

## 1. Aggregate Scorecard

| Metric | Score | Type |
| :--- | :--- | :--- |
| **Intent Routing Accuracy** | **90.0%** | Deterministic |
| **Smart GitHub Routing Accuracy** | **100.0%** | Deterministic |
| **Zero-Hallucination URL Grounding** | **100.0%** | Deterministic |
| **Live URL Liveness (HTTP < 400)** | **97.14%** | Deterministic |
| **Transcript Timestamp Grounding** | **0.0%** | Deterministic |
| **Critic Self-Correction Trigger Rate** | **12.5%** | Telemetry |
| **Avg End-to-End Latency** | **34.43s** | Telemetry |
| **Depth Alignment (1–5)** | **4.25 / 5** | LLM-as-a-Judge |
| **Practicality (1–5)** | **4.25 / 5** | LLM-as-a-Judge |
| **Roadmap Coherence (1–5)** | **4.5 / 5** | LLM-as-a-Judge |
| **Signal-to-Noise (1–5)** | **4.38 / 5** | LLM-as-a-Judge |

## 2. Per-Case Breakdown

| Case | Intent | GH Route | Grounded | Live URLs | Timestamps | Critic Retry | Counts (V/A/R/B) | Judge Avg | Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `vague_learning_goal` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 3V / 4A / 2R / 0B | 5.0/5 | 34.95s |
| `niche_historical_research` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 2V / 4A / 0R / 0B | 3.75/5 | 30.99s |
| `advanced_rag_system` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 3V / 4A / 3R / 0B | 5.0/5 | 47.16s |
| `learning_resource_comparison` | ❌ | ✅ | 100.0% | N/A | 0.0% | — | 0V / 0A / 0R / 0B | 5.0/5 | 5.2s |
| `misleading_github_request` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | 🔁 | 3V / 4A / 0R / 0B | 4.75/5 | 50.66s |
| `ambiguous_quick_question` | ✅ | ✅ | 100.0% | 100.0% | N/A | — | chat | N/A | 4.29s |
| `practical_electronics_build` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 3V / 4A / 4R / 0B | 5.0/5 | 40.47s |
| `book_discovery_niche` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 3V / 1A / 0R / 0B | 3.75/5 | 35.97s |
| `chat_comparison_request` | ✅ | ✅ | 100.0% | 100.0% | N/A | — | chat | N/A | 6.97s |
| `practical_urban_farming` | ✅ | ✅ | 100.0% | 80.0% | 0.0% | — | 4V / 1A / 0R / 0B | 2.5/5 | 30.07s |

## 3. Judge Verdicts

- **`vague_learning_goal`**: The dossier provides an exceptionally coherent, highly practical, and well-sequenced beginner roadmap backed by top-tier resources like freeCodeCamp and TryHackMe.
- **`niche_historical_research`**: The dossier provides solid historical and architectural sources, including an hour-long deep-dive video and well-filtered articles, but lacks foundational books or blueprints for true engineering reconstruction.
- **`advanced_rag_system`**: The dossier precisely matches the user's constraints, offering a staged, CPU-friendly roadmap for local RAG with OCR, hybrid retrieval, and UI development using highly relevant open-source repositories and guides.
- **`learning_resource_comparison`**: The generated dossier directly addresses the user's comparison request with high fidelity, offering a practical hybrid study sequence that leverages the distinct strengths of Coursera, NPTEL, and MIT OCW.
- **`misleading_github_request`**: The dossier correctly pivots away from useless GitHub results to provide high-quality, practical resources for Renaissance painting and art analysis that match the requested overview depth.
- **`practical_electronics_build`**: The dossier provides an exceptional, highly actionable blueprint featuring exact wiring guides, realistic build steps, and robust open-source repositories perfectly tailored to a beginner looking to build an ESP32 air quality monitor.
- **`book_discovery_niche`**: The dossier provides an accessible and well-structured overview tailored to a non-performer, though some selected videos lean a bit short on depth for a comprehensive foundational study.
- **`practical_urban_farming`**: The dossier lacks deep technical coverage on crucial elements like nutrient solutions, pH/EC calibration, and specific crop selection for Jaipur's extreme climate, relying instead on superficial YouTube videos and missing books/articles entirely.
