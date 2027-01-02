# Architecture Decision Log (ADRs)

> One entry per decision. Never delete an entry. If a decision changes, add a new ADR that says
> "Supersedes ADR-00X" and mark the old one "Superseded".
> In interviews, these entries are your answers to "why did you choose X?".

## Template (copy for each new decision)
```
## ADR-0XX: <short title>
- Date:
- Status: Proposed | Accepted | Superseded by ADR-0YY
- Context: what problem or constraint forced a decision?
- Options considered: A / B / C (one line each with the main trade-off)
- Decision: what we chose
- Why: the 2–3 reasons that decided it
- Consequences: what this makes easy, what it makes hard, what to watch
- Revisit when: the signal that would make us change it
```

---

## ADR-001: Flagship project = NoticeDesk (GST notice copilot for CA firms)
- Date: 2026-11-30 · Status: Accepted
- Context: I need one project that proves RAG + multi-agent + production skills to a real user, built in ~8 weeks.
- Options: generic "chat with PDF" (overdone) / tender-response assistant / GST notice copilot.
- Decision: GST notice copilot.
- Why: (1) the public corpus is large, messy and official, so retrieval is genuinely hard; (2) every city has CA firms, so a real user is reachable; (3) the work has clear money stakes and a natural human-approval step.
- Consequences: needs synthetic client data; needs a domain expert to check answers.
- Revisit when: no CA or trainee is reachable by Dec 14. Fallback: keep the architecture, switch the domain to public tenders.

## ADR-002: ₹0 budget, no-credit-card services only
- Date: 2026-11-30 · Status: Accepted
- Decision: use only free tiers that don't ask for a card. Avoid Oracle/GCP/AWS free tiers (they need a card).
- Consequences: rate limits, cold starts, small DB. These become design features: caching, fallback, token budgets.

## ADR-003: LLMs = Groq (primary) + Gemini free tier (fallback) behind our own router
- Date: 2026-11-30 · Status: Accepted
- Why: both free with no card; switching providers protects against rate limits; a provider-agnostic interface is good design.
- Constraint: the Gemini free tier may use inputs to improve Google's products, so send ONLY public or synthetic data. Real client data is never sent to a free tier.
- Consequences: build `LLMProvider` interface, retries with backoff, fallback on 429/timeout, a response cache, and per-call logs of tokens and latency.

## ADR-004: Embeddings + reranker run locally (open models)
- Date: 2026-11-30 · Status: Proposed (final model picked by eval in Week 4) · Updated 2026-12-01 by ADR-012
- Candidates: bge-small-en-v1.5 (fast baseline), bge-m3 (multilingual, stronger), a BGE or Jina cross-encoder reranker.
- Why: free, unlimited, no data leaves the machine.
- Runtime: **FastEmbed (ONNX Runtime), not sentence-transformers/PyTorch**. See ADR-012. Use `TextEmbedding` for embeddings and `TextCrossEncoder` for reranking. Check `list_supported_models()` before choosing; if a model we want isn't supported, decide in a new ADR.

## ADR-005: One database: Postgres + pgvector
- Date: 2026-11-30 · Status: Accepted
- Decision: vectors, keyword search (Postgres full-text), app data, job queue and LLM cache all live in Postgres. Local: Docker `pgvector/pgvector` image. Deployed: Neon free tier.
- Why: one system to learn, host and back up; good enough at our scale; a strong interview talking point.
- Revisit when: more than ~700MB chunks or p95 retrieval latency over 300 ms.

## ADR-006: Agent orchestration = LangGraph
- Date: 2026-11-30 · Status: Accepted (implementation in Week 5)
- Why: explicit state graph, checkpoints, human-in-the-loop interrupts, widely asked for in job posts.

## ADR-007: Backend = FastAPI + Pydantic. UI = Streamlit first, Next.js later
- Date: 2026-11-30 · Status: Accepted

## ADR-008: Observability = Langfuse (Hobby cloud or self-hosted)
- Date: 2026-11-30 · Status: Accepted (Week 7)

## ADR-009: Data policy
- Date: 2026-11-30 · Status: Accepted
- Public corpus only from official sites (CBIC, GST Council). Client docs are synthetic. Real samples are redacted, used only locally, and listed in `.gitignore`.

## ADR-010: Hosting = Render free (API) + Streamlit Community Cloud / Vercel (UI) + Neon (DB)
- Date: 2026-11-30 · Status: Accepted
- Consequence: the API sleeps after inactivity, so the first request is slow. Mention this in the demo, or wake it before calls.

