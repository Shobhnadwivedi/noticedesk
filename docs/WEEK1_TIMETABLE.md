# Week 1 Timetable — Foundations (Tue Dec 1 → Mon Dec 7, 2026)

**Week goal:** a GitHub repo where `docker compose up` starts a FastAPI app + Postgres (pgvector). The app can store parsed PDFs and call an LLM (Groq → Gemini fallback) that returns structured JSON. CI is green. You've solved ~20 DSA problems. On the ML/DL side, you've built a neural-network autograd engine from scratch (micrograd), rebuilt it in PyTorch, and done the Kaggle "Intro to ML" course. Full 12-week ML/DL plan: **ML_DL_TRACK.md**.

**Golden rule this week:** type the code yourself. Use Claude to explain, hint, review and debug, not to write your build tasks.

**Machine:** MacBook Air M2 (Apple silicon, arm64), ~34 GB free. Every command below is for macOS + zsh (the default Terminal shell).

---

## Storage budget (34 GB at start → ~15 GB after Day 1 setup → always keep ≥ 10 GB free for macOS)

> **Day 2 update:** solved. The missing ~10 GB was a staged macOS update; after installing it, **~55 GB is free**. ADR-015 replaces the emergency limits: Colima stays capped at 8 GB, local experiments with larger models (≤ 2–3 GB) are OK, deployed models stay small, training stays on Kaggle/Colab, and the new floor is 20 GB free.

Sizes are rough. Check your real numbers with `df -h /` and `du -sh <folder>`.

| Item | Approx. size | Notes |
|---|---|---|
| Xcode Command Line Tools | ~2–3 GB | Needed for git + compilers. Do NOT install full Xcode (~15 GB+) |
| Homebrew + git, uv, colima, docker CLI | ~1–2 GB | |
| VS Code + Claude Desktop | ~1–1.5 GB | |
| Colima VM disk (Docker images + Postgres data) | **capped at 8 GB** (was 15; see ADR-014) | Actual use ~2–3 GB for this project |
| Python 3.12 (via uv) + project packages | ~0.5–1 GB | No PyTorch (see ADR-012) |
| Embedding models (fastembed, ONNX) | ~0.1–0.4 GB | Small models only locally (bge-small, a small reranker, your fine-tuned bge-small). bge-m3-size models: Kaggle only (ADR-014) |
| PDFs / synthetic data | < 1 GB | |
| **Total, worst case** | **~20–24 GB** | Leaves ~10 GB free |

**Never install:** Anaconda, full Xcode, Ollama or local LLMs (4–8 GB each), PyTorch / CUDA stacks, Docker Desktop (Colima is lighter and has a disk cap).

**Weekly cleanup (Sunday LOG block, 2 min):**
`docker system prune -f && docker builder prune -f && uv cache clean && brew cleanup` → then check `df -h /`.

---

## Daily template (~10 hours)

| Time | Block | What it's for |
|---|---|---|
| 06:30–08:00 | **DSA** (90 min) | NeetCode 150, pattern by pattern |
| 09:00–11:00 | **LEARN** (120 min) | Tutorials / docs for today's build |
| 11:15–13:30 | **BUILD 1** (135 min) | Apply what you just learned |
| 14:30–17:00 | **BUILD 2** (150 min) | Finish today's feature + tests |
| 17:30–19:00 | **ML/DL** (90 min) | Hands-on ML + deep learning on Kaggle/Colab (see ML_DL_TRACK.md) |
| 21:30–22:00 | **LOG + REVISE** (30 min) | Update PROGRESS.md, commit + push, tell Claude what to remember, revise notes |

Adding ML/DL costs about 30 extra minutes a day versus the old plan. If you have college classes, move LEARN or BUILD 2 to the evening. **Never skip DSA, ML/DL or LOG**, because those are the habits that compound. If something has to give on a bad day, shorten BUILD 2.

