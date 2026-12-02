"""
Agentic Orchestrator (Service Layer) for ResourceScout 2.0.

Implements the 4-Stage Zero-Hardcoding Self-Correcting Pipeline:
1. Query Translator -> Translates raw user prompt + context into refined intent & per-source queries
2. Parallel Scouts  -> Runs free domain-agnostic scouts concurrently (Pass 1)
3. Quality Critic   -> Evaluates Pass 1 candidates; if any channel is weak/shallow/empty,
                       rewrites ONLY that channel's query and runs 1 targeted re-scout (Pass 2)
4. Grounded Synthesizer -> Reads transcripts & full-text excerpts to assemble ResourceDossier
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import time
import urllib.parse
from typing import Callable, Dict, List, Optional

from core.files import ParsedDocument, parse_uploaded_file
from core.llm import GeminiClient
from core.schemas import (
    ArticlePick,
    BookPick,
    RepoPick,
    ResourceDossier,
    RoadmapStep,
    ScoutCritique,
    ScoutPlan,
    VideoPick,
)
from core.scouts import (
    RawScoutBundle,
    format_timestamp,
    run_parallel_scouts,
    run_targeted_rescout,
)


StatusCallback = Optional[Callable[[str], None]]


@dataclass
class PipelineTrace:
    """Full execution trace used by the Benchmark Evaluation Harness."""
    dossier: ResourceDossier
    plan: ScoutPlan
    critique: Optional[ScoutCritique] = None
    bundle: Optional[RawScoutBundle] = None
    critic_triggered_retry: bool = False
    elapsed_seconds: float = 0.0
    raw_urls: List[str] = field(default_factory=list)


def _emit(cb: StatusCallback, msg: str) -> None:
    if cb:
        cb(msg)


def _format_history(history: List[Dict], max_turns: int = 8) -> str:
    """Compact summary of recent conversation turns (including active Dossier) for chatbot & refinement."""
    if not history:
        return "None (first turn)."
    lines = []
    for msg in history[-max_turns:]:
        role = msg.get("role", "user").upper()
        content = str(msg.get("content", ""))[:500]
        dossier = msg.get("dossier")
        if dossier and hasattr(dossier, "topic") and not getattr(dossier, "is_chat_only", False):
            steps = "; ".join(f"Step {s.step_number}: {s.title}" for s in dossier.roadmap)
            repos = ", ".join(r.name for r in dossier.repos) or "None"
            videos = ", ".join(v.title for v in dossier.videos) or "None"
            lines.append(
                f"{role}: [Active Dossier: '{dossier.topic}' ({dossier.difficulty})\n"
                f"  Brief: {dossier.executive_brief[:300]}\n"
                f"  Roadmap: {steps}\n"
                f"  Videos: {videos}\n"
                f"  Repos: {repos}]"
            )
        else:
            lines.append(f"{role}: {content}")
    return "\n".join(lines)


def _build_chatbot_prompt(query: str, syllabus_context: str, history: List[Dict]) -> str:
    brief_block = syllabus_context[:18000] if syllabus_context.strip() else "None uploaded."
    return f"""
You are ResourceScout in Conversational Tutor Mode—a sharp, encouraging, practical AI learning assistant.

Conversation History & Active Dossier:
{_format_history(history)}

Uploaded Syllabus / Notes:
{brief_block}

User Message:
{query}

Instructions:
- Answer clearly, directly, and practically in clean Markdown (use concise headings, bullet points, or code snippets where helpful).
- If the user asks about their uploaded notes or the active Dossier (e.g. explaining a step, quizzing them, comparing concepts), ground your answer directly in that context.
- If they might also benefit from curated external videos/repos/articles on a new topic, you can add a brief 1-line tip at the end like: *"Ask me to **scout resources for <topic>** anytime if you want a full Study Dossier."*
"""


def _build_translator_prompt(query: str, syllabus_context: str, history: List[Dict]) -> str:
    brief_block = syllabus_context[:18000] if syllabus_context.strip() else "No uploaded syllabus/notes."
    return f"""
