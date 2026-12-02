"""
ResourceScout 2.0 — Benchmark Evaluation Harness.

Evaluates the 4-stage Self-Correcting Query Translation pipeline across a
multi-domain golden dataset using:
1. Deterministic / Objective Metrics (Zero LLM Bias):
   - Intent Routing Accuracy
   - Smart GitHub Routing Accuracy (skipping GitHub on non-coding topics)
   - Zero-Hallucination Grounding Rate (% of Dossier URLs verbatim in raw scout bundle)
   - Live URL Liveness Rate (% HTTP < 400)
   - Transcript Timestamp Grounding Rate (% videos with transcript-derived jump)
   - Critic Reiteration Rate & Wall-Clock Latency
2. LLM-as-a-Judge Rubric (Pydantic structured 1-5 scores):
   - Depth Alignment, Practicality, Roadmap Coherence, Signal-to-Noise

Usage:
    python evals/run_benchmark.py --api-key YOUR_GEMINI_KEY
    # or set GEMINI_API_KEY in environment:
    python evals/run_benchmark.py
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from core.llm import GeminiClient
from core.schemas import ResourceDossier
from service import PipelineTrace, run_scout_with_trace


class JudgeScorecard(BaseModel):
    depth_alignment: int = Field(ge=1, le=5, description="1-5: How well resources match the user's requested depth (penalize shallow 5-min intros on deep requests).")
    practicality: int = Field(ge=1, le=5, description="1-5: How actionable and practical the selected resources + roadmap are.")
    roadmap_coherence: int = Field(ge=1, le=5, description="1-5: Logical prerequisite progression and concrete references to scouted resources.")
    signal_to_noise: int = Field(ge=1, le=5, description="1-5: Absence of fluff, dead/unrelated books, or off-topic hits.")
    verdict: str = Field(description="Concise 1-sentence justification of the scores.")


def _check_url_live(url: str) -> bool:
    headers = {"User-Agent": "ResourceScout-Eval/2.0"}
    try:
        with httpx.Client(timeout=6.0, follow_redirects=True, headers=headers) as client:
            resp = client.head(url)
            if resp.status_code < 400 or resp.status_code == 405:
                return True
            resp = client.get(url)
            return resp.status_code < 400
    except Exception:
        return False


def _collect_dossier_urls(dossier: ResourceDossier) -> List[str]:
    urls: List[str] = []
    urls.extend(v.url for v in dossier.videos if v.url)
    urls.extend(a.url for a in dossier.articles if a.url)
    urls.extend(r.url for r in dossier.repos if r.url)
    urls.extend(b.url for b in dossier.books if b.url)
    return list(dict.fromkeys(urls))


def compute_objective_metrics(
    case: Dict[str, Any],
    trace: PipelineTrace,
    check_http: bool = True,
) -> Dict[str, Any]:
    dossier = trace.dossier
    plan = trace.plan

    intent_ok = (plan.intent == case["expected_intent"])
    gh_expected = case.get("expected_use_github")
    gh_ok = True if gh_expected is None else (plan.use_github == gh_expected)

    if case["expected_intent"] == "chat":
        return {
            "intent_ok": intent_ok,
            "gh_ok": True,
            "grounding_pct": 100.0 if dossier.is_chat_only else 0.0,
            "liveness_pct": 100.0,
            "timestamp_pct": None,
            "critic_retried": False,
            "elapsed_s": trace.elapsed_seconds,
            "counts": "chat",
        }

    dossier_urls = _collect_dossier_urls(dossier)
    raw_url_set = set(trace.raw_urls)

    # Zero-hallucination check: every non-deterministic URL must come verbatim from raw scouts
    non_fallback_urls = [
        u
        for u in dossier_urls
        if "wikipedia.org/wiki/Special:Search" not in u
        and "google.com/search?tbm=bks" not in u
    ]
    grounded_count = sum(1 for u in non_fallback_urls if u in raw_url_set)
    grounding_pct = (
        round(100.0 * grounded_count / len(non_fallback_urls), 1)
        if non_fallback_urls
        else 100.0
    )

    # Live HTTP verification
    if check_http and dossier_urls:
        live_hits = 0
        with ThreadPoolExecutor(max_workers=min(8, len(dossier_urls))) as pool:
            futs = [pool.submit(_check_url_live, u) for u in dossier_urls]
            for fut in as_completed(futs):
                if fut.result():
                    live_hits += 1
        liveness_pct = round(100.0 * live_hits / len(dossier_urls), 1)
    else:
        liveness_pct = None

    # Transcript timestamp grounding rate
    if dossier.videos:
        ts_hits = sum(
            1 for v in dossier.videos if v.has_transcript and (v.timestamp_seconds or 0) > 0
        )
        timestamp_pct = round(100.0 * ts_hits / len(dossier.videos), 1)
    else:
        timestamp_pct = 0.0

    counts = f"{len(dossier.videos)}V / {len(dossier.articles)}A / {len(dossier.repos)}R / {len(dossier.books)}B"
    return {
        "intent_ok": intent_ok,
        "gh_ok": gh_ok,
        "grounding_pct": grounding_pct,
        "liveness_pct": liveness_pct,
        "timestamp_pct": timestamp_pct,
        "critic_retried": trace.critic_triggered_retry,
        "elapsed_s": trace.elapsed_seconds,
        "counts": counts,
    }


def run_llm_judge(
    client: GeminiClient,
    case: Dict[str, Any],
    dossier: ResourceDossier,
) -> Optional[JudgeScorecard]:
    if case["expected_intent"] == "chat":
        return None
    prompt = f"""
