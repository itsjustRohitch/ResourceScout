# ResourceScout 2.0 — Benchmark Evaluation Report

**Run Timestamp:** 2026-12-02 13:25:31  
**Cases Evaluated:** 10 (8 full scouts + 2 edge cases)

## 1. Aggregate Scorecard

| Metric | Score | Type |
| :--- | :--- | :--- |
| **Intent Routing Accuracy** | **100.0%** | Deterministic |
| **Smart GitHub Routing Accuracy** | **100.0%** | Deterministic |
| **Zero-Hallucination URL Grounding** | **100.0%** | Deterministic |
| **Live URL Liveness (HTTP < 400)** | **88.33%** | Deterministic |
| **Transcript Timestamp Grounding** | **0.0%** | Deterministic |
| **Critic Self-Correction Trigger Rate** | **62.5%** | Telemetry |
| **Avg End-to-End Latency** | **36.75s** | Telemetry |
| **Depth Alignment (1–5)** | **4.25 / 5** | LLM-as-a-Judge |
| **Practicality (1–5)** | **4.38 / 5** | LLM-as-a-Judge |
| **Roadmap Coherence (1–5)** | **4.75 / 5** | LLM-as-a-Judge |
| **Signal-to-Noise (1–5)** | **4.5 / 5** | LLM-as-a-Judge |

## 2. Per-Case Breakdown

| Case | Intent | GH Route | Grounded | Live URLs | Timestamps | Critic Retry | Counts (V/A/R/B) | Judge Avg | Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `explicit_no_search_trap` | ✅ | ✅ | 100.0% | 100.0% | N/A | — | chat | N/A | 7.34s |
| `github_keyword_non_tech` | ✅ | ✅ | 100.0% | 66.7% | 0.0% | 🔁 | 4V / 3A / 0R / 2B | 4.5/5 | 40.74s |
| `tech_without_repository_need` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 3V / 4A / 0R / 2B | 4.75/5 | 25.05s |
| `non_tech_github_disguise` | ✅ | ✅ | 100.0% | 85.7% | 0.0% | 🔁 | 3V / 3A / 0R / 1B | 4.25/5 | 52.16s |
| `chat_with_research_keywords` | ✅ | ✅ | 100.0% | 100.0% | N/A | — | chat | N/A | 5.36s |
| `advanced_implementation_depth` | ✅ | ✅ | 100.0% | 66.7% | 0.0% | 🔁 | 2V / 3A / 3R / 1B | 2.75/5 | 35.11s |
| `ambiguous_build_or_explanation` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | — | 3V / 4A / 3R / 1B | 5.0/5 | 28.55s |
| `mixed_domain_github_filter` | ✅ | ✅ | 100.0% | 87.5% | 0.0% | — | 2V / 3A / 2R / 1B | 4.5/5 | 36.31s |
| `simple_tech_overengineering` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | 🔁 | 3V / 3A / 3R / 1B | 5.0/5 | 29.62s |
| `multi_intent_message` | ✅ | ✅ | 100.0% | 100.0% | 0.0% | 🔁 | 2V / 1A / 2R / 1B | 5.0/5 | 46.49s |

## 3. Judge Verdicts

- **`github_keyword_non_tech`**: The dossier aligns well with the user's historical query, effectively excluding GitHub repos as requested and providing a coherent roadmap with high-signal books and relevant documentaries.
- **`tech_without_repository_need`**: The dossier provides an exceptionally well-targeted, practical, and logically structured path for SQL interview preparation matching the exact requested topics and overview depth.
- **`non_tech_github_disguise`**: The dossier provides an exceptionally coherent and practical roadmap for wildlife photography, leveraging solid long-form video resources and real-world field guides, though slightly weighed down by a generic Wikipedia article.
- **`advanced_implementation_depth`**: The roadmap misses key requirements like negative sampling, cold-start handling, and ranking metrics explicitly requested by the user, and includes a shallow 8-minute introductory video.
- **`ambiguous_build_or_explanation`**: The dossier perfectly matches the requested beginner overview depth, provides highly practical Python resources and canonical backtesting frameworks, and maintains immaculate roadmap coherence and signal quality.
- **`mixed_domain_github_filter`**: The dossier effectively targets the user's advanced requirements with high-quality academic papers, appropriate practical repositories like vidyut, and a well-structured roadmap, though video duration is brief.
- **`simple_tech_overengineering`**: The dossier perfectly matches the requested beginner scope, offering highly practical hands-on practice repositories, logical step-by-step progression, and zero irrelevant noise.
- **`multi_intent_message`**: The dossier perfectly matches the requested depth and multi-intent structure, offering a logical 3-step progression from fundamentals to a practical Python implementation backed by high-signal tutorials and repositories.
