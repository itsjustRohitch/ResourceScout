"""
ResourceScout 2.0 — Autonomous Learning Resource Scouting Engine.

Entry point for the Streamlit application.
Features:
- Dark Research Brutalism UI with Tabbed Resource Dossiers.
- 1-Click Instant Demo Mode (zero API key required).
- Optional Syllabus / Notes Target Brief upload (PDF, PPTX, TXT/MD, Images).
- Multi-turn Dossier refinement & Markdown export.
"""

from __future__ import annotations

import html
import streamlit as st

import demo_data
import frontend
import service
from core.schemas import ResourceDossier


st.set_page_config(
    page_title="ResourceScout — Autonomous Scouting Engine",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- SESSION STATE ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "syllabus_context" not in st.session_state:
    st.session_state.syllabus_context = ""
if "uploaded_docs" not in st.session_state:
    st.session_state.uploaded_docs = {}  # filename -> page_count
if "deep_mode" not in st.session_state:
    st.session_state.deep_mode = False

frontend.render_css()


def _esc(text: str) -> str:
    return html.escape(str(text or ""))


def _dossier_to_markdown(dossier: ResourceDossier) -> str:
    lines = [
        f"# Resource Dossier: {dossier.topic}",
        f"**Level:** {dossier.difficulty.title()}",
        "",
        "## Executive Brief",
        dossier.executive_brief,
        "",
        "## Ordered Learning Roadmap",
    ]
    for step in dossier.roadmap:
        lines.append(f"### Step {step.step_number}: {step.title} ({step.estimated_time})")
        lines.append(f"- **Goal:** {step.goal}")
        if step.recommended_resources:
            lines.append(f"- **Use:** {', '.join(step.recommended_resources)}")
        lines.append("")

    if dossier.videos:
        lines.append("## Videos & Exact Timestamps")
        for v in dossier.videos:
            ts = f" (Jump to {v.timestamp_label})" if v.timestamp_label else ""
            lines.append(f"- [{v.title}]({v.timestamp_url or v.url}){ts} — {v.why_watch}")
        lines.append("")

    if dossier.articles:
        lines.append("## Verified Articles & Docs")
        for a in dossier.articles:
            lines.append(f"- [{a.title}]({a.url}) ({a.domain}) — {a.key_takeaway}")
        lines.append("")

    if dossier.repos:
        lines.append("## Hands-On GitHub Projects")
        for r in dossier.repos:
            lines.append(f"- [{r.name}]({r.url}) (★ {r.stars:,} | {r.language}) — {r.what_you_learn}")
        lines.append("")

    if dossier.books:
        lines.append("## Reference Books")
        for b in dossier.books:
            yr = f" ({b.year})" if b.year else ""
            lines.append(f"- [{b.title}]({b.url}) by {b.author}{yr} — {b.why_read}")
        lines.append("")

    return "\n".join(lines)


def render_dossier(dossier: ResourceDossier, key_prefix: str) -> None:
    """Render a structured ResourceDossier as a Dark-Brutalist tabbed workspace."""
    if dossier.is_chat_only:
        st.markdown(dossier.executive_brief)
        return

    demo_pill = '<span class="pill pill-green">⚡ INSTANT DEMO</span>' if dossier.is_demo else ""
    header_html = (
        '<div class="dossier-header">'
        f'<div>'
        f'<span class="pill pill-yellow">LEVEL: {_esc(dossier.difficulty)}</span>'
        f'<span class="pill pill-dark">{len(dossier.roadmap)} STEPS</span>'
        f'<span class="pill pill-dark">{len(dossier.videos)} VIDEOS</span>'
        f'<span class="pill pill-dark">{len(dossier.articles)} ARTICLES</span>'
        f'<span class="pill pill-dark">{len(dossier.repos)} REPOS</span>'
        f'<span class="pill pill-dark">{len(dossier.books)} BOOKS</span>'
        f'{demo_pill}'
        f'</div>'
        f'<div class="dossier-title">{_esc(dossier.topic)}</div>'
        f'<p class="dossier-brief">{_esc(dossier.executive_brief)}</p>'
        '</div>'
    )
    st.markdown(header_html, unsafe_allow_html=True)

    tab_roadmap, tab_videos, tab_articles, tab_repos, tab_books = st.tabs(
        [
            f"🗺️ Roadmap ({len(dossier.roadmap)})",
            f"🎬 Videos ({len(dossier.videos)})",
            f"📖 Articles ({len(dossier.articles)})",
            f"💻 GitHub ({len(dossier.repos)})",
            f"📚 Books ({len(dossier.books)})",
        ]
    )

    # --- TAB 1: ORDERED ROADMAP ---
    with tab_roadmap:
        if not dossier.roadmap:
            st.info("No roadmap steps generated for this query.")
        for step in dossier.roadmap:
            rec_chips = "".join(
                f'<span class="pill pill-dark">→ {_esc(r)}</span>'
                for r in step.recommended_resources
            )
            st.markdown(
                f"""
                <div class="scout-card">
                    <div>
                        <span class="pill pill-yellow">STEP {step.step_number}</span>
                        <span class="pill pill-dark">⏱ {_esc(step.estimated_time)}</span>
                    </div>
                    <div class="scout-card-title" style="margin-top:8px;">{_esc(step.title)}</div>
                    <div class="scout-card-body">{_esc(step.goal)}</div>
                    <div style="margin-top:10px;">{rec_chips}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # --- TAB 2: YOUTUBE VIDEOS + EXACT TIMESTAMPS ---
    with tab_videos:
        if not dossier.videos:
            st.info("No YouTube videos found for this scout.")
        else:
            cols = st.columns(min(2, len(dossier.videos)))
            for idx, vid in enumerate(dossier.videos):
                with cols[idx % len(cols)]:
                    start_sec = vid.timestamp_seconds or 0
                    st.video(vid.url, start_time=start_sec)
                    ts_badge = (
                        f'<span class="pill pill-green">✓ TRANSCRIPT JUMP: {_esc(vid.timestamp_label)}</span>'
                        if vid.timestamp_label
                        else '<span class="pill pill-dark">FULL VIDEO</span>'
                    )
                    jump_btn = (
                        f'<a class="timestamp-link" href="{_esc(vid.timestamp_url)}" target="_blank">'
                        f'▶ Jump to {_esc(vid.timestamp_label)} on YouTube ↗</a>'
                        if vid.timestamp_label
                        else f'<a class="timestamp-link" href="{_esc(vid.url)}" target="_blank">▶ Watch on YouTube ↗</a>'
                    )
                    st.markdown(
                        f"""
                        <div class="scout-card">
                            <div>{ts_badge} <span class="mono-meta">{_esc(vid.channel)} · {_esc(vid.duration)}</span></div>
                            <div class="scout-card-title" style="margin-top:6px;">{_esc(vid.title)}</div>
                            <div class="scout-card-body">{_esc(vid.why_watch)}</div>
                            {jump_btn}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # --- TAB 3: VERIFIED ARTICLES & DOCS ---
    with tab_articles:
        if not dossier.articles:
            st.info("No articles matched.")
        for art in dossier.articles:
            ver_badge = (
                '<span class="pill pill-green">✓ FULL-TEXT VERIFIED</span>'
                if art.verified
                else '<span class="pill pill-dark">DIRECT LINK</span>'
            )
            rt = f" · ~{art.read_time_min} min read" if art.read_time_min else ""
            st.markdown(
                f"""
                <div class="scout-card">
                    <div>{ver_badge} <span class="mono-meta">{_esc(art.domain)}{rt}</span></div>
                    <div class="scout-card-title" style="margin-top:6px;">
                        <a href="{_esc(art.url)}" target="_blank">{_esc(art.title)} ↗</a>
                    </div>
                    <div class="scout-card-body">{_esc(art.key_takeaway)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # --- TAB 4: HANDS-ON GITHUB REPOS ---
    with tab_repos:
        if not dossier.repos:
            st.info("No GitHub repositories matched this topic.")
        for repo in dossier.repos:
            st.markdown(
                f"""
                <div class="scout-card">
                    <div>
                        <span class="pill pill-yellow">★ {repo.stars:,}</span>
                        <span class="pill pill-dark">{_esc(repo.language)}</span>
                    </div>
                    <div class="scout-card-title" style="margin-top:6px;">
                        <a href="{_esc(repo.url)}" target="_blank">{_esc(repo.name)} ↗</a>
                    </div>
                    <div class="scout-card-body">{_esc(repo.what_you_learn)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # --- TAB 5: OPEN LIBRARY BOOKS ---
    with tab_books:
        if not dossier.books:
            st.info("No reference books matched on Open Library.")
        for book in dossier.books:
            yr = f" · {book.year}" if book.year else ""
            src_label = "GOOGLE BOOKS" if ("books.google." in book.url or "tbm=bks" in book.url) else "OPEN LIBRARY"
            st.markdown(
                f"""
                <div class="scout-card">
                    <div class="mono-meta">{src_label} · {_esc(book.author)}{yr}</div>
                    <div class="scout-card-title" style="margin-top:4px;">
                        <a href="{_esc(book.url)}" target="_blank">{_esc(book.title)} ↗</a>
                    </div>
                    <div class="scout-card-body">{_esc(book.why_read)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # --- FOOTER: TELEMETRY + EXPORT ---
    f1, f2 = st.columns([3, 1])
    with f1:
        if dossier.scout_notes:
            with st.expander("🛰️ Scout Telemetry & Verification Log", expanded=False):
                for note in dossier.scout_notes:
                    st.markdown(f"- `{note}`")
    with f2:
        st.download_button(
            label="⬇️ Export .md",
            data=_dossier_to_markdown(dossier),
            file_name=f"resourcescout_{dossier.topic.lower().replace(' ', '_')[:30]}.md",
            mime="text/markdown",
            key=f"dl_{key_prefix}",
            use_container_width=True,
        )


def main():
    # ==========================================
    # SIDEBAR: API ACCESS, TARGET BRIEF & CONTROLS
    # ==========================================
    with st.sidebar:
        st.markdown('<div class="sidebar-card">🔑 GEMINI API KEY (FREE TIER)</div>', unsafe_allow_html=True)
        api_key = st.text_input(
            "Gemini API Key",
            type="password",
            placeholder="Paste key or use Instant Demo →",
            label_visibility="collapsed",
        )
        st.caption(
            "100% free & session-only. [Get a free Gemini key in 30s ↗](https://aistudio.google.com/apikey)"
        )

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="sidebar-card">📂 TARGET BRIEF (OPTIONAL)</div>', unsafe_allow_html=True)
        st.caption("Upload a syllabus, slides, or notes to steer what ResourceScout hunts for.")
        uploaded_file = st.file_uploader(
            "Upload Target Brief",
            type=["pdf", "pptx", "txt", "md", "png", "jpg", "jpeg"],
            label_visibility="collapsed",
        )

        if uploaded_file and uploaded_file.name not in st.session_state.uploaded_docs:
            with st.spinner(f"Reading {uploaded_file.name}..."):
                parsed = service.process_uploaded_file(uploaded_file, api_key)
                if parsed.ok:
                    st.session_state.syllabus_context += (
                        f"\n\n=== {parsed.filename} ({parsed.page_count} pages) ===\n{parsed.text}"
                    )
                    st.session_state.uploaded_docs[parsed.filename] = parsed.page_count
                    st.success(f"Loaded {parsed.filename} ({parsed.page_count}p)")
                else:
                    st.error(parsed.error or "Could not extract text from file.")

        if st.session_state.uploaded_docs:
            for fname, pcount in st.session_state.uploaded_docs.items():
                st.markdown(f"- `📄 {fname}` ({pcount}p)")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="sidebar-card">⚙️ SCOUT DEPTH</div>', unsafe_allow_html=True)
        st.session_state.deep_mode = st.toggle(
            "Deep Scout (more repos & articles)",
            value=st.session_state.deep_mode,
        )

        st.markdown("---")
        if st.button("🗑️ New Scout Session", use_container_width=True):
            st.session_state.messages = []
            st.session_state.syllabus_context = ""
            st.session_state.uploaded_docs = {}
            st.rerun()

    # ==========================================
    # MAIN AREA: LANDING OR DOSSIER STREAM
    # ==========================================
    if not st.session_state.messages:
        st.markdown(
            """
            <div style="text-align:center; margin-top: 36px;">
                <span class="hero-badge">⚡ 100% Free-Forever Scouting Engine</span>
                <div class="hero-title">ResourceScout</div>
                <div class="hero-subtitle">
                    Drop a topic or course syllabus. ResourceScout autonomously hunts YouTube transcripts
                    for exact jump timestamps, verifies web docs, finds hands-on GitHub repos, and assembles
                    a structured Study Dossier.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        _, center_col, _ = st.columns([1, 4, 1])
        with center_col:
            query_input = st.text_input(
                "Scout Topic",
                placeholder="What do you want to master? e.g. 'Docker networking', 'Redis caching', 'Linear algebra eigenvalues'...",
                label_visibility="collapsed",
            )
            st.markdown("<br>", unsafe_allow_html=True)

            b1, b2, b3 = st.columns(3)
            with b1:
                if st.button("⚡ Instant Demo: Docker", use_container_width=True):
                    demo = demo_data.get_demo_docker()
                    st.session_state.messages.append(
                        {"role": "user", "content": "Scout a beginner study kit for Docker Networking & Containers"}
                    )
                    st.session_state.messages.append(
                        {"role": "assistant", "content": demo.executive_brief, "dossier": demo}
                    )
                    st.rerun()
            with b2:
                if st.button("🧠 Instant Demo: Transformers", use_container_width=True):
                    demo = demo_data.get_demo_transformers()
                    st.session_state.messages.append(
                        {"role": "user", "content": "Scout a visual & code-first study kit for Transformers & Self-Attention"}
                    )
                    st.session_state.messages.append(
                        {"role": "assistant", "content": demo.executive_brief, "dossier": demo}
                    )
                    st.rerun()
            with b3:
                if st.button("📄 Scout Uploaded Notes", use_container_width=True):
                    if not st.session_state.syllabus_context.strip():
                        st.warning("Upload a PDF, PPTX, or image in the sidebar first.")
                    elif not api_key.strip():
                        st.error("Enter your free Gemini API key in the sidebar to run a live scout.")
                    else:
                        st.session_state.messages.append(
                            {
                                "role": "user",
                                "content": "Analyze my uploaded syllabus/notes and scout a complete Resource Dossier for the core technical concepts.",
                            }
                        )
                        st.rerun()

            if query_input:
                if not api_key.strip():
                    st.error(
                        "Enter a free Gemini API key in the sidebar to run a live scout—or click an **Instant Demo** button above!"
                    )
                else:
                    st.session_state.messages.append({"role": "user", "content": query_input})
                    st.rerun()

    else:
        # Render full conversation + structured Dossiers
        for idx, msg in enumerate(st.session_state.messages):
            with st.chat_message(msg["role"]):
                if msg["role"] == "assistant" and "dossier" in msg:
                    render_dossier(msg["dossier"], key_prefix=f"msg_{idx}")
                else:
                    st.markdown(msg["content"])

        # Follow-up chat or refinement input
        if follow_up := st.chat_input("Ask a follow-up question, request a quiz, refine this dossier, or scout a new topic..."):
            if not api_key.strip():
                st.error("Add your free Gemini API key in the sidebar to run live follow-up scouts.")
            else:
                st.session_state.messages.append({"role": "user", "content": follow_up})
                st.rerun()

    # ==========================================
    # AGENT WORKER: EXECUTE PIPELINE FOR NEW TURN
    # ==========================================
    if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
        with st.chat_message("assistant"):
            with st.status("🛰️ ResourceScout is scouting the web...", expanded=True) as status_box:
                try:
                    dossier = service.run_scout_pipeline(
                        query=st.session_state.messages[-1]["content"],
                        api_key=api_key,
                        syllabus_context=st.session_state.syllabus_context,
                        history=st.session_state.messages[:-1],
                        deep_mode=st.session_state.deep_mode,
                        status_cb=lambda m: status_box.write(m),
                    )
                    status_box.update(
                        label=f"✅ Dossier ready for '{dossier.topic}'" if not dossier.is_chat_only else "✅ Ready",
                        state="complete",
                        expanded=False,
                    )
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": dossier.executive_brief,
                            "dossier": dossier,
                        }
                    )
                    st.rerun()
                except Exception as exc:
                    status_box.update(label="❌ Scout failed", state="error", expanded=True)
                    st.error(f"Could not complete scout: {exc}")


if __name__ == "__main__":
    main()