## ADR-011: Tooling and workflow
- Date: 2026-11-30 · Status: Accepted · Updated 2026-12-01
- uv (env + packages), ruff (lint/format), pytest, GitHub Actions CI. Feature branch → PR → self-review → merge. Commit messages in "feat: / fix: / docs: / test:" style.
- macOS setup: Homebrew + Xcode Command Line Tools (not full Xcode). Containers via Colima (ADR-012).

## ADR-012: Dev machine = MacBook Air M2 with ~34 GB free → storage-first choices
- Date: 2026-12-01 · Status: Accepted
- Context: Apple silicon (arm64), limited disk. Rough worst-case project footprint must stay ≤ ~24 GB, keeping ≥ 10 GB free for macOS.
- Decisions:
  1. **Containers: Colima** (`colima start --cpu 2 --memory 4 --disk 15`), not Docker Desktop. It has a hard disk cap, is lighter, and is open-source and free even for paid client work. OrbStack is easier but free only for personal, non-commercial use, which would conflict with the client track later.
  2. **Embeddings and reranking: FastEmbed (ONNX)**, not PyTorch. This saves roughly 1–2 GB on disk and in every Docker image, and runs well on the M2 CPU. Set an explicit model `cache_dir`.
  3. **No local LLMs** (Ollama etc.). All generation goes through Groq/Gemini free tiers (ADR-003).
  4. **PDF parsing: pypdf / PyMuPDF + Tesseract first.** Docling (which pulls in PyTorch and layout models) only if Week 4 evals show tables are failing. If adopted, run it as an offline ingestion step on the host, not inside the API image.
  5. **Docker images: python slim + `.dockerignore`, target API image < 500 MB.** All images used must have arm64 builds (pgvector/pgvector and python:slim do).
  6. **Weekly cleanup:** `docker system prune -f && docker builder prune -f && uv cache clean && brew cleanup`, then log `df -h /`.
- Consequences: smaller, faster images (a good interview point: "the API image is X MB"). A few models may be unavailable in FastEmbed, which is handled in ADR-004.
- Revisit when: free disk < 10 GB, or an eval shows a PyTorch-only model is clearly better.

## ADR-017: Memory system on the new Claude Projects (repo-connected)
- Date: 2026-12-03 · Status: Accepted
- Context: my Claude account uses the new Projects experience (project chat + threads + Context tab), not the classic "project knowledge + Sync now". The GitHub App is installed on `noticedesk` only, and the repo is added in Project settings → Environment.
- Decision:
  1. The repo's `docs/` folder is the single source of truth (context, ADRs, progress, timetables). Claude reads it from the repo; nothing is uploaded to the Context tab.
  2. Project instructions (Project settings → Memory) = how Claude should help me. Kept in `docs/CLAUDE_PROJECT_INSTRUCTIONS.md` so it's versioned.
  3. Project memory = short facts I ask Claude to "remember" (current day, key decisions, recurring mistakes).
  4. Repo `CLAUDE.md` = repo rules + commands only (threads load it automatically).
  5. Usage guardrails: Claude answers in the project chat; no threads unless I ask (max 1 at a time); no commits, pushes or PRs unless I ask.
- Why: one place to update (the repo), always current; protects my Pro usage limits; protects the "I write the code myself" learning rule.
- Consequences: after editing docs, I must push before Claude sees the change. The project chat may need to re-open the repo in a long session, so the instructions tell it to read from the repo when needed.
- Revisit when: Claude can't reach the repo reliably, or I start using threads for real build work (Week 2+).

## ADR-016: Learning notebooks live in a separate repo; only applied ML stays in NoticeDesk
- Date: 2026-12-02 · Status: Accepted
- Context: the ML/DL track produces two kinds of notebooks: practice (micrograd, GPT from scratch, NumPy implementations, tutorials) and applied models that affect the product (Projects A–D).
- Options: (A) everything in `noticedesk/ml/`: simple, but the product repo looks like coursework · (B) everything in a separate repo: the product loses its experiment evidence · (C) split by purpose.
- Decision: C. Practice → public repo **`ml-dl-from-scratch`** (README = table of contents, pinned on GitHub). Applied Projects A–D → **`noticedesk/ml/`** (notebooks 10_–15_, `ml/README.md` with results tables, linked from ADRs).
- Rule: "Does it make NoticeDesk better or decide something about it?" Yes → NoticeDesk. Otherwise → learning repo.
- Consequences: NoticeDesk reads as a product in a 2-minute review; the learning repo becomes a second portfolio piece showing fundamentals; two repos to push.

