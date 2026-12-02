# ⚡ ResourceScout

**An Autonomous, 100% Free-Forever Learning Resource Scouting Engine & Conversational AI Tutor.**

🚀 **Live App:** **[Try ResourceScout Live on Streamlit Cloud ↗](https://resourcescout-afq7rkq6bfubbwevrp2yzz.streamlit.app/)** *(Click **⚡ Instant Demo** to explore immediately — zero API key required!)*

ResourceScout isn't another generic "chat with your PDF" wrapper. Give it any topic—or upload a course syllabus/slides/notes as a target brief—and it runs a **4-stage self-correcting agentic pipeline** that translates your intent, scouts 4 zero-cost sources in parallel, critiques and rewrites weak queries automatically, enforces a deterministic **URL Grounding Gate**, and assembles a structured **Resource Dossier**. For conceptual Q&A, comparisons, or quizzes, it switches seamlessly into fast **Conversational Tutor Mode**.

---

## 📸 Live App Preview

### Landing Page (Dark Research Brutalism + Instant Demo Mode)
![ResourceScout Landing Page](assets/landing.png)

### Live 4-Stage Self-Correcting Critic Loop
![Live 4-Stage Agentic Critic Loop](assets/agentic_critic_loop.png)

### Generated Resource Dossier & Ordered Learning Roadmap
![Resource Dossier and Roadmap](assets/dossier_roadmap.png)

### Live Hands-On GitHub Repository Scout
![GitHub Repositories Tab](assets/dossier_github.png)

---

## 🌟 What Makes It Different

* **🧠 4-Stage Self-Correcting Pipeline (`Translate → Parallel Scout → Critic Retry → Synthesize + URL Gate`)**
  * **Stage 1 — Query Translator & Router:** Uses Gemini (`google-genai` SDK) with strict **Pydantic v2 `response_schema`** to route between fast **Conversational Tutor Mode** and full **Scouting Mode**, smartly skipping GitHub on non-coding topics.
  * **Stage 2 — Parallel Free Scouts (Zero Paid APIs, Zero Topic Hardcoding):**
    1. **YouTube + Transcripts:** Fetches real video transcripts (`youtube-transcript-api`) to pinpoint **exact jump timestamps** (`?t=165s`).
    2. **Verified Web & Docs:** Combines `ddgs`, Hacker News Algolia, and Wikipedia Search API with concurrent `trafilatura` full-text extraction—plus automatic **Gemini Google Search Grounding** fallback on cloud deployments.
    3. **Hands-On GitHub Repos:** Queries GitHub's free public API for starred, practical repositories (when relevant).
    4. **Reference Books:** Fast Open Library lookup + deterministic **Google Books** links for canonical titles.
  * **Stage 3 — LLM Quality Critic (Pass 2 Reiteration):** Inspects Pass 1 results and rewrites *only* weak/empty channels for 1 bounded re-scout pass.
  * **Stage 4 — Grounded Synthesizer + Deterministic URL Gate:** Verifies every video, article, and repo URL against live-fetched scout results in Python—eliminating hallucinated links mathematically.
* **💬 Hybrid Conversational Tutor Mode:** Ask follow-up conceptual questions, comparisons, or quizzes grounded in your chat history, uploaded PDFs/notes, and active Dossier (~5s, no redundant web scouting).
* **⚡ 1-Click Instant Demo Mode:** Visitors opening the deployed link can explore full pre-scouted Dossiers immediately—zero API key required.
* **🎨 Dark Research Brutalism UI:** Sleek obsidian research workspace with sharp brutalist borders, tabbed Dossiers, and Markdown `.md` export (original Neo-Brutalist theme preserved in `frontend_neobrutalism_backup.py`).

---

## 📊 Reproducible Benchmark Results

Evaluated across **26 multi-domain queries**—including **20 blind adversarial prompts generated independently by ChatGPT** (covering Mughal architecture, ancient Indian stepwells, Sanskrit NLP, ESP32 hardware, Jaipur rooftop hydroponics, and GitHub/chat routing traps):

| Benchmark Suite | Cases | Intent Acc | Smart GitHub Acc | Zero-Hallucination URLs | Roadmap Coherence | Signal-to-Noise | Full Report |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Core Multi-Domain** | 6 | **100.0%** | **100.0%** | 98.8% *(pre-gate)* | **5.0 / 5** | 4.6 / 5 | [`evals/benchmark_report.md`](evals/benchmark_report.md) |
| **Blind GPT Adversarial v1** | 10 | 90.0% | **100.0%** | **100.0%** | 4.5 / 5 | 4.38 / 5 | [`evals/blind_gpt_report.md`](evals/blind_gpt_report.md) |
| **Blind GPT Unseen Holdout v2** | 10 | **100.0%** | **100.0%** | **100.0%** | **4.75 / 5** | **4.5 / 5** | [`evals/blind_gpt_v2_report.md`](evals/blind_gpt_v2_report.md) |

> **Honest Free-Tier Tradeoffs Documented:** Running 20+ consecutive batch scouts from a single IP can trigger temporary rate-limits on YouTube's unofficial transcript endpoint (transcript timestamps hit `100%` in normal runs, `0%` during heavy batch cooldowns). All scouts degrade gracefully without crashing.

Re-run any benchmark yourself:
```bash
python evals/run_benchmark.py --dataset evals/blind_gpt_v2_queries.json --out evals/blind_gpt_v2_report.md --api-key YOUR_GEMINI_KEY
```

---

## 🛠️ 100% Free-Forever Stack

* **LLM:** Google Gemini 2.5 Flash (`google-genai` free tier, BYOK — never stored)
* **Schemas:** `pydantic` v2 (`response_schema`)
* **Scouts:** `youtube-search`, `youtube-transcript-api`, `ddgs`, `trafilatura`, `httpx`, Gemini Google Search Grounding, GitHub Public API, HN Algolia API, Wikipedia API, Open Library + Google Books
* **Document Briefs:** `pymupdf`, `python-pptx`, `Pillow`
* **UI & Hosting:** Streamlit (deployable for $0 on **Streamlit Community Cloud** or **Hugging Face Spaces**)

---

## 🚀 Run Locally

```bash
git clone https://github.com/itsjustRohitch/ResourceScout.git
cd ResourceScout
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run main.py
```

## ☁️ Deploy for $0 (Streamlit Community Cloud)

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**.
3. Select your repo (`itsjustRohitch/ResourceScout`), branch `main`, and main file path `main.py` → click **Deploy**.
4. Visitors can immediately click **⚡ Instant Demo** or paste their own free Gemini API key.