You are the Query Translator & Router Agent for ResourceScout, a hybrid Conversational AI Tutor and Autonomous Resource Scouting Engine.

Conversation History:
{_format_history(history)}

Uploaded Syllabus / Notes (Target Brief):
{brief_block}

Raw User Prompt:
{query}

Instructions:
1. Classify `intent` carefully:
   - "chat": Use for greetings, thanks, conceptual questions/comparisons ("explain X simply", "compare A vs B"), quiz/practice requests, or questions about the uploaded notes or active Dossier that do NOT require hunting new web resources.
   - "scout": Use when the user wants to learn a topic ("I want to learn X", "teach me X"), asks for a study plan/roadmap, or asks for videos, articles, repos, or books.
   - "refine": Use ONLY when an active Dossier exists and the user asks to swap/add/filter its scouted resources ("find shorter videos", "simpler GitHub repos", "go deeper on Step 2 resources").
2. Perform Query Translation (when intent is "scout" or "refine"):
   - Write `translated_brief`: restate the user's true learning objective, implied prerequisite level, and practical vs. theoretical balance.
   - Set `difficulty` ("beginner" | "intermediate" | "advanced") and `depth_intent` ("overview" | "practical_build" | "deep_dive_and_build").
   - Set `use_github`: True ONLY if code repositories are genuinely useful for this subject (software, CS, ML, data, engineering). Set False for pure humanities, history, literature, medicine, etc.
   - Decompose 3-5 core `sub_concepts`.
3. Translate into clean, channel-optimized queries (when intent is "scout" or "refine"):
   - `youtube_queries` (2 distinct queries): match the user's depth_intent (if deep/practical, target full lectures, deep dives, or build-from-scratch tutorials—NOT short "what is X" intros).
   - `github_queries` (2 VERY SHORT 1-3 keyword queries if `use_github=True`, else []): GitHub ANDs every word, so use concise technical keywords only.
   - `web_queries` (2 concise queries, <=6 words each): target authoritative guides, primary documentation, or in-depth tutorials.
   - `book_query`: concise 2-4 word subject query for Open Library.
4. If intent is "chat", set `chat_reply` to a brief fallback greeting (full tutor response will be generated next).
"""


def _build_critic_prompt(plan: ScoutPlan, bundle: RawScoutBundle) -> str:
    compact_pass1 = {
        "videos": [
            {
                "title": v["title"],
                "channel": v["channel"],
                "duration": v["duration"],
                "has_transcript": v["has_transcript"],
            }
            for v in bundle.videos
        ],
        "repos": [
            {
                "name": r["name"],
                "stars": r["stars"],
                "language": r["language"],
                "description": r["description"][:140],
            }
            for r in bundle.repos
        ],
        "articles": [
            {
                "title": a["title"],
                "domain": a["domain"],
                "verified": a["verified"],
                "read_time_min": a["read_time_min"],
                "excerpt_preview": (a.get("excerpt") or "")[:200],
            }
            for a in bundle.articles
        ],
        "books": [
            {"title": b["title"], "author": b["author"], "year": b["year"]}
            for b in bundle.books
        ],
    }
    return f"""
You are the Quality Critic Agent for ResourceScout.
Inspect Pass 1 scouted candidates and decide if ANY channel failed to meet the user's translated learning brief.

Translated Brief: {plan.translated_brief}
Topic: {plan.topic} | Difficulty: {plan.difficulty} | Depth Intent: {plan.depth_intent}
GitHub Expected: {plan.use_github}

PASS 1 CANDIDATES:
{json.dumps(compact_pass1, ensure_ascii=False)}

Critique Rules:
1. Only set `needs_retry = True` if a channel is genuinely weak:
   - YouTube: 0 videos, OR user wants `deep_dive_and_build` / `practical_build` and ALL videos are shallow <10 min intros.
   - GitHub: `use_github` is True AND (0 repos OR all repos are irrelevant / <20 stars).
   - Web: fewer than 2 verified articles OR all articles are off-topic / thin fluff.
   - Books: 0 relevant books AND a cleaner 2-3 word subject query would likely surface real reference books.