**Note:** the LLM-theory videos from the old plan (3Blue1Brown transformers, Illustrated Transformer, the tokenizer video, "Deep Dive into LLMs") have moved to Weeks 3–4 of ML_DL_TRACK.md. You'll understand them much better after building neural nets yourself.

### How to do the DSA block, every day
1. Open the problem on **neetcode.io/practice** (NeetCode 150 list, which links to LeetCode).
2. **20 minutes** trying on your own, on paper first, then code.
3. Stuck? Ask Claude for a *pattern hint only*. Still stuck after 25 minutes total? Watch NeetCode's YouTube explanation (linked on the site).
4. Re-code it from memory without looking.
5. Write one line in a "DSA patterns" note: *problem → pattern → key trick*.

### The LOG block, every night (keeps Claude's memory intact)
1. In the NoticeDesk project chat, type **`handoff`** and paste the reply into `docs/PROGRESS.md`. Paste any ADR drafts into `docs/DECISIONS.md`.
2. `git add . && git commit -m "docs: day N log" && git push`. If you saved a learning notebook today, push `ml-dl-from-scratch` too.
3. In the project chat, say: *remember: <today's one key decision or mistake>* (skip if nothing new). No syncing needed: Claude reads the repo fresh each time.
4. 15 min of revision: reread your notes from today, then yesterday's (spaced repetition).

---

## Day 0 — Tonight (Mon Nov 30), 20 minutes
- [x] Created the `NoticeDesk` project (new Claude Projects: Threads / Context tabs).
- [x] Project settings (gear) → Memory → **Project instructions** → pasted the text from `CLAUDE_PROJECT_INSTRUCTIONS.md`.
- [x] Uploaded the docs to the **Context** tab temporarily (removed once the repo was connected).
- [ ] Sleep. The day starts at 06:30.

---

## Day 1 — Tue Dec 1: Toolchain + modern Python project

**DSA — Arrays & Hashing:** Contains Duplicate · Valid Anagram · Two Sum
→ Pattern: a hash set or hash map turns O(n²) into O(n).

