# ResourceScout 2.0 — Benchmark Evaluation Report

**Run Timestamp:** 2026-12-02 11:06:13  
**Cases Evaluated:** 6 (5 full scouts + 1 edge cases)

## 1. Aggregate Scorecard

| Metric | Score | Type |
| :--- | :--- | :--- |
| **Intent Routing Accuracy** | **100.0%** | Deterministic |
| **Smart GitHub Routing Accuracy** | **100.0%** | Deterministic |
| **Zero-Hallucination URL Grounding** | **98.76%** | Deterministic |
| **Live URL Liveness (HTTP < 400)** | **98.76%** | Deterministic |
| **Transcript Timestamp Grounding** | **100.0%** | Deterministic |
| **Critic Self-Correction Trigger Rate** | **40.0%** | Telemetry |
| **Avg End-to-End Latency** | **35.56s** | Telemetry |
| **Depth Alignment (1–5)** | **4.8 / 5** | LLM-as-a-Judge |
| **Practicality (1–5)** | **4.8 / 5** | LLM-as-a-Judge |
| **Roadmap Coherence (1–5)** | **5.0 / 5** | LLM-as-a-Judge |
| **Signal-to-Noise (1–5)** | **4.6 / 5** | LLM-as-a-Judge |

## 2. Per-Case Breakdown

| Case | Intent | GH Route | Grounded | Live URLs | Timestamps | Critic Retry | Counts (V/A/R/B) | Judge Avg | Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `rag_deep_practical` | ✅ | ✅ | 93.8% | 93.8% | 100.0% | — | 4V / 5A / 4R / 3B | 5.0/5 | 44.28s |
| `docker_beginner_hands_on` | ✅ | ✅ | 100.0% | 100.0% | 100.0% | 🔁 | 3V / 4A / 2R / 0B | 4.75/5 | 28.41s |
| `fourier_stem` | ✅ | ✅ | 100.0% | 100.0% | 100.0% | — | 4V / 5A / 3R / 0B | 5.0/5 | 23.67s |
| `roman_republic_humanities` | ✅ | ✅ | 100.0% | 100.0% | 100.0% | — | 4V / 5A / 0R / 0B | 4.5/5 | 36.23s |
| `vague_caching` | ✅ | ✅ | 100.0% | 100.0% | 100.0% | 🔁 | 2V / 4A / 3R / 0B | 4.75/5 | 45.2s |
| `casual_chat_guard` | ✅ | ✅ | 100.0% | 100.0% | N/A | — | chat | N/A | 1.88s |

## 3. Judge Verdicts

- **`rag_deep_practical`**: The dossier exceptionally matches the user's deep and practical RAG learning goals, providing robust architectural theory, hands-on Python guides, and industry-standard repositories without unnecessary fluff.
- **`docker_beginner_hands_on`**: The dossier provides an exceptionally well-aligned, practical, and coherent learning path for Docker networking, backed by authoritative documentation and hands-on video tutorials, with only a minor deduction for slightly generalized GitHub repositories.
- **`fourier_stem`**: The dossier expertly bridges deep mathematical intuition with practical Python implementation through world-class resources, well-sequenced steps, and highly actionable repositories.
- **`roman_republic_humanities`**: The dossier provides an exceptionally well-curated selection of deep-dive documentaries and reputable historical sources that perfectly match the user's requested overview of the Roman Republic's fall, though a minor formatting glitch in one article title slightly impacts the signal-to-noise ratio.
- **`vague_caching`**: The dossier provides an excellent balance of architectural concepts, system design principles, and practical hands-on repositories like GeeCache and Valkey that perfectly match a practical build expectation.