You are a strict, impartial AI Engineering Evaluator grading a learning resource dossier.

User Query: {case['query']}
Category: {case['category']}
Expected Depth: {case.get('expected_depth')}

GENERATED DOSSIER (JSON):
{dossier.model_dump_json(indent=2)[:18000]}

Grading Rubric (be honest and strict—do not inflate scores):
- depth_alignment (1-5): If the user asked for depth/practicality, penalize shallow <10 min "What is X?" intro videos.
- practicality (1-5): Can the learner actually follow this kit and apply the skill?
- roadmap_coherence (1-5): Are steps logically ordered and tied to the selected resources?
- signal_to_noise (1-5): Are all selected articles, repos, and books genuinely relevant and high-signal?
"""
    try:
        return client.generate_structured(prompt=prompt, schema=JudgeScorecard, temperature=0.1)
    except Exception:
        return None


def write_markdown_report(results: List[Dict[str, Any]], out_path: Path) -> None:
    scout_rows = [r for r in results if r["case"]["expected_intent"] == "scout"]

    def _avg(vals):
        clean = [v for v in vals if v is not None]
        return round(sum(clean) / len(clean), 2) if clean else None

    intent_acc = round(100.0 * sum(1 for r in results if r["obj"]["intent_ok"]) / len(results), 1)
    gh_acc = round(100.0 * sum(1 for r in results if r["obj"]["gh_ok"]) / len(results), 1)
    avg_grounding = _avg([r["obj"]["grounding_pct"] for r in scout_rows])
    avg_liveness = _avg([r["obj"]["liveness_pct"] for r in scout_rows])
    avg_ts = _avg([r["obj"]["timestamp_pct"] for r in scout_rows])
    avg_latency = _avg([r["obj"]["elapsed_s"] for r in scout_rows])
    critic_rate = round(
        100.0 * sum(1 for r in scout_rows if r["obj"]["critic_retried"]) / max(1, len(scout_rows)),
        1,
    )

    judge_scores = [r["judge"] for r in scout_rows if r["judge"] is not None]
    avg_depth = _avg([j.depth_alignment for j in judge_scores])
    avg_prac = _avg([j.practicality for j in judge_scores])
    avg_road = _avg([j.roadmap_coherence for j in judge_scores])
    avg_snr = _avg([j.signal_to_noise for j in judge_scores])

    lines = [
        "# ResourceScout 2.0 — Benchmark Evaluation Report",
        "",
        f"**Run Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"**Cases Evaluated:** {len(results)} ({len(scout_rows)} full scouts + {len(results) - len(scout_rows)} edge cases)",
        "",
        "## 1. Aggregate Scorecard",
        "",
        "| Metric | Score | Type |",
        "| :--- | :--- | :--- |",
        f"| **Intent Routing Accuracy** | **{intent_acc}%** | Deterministic |",
        f"| **Smart GitHub Routing Accuracy** | **{gh_acc}%** | Deterministic |",
        f"| **Zero-Hallucination URL Grounding** | **{avg_grounding}%** | Deterministic |",
        f"| **Live URL Liveness (HTTP < 400)** | **{avg_liveness}%** | Deterministic |",
        f"| **Transcript Timestamp Grounding** | **{avg_ts}%** | Deterministic |",
        f"| **Critic Self-Correction Trigger Rate** | **{critic_rate}%** | Telemetry |",
        f"| **Avg End-to-End Latency** | **{avg_latency}s** | Telemetry |",
        f"| **Depth Alignment (1–5)** | **{avg_depth} / 5** | LLM-as-a-Judge |",
        f"| **Practicality (1–5)** | **{avg_prac} / 5** | LLM-as-a-Judge |",
        f"| **Roadmap Coherence (1–5)** | **{avg_road} / 5** | LLM-as-a-Judge |",
        f"| **Signal-to-Noise (1–5)** | **{avg_snr} / 5** | LLM-as-a-Judge |",
        "",
        "## 2. Per-Case Breakdown",
        "",
        "| Case | Intent | GH Route | Grounded | Live URLs | Timestamps | Critic Retry | Counts (V/A/R/B) | Judge Avg | Latency |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for r in results:
        c = r["case"]
        o = r["obj"]
        j: Optional[JudgeScorecard] = r["judge"]
        j_avg = (
            f"{round((j.depth_alignment + j.practicality + j.roadmap_coherence + j.signal_to_noise) / 4, 2)}/5"
            if j
            else "N/A"
        )
        ts_str = f"{o['timestamp_pct']}%" if o["timestamp_pct"] is not None else "N/A"
        live_str = f"{o['liveness_pct']}%" if o["liveness_pct"] is not None else "N/A"
        lines.append(
            f"| `{c['id']}` | {'✅' if o['intent_ok'] else '❌'} | {'✅' if o['gh_ok'] else '❌'} "
            f"| {o['grounding_pct']}% | {live_str} | {ts_str} | {'🔁' if o['critic_retried'] else '—'} "
            f"| {o['counts']} | {j_avg} | {o['elapsed_s']}s |"
        )

    lines.extend(["", "## 3. Judge Verdicts", ""])
    for r in results:
        if r["judge"]:
            lines.append(f"- **`{r['case']['id']}`**: {r['judge'].verdict}")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Run ResourceScout 2.0 Benchmark Evaluation")
    parser.add_argument("--api-key", default=os.environ.get("GEMINI_API_KEY", ""), help="Google Gemini API key")
    parser.add_argument("--dataset", default=str(ROOT_DIR / "evals" / "benchmark_queries.json"), help="Path to JSON benchmark dataset")
    parser.add_argument("--out", default=str(ROOT_DIR / "evals" / "benchmark_report.md"), help="Output Markdown report path")
    parser.add_argument("--cases", type=int, default=0, help="Limit number of benchmark cases (0 = all)")
    parser.add_argument("--skip-http", action="store_true", help="Skip live HTTP liveness checks")
    parser.add_argument("--deep", action="store_true", help="Run scouts in Deep Mode")
    args = parser.parse_args()

    if not args.api_key.strip():
        print("❌ Missing Gemini API key. Pass --api-key YOUR_KEY or set GEMINI_API_KEY.")
        sys.exit(1)

    dataset_path = Path(args.dataset)
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    if args.cases > 0:
        cases = cases[: args.cases]

    judge_client = GeminiClient(api_key=args.api_key)
    results = []

    print(f"🚀 Running ResourceScout Benchmark ({len(cases)} cases from {dataset_path.name})...\n")
    for idx, case in enumerate(cases, start=1):
        print(f"[{idx}/{len(cases)}] {case['id']} — {case['query'][:90]}")
        trace = run_scout_with_trace(
            query=case["query"],
            api_key=args.api_key,
            deep_mode=args.deep,
        )
        obj = compute_objective_metrics(case, trace, check_http=not args.skip_http)
        judge = run_llm_judge(judge_client, case, trace.dossier)
        results.append({"case": case, "trace": trace, "obj": obj, "judge": judge})

        j_summary = (
            f"Judge={round((judge.depth_alignment + judge.practicality + judge.roadmap_coherence + judge.signal_to_noise)/4, 2)}/5"
            if judge
            else "Chat Guard"
        )
        print(
            f"   -> {obj['counts']} | Grounded={obj['grounding_pct']}% | "
            f"Live={obj['liveness_pct']}% | CriticRetry={obj['critic_retried']} | "
            f"{j_summary} | {obj['elapsed_s']}s\n"
        )

    out_path = Path(args.out)
    write_markdown_report(results, out_path)
    print(f"✅ Benchmark report written to: {out_path}")


if __name__ == "__main__":
    main()
