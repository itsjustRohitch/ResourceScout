"""
Pre-built Instant Demo Dossiers for ResourceScout 2.0.

Allows recruiters and visitors opening the deployed app to experience the full
Resource Dossier Engine immediately—with zero API key required.
"""

from core.schemas import (
    ArticlePick,
    BookPick,
    RepoPick,
    ResourceDossier,
    RoadmapStep,
    VideoPick,
)


def get_demo_docker() -> ResourceDossier:
    return ResourceDossier(
        topic="Docker Networking & Containers",
        difficulty="beginner",
        executive_brief=(
            "Docker networking lets isolated containers discover and communicate with each other "
            "using virtual bridges, DNS name resolution, and port mapping instead of hardcoded IPs. "
            "Start by understanding the default bridge vs. user-defined bridge networks, then practice "
            "wiring a multi-container app (API + database) with Docker Compose."
        ),
        roadmap=[
            RoadmapStep(
                step_number=1,
                title="Mental Model: Containers vs. VMs & Virtual Bridges",
                goal="Understand Linux network namespaces, veth pairs, and why containers get private IPs.",
                estimated_time="25 mins",
                recommended_resources=[
                    "Docker Networking is CRAZY!! (you NEED to learn it)",
                    "Docker Docs — Networking overview",
                ],
            ),
            RoadmapStep(
                step_number=2,
                title="User-Defined Bridges & Automatic DNS",
                goal="Create a custom bridge network so containers reach each other by service name.",
                estimated_time="35 mins",
                recommended_resources=[
                    "Docker Docs — Bridge network driver",
                    "docker/awesome-compose",
                ],
            ),
            RoadmapStep(
                step_number=3,
                title="Hands-On Multi-Container Stack",
                goal="Clone a working Compose stack, inspect its network with `docker network inspect`, and expose only the gateway port.",
                estimated_time="1 hour",
                recommended_resources=[
                    "docker/awesome-compose",
                    "Docker Deep Dive",
                ],
            ),
        ],
        videos=[
            VideoPick(
                title="Docker Networking is CRAZY!! (you NEED to learn it)",
                url="https://www.youtube.com/watch?v=bKFMS5C4CG0",
                video_id="bKFMS5C4CG0",
                channel="NetworkChuck",
                duration="20:15",
                timestamp_seconds=165,
                timestamp_label="02:45",
                timestamp_url="https://www.youtube.com/watch?v=bKFMS5C4CG0&t=165s",
                why_watch="Skips the intro and jumps straight into a visual lab showing default bridge, host, and macvlan networks live in the terminal.",
                has_transcript=True,
            ),
            VideoPick(
                title="Docker Compose in 12 Minutes",
                url="https://www.youtube.com/watch?v=Qw9zlE3t8Ko",
                video_id="Qw9zlE3t8Ko",
                channel="Jake Wright",
                duration="12:04",
                timestamp_seconds=90,
                timestamp_label="01:30",
                timestamp_url="https://www.youtube.com/watch?v=Qw9zlE3t8Ko&t=90s",
                why_watch="Clean walkthrough of how Compose automatically provisions an isolated network and DNS aliases between services.",
                has_transcript=True,
            ),
        ],
        articles=[
            ArticlePick(
                title="Docker Docs — Networking overview",
                url="https://docs.docker.com/engine/network/",
                domain="docs.docker.com",
                key_takeaway="Official breakdown of bridge, host, overlay, ipvlan, and macvlan drivers and when to choose each in production.",
                verified=True,
                read_time_min=6,
            ),
            ArticlePick(
                title="Docker Docs — Bridge network driver",
                url="https://docs.docker.com/engine/network/drivers/bridge/",
                domain="docs.docker.com",
                key_takeaway="Explains the critical difference between the legacy default bridge and user-defined bridges (automatic DNS resolution + isolation).",
                verified=True,
                read_time_min=8,
            ),
        ],
        repos=[
            RepoPick(
                name="docker/awesome-compose",
                url="https://github.com/docker/awesome-compose",
                stars=37500,
                language="HTML",
                what_you_learn="Official collection of 30+ real multi-container Compose stacks (Nginx + FastAPI + Postgres, React + Go, etc.) showing clean service networking.",
            ),
            RepoPick(
                name="dockersamples/example-voting-app",
                url="https://github.com/dockersamples/example-voting-app",
                stars=4600,
                language="Python",
                what_you_learn="Classic 5-service microservice architecture (front-tier + back-tier networks) demonstrating network segmentation.",
            ),
        ],
        books=[
            BookPick(
                title="Docker Deep Dive",
                author="Nigel Poulton",
                year=2017,
                url="https://openlibrary.org/search?q=Docker+Deep+Dive+Nigel+Poulton",
                why_read="One of the clearest practical books on container internals, CNM networking, and production patterns.",
            ),
            BookPick(
                title="Docker: Up & Running",
                author="Sean P. Kane & Karl Matthias",
                year=2015,
                url="https://openlibrary.org/search?q=Docker+Up+and+Running",
                why_read="Strong operational perspective on container networking, logging, and deployment workflows.",
            ),
        ],
        scout_notes=[
            "DEMO MODE — Instant pre-scouted Dossier (0 API calls used)",
            "YouTube: 2 videos matched (2 transcripts analyzed for exact jump timestamps)",
            "Web/Docs: 2 official documentation guides verified",
            "GitHub: 2 high-signal hands-on repositories matched",
            "Open Library: 2 reference books matched",
        ],
        is_chat_only=False,
        is_demo=True,
    )


