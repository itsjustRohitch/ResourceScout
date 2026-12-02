"""
Pydantic v2 Schemas for ResourceScout 2.0.

Enforces strict structured outputs from Gemini (via response_schema) across all
4 stages of the Self-Correcting Query Translation Pipeline:
1. ScoutPlan      (Query Translator)
2. ScoutCritique  (Quality Critic & Query Rewriter)
3. ResourceDossier (Grounded Synthesizer)
"""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ScoutPlan(BaseModel):
    """Output of Stage 1 (Context-Aware Query Translator & Router)."""
    intent: Literal["scout", "chat", "refine"] = Field(
        description=(
            "'chat' for greetings, conceptual explanations, comparisons, quizzes, or questions about uploaded notes/active dossier (fast conversational reply, no web scouting). "
            "'scout' when the user wants to learn a new topic or asks for resources, roadmaps, videos, repos, or books. "
            "'refine' when the user asks to swap, filter, or expand the scouted resources in an existing dossier."
        )
    )
    topic: str = Field(description="Clean, canonical topic title.")
    translated_brief: str = Field(
        default="",
        description="1-2 sentence refined translation of what the user actually wants to achieve, incorporating context and implied depth."
    )
    difficulty: Literal["beginner", "intermediate", "advanced"] = Field(
        default="intermediate",
        description="Target learner depth inferred from the query and any uploaded notes."
    )
    depth_intent: Literal["overview", "practical_build", "deep_dive_and_build"] = Field(
        default="practical_build",
        description="Whether the user wants a high-level overview, hands-on practice, or deep theory + practical application."
    )
    use_github: bool = Field(
        default=True,
        description="True ONLY for coding, engineering, data, or software topics where GitHub repos add value. False for pure humanities, history, literature, etc."
    )
    sub_concepts: List[str] = Field(
        default_factory=list,
        description="3-5 core sub-concepts the learner needs to master."
    )
    youtube_queries: List[str] = Field(
        default_factory=list,
        description="2 distinct YouTube queries tailored to the translated brief and depth_intent."
    )
    github_queries: List[str] = Field(
        default_factory=list,
        description="2 SHORT GitHub search queries (1-3 keywords ONLY) when use_github is True; empty list when False."
    )
    web_queries: List[str] = Field(
        default_factory=list,
        description="2 distinct, concise web queries (<=6 words each) for authoritative guides, primary docs, or in-depth references."
    )
    book_query: str = Field(
        default="",
        description="Short 2-4 word subject query for Open Library textbooks or canonical references."
    )
    chat_reply: Optional[str] = Field(
        default=None,
        description="Friendly direct reply ONLY when intent == 'chat'."
    )


class ScoutCritique(BaseModel):
    """Output of Stage 3 (LLM Quality Critic & Iterative Query Rewriter)."""
    needs_retry: bool = Field(
        description="True if one or more channels returned empty, off-topic, or too-shallow results for the user's depth_intent."
    )
    critique_summary: str = Field(
        description="1-sentence diagnosis of Pass 1 candidate quality (e.g. what passed and what needs a better query)."
    )
    retry_youtube_query: Optional[str] = Field(
        default=None,
        description="A sharper replacement YouTube query ONLY if Pass 1 videos are empty, off-topic, or too shallow."
    )
    retry_github_query: Optional[str] = Field(
        default=None,
        description="A broader/better 1-3 word GitHub query ONLY if use_github is True and Pass 1 repos are empty or irrelevant."
    )
    retry_web_query: Optional[str] = Field(
        default=None,
        description="A sharper concise web query (<=5 words) ONLY if Pass 1 articles are empty or thin fluff."
    )
    retry_book_query: Optional[str] = Field(
        default=None,
        description="A cleaner 2-3 word Open Library query ONLY if Pass 1 books are empty or unrelated."
    )


class RoadmapStep(BaseModel):
    """A single ordered milestone in the Resource Dossier learning path."""
    step_number: int = Field(description="1-based milestone order.")
    title: str = Field(description="Short action-oriented milestone title.")
    goal: str = Field(description="Concrete outcome the learner will achieve in this step.")
    estimated_time: str = Field(description="Realistic time estimate, e.g. '30 mins' or '2 hours'.")
    recommended_resources: List[str] = Field(
        default_factory=list,
        description="Titles of specific scouted videos, articles, repos, or books to use for this step."
    )


class VideoPick(BaseModel):
    """A verified YouTube video with optional transcript-derived timestamp jump."""
    title: str
    url: str
    video_id: str = ""
    channel: str = ""
    duration: str = ""
    timestamp_seconds: Optional[int] = Field(
        default=None,
        description="Exact start second where the core explanation begins, derived from the transcript."
    )
    timestamp_label: Optional[str] = Field(
        default=None,
        description="Human-readable timestamp like '04:15'."
    )
    timestamp_url: str = Field(
        default="",
        description="Direct YouTube URL with &t=<seconds>s if a timestamp was identified."
    )
    why_watch: str = Field(description="1-2 sentence explanation of why this video/segment is worth watching.")
    has_transcript: bool = False


class ArticlePick(BaseModel):
    """A content-verified web article or official documentation page."""
    title: str
    url: str
    domain: str = ""
    key_takeaway: str = Field(description="Concrete takeaway grounded in the actual extracted article text.")
    verified: bool = True
    read_time_min: Optional[int] = None


class RepoPick(BaseModel):
    """A hands-on GitHub repository."""
    name: str = Field(description="owner/repo format")
    url: str
    stars: int = 0
    language: str = "Mixed"
    what_you_learn: str = Field(description="What the user will learn or build by exploring this repo.")


class BookPick(BaseModel):
    """A real reference book or textbook verified via Open Library."""
    title: str
    author: str = "Unknown"
    year: Optional[int] = None
    url: str
    why_read: str = Field(description="Why this book is a strong reference for the topic.")


class ResourceDossier(BaseModel):
    """Final structured Study Kit returned to the UI."""
    topic: str
    difficulty: str = "intermediate"
    executive_brief: str = Field(
        description="Crisp 3-5 sentence overview of the topic grounded in the scouted sources and any uploaded syllabus."
    )
    roadmap: List[RoadmapStep] = Field(default_factory=list)
    videos: List[VideoPick] = Field(default_factory=list)
    articles: List[ArticlePick] = Field(default_factory=list)
    repos: List[RepoPick] = Field(default_factory=list)
    books: List[BookPick] = Field(default_factory=list)
    scout_notes: List[str] = Field(
        default_factory=list,
        description="Short telemetry notes on query translation, critic reiteration, and verification."
    )
    is_chat_only: bool = False
    is_demo: bool = False
