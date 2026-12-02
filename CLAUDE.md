 # NoticeDesk — notes for Claude

GST notice copilot (multi-agent RAG). The owner is a beginner learning by building, so explain before changing anything.

## Rules
- Don't commit, push, create branches or open PRs unless explicitly asked in the current message.
- Week 1: don't write the owner's build tasks. Give hints, review and explain.
- Follow docs/DECISIONS.md (ADRs). If a change conflicts with an ADR, stop and ask.
- ₹0 budget, no-card services only. Never send real client data to free LLM tiers (ADR-003, ADR-009).
- Local machine is a Mac M2 (arm64): no PyTorch locally; ML training runs on Kaggle/Colab (ADR-012, ADR-013, ADR-015).

## Stack
Python 3.12 + uv · FastAPI + Pydantic · Postgres + pgvector (Docker via Colima) · Groq → Gemini LLM router · FastEmbed · pytest + ruff · GitHub Actions

## Commands
- Install deps: `uv sync`
- Tests: `uv run pytest`
- Lint / format: `uv run ruff check .` / `uv run ruff format .`
- Run API (from Day 4): `uv run uvicorn noticedesk.api.main:app --reload`
- DB + API (from Day 6): `colima start` then `docker compose up --build`

## Layout
src/noticedesk/ (app code) · tests/ · docs/ (context, ADRs, progress, timetables) · ml/ (applied models A–D) · data/ (gitignored)