def get_demo_transformers() -> ResourceDossier:
    return ResourceDossier(
        topic="Transformers & Self-Attention Visually",
        difficulty="intermediate",
        executive_brief=(
            "Transformers replace sequential recurrence with parallel Self-Attention, allowing every token "
            "in a sequence to dynamically weigh every other token via Query, Key, and Value projections. "
            "The fastest way to truly understand them is to start with geometric visual intuition, read an "
            "annotated tensor walkthrough, and then step through a 300-line minimal PyTorch implementation."
        ),
        roadmap=[
            RoadmapStep(
                step_number=1,
                title="Geometric Intuition of Q, K, V Attention",
                goal="Visualize how dot-product attention routes context between words in embedding space.",
                estimated_time="30 mins",
                recommended_resources=[
                    "Attention in transformers, step-by-step | Deep Learning Chapter 6",
                    "The Illustrated Transformer — Jay Alammar",
                ],
            ),
            RoadmapStep(
                step_number=2,
                title="Tensor Shapes, Masking & Multi-Head Blocks",
                goal="Trace exact matrix dimensions through causal masking, LayerNorm, and residual streams.",
                estimated_time="45 mins",
                recommended_resources=[
                    "The Illustrated Transformer — Jay Alammar",
                    "Let's build GPT: from scratch, in code, spelled out",
                ],
            ),
            RoadmapStep(
                step_number=3,
                title="Code a Minimal GPT From Scratch",
                goal="Read and run a clean, dependency-light PyTorch implementation to cement every equation.",
                estimated_time="2 hours",
                recommended_resources=[
                    "karpathy/nanoGPT",
                    "rasbt/LLMs-from-scratch",
                ],
            ),
        ],
        videos=[
            VideoPick(
                title="Attention in transformers, step-by-step | Deep Learning Chapter 6",
                url="https://www.youtube.com/watch?v=eMlx5fFNoYc",
                video_id="eMlx5fFNoYc",
                channel="3Blue1Brown",
                duration="26:09",
                timestamp_seconds=260,
                timestamp_label="04:20",
                timestamp_url="https://www.youtube.com/watch?v=eMlx5fFNoYc&t=260s",
                why_watch="Jumps directly to the visual breakdown of Query/Key dot products and softmax attention patterns.",
                has_transcript=True,
            ),
            VideoPick(
                title="Let's build GPT: from scratch, in code, spelled out",
                url="https://www.youtube.com/watch?v=kCc8FmEb1nY",
                video_id="kCc8FmEb1nY",
                channel="Andrej Karpathy",
                duration="1:56:20",
                timestamp_seconds=2540,
                timestamp_label="42:20",
                timestamp_url="https://www.youtube.com/watch?v=kCc8FmEb1nY&t=2540s",
                why_watch="Starts right at the mathematical trick behind self-attention and builds a single attention head line-by-line in PyTorch.",
                has_transcript=True,
            ),
        ],
        articles=[
            ArticlePick(
                title="The Illustrated Transformer — Jay Alammar",
                url="https://jalammar.github.io/illustrated-transformer/",
                domain="jalammar.github.io",
                key_takeaway="The gold-standard visual walkthrough of encoder-decoder stacks, Q/K/V matrices, positional encodings, and multi-head concatenation.",
                verified=True,
                read_time_min=15,
            ),
            ArticlePick(
                title="The Annotated Transformer — Harvard NLP",
                url="https://nlp.seas.harvard.edu/annotated-transformer/",
                domain="nlp.seas.harvard.edu",
                key_takeaway="Pairs every paragraph of the original 'Attention Is All You Need' architecture directly with runnable PyTorch code.",
                verified=True,
                read_time_min=25,
            ),
        ],
        repos=[
            RepoPick(
                name="karpathy/nanoGPT",
                url="https://github.com/karpathy/nanoGPT",
                stars=41000,
                language="Python",
                what_you_learn="Cleanest ~300-line GPT training & inference codebase for understanding causal self-attention and transformer blocks end-to-end.",
            ),
            RepoPick(
                name="rasbt/LLMs-from-scratch",
                url="https://github.com/rasbt/LLMs-from-scratch",
                stars=42000,
                language="Jupyter Notebook",
                what_you_learn="Step-by-step notebooks building tokenization, self-attention, pretraining, and instruction fine-tuning from zero.",
            ),
        ],
        books=[
            BookPick(
                title="Build a Large Language Model (From Scratch)",
                author="Sebastian Raschka",
                year=2024,
                url="https://openlibrary.org/search?q=Build+a+Large+Language+Model+Sebastian+Raschka",
                why_read="Hands-on companion to the repo explaining every design choice in modern decoder-only transformers.",
            ),
            BookPick(
                title="Natural Language Processing with Transformers",
                author="Lewis Tunstall, Leandro von Werra & Thomas Wolf",
                year=2022,
                url="https://openlibrary.org/search?q=Natural+Language+Processing+with+Transformers",
                why_read="Practical guide to applying, fine-tuning, and deploying transformer models efficiently.",
            ),
        ],
        scout_notes=[
            "DEMO MODE — Instant pre-scouted Dossier (0 API calls used)",
            "YouTube: 2 videos matched (2 transcripts analyzed for exact jump timestamps)",
            "Web/Docs: 2 canonical visual guides verified",
            "GitHub: 2 flagship hands-on repositories matched",
            "Open Library: 2 reference books matched",
        ],
        is_chat_only=False,
        is_demo=True,
    )
