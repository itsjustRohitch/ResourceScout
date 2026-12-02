"""
Dark Research Brutalism CSS Theme for ResourceScout 2.0.

Blends the sleek readability of a modern dark research workspace with sharp
brutalist borders, hard offset shadows, and electric-yellow accents.
(Original Neo-Brutalist theme is preserved in frontend_neobrutalism_backup.py.)
"""

import streamlit as st


def render_css():
    st.markdown(
        """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');

        :root {
            --bg-main: #0D0D11;
            --bg-surface: #15151C;
            --bg-elevated: #1C1C26;
            --border-subtle: #2C2C3A;
            --border-strong: #FFD54F;
            --accent: #FFD54F;
            --accent-hover: #FFE082;
            --text-primary: #F3F4F6;
            --text-muted: #9CA3AF;
            --green-ok: #34D399;
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Space Grotesk', sans-serif !important;
            background-color: var(--bg-main) !important;
            color: var(--text-primary) !important;
        }

        /* --- SIDEBAR --- */
        [data-testid="stSidebar"] {
            background-color: #111117 !important;
            border-right: 2px solid var(--border-subtle) !important;
        }

        .sidebar-card {
            background-color: var(--bg-elevated);
            border: 2px solid var(--accent);
            box-shadow: 4px 4px 0px #000000;
            padding: 8px 12px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.82rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--accent);
            margin-bottom: 10px;
            display: block;
        }

        /* --- HERO SECTION --- */
        .hero-badge {
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem;
            font-weight: 700;
            color: #0D0D11;
            background-color: var(--accent);
            padding: 4px 12px;
            border: 2px solid #000;
            box-shadow: 3px 3px 0px #000;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 14px;
        }
        .hero-title {
            font-size: 3.6rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            line-height: 1.05;
            color: #FFFFFF;
            text-shadow: 4px 4px 0px rgba(255, 213, 79, 0.28);
            margin-bottom: 10px;
        }
        .hero-subtitle {
            font-size: 1.08rem;
            color: var(--text-muted);
            max-width: 680px;
            margin: 0 auto 28px auto;
            line-height: 1.5;
        }

        /* --- BRUTALIST BUTTONS --- */
        .stButton button {
            background-color: var(--accent) !important;
            color: #0D0D11 !important;
            border: 2px solid #000000 !important;
            box-shadow: 4px 4px 0px #000000 !important;
            font-family: 'Space Grotesk', sans-serif !important;
            font-weight: 700 !important;
            border-radius: 0px !important;
            transition: transform 0.1s ease, box-shadow 0.1s ease !important;
        }
        .stButton button:hover {
            background-color: var(--accent-hover) !important;
            transform: translate(-2px, -2px);
            box-shadow: 6px 6px 0px #000000 !important;
        }
        .stButton button:active {
            transform: translate(2px, 2px);
            box-shadow: 2px 2px 0px #000000 !important;
        }

        /* Secondary / Download buttons */
        .stDownloadButton button {
            background-color: var(--bg-elevated) !important;
            color: var(--accent) !important;
            border: 2px solid var(--accent) !important;
            box-shadow: 3px 3px 0px #000000 !important;
            border-radius: 0px !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
        }

        /* --- INPUTS --- */
        .stTextInput input, .stChatInput textarea {
            background-color: var(--bg-surface) !important;
            color: #FFFFFF !important;
            border: 2px solid var(--border-subtle) !important;
            border-radius: 0px !important;
            font-family: 'Space Grotesk', sans-serif !important;
        }
        .stTextInput input:focus, .stChatInput textarea:focus {
            border-color: var(--accent) !important;
            box-shadow: 3px 3px 0px rgba(255, 213, 79, 0.35) !important;
        }

        /* --- DOSSIER CARDS --- */
        .dossier-header {
            background-color: var(--bg-surface);
            border: 2px solid var(--accent);
            box-shadow: 6px 6px 0px #000000;
            padding: 20px 24px;
            margin-bottom: 18px;
        }
        .dossier-title {
            font-size: 1.7rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 6px 0 10px 0;
        }
        .dossier-brief {
            color: #D1D5DB;
            font-size: 0.98rem;
            line-height: 1.6;
            margin: 0;
        }

        .pill {
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 3px 9px;
            margin-right: 6px;
            text-transform: uppercase;
            border: 1.5px solid #000;
        }
        .pill-yellow { background: var(--accent); color: #0D0D11; }
        .pill-green { background: #064E3B; color: var(--green-ok); border-color: var(--green-ok); }
        .pill-dark { background: var(--bg-elevated); color: var(--text-muted); border-color: var(--border-subtle); }

        .scout-card {
            background-color: var(--bg-surface);
            border: 2px solid var(--border-subtle);
            box-shadow: 4px 4px 0px #000000;
            padding: 16px 18px;
            margin-bottom: 14px;
            transition: border-color 0.15s ease;
        }
        .scout-card:hover {
            border-color: var(--accent);
        }
        .scout-card-title {
            font-size: 1.06rem;
            font-weight: 700;
            color: #FFFFFF;
            margin-bottom: 6px;
        }
        .scout-card-title a {
            color: #FFFFFF !important;
            text-decoration: none !important;
        }
        .scout-card-title a:hover {
            color: var(--accent) !important;
            text-decoration: underline !important;
        }
        .scout-card-body {
            color: #C7CBD4;
            font-size: 0.92rem;
            line-height: 1.5;
            margin-top: 6px;
        }
        .mono-meta {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem;
            color: var(--text-muted);
        }

        .timestamp-link {
            display: inline-block;
            margin-top: 8px;
            padding: 6px 12px;
            background-color: var(--accent);
            color: #0D0D11 !important;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.8rem;
            font-weight: 700;
            text-decoration: none !important;
            border: 2px solid #000;
            box-shadow: 3px 3px 0px #000;
        }
        .timestamp-link:hover {
            background-color: var(--accent-hover);
        }

        /* --- TABS --- */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background-color: transparent;
            border-bottom: 2px solid var(--border-subtle);
            padding-bottom: 6px;
        }
        .stTabs [data-baseweb="tab"] {
            background-color: var(--bg-surface) !important;
            color: var(--text-muted) !important;
            border: 2px solid var(--border-subtle) !important;
            border-radius: 0px !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            padding: 8px 14px !important;
        }
        .stTabs [aria-selected="true"] {
            background-color: var(--accent) !important;
            color: #0D0D11 !important;
            border-color: #000000 !important;
            box-shadow: 3px 3px 0px #000000 !important;
        }

        /* --- CHAT MESSAGES --- */
        [data-testid="stChatMessage"] {
            background-color: var(--bg-surface) !important;
            border: 2px solid var(--border-subtle) !important;
            border-radius: 0px !important;
            padding: 16px !important;
        }
    </style>
    """,
        unsafe_allow_html=True,
    )