**LEARN — Install everything on your Mac (go in this order):**
1. **Check free space first:** `df -h /` → write the number in PROGRESS.md.
2. **Xcode Command Line Tools** (gives you `git` and compilers): `xcode-select --install` → click Install. Only the small tools, not full Xcode.
3. **Homebrew** (Mac package manager): copy the one-line install command from **brew.sh** into Terminal. At the end it prints 2 lines starting with `echo ... >> ~/.zprofile`. **Run them**, or `brew` won't be found. Check with `brew --version`.
4. **Git setup:** `git config --global user.name "Your Name"` · `git config --global user.email "you@example.com"` · `git config --global init.defaultBranch main`
5. **GitHub:** create an account → add an SSH key. GitHub Docs: "Generating a new SSH key and adding it to the ssh-agent". **Choose the macOS tab**, which includes the `~/.ssh/config` + Keychain step. Test with `ssh -T git@github.com`.
6. **VS Code:** `brew install --cask visual-studio-code` → open it → Cmd+Shift+P → "Shell Command: Install 'code' command in PATH". Extensions: Python, Ruff, Docker, GitLens.
7. **uv** (Python + package manager): `brew install uv`. Then read **docs.astral.sh/uv** → "Getting started" and "Working on projects" (~30 min).
8. **Docker, the light way (Colima, not Docker Desktop):**
   - `brew install colima docker docker-compose`
   - Brew prints a note about adding `cliPluginsExtraDirs` to `~/.docker/config.json` so `docker compose` works. **Follow it exactly.**
   - Start the Linux VM with hard limits: `colima start --cpu 2 --memory 4 --disk 8`. If your Mac has 8 GB RAM, use `--memory 3`. (Already started it with `--disk 15`? Colima can't shrink a disk, so run `colima delete` then the command above. You lose nothing, since only hello-world is in there.)
   - Test: `docker run --rm hello-world`. Then `colima stop` whenever you're done for the day, to free RAM and battery.
   - Colima is open-source and free for all uses, including paid client work later.
9. **Claude Code:** download **Claude Desktop for Mac** → sign in with Pro → open the **Code** tab. Don't set an `ANTHROPIC_API_KEY` environment variable, or it bills the API instead of your plan.
10. Skim the **mypy "Type hints cheat sheet"** (mypy.readthedocs.io). You'll use type hints everywhere.
11. `df -h /` again → note how much the installs used.

**BUILD 1 — Create the repo:**
- [ ] `uv init noticedesk` → `cd noticedesk` → `uv python pin 3.12`
- [ ] `uv add fastapi uvicorn pydantic pypdf` and `uv add --dev ruff pytest`
- [ ] Create folders: `src/noticedesk/`, `tests/`, `docs/`, `data/` (put `data/` in `.gitignore`)
- [ ] Copy the memory files (PROJECT_CONTEXT, DECISIONS, PROGRESS, ML_DL_TRACK, CLAUDE_PROJECT_INSTRUCTIONS, this timetable) into `docs/`, and create a short `CLAUDE.md` at the repo root (repo rules only; the mentoring rules live in the project instructions).
- [ ] Create a GitHub repo `noticedesk` (public), push the first commit.
- [ ] Connect the repo to the Claude project: install the Claude GitHub App (github.com/apps/claude) on `noticedesk` only → Project settings → **Environment** → add `noticedesk` → delete the old uploaded copies from the **Context** tab.

**BUILD 2 — Python practice with tests:**
- [ ] Read **pytest "Get Started"** (docs.pytest.org), ~20 min.
- [ ] Write `src/noticedesk/text_utils.py` with type hints: `clean_text()` (collapse whitespace, strip page headers), `split_sentences()`, `approx_token_count()` (≈ words × 1.3).
- [ ] Write 6+ tests in `tests/test_text_utils.py`. Run `uv run pytest` and `uv run ruff check .`
- [ ] Weak Python spots? Use **CS50P** (cs50.harvard.edu/python; free lectures on YouTube) for the specific topic: Exceptions, Libraries, Unit Tests, File I/O.

**ML/DL (17:30–19:00) — Big picture + set up free GPUs:**
- [ ] Andrej Karpathy, **"[1hr Talk] Intro to Large Language Models"** (YouTube). Write 5 bullets: what an LLM *is*, pretraining vs fine-tuning, why it hallucinates.
- [ ] Create a **Kaggle** account → Settings → **verify your phone number** (needed for GPU + internet in notebooks). Sign in to **Google Colab** (colab.research.google.com).
- [ ] In a new Kaggle notebook, turn on the GPU accelerator → run `import torch; print(torch.__version__, torch.cuda.is_available())`. Should print `True`. This is where all your ML/DL code runs (ADR-013).
- [ ] Create a second public GitHub repo, **`ml-dl-from-scratch`** (ADR-016), with `notebooks/`, `drills/` and a `README.md` that has an empty index table: `| # | Topic | Notebook | Key takeaway | Source |`. All learning notebooks go here, not in noticedesk.

**Done when:** repo on GitHub, tests pass, ruff clean, repo added to the Claude project's Environment.

---

## Day 2 — Wed Dec 2: Git workflow + OOP + Pydantic + first PDF parsing

**DSA:** Group Anagrams · Top K Frequent Elements · Product of Array Except Self
→ Patterns: sorted-key hashing; bucket sort / heap; prefix and suffix products.

**LEARN:**
1. **learngitbranching.js.org**: "Introduction Sequence" (all levels) + "Push & Pull — Git Remotes" (first 4 levels), ~75 min.
2. freeCodeCamp **"Git and GitHub for Beginners – Crash Course"** (YouTube). Watch only the branching / pull request parts.
3. Corey Schafer **"Python OOP Tutorial"** parts 1–4 (YouTube): classes, class variables, classmethods/staticmethods, inheritance, ~60 min.
4. **Pydantic docs** (docs.pydantic.dev) → "Models" page: fields, validation, `model_dump()`, ~30 min.

**BUILD 1 — Get real data:**
- [ ] On **cbic-gst.gov.in**, open the GST circulars list and manually download **3 circular PDFs**. Pick ones that have a table or a long section. Save them in `data/raw/`.
- [ ] Open them and look: headers, footers, numbering, tables. Note in PROGRESS.md what looks hard to parse.

**BUILD 2 — First feature, done the proper way:**
- [ ] `git checkout -b feat/pdf-loader`
- [ ] `src/noticedesk/models.py`: Pydantic models `Document(id, title, source_url, doc_type, issued_on)` and `Page(document_id, page_number, text)`.
- [ ] `src/noticedesk/pdf_loader.py`: `load_pdf(path) -> tuple[Document, list[Page]]` using **pypdf**, and run `clean_text()` on each page.
- [ ] Tests with one small PDF in `tests/fixtures/`.
- [ ] Push the branch → open a **Pull Request** on GitHub → read your own diff → merge. Ask Claude: "Review this PR diff like a senior engineer" (paste the diff).

**ML/DL — ML fundamentals, by doing:**
- [ ] **StatQuest** (YouTube): "Machine Learning Fundamentals: Bias and Variance" + "Machine Learning Fundamentals: Cross Validation" (~15 min).
- [ ] **Kaggle Learn → "Intro to Machine Learning"**, lessons 1–4 *with the exercises* (how models work, basic data exploration, your first model, model validation). Type every line yourself.
- [ ] Notebook log: in your own words, why validation data must be separate from training data.

**Done when:** PR merged; `load_pdf()` works on all 3 circulars.

---

## Day 3 — Thu Dec 3: SQL + Postgres (with pgvector) in Docker

**DSA (SQL day):** LeetCode **"SQL 50"** study plan, first ~8 problems (Select + Basic Joins) + **Longest Consecutive Sequence** (hash set).

**LEARN:**
1. **sqlbolt.com**, lessons 1–18 (SELECT, WHERE, ORDER BY, JOINs, aggregates, GROUP BY/HAVING, INSERT/UPDATE/DELETE, CREATE/ALTER TABLE), ~2 h.
2. Backup if a concept doesn't click: freeCodeCamp **"SQL Tutorial – Full Database Course for Beginners"** (YouTube). Watch just that section.
3. Read about **primary keys, foreign keys and indexes**: postgresqltutorial.com.

**BUILD 1 — Postgres running:**
- [ ] `colima start` (if it isn't running) → `docker run --name nd-pg -e POSTGRES_PASSWORD=dev -p 5432:5432 -d pgvector/pgvector:pg16`. The image has a native arm64 build, so it runs fast on M2.
- [ ] Connect with `psql` inside the container (`docker exec -it nd-pg psql -U postgres`); nothing extra to install. Optional free GUI: `brew install --cask dbeaver-community` (~300 MB). Skip it if space is tight.
- [ ] Write `sql/001_init.sql`: tables `documents`, `pages` (foreign key to documents), with an index on `pages(document_id)`. Run `CREATE EXTENSION vector;` to confirm pgvector works.

**BUILD 2 — Python ↔ Postgres:**
- [ ] `uv add "psycopg[binary]" pydantic-settings`
- [ ] `src/noticedesk/db.py`: connection from settings (`DATABASE_URL` in `.env`; **`.env` goes in `.gitignore`**).
- [ ] `scripts/ingest_pdfs.py`: parse every PDF in `data/raw/` → insert documents + pages.
- [ ] Write 5 SQL queries by hand, e.g. pages per document, longest page, search pages with `ILIKE '%input tax credit%'`. Save them in `sql/queries.sql`.

**ML/DL — Overfitting + how to measure a classifier:**
- [ ] **Kaggle Learn "Intro to Machine Learning"**, lessons 5–7 + exercises (underfitting/overfitting, random forests, your first competition submission).
- [ ] **StatQuest**: "The Confusion Matrix", "Sensitivity and Specificity", "ROC and AUC, Clearly Explained!"
- [ ] **Experiment:** in the lesson-5 notebook, plot validation error vs `max_leaf_nodes` and find the sweet spot. Write one line on what overfitting looks like on that plot.

**Done when:** your 3 circulars are in Postgres and you can query them by hand.

---

## Day 4 — Fri Dec 4: FastAPI — your first real API

**DSA — Two Pointers:** Valid Palindrome · Two Sum II · 3Sum

**LEARN:**
1. MDN **"An overview of HTTP"** (developer.mozilla.org): methods, status codes, headers, JSON bodies, ~20 min.
2. **FastAPI official tutorial** (fastapi.tiangolo.com/tutorial). Do these sections and type every example: First Steps → Path Parameters → Query Parameters → Request Body → Response Model → Handling Errors → Dependencies (intro) → Request Files → Testing.

**BUILD 1 + 2 — API endpoints:**
- [ ] `src/noticedesk/api/main.py`:
  - `GET /health` → `{"status": "ok"}` (also checks the DB connection)
  - `GET /documents` → list of documents
  - `GET /documents/{id}` → document + page count (404 if missing)
  - `POST /documents/upload` → accepts a PDF (`UploadFile`), runs `load_pdf`, stores it, returns the document
- [ ] Use a FastAPI **dependency** for the DB connection.
- [ ] Tests with `TestClient` for all 4 endpoints (including the 404 case).
- [ ] Run `uv run uvicorn noticedesk.api.main:app --reload` → open **http://localhost:8000/docs** and try every endpoint in Swagger.
- [ ] Commit through a PR again.

**ML/DL — How neural networks learn (intuition + math):**
- [ ] **3Blue1Brown "Neural Networks"** series, Chapters 1–4: "But what is a neural network?", "Gradient descent, how neural networks learn", "Backpropagation, intuitively", "Backpropagation calculus" (~70 min).
- [ ] **On paper:** one neuron `y = w·x + b`, loss `(y − t)²`. Compute ∂loss/∂w and ∂loss/∂b by the chain rule for x=2, w=0.5, b=1, t=3. Then do one gradient-descent step with learning rate 0.1. Check the result with Claude.

**Done when:** you can upload a PDF in Swagger and see it in the DB.

---

## Day 5 — Sat Dec 5: LLM APIs, structured outputs and your LLM router

**DSA:** Container With Most Water · Trapping Rain Water (attempt, then watch the video) · re-solve Two Sum from memory.

**LEARN:**
1. Get **free API keys (no card)**: Groq at console.groq.com, Gemini at aistudio.google.com. Put them in `.env`, **never in code**.
2. Read **Groq docs**: Quickstart + "Rate limits" (note your model's RPM/RPD).
3. Read **Gemini API docs** (ai.google.dev/gemini-api/docs): Quickstart + "Structured output".
4. Read Anthropic's **prompt engineering overview** (docs.claude.com → Prompt engineering): be clear and direct, give examples, use XML tags, specify the output format. The ideas apply to every LLM.
5. Skim **Instructor** docs (python.useinstructor.com) → Getting started: Pydantic model in, validated object out.
6. Skim **tenacity** (retries with exponential backoff). Read the README examples.

**BUILD 1 — The router (your first ADR-backed design):**
- [ ] `src/noticedesk/llm/base.py`: an `LLMProvider` Protocol with `complete(messages, response_model=None) -> LLMResult` (text/object, tokens in/out, latency_ms, provider).
- [ ] `groq_provider.py`, `gemini_provider.py`.
- [ ] `router.py`: try Groq → on 429 / timeout / 5xx, retry with backoff (max 2), then fall back to Gemini.
- [ ] `llm_calls` table: log provider, model, tokens, latency, success/failure on every call.
- [ ] `llm_cache` table: key = sha256(model + prompt), so the same prompt returns the cached answer at zero cost.

**BUILD 2 — First structured extraction:**
- [ ] Write 3 fake notice texts by hand in `data/synthetic/` (e.g. "Intimation of discrepancy... difference in ITC between GSTR-3B and GSTR-2B for July 2025... reply within 30 days").
- [ ] Pydantic model `NoticeFields(form_type, section, tax_period, demand_amount, reply_due_date, issues: list[str])`.
- [ ] `POST /extract` → takes notice text → returns `NoticeFields` via the router.
- [ ] Tests: mock the providers (don't call the real API in tests). Test that fallback happens when Groq raises a 429.
- [ ] Ask Claude for an **ADR draft** on the router design and paste it into DECISIONS.md.

**ML/DL — Build an autograd engine from scratch (part 1):**
- [ ] Karpathy, **"The spelled-out intro to neural networks and backpropagation: building micrograd"** (YouTube, ~2.5 h total). Today: first ~80 min. **Code along in Colab**: the `Value` class, `+`/`*`/`tanh`, manual backprop, then `_backward` functions and the topological sort.
- [ ] Save it in Colab (it autosaves to your Drive) as `01_micrograd.ipynb` (finish tomorrow).

**Done when:** `/extract` works; killing Groq (bad key) still returns an answer from Gemini; calls appear in `llm_calls`.

---

## Day 6 — Sun Dec 6: Docker Compose + CI + weekly revision

**DSA:** **LeetCode Weekly Contest** (Sundays, usually 08:00 IST; check the time on leetcode.com/contest). Afterwards, re-solve 4 earlier problems from scratch on a timer: Two Sum, Group Anagrams, Product Except Self, 3Sum.

**LEARN:**
1. TechWorld with Nana, **"Docker Crash Course for Absolute Beginners"** (YouTube, ~1 h): images, containers, ports, volumes, Dockerfile, Compose.
2. **docs.docker.com → Get started**: containerise an app + Docker Compose sections.
3. **GitHub Actions Quickstart** (docs.github.com/actions).

**BUILD 1 — One-command startup:**
- [ ] `Dockerfile` for the API (python 3.12 slim base + uv; copy the lockfile first for layer caching). Add a `.dockerignore` (`.venv`, `data/`, `.git`, caches) so the image stays small. Check its size with `docker images`; target < 500 MB.
- [ ] `docker-compose.yml`: `api` + `db` (pgvector image, named volume, healthcheck); the API waits for the DB.
- [ ] `docker compose up --build` → Swagger works at localhost:8000/docs.

**BUILD 2 — CI + README:**
- [ ] `.github/workflows/ci.yml`: on push/PR, install uv → `ruff check` → `pytest` (with a postgres service container).
- [ ] Get the badge green.
- [ ] `README.md` v0: what NoticeDesk is (2 lines), how to run (`docker compose up`), current features, a link to `docs/DECISIONS.md`.

**ML/DL — micrograd (part 2): train your own neural net:**
- [ ] Finish the micrograd video: `Neuron` → `Layer` → `MLP` classes, loss, the training loop (forward → zero grads → backward → update).
- [ ] **Break it on purpose:** forget to zero the gradients, use a learning rate 10× too high, then 10× too low. Log what happens to the loss each time. Interviewers love these "what goes wrong" questions.
- [ ] Colab → File → *Save a copy in GitHub* → repo **ml-dl-from-scratch**, path `notebooks/01_micrograd.ipynb` (outputs included). Add row 1 to the README index.
- [ ] Bonus (5 min): Jay Alammar, **"The Illustrated Word2vec"**, for embedding intuition before tomorrow's build.

**Done when:** a fresh clone + `docker compose up` works; CI is green.

---

## Day 7 — Mon Dec 7: First embeddings experiment + week review

**DSA — Stack:** Valid Parentheses · Min Stack. Upsolve one contest problem you missed.

**LEARN:**
1. **sbert.net** → read only the intro pages "What are embeddings / semantic search" for the concepts (cosine similarity, bi-encoder vs cross-encoder). You won't install this library (it pulls in PyTorch, ~1–2 GB).
2. **FastEmbed** README (github.com/qdrant/fastembed): the library you will use. It runs the same BGE models through ONNX Runtime, is small and fast on the M2 CPU, and needs no PyTorch.
3. Hugging Face model cards for **BAAI/bge-small-en-v1.5** (384 dims, ~130 MB) and **BAAI/bge-m3** (1024 dims, ~2+ GB, multilingual). Note the sizes; that's why we start small.
4. pgvector README (github.com/pgvector/pgvector): `vector(n)` column, the `<=>` cosine distance operator, HNSW index.

**BUILD 1 + 2 — Baseline semantic search:**
- [ ] `uv add fastembed`
- [ ] Create the model with an explicit cache folder so it downloads once and you can see its size: `TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir="~/.cache/fastembed")`. Expand the `~` with `os.path.expanduser`.
- [ ] Add a `chunks` table: `id, page_id, text, embedding vector(384)`. For now, one chunk per page (naive on purpose).
- [ ] `scripts/embed.py`: embed every page with **bge-small-en-v1.5** → store. Time it and note pages/second on your M2.
- [ ] `scripts/search.py "question"` → embed the question → `ORDER BY embedding <=> :q LIMIT 5`.
- [ ] Write **10 questions** whose answers you know are in your 3 circulars. Record how many come back in the top 5. **This is your first baseline number.** Write it in PROGRESS.md; next week you'll beat it.
- [ ] Note the failures (e.g. tables, page-sized chunks too big). These are next week's problems to solve.

**ML/DL — From your engine to PyTorch:**
- [ ] **PyTorch "Learn the Basics"** tutorial (pytorch.org/tutorials), on Kaggle GPU: Tensors → Datasets & DataLoaders → Build the Neural Network → Automatic Differentiation → Optimization Loop.
- [ ] **Rebuild your micrograd MLP in PyTorch**: same architecture, trained on `sklearn.datasets.make_moons`. Plot the decision boundary. Note what `loss.backward()` and `optimizer.step()` do, in terms of your own micrograd code.
- [ ] Kaggle → File → *Download notebook* → move it to **ml-dl-from-scratch** `notebooks/02_pytorch_basics.ipynb` → commit + push. Add row 2 to the README index.

**WEEK REVIEW (21:00–22:00, replaces normal LOG):**
- [ ] Without notes, write a 1-page **"How a neural network learns"** (neuron → loss → gradient → chain rule/backprop → gradient descent step → overfitting and how validation catches it) plus 5 bullets from the "Intro to LLMs" talk. Ask Claude to grade it harshly.
- [ ] Run the weekly cleanup command (top of this file) and record `df -h /` in PROGRESS.md.
- [ ] Update the "Current status" section of PROJECT_CONTEXT.md. Commit and push.
- [ ] In the project chat: *"Week 1 is done. Read docs/PROGRESS.md, docs/WEEK1_TIMETABLE.md and docs/DECISIONS.md from the noticedesk repo and make my Week 2 timetable in the same format."*

---

## End-of-week checklist
- [ ] Repo public, CI green, `docker compose up` works from a fresh clone
- [ ] Free disk still ≥ 10 GB (`df -h /`)
- [ ] Endpoints: /health, /documents, /documents/{id}, /documents/upload, /extract
- [ ] LLM router with retry + fallback + cache + call logging
- [ ] Baseline retrieval number recorded (x / 10 in top 5)
- [ ] ~20 DSA problems + 8 SQL problems, all logged with patterns
- [ ] 7 PROGRESS entries, router ADR added
- [ ] ML/DL: Kaggle "Intro to ML" finished; `01_micrograd.ipynb` + `02_pytorch_basics.ipynb` in **ml-dl-from-scratch**, README index has 2 rows, and both repos are pinned on your GitHub profile
- [ ] I can explain without notes: pretraining vs fine-tuning, why LLMs hallucinate, train/validation split, overfitting, precision/recall/ROC-AUC, gradient descent, backpropagation (chain rule), what a REST API is, what a Docker container is, what a foreign key and an index are