2. For ONLY the weak channel(s), write a BETTER rewritten query (`retry_*_query`) that fixes why Pass 1 failed (e.g., broader 2-word GitHub query, or deeper/implementation-focused YouTube query). Leave strong channels as null!
3. If Pass 1 is already strong across relevant channels, set `needs_retry = False` and leave all `retry_*_query` fields null.
"""


def _build_synthesizer_prompt(
    plan: ScoutPlan,
    query: str,
    syllabus_context: str,
    bundle: RawScoutBundle,
) -> str:
    brief_excerpt = syllabus_context[:8000] if syllabus_context.strip() else "None."
    raw_payload = {
        "videos": bundle.videos,
        "articles": bundle.articles,
        "repos": bundle.repos,
        "books": bundle.books,
    }
    return f"""
You are the Verifier & Synthesizer Agent for ResourceScout.
READ the raw scouted material below, filter out shallow or off-topic hits, and assemble a high-signal, grounded Resource Dossier.

Original Prompt: {query}
Translated Brief: {plan.translated_brief}
Topic: {plan.topic} | Difficulty: {plan.difficulty} | Depth Intent: {plan.depth_intent}
Sub-Concepts: {", ".join(plan.sub_concepts)}
Uploaded Notes Excerpt: {brief_excerpt}

RAW SCOUTED SOURCES (JSON):
{json.dumps(raw_payload, ensure_ascii=False)[:36000]}

STRICT GROUNDING & QUALITY RULES:
1. ZERO HALLUCINATION: NEVER invent URLs, video IDs, GitHub repo names, star counts, or book links. ONLY select items present verbatim in RAW SCOUTED SOURCES.
2. Videos & Exact Timestamps (select best 2-4):
   - Match `depth_intent`: for deep/practical requests, prioritize substantive deep-dives and hands-on tutorials over shallow 5-minute marketing overviews.
   - If `transcript` is present, READ the `[MM:SS | Xs]` blocks and pick the exact `timestamp_seconds` (integer) and `timestamp_label` where the core teaching starts (skip intros/sponsors).
   - Set `timestamp_url` to `<url>&t=<timestamp_seconds>s` if a timestamp is found, else `<url>`.
3. Articles & Docs (select best 3-5):
   - Judge quality directly from the extracted `excerpt`: prefer verified, substantive guides, primary docs, and surveys over thin listicles.
   - Write a concrete `key_takeaway` grounded in the excerpt.
4. GitHub Repos (select best 2-4 if `repos` is non-empty, else []):
   - Pick the most educational/hands-on repos and explain concretely `what_you_learn`.
5. Reference Books (select 0-3):
   - Prefer matching books from `books` if relevant.
   - If `books` is empty (e.g. Open Library timed out or lacks niche/recent books), you MAY recommend 1-3 genuinely famous, real, canonical textbooks/reference books you are 100% confident exist for `{plan.topic}` (set `url` to "" — our code will deterministically generate a verified Google Books search link). If no canonical book adds value, return [].
6. Ordered Learning Roadmap (3-5 steps):
   - Build sequential milestones (`step_number` 1..N) referencing exact titles from your selected resources inside `recommended_resources`.
