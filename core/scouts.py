"""
Parallel Multi-Source Scouting Engine (100% Free, Zero API Keys, Zero Topic Hardcoding).

Domain-agnostic scouting across four free sources:
1. YouTube + Transcripts (youtube-search + youtube-transcript-api)
2. GitHub Hands-On Repositories (GitHub Public Search REST API — only when relevant)
3. Verified Web Articles & Docs (ddgs + HN Algolia + httpx + trafilatura)
4. Open Textbooks & References (Open Library Search API)

Supports both initial Pass 1 scouting and targeted Pass 2 re-scouting driven by
the LLM Critic Agent.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import re

import httpx
import trafilatura
from youtube_search import YoutubeSearch

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS  # type: ignore

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    YouTubeTranscriptApi = None  # type: ignore


USER_AGENT = "ResourceScout/2.0 (https://github.com/itsjustRohitch/ResourceScout)"

# Reject non-Latin scripts (CJK, Cyrillic, Arabic, Devanagari, etc.) while
# preserving valid English titles with Unicode punctuation, math, or accents.
_NON_LATIN_RE = re.compile(
    r"[\u0400-\u04FF\u0600-\u06FF\u0900-\u097F\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]"
)


def is_clean_english_title(text: str) -> bool:
    """Unicode-safe English title filter (allows em-dashes, smart quotes, math, accents)."""
    if not text or not text.strip():
        return False
    return _NON_LATIN_RE.search(text) is None


def format_timestamp(seconds: int) -> str:
    """Convert integer seconds to MM:SS or HH:MM:SS."""
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _structural_authority(domain: str) -> int:
    """
    Domain-agnostic structural signal (no hardcoded topic/brand lists).
    Slightly prioritizes universal reference structures (.edu, .gov, docs.*)
    before letting the LLM judge actual content quality.
    """
    d = domain.lower()
    if d.endswith(".edu") or d.endswith(".gov") or d.startswith("docs.") or d.startswith("developer."):
        return 2
    if d.endswith(".org"):
        return 1
    return 0


# In-memory transcript cache so repeated/refined queries never re-hit YouTube for the same video
_TRANSCRIPT_CACHE: Dict[str, Optional[str]] = {}


def _fetch_youtube_transcript(video_id: str, max_chars: int = 2400) -> Optional[str]:
    """
    Fetch and compress a YouTube video's English transcript into timestamped
    blocks like `[02:15 | 135s] ...` so Gemini can pinpoint the exact start moment.
    Compatible with both youtube-transcript-api v0.6.x and v1.x.
    """
    if not YouTubeTranscriptApi or not video_id:
        return None
    if video_id in _TRANSCRIPT_CACHE:
        return _TRANSCRIPT_CACHE[video_id]
    try:
        entries: List[Dict[str, Any]] = []
        if hasattr(YouTubeTranscriptApi, "get_transcript"):
            entries = YouTubeTranscriptApi.get_transcript(
                video_id, languages=["en", "en-US", "en-GB"]
            )
        else:
            api = YouTubeTranscriptApi()
            fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
            entries = [
                {"start": getattr(s, "start", 0), "text": getattr(s, "text", "")}
                for s in fetched
            ]

        if not entries:
            _TRANSCRIPT_CACHE[video_id] = None
            return None

        buckets: List[str] = []
        bucket_start = 0
        bucket_words: List[str] = []
        total_len = 0

        for item in entries:
            start = int(float(item.get("start", 0)))
            snippet = str(item.get("text", "")).replace("\n", " ").strip()
            if not snippet:
                continue

            if not bucket_words:
                bucket_start = start

            if start - bucket_start >= 45 and bucket_words:
                line = f"[{format_timestamp(bucket_start)} | {bucket_start}s] " + " ".join(bucket_words)
                if total_len + len(line) > max_chars:
                    break
                buckets.append(line)
                total_len += len(line) + 1
                bucket_start = start
                bucket_words = [snippet]
            else:
                bucket_words.append(snippet)

        if bucket_words and total_len < max_chars:
            line = f"[{format_timestamp(bucket_start)} | {bucket_start}s] " + " ".join(bucket_words)
            buckets.append(line[: max_chars - total_len])

        result = "\n".join(buckets) if buckets else None
        _TRANSCRIPT_CACHE[video_id] = result
        return result
    except Exception:
        return None


def scout_youtube_multi(queries: List[str], max_total: int = 6) -> List[Dict[str, Any]]:
    """Run multiple targeted YouTube queries, deduplicate, and fetch transcripts concurrently."""
    clean_queries = [q.strip() for q in queries if q and q.strip()][:2]
    if not clean_queries:
        return []

    seen_ids = set()
    candidates: List[Dict[str, Any]] = []
    per_query = max(3, (max_total // len(clean_queries)) + 1)

    for q in clean_queries:
        try:
            raw = YoutubeSearch(q, max_results=per_query).to_dict() or []
            for item in raw:
                vid_id = item.get("id", "")
                title = (item.get("title") or "").strip()
                if not vid_id or not title or vid_id in seen_ids:
                    continue
                if not is_clean_english_title(title):
                    continue
                seen_ids.add(vid_id)
                candidates.append(
                    {
                        "video_id": vid_id,
                        "title": title,
                        "url": f"https://www.youtube.com/watch?v={vid_id}",
                        "channel": item.get("channel", "YouTube"),
                        "duration": str(item.get("duration", "")),
                        "matched_query": q,
                        "transcript": None,
                        "has_transcript": False,
                    }
                )
                if len(candidates) >= max_total:
                    break
        except Exception:
            continue

    if candidates:
        # Cap concurrent transcript fetches to top 4 to avoid tripping YouTube IP rate limits
        to_fetch = candidates[:4]
        with ThreadPoolExecutor(max_workers=min(3, len(to_fetch))) as pool:
            future_map = {
                pool.submit(_fetch_youtube_transcript, c["video_id"]): c for c in to_fetch
            }
            for fut in as_completed(future_map):
                cand = future_map[fut]
                try:
                    transcript = fut.result()
                    if transcript:
                        cand["transcript"] = transcript
                        cand["has_transcript"] = True
                except Exception:
                    pass

    return candidates


def _query_github_once(client: httpx.Client, q: str, per_page: int) -> List[Dict[str, Any]]:
    url = "https://api.github.com/search/repositories"
    params = {"q": q, "sort": "stars", "order": "desc", "per_page": per_page}
    resp = client.get(url, params=params)
    if resp.status_code != 200:
        return []
    return resp.json().get("items", []) or []


def scout_github_multi(queries: List[str], max_total: int = 5) -> List[Dict[str, Any]]:
    """
    Scout high-signal repositories using GitHub's free public API with smart
    broadening fallback so over-specific queries don't return 0.
    """
    clean_queries = [q.strip() for q in queries if q and q.strip()][:2]
    if not clean_queries:
        return []

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    seen_names = set()
    repos: List[Dict[str, Any]] = []

    try:
        with httpx.Client(timeout=8.0, headers=headers) as client:
            for q in clean_queries:
                tokens = [
                    t for t in re.split(r"\s+", q)
                    if t.lower() not in ("tutorial", "guide", "course", "learn", "in", "depth", "practically", "for", "beginners")
                ]
                short_q = " ".join(tokens[:3]) if tokens else q

                items = _query_github_once(client, f"{short_q} stars:>50", per_page=max_total)
                if not items:
                    items = _query_github_once(client, short_q, per_page=max_total)
                if not items and len(tokens) >= 2:
                    items = _query_github_once(client, " ".join(tokens[:2]), per_page=max_total)

                for r in items:
                    full_name = r.get("full_name", "")
                    if not full_name or full_name in seen_names:
                        continue
                    seen_names.add(full_name)
                    repos.append(
                        {
                            "name": full_name,
                            "url": r.get("html_url", ""),
                            "stars": int(r.get("stargazers_count", 0)),
                            "language": r.get("language") or "Mixed",
                            "description": (r.get("description") or "").strip()[:320],
                            "topics": r.get("topics", [])[:6],
                        }
                    )
    except Exception:
        pass

    repos.sort(key=lambda r: r["stars"], reverse=True)
    return repos[:max_total]


def _fetch_and_extract_article(url: str) -> Optional[Dict[str, Any]]:
    """Verify HTTP 200 and extract clean readable text using trafilatura."""
    try:
        headers = {"User-Agent": USER_AGENT}
        with httpx.Client(timeout=6.0, follow_redirects=True, headers=headers) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return None
            content_type = resp.headers.get("content-type", "").lower()
            if "text/html" not in content_type and "text/plain" not in content_type:
                return None
            extracted = trafilatura.extract(
                resp.text,
                include_comments=False,
                include_tables=False,
                no_fallback=False,
            )
            if not extracted or len(extracted.strip()) < 220:
                return None
            words = len(extracted.split())
            read_time_min = max(1, round(words / 220))
            return {
                "excerpt": extracted.strip()[:1600],
                "read_time_min": read_time_min,
                "verified": True,
            }
    except Exception:
        return None


def _scout_hn_articles(query: str, max_hits: int = 4) -> List[Dict[str, Any]]:
    """Free, zero-key Hacker News Algolia Search API for community-vetted articles."""
    hits: List[Dict[str, Any]] = []
    try:
        tokens = [
            t for t in re.split(r"\s+", query)
            if t.lower() not in ("official", "docs", "guide", "tutorial", "build", "practical", "for", "beginners")
        ]
        short_q = " ".join(tokens[:4]) if tokens else query
        url = "https://hn.algolia.com/api/v1/search"
        params = {
            "query": short_q,
            "tags": "story",
            "numericFilters": "points>15",
            "hitsPerPage": max_hits + 4,
        }
        with httpx.Client(timeout=6.0, headers={"User-Agent": USER_AGENT}) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                return []
            for item in resp.json().get("hits", []):
                href = (item.get("url") or "").strip()
                title = (item.get("title") or "").strip()
                if not href or not title or not is_clean_english_title(title):
                    continue
                domain = urlparse(href).netloc.replace("www.", "")
                if any(skip in domain for skip in ("youtube.com", "youtu.be", "github.com", "news.ycombinator.com", "twitter.com", "x.com")):
                    continue
                hits.append(
                    {
                        "title": title,
                        "url": href,
                        "domain": domain,
                        "priority": _structural_authority(domain),
                        "snippet": f"Community-vetted article ({item.get('points', 0)} pts on HN).",
                    }
                )
                if len(hits) >= max_hits:
                    break
    except Exception:
        pass
    return hits


def _scout_wikipedia_articles(query: str, max_hits: int = 3) -> List[Dict[str, Any]]:
    """
    Domain-agnostic, zero-key Wikipedia Search API fallback.
    Covers non-tech domains (history, music, agriculture, physics) whenever
    DuckDuckGo rate-limits and HN Algolia has no tech stories.
    """
    hits: List[Dict[str, Any]] = []
    try:
        short_q = " ".join(query.split()[:5])
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": short_q,
            "srlimit": max_hits,
            "format": "json",
        }
        with httpx.Client(timeout=6.0, headers={"User-Agent": USER_AGENT}) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                return []
            for item in resp.json().get("query", {}).get("search", []):
                title = (item.get("title") or "").strip()
                if not title:
                    continue
                slug = title.replace(" ", "_")
                href = f"https://en.wikipedia.org/wiki/{slug}"
                snippet = re.sub(r"<[^>]+>", "", item.get("snippet") or "").strip()
                hits.append(
                    {
                        "title": f"{title} — Wikipedia",
                        "url": href,
                        "domain": "en.wikipedia.org",
                        "priority": 1,
                        "snippet": snippet[:400],
                    }
                )
    except Exception:
        pass
    return hits


def scout_web_multi(queries: List[str], max_total: int = 8) -> List[Dict[str, Any]]:
    """
    Domain-agnostic web search (DDGS + HN Algolia + Wikipedia fallback) with
    concurrent trafilatura full-text verification.
    """
    clean_queries = [q.strip() for q in queries if q and q.strip()][:2]
    if not clean_queries:
        return []

    seen_urls = set()
    raw_hits: List[Dict[str, Any]] = []
    per_query = max(5, (max_total // len(clean_queries)) + 2)

    try:
        with DDGS() as ddgs:
            for q in clean_queries:
                concise_q = " ".join(q.split()[:6])
                try:
                    results = list(ddgs.text(concise_q, region="us-en", max_results=per_query))
                except Exception:
                    results = []
                for r in results:
                    title = (r.get("title") or "").strip()
                    href = (r.get("href") or "").strip()
                    snippet = (r.get("body") or "").strip()
                    if not href or href in seen_urls or not is_clean_english_title(title):
                        continue
                    domain = urlparse(href).netloc.replace("www.", "")
                    if any(skip in domain for skip in ("youtube.com", "youtu.be", "github.com")):
                        continue
                    seen_urls.add(href)
                    raw_hits.append(
                        {
                            "title": title,
                            "url": href,
                            "domain": domain,
                            "priority": _structural_authority(domain),
                            "snippet": snippet[:400],
                        }
                    )
    except Exception:
        pass

    for hn_hit in _scout_hn_articles(clean_queries[0], max_hits=4):
        if hn_hit["url"] not in seen_urls:
            seen_urls.add(hn_hit["url"])
            raw_hits.append(hn_hit)

    # If DDGS + HN yielded sparse results (common on non-tech topics or rate limits),
    # enrich with domain-agnostic Wikipedia reference articles
    if len(raw_hits) < 4:
        for wiki_hit in _scout_wikipedia_articles(clean_queries[0], max_hits=3):
            if wiki_hit["url"] not in seen_urls:
                seen_urls.add(wiki_hit["url"])
                raw_hits.append(wiki_hit)

    if not raw_hits:
        return []

    raw_hits.sort(key=lambda h: h["priority"], reverse=True)
    candidates_to_verify = raw_hits[:max_total]

    verified_articles: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(8, len(candidates_to_verify))) as pool:
        future_map = {
            pool.submit(_fetch_and_extract_article, hit["url"]): hit
            for hit in candidates_to_verify
        }
        for fut in as_completed(future_map):
            hit = future_map[fut]
            try:
                content = fut.result()
                if content:
                    verified_articles.append(
                        {
                            "title": hit["title"],
                            "url": hit["url"],
                            "domain": hit["domain"],
                            "excerpt": content["excerpt"],
                            "read_time_min": content["read_time_min"],
                            "verified": True,
                        }
                    )
                else:
                    verified_articles.append(
                        {
                            "title": hit["title"],
                            "url": hit["url"],
                            "domain": hit["domain"],
                            "excerpt": hit["snippet"],
                            "read_time_min": None,
                            "verified": False,
                        }
                    )
            except Exception:
                pass

    verified_articles.sort(key=lambda a: not a["verified"])
    return verified_articles[:max_total]


def scout_books(query: str, max_results: int = 4) -> List[Dict[str, Any]]:
    """
    Fast best-effort Open Library lookup (4s timeout).
    If Open Library is slow/unreachable or lacks niche titles, the Synthesizer
    still recommends canonical books with deterministic Google Books search links.
    """
    if not query.strip():
        return []
    url = "https://openlibrary.org/search.json"
    short_q = " ".join(query.split()[:3])
    params = {
        "q": short_q,
        "limit": max_results + 2,
        "fields": "key,title,author_name,first_publish_year",
    }
    books: List[Dict[str, Any]] = []
    seen_titles = set()
    try:
        with httpx.Client(timeout=4.0, headers={"User-Agent": USER_AGENT}) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                return []
            docs = resp.json().get("docs", [])
            for d in docs:
                title = (d.get("title") or "").strip()
                key = d.get("key") or ""
                if not title or not key or title.lower() in seen_titles:
                    continue
                if not is_clean_english_title(title):
                    continue
                seen_titles.add(title.lower())
                authors = d.get("author_name") or ["Unknown"]
                year = d.get("first_publish_year")
                books.append(
                    {
                        "title": title,
                        "author": authors[0],
                        "year": int(year) if isinstance(year, int) else None,
                        "url": f"https://openlibrary.org{key}",
                    }
                )
                if len(books) >= max_results:
                    break
    except Exception:
        return []
    return books


@dataclass
class RawScoutBundle:
    videos: List[Dict[str, Any]] = field(default_factory=list)
    repos: List[Dict[str, Any]] = field(default_factory=list)
    articles: List[Dict[str, Any]] = field(default_factory=list)
    books: List[Dict[str, Any]] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


def run_parallel_scouts(
    youtube_queries: List[str],
    github_queries: List[str],
    web_queries: List[str],
    book_query: str,
    use_github: bool = True,
    deep_mode: bool = False,
) -> RawScoutBundle:
    """Execute selected free scouts concurrently (Pass 1)."""
    yt_limit = 7 if deep_mode else 5
    gh_limit = 6 if deep_mode else 4
    web_limit = 10 if deep_mode else 7
    book_limit = 4

    bundle = RawScoutBundle()
    tasks = {
        "videos": (scout_youtube_multi, youtube_queries, yt_limit),
        "articles": (scout_web_multi, web_queries, web_limit),
        "books": (scout_books, book_query, book_limit),
    }
    if use_github and github_queries:
        tasks["repos"] = (scout_github_multi, github_queries, gh_limit)

    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        future_map = {
            pool.submit(fn, q, lim): name for name, (fn, q, lim) in tasks.items()
        }
        for fut in as_completed(future_map):
            name = future_map[fut]
            try:
                setattr(bundle, name, fut.result() or [])
            except Exception:
                setattr(bundle, name, [])

    transcript_count = sum(1 for v in bundle.videos if v.get("has_transcript"))
    verified_web_count = sum(1 for a in bundle.articles if a.get("verified"))
    gh_note = (
        f"GitHub: {len(bundle.repos)} repositories matched"
        if use_github
        else "GitHub: skipped (non-coding topic)"
    )

    bundle.notes = [
        f"Pass 1 — YouTube: {len(bundle.videos)} videos ({transcript_count} transcripts read)",
        f"Pass 1 — Web/Docs: {len(bundle.articles)} articles ({verified_web_count} full-text verified)",
        f"Pass 1 — {gh_note}",
        f"Pass 1 — Open Library: {len(bundle.books)} reference books matched",
    ]
    return bundle


def run_targeted_rescout(
    bundle: RawScoutBundle,
    retry_youtube: Optional[str] = None,
    retry_github: Optional[str] = None,
    retry_web: Optional[str] = None,
    retry_book: Optional[str] = None,
) -> List[str]:
    """
    Pass 2 (Critic-Driven Reiteration): Re-scout ONLY the channels flagged by the
    LLM Critic, deduplicate, and merge new candidates into `bundle`.
    """
    tasks = {}
    if retry_youtube and retry_youtube.strip():
        tasks["videos"] = (scout_youtube_multi, [retry_youtube.strip()], 4)
    if retry_github and retry_github.strip():
        tasks["repos"] = (scout_github_multi, [retry_github.strip()], 4)
    if retry_web and retry_web.strip():
        tasks["articles"] = (scout_web_multi, [retry_web.strip()], 5)
    if retry_book and retry_book.strip():
        tasks["books"] = (scout_books, retry_book.strip(), 3)

    if not tasks:
        return []

    added_notes: List[str] = []
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        future_map = {
            pool.submit(fn, q, lim): name for name, (fn, q, lim) in tasks.items()
        }
        for fut in as_completed(future_map):
            name = future_map[fut]
            try:
                new_items = fut.result() or []
            except Exception:
                new_items = []

            if name == "videos":
                seen = {v["video_id"] for v in bundle.videos}
                fresh = [v for v in new_items if v["video_id"] not in seen]
                bundle.videos.extend(fresh)
                added_notes.append(f"Pass 2 — Re-scouted YouTube ('{retry_youtube}'): +{len(fresh)} new videos")
            elif name == "repos":
                seen = {r["name"] for r in bundle.repos}
                fresh = [r for r in new_items if r["name"] not in seen]
                bundle.repos.extend(fresh)
                bundle.repos.sort(key=lambda r: r["stars"], reverse=True)
                added_notes.append(f"Pass 2 — Re-scouted GitHub ('{retry_github}'): +{len(fresh)} new repos")
            elif name == "articles":
                seen = {a["url"] for a in bundle.articles}
                fresh = [a for a in new_items if a["url"] not in seen]
                bundle.articles.extend(fresh)
                bundle.articles.sort(key=lambda a: not a["verified"])
                added_notes.append(f"Pass 2 — Re-scouted Web ('{retry_web}'): +{len(fresh)} new articles")
            elif name == "books":
                seen = {b["title"].lower() for b in bundle.books}
                fresh = [b for b in new_items if b["title"].lower() not in seen]
                bundle.books.extend(fresh)
                added_notes.append(f"Pass 2 — Re-scouted Open Library ('{retry_book}'): +{len(fresh)} new books")

    bundle.notes.extend(added_notes)
    return added_notes