## ADR-015: Disk recovered to ~55 GB → relax ADR-014, keep ADR-012 habits
- Date: 2026-12-02 · Status: Accepted · Supersedes ADR-014
- Context: the missing ~10 GB was a staged macOS update (`com.apple.os.update-MSUPrepareUpdate` snapshot). After installing the update, `df -h /` shows ~55 GB available. Dev tools themselves use ~8.4 GB (normal).
- Decisions:
  1. **Keep Colima's disk cap at 8 GB.** That's plenty for this project (real use 2–3 GB). If needed, grow it later (Colima can increase a disk, not shrink it).
  2. **Local models up to ~2–3 GB are allowed for experiments** (e.g. trying bge-m3 locally via FastEmbed if it's supported). **Deployed/query-time models still have to be small** (Render free tier = 512 MB RAM), so Project B (fine-tuned bge-small) stays the main lever.
  3. **Still no PyTorch locally, and ML/DL training still runs on Kaggle/Colab** (ADR-013): no CUDA on the M2, and it keeps the Mac clean.
  4. Keep the weekly cleanup. Keep "Download new updates when available" off during the project, and install macOS updates deliberately.
  5. New floor: stop and clean if free space drops below 20 GB.
- Revisit when: free space < 20 GB.

## ADR-014: Disk is down to ~15 GB after setup → tighter limits (amends ADR-012)
- Date: 2026-12-02 · Status: Superseded by ADR-015
- Context: after Day 1 installs, `df -h /` shows ~15 GB available (down from ~34 GB, ~19 GB used, more than estimated). Keeping ≥ 10 GB free for macOS leaves ~5 GB for the project.
- Decisions:
  1. Colima disk cap **8 GB** (recreate: `colima delete` → `colima start --cpu 2 --memory 4 --disk 8`). Expected real use is 2–3 GB.
  2. **Local models must be small** (each ≲ 200 MB): bge-small-en-v1.5, a small cross-encoder reranker, and our own fine-tuned bge-small (Project B). bge-m3-size models (2 GB+) are only for Kaggle experiments, never local or deployed.
  3. No optional GUI tools (DBeaver etc.). Use `psql` inside the container.
  4. Weekly cleanup is mandatory, and you stop and clean whenever free space is < 11 GB.
- Consequences: this matches the deployment limit anyway (the Render free tier has 512 MB RAM, so only small models can serve queries). Project B ("fine-tuned small model beats base model") becomes the main retrieval-quality lever instead of "use a bigger model", which is a better ML story.
- Revisit when: the space investigation frees ≥ 5 GB, or free space drops below 10 GB.

## ADR-013: All ML/DL training and experiments run on Kaggle / Colab, not the Mac
- Date: 2026-12-01 · Status: Accepted
- Context: I'm adding a hands-on ML/DL track (ML_DL_TRACK.md) with 4 applied models. PyTorch, datasets and checkpoints would use several GB, which conflicts with ADR-012, and the M2 has no CUDA GPU.
- Options: (A) PyTorch locally with Apple MPS: uses disk, slower training · (B) Kaggle as main + Colab for quick tests: free GPUs, 0 GB local · (C) paid cloud GPUs: breaks the ₹0 budget (ADR-002).
- Decision: B. Notebooks live in `ml/notebooks/` (committed with outputs). Trained models are stored as Kaggle Datasets or in Google Drive. Only small exported artifacts (ONNX models, result CSVs) come back to the Mac or the app.
- Data rule: only public or synthetic data on Kaggle/Colab (consistent with ADR-009).
- Consequences: training needs internet and is subject to GPU quotas, so plan longer training runs early in the week. A model enters NoticeDesk only through an ONNX export + an ADR showing it beats the baseline on the eval set.
- Revisit when: GPU quota blocks progress for more than 2 days.

## ADR-018: Corpus facts live in a manifest; document id = file hash
- Date: 2027-01-01
- Status: Proposed
- Context: PDFs don't reliably contain their link, type or date, and hand edits in the database get lost.
- Options considered: edit the database by hand (lost on re-run) / COALESCE (keeps wrong values) / CSV in Git (small manual step)
- Decision: corpus/manifest.csv holds source_url, doc_type and optional issued_on. Re-ingesting overwrites the database. id = SHA-256 of the file.
- Why: every citation has a link; changes show up in Git; the database can be rebuilt.
- Consequences: each new PDF needs a row; a re-issued PDF becomes a new document.
- Revisit when: the corpus passes ~200 files, or users upload their own.