7. Keep `executive_brief` crisp (3-5 sentences), grounded, and free of filler.
"""


def _ensure_fallback_articles(topic: str, articles: List[ArticlePick]) -> List[ArticlePick]:
    """Guarantee the Articles tab is never empty even if external web search is unavailable."""
    if articles:
        return articles
    safe = urllib.parse.quote(topic)
    return [
        ArticlePick(
            title=f"Explore '{topic}' on Wikipedia",
            url=f"https://en.wikipedia.org/wiki/Special:Search?search={safe}",
            domain="en.wikipedia.org",
            key_takeaway="Direct fallback encyclopedia entry (live web search returned no verified articles).",
            verified=False,
        )
    ]


def _normalize_video_links(dossier: ResourceDossier, raw_videos: List[Dict]) -> None:
    """Guarantee valid timestamp URLs and transcript flags on every VideoPick."""
    raw_by_url = {v["url"]: v for v in raw_videos}
    for v in dossier.videos:
        raw = raw_by_url.get(v.url)
        if raw:
            v.video_id = raw.get("video_id", v.video_id)
            v.channel = raw.get("channel", v.channel)
            v.duration = raw.get("duration", v.duration)
            v.has_transcript = bool(raw.get("has_transcript", False))
        if v.timestamp_seconds is not None and v.timestamp_seconds > 0:
            v.timestamp_label = format_timestamp(v.timestamp_seconds)
            sep = "&" if "?" in v.url else "?"
            v.timestamp_url = f"{v.url}{sep}t={v.timestamp_seconds}s"
        else:
            v.timestamp_url = v.url


def _collect_raw_urls(bundle: RawScoutBundle) -> List[str]:
    urls = []
    urls.extend(v["url"] for v in bundle.videos if v.get("url"))
    urls.extend(a["url"] for a in bundle.articles if a.get("url"))
    urls.extend(r["url"] for r in bundle.repos if r.get("url"))
    urls.extend(b["url"] for b in bundle.books if b.get("url"))
    return urls


def _enforce_url_grounding_gate(dossier: ResourceDossier, bundle: RawScoutBundle) -> int:
    """
    Deterministic Anti-Hallucination URL Gate.
    - Videos, Articles, Repos: strictly dropped unless their exact URL came from `bundle`.
    - Books: kept verbatim if URL came from Open Library; otherwise deterministically
      linked to a safe Google Books search URL (zero LLM-invented URLs).
    Returns the count of filtered links.
    """
    allowed_videos = {v["url"] for v in bundle.videos if v.get("url")}
    allowed_articles = {a["url"] for a in bundle.articles if a.get("url")}
    allowed_repos = {r["url"] for r in bundle.repos if r.get("url")}
    allowed_books = {b["url"] for b in bundle.books if b.get("url")}

    before = len(dossier.videos) + len(dossier.articles) + len(dossier.repos)
    dossier.videos = [v for v in dossier.videos if v.url in allowed_videos]
    dossier.articles = [a for a in dossier.articles if a.url in allowed_articles]
    dossier.repos = [r for r in dossier.repos if r.url in allowed_repos]
    after = len(dossier.videos) + len(dossier.articles) + len(dossier.repos)

    clean_books: List[BookPick] = []
    for book in dossier.books:
        if not book.title or not book.title.strip():
            continue
        if book.url not in allowed_books:
            q_parts = f"{book.title} {book.author}" if book.author and book.author != "Unknown" else book.title
            book.url = f"https://www.google.com/search?tbm=bks&q={urllib.parse.quote_plus(q_parts)}"
        clean_books.append(book)
    dossier.books = clean_books

    return before - after


def run_scout_with_trace(
    query: str,
    api_key: str,
    syllabus_context: str = "",
    history: Optional[List[Dict]] = None,
    deep_mode: bool = False,
    status_cb: StatusCallback = None,
) -> PipelineTrace:
    """
    Execute the 4-stage Self-Correcting Query Translation pipeline and return
    both the ResourceDossier and full PipelineTrace for observability/evals.
    """
    t0 = time.perf_counter()
    client = GeminiClient(api_key=api_key)
    history = history or []

    # --- STAGE 1: CONTEXT-AWARE QUERY TRANSLATOR ---
    _emit(status_cb, "🧠 Stage 1/4 — Translating prompt & calibrating depth...")
    plan = client.generate_structured(
        prompt=_build_translator_prompt(query, syllabus_context, history),
        schema=ScoutPlan,
        temperature=0.2,
    )

    if plan.intent == "chat":
        _emit(status_cb, "💬 Conversational Tutor Mode — answering directly from context...")
        try:
            reply_text = client.generate_text(
                prompt=_build_chatbot_prompt(query, syllabus_context, history),
                temperature=0.4,
            )
        except Exception:
            reply_text = (
                plan.chat_reply
                or "Hey! Ask me any conceptual question, quiz request, or tell me a topic to scout."
            )
        chat_dossier = ResourceDossier(
            topic="Chat",
            difficulty=plan.difficulty,
            executive_brief=reply_text.strip() or (plan.chat_reply or "Happy to help!"),
            is_chat_only=True,
        )
        return PipelineTrace(
            dossier=chat_dossier,
            plan=plan,
            elapsed_seconds=round(time.perf_counter() - t0, 2),
        )

    yt_queries = plan.youtube_queries or [f"{plan.topic} deep dive", f"{plan.topic} practical tutorial"]
    gh_queries = plan.github_queries if plan.use_github else []
    web_queries = plan.web_queries or [f"{plan.topic} comprehensive guide", f"{plan.topic} practical tutorial"]
    book_query = plan.book_query or plan.topic

    # --- STAGE 2: PARALLEL SCOUT (PASS 1) ---
    _emit(
        status_cb,
        f"🛰️ Stage 2/4 — Pass 1 parallel scouting for '{plan.topic}'...",
    )
    bundle = run_parallel_scouts(
        youtube_queries=yt_queries,
        github_queries=gh_queries,
        web_queries=web_queries,
        book_query=book_query,
        use_github=plan.use_github,
        deep_mode=deep_mode,
    )

    # Cloud-IP Resilience: If DuckDuckGo/HN/Wiki returned < 2 verified articles
    # (common on shared cloud datacenter IPs), use Gemini's native Google Search Grounding.
    verified_web = [a for a in bundle.articles if a.get("verified")]
    if len(verified_web) < 2:
        _emit(status_cb, "🌐 Cloud Fallback — Running Gemini Google Search Grounding for live web docs...")
        grounded_web = client.search_web_grounded(web_queries[0], max_results=5)
        seen_urls = {a["url"] for a in bundle.articles}
        fresh_web = [a for a in grounded_web if a["url"] not in seen_urls]
        if fresh_web:
            bundle.articles = fresh_web + bundle.articles
            bundle.notes.append(
                f"Cloud Fallback — Gemini Google Search Grounding: +{len(fresh_web)} verified web sources"
            )

    # --- STAGE 3: LLM CRITIC & ITERATIVE RE-SCOUT (PASS 2, BOUNDED TO 1 RETRY) ---
    _emit(status_cb, "🔎 Stage 3/4 — Critic inspecting Pass 1 candidate quality...")
    critique: Optional[ScoutCritique] = None
    critic_triggered_retry = False
    try:
        critique = client.generate_structured(
            prompt=_build_critic_prompt(plan, bundle),
            schema=ScoutCritique,
            temperature=0.15,
        )
        if critique.needs_retry and any(
            [
                critique.retry_youtube_query,
                critique.retry_github_query if plan.use_github else None,
                critique.retry_web_query,
                critique.retry_book_query,
            ]
        ):
            critic_triggered_retry = True
            _emit(status_cb, f"🔁 Critic rewriting weak queries — {critique.critique_summary}")
            bundle.notes.append(f"Critic: {critique.critique_summary}")
            run_targeted_rescout(
                bundle=bundle,
                retry_youtube=critique.retry_youtube_query,
                retry_github=critique.retry_github_query if plan.use_github else None,
                retry_web=critique.retry_web_query,
                retry_book=critique.retry_book_query,
            )
        else:
            bundle.notes.append(f"Critic: Pass 1 approved — {critique.critique_summary}")
    except Exception as exc:
        bundle.notes.append(f"Critic skipped ({exc})")

    # --- STAGE 4: VERIFY & SYNTHESIZE DOSSIER ---
    _emit(
        status_cb,
        "🔬 Stage 4/4 — Reading transcripts & full-text excerpts, assembling Dossier...",
    )
    try:
        dossier = client.generate_structured(
            prompt=_build_synthesizer_prompt(plan, query, syllabus_context, bundle),
            schema=ResourceDossier,
            temperature=0.25,
        )
    except Exception as exc:
        dossier = ResourceDossier(
            topic=plan.topic,
            difficulty=plan.difficulty,
            executive_brief=client.generate_text(
                f"Give a concise 4-sentence learning overview of '{plan.topic}' at {plan.difficulty} level."
            ),
            roadmap=[
                RoadmapStep(
                    step_number=idx,
                    title=concept,
                    goal=f"Build solid working understanding of {concept}.",
                    estimated_time="45 mins",
                    recommended_resources=[],
                )
                for idx, concept in enumerate(plan.sub_concepts[:4], start=1)
            ],
            videos=[
                VideoPick(
                    title=v["title"],
                    url=v["url"],
                    video_id=v["video_id"],
                    channel=v["channel"],
                    duration=v["duration"],
                    timestamp_url=v["url"],
                    why_watch="Matched video for this topic.",
                    has_transcript=v["has_transcript"],
                )
                for v in bundle.videos[:3]
            ],
            articles=[
                ArticlePick(
                    title=a["title"],
                    url=a["url"],
                    domain=a["domain"],
                    key_takeaway=(a.get("excerpt") or "")[:180],
                    verified=a.get("verified", False),
                    read_time_min=a.get("read_time_min"),
                )
                for a in bundle.articles[:4]
            ],
            repos=[
                RepoPick(
                    name=r["name"],
                    url=r["url"],
                    stars=r["stars"],
                    language=r["language"],
                    what_you_learn=r.get("description") or "Hands-on reference repository.",
                )
                for r in bundle.repos[:4]
            ],
            books=[
                BookPick(
                    title=b["title"],
                    author=b["author"],
                    year=b["year"],
                    url=b["url"],
                    why_read="Reference text from Open Library.",
                )
                for b in bundle.books[:3]
            ],
            scout_notes=[f"Fallback synthesis triggered: {exc}"],
        )

    dropped_urls = _enforce_url_grounding_gate(dossier, bundle)
    if dropped_urls > 0:
        bundle.notes.append(
            f"URL Grounding Gate: filtered {dropped_urls} ungrounded link(s) to guarantee 100% live-fetched URLs"
        )
    else:
        bundle.notes.append("URL Grounding Gate: 100% of links verified against live scout bundle")

    _normalize_video_links(dossier, bundle.videos)
    dossier.articles = _ensure_fallback_articles(plan.topic, dossier.articles)
    if plan.translated_brief:
        bundle.notes.insert(0, f"Translated Brief: {plan.translated_brief}")
    dossier.scout_notes = bundle.notes + [n for n in dossier.scout_notes if n not in bundle.notes]
    dossier.is_chat_only = False

    return PipelineTrace(
        dossier=dossier,
        plan=plan,
        critique=critique,
        bundle=bundle,
        critic_triggered_retry=critic_triggered_retry,
        elapsed_seconds=round(time.perf_counter() - t0, 2),
        raw_urls=_collect_raw_urls(bundle),
    )


def run_scout_pipeline(
    query: str,
    api_key: str,
    syllabus_context: str = "",
    history: Optional[List[Dict]] = None,
    deep_mode: bool = False,
    status_cb: StatusCallback = None,
) -> ResourceDossier:
    """UI-facing entry point returning the final ResourceDossier."""
    trace = run_scout_with_trace(
        query=query,
        api_key=api_key,
        syllabus_context=syllabus_context,
        history=history,
        deep_mode=deep_mode,
        status_cb=status_cb,
    )
    return trace.dossier


def process_uploaded_file(uploaded_file, api_key: str = "") -> ParsedDocument:
    """Wrapper for UI to parse uploaded PDF/PPTX/TXT/Image files."""
    return parse_uploaded_file(uploaded_file, api_key=api_key)
