# ML + Deep Learning Track — learn by building (12 weeks, 90 min/day)

> Runs in parallel with the NoticeDesk build, in the daily **ML/DL block (17:30–19:00)**.
> Rule: **from scratch first, then the library.** You implement it by hand once (NumPy/PyTorch) so you understand it, then use the professional tool (scikit-learn / Hugging Face) for real work.
> Every phase ends with a model that goes **into NoticeDesk** with measured results, so this is resume material, not just coursework.

## Where the code runs (ADR-013)
- **All ML/DL notebooks run on Kaggle or Google Colab, never on the Mac.** PyTorch + datasets + checkpoints would use 3–10 GB of your disk. On Kaggle/Colab it costs ₹0 and 0 GB.
- **Kaggle** = main training place: free GPUs with a weekly quota (see your Kaggle settings; you must verify your phone number to unlock GPU), saved notebook versions, datasets you can upload. **Colab** = quick experiments.
- Save trained models to a Kaggle Dataset or Google Drive. Bring back to the Mac only small exported files (ONNX models, result CSVs).
## Two repos (ADR-016)
| Repo | What goes in it | Rule of thumb |
|---|---|---|
| **`ml-dl-from-scratch`** (new, public, pinned on GitHub) | Learning practice: micrograd, PyTorch basics, NumPy logistic regression, makemore, GPT from scratch, HF course exercises, interview drills | *Practice* → here |
| **`noticedesk`** → `ml/` folder | Applied projects A–D: notebooks, results tables, exported models (via Kaggle Dataset or Releases, not git) | *Makes NoticeDesk better, or decided something about it* → here |

`ml-dl-from-scratch` layout:
```
ml-dl-from-scratch/
├── README.md        # index table: # | topic | notebook | one-line takeaway | source (video/course)
├── notebooks/       # 01_micrograd.ipynb, 02_pytorch_basics.ipynb, 03_logreg_numpy.ipynb, ...
└── drills/          # Weeks 10–12: plain .py from-scratch implementations + pytest tests
```
- Keep notebook **outputs** (plots, losses) so results are visible on GitHub.
- Getting notebooks into git: in **Colab**, File → *Save a copy in GitHub* (pick the repo + path). In **Kaggle**, File → *Download notebook*, then move it into `notebooks/` and commit from your Mac.
- Kaggle Learn exercises stay on Kaggle. Link your completed courses/certificates in the README instead of copying them.
- The plan itself (this file) stays in `noticedesk/docs/`, so your Claude Project sees it.

## The 4 applied projects (these go on your resume)
| # | Project | What it proves | Ends up in NoticeDesk as |
|---|---|---|---|
| **A** | **Notice-type classifier**: TF-IDF + Logistic Regression → fine-tuned small transformer → compared with LLM zero-shot on accuracy, latency and cost | Classical ML, fine-tuning, honest evaluation, cost thinking | The Intake agent's router: a cheap model decides the notice type before any LLM call |
| **B** | **Fine-tuned embedding model**: bge-small fine-tuned on GST (question, chunk) pairs with hard negatives → recall@5 before vs after → exported to ONNX | Contrastive learning, retrieval metrics, deployment | Your retriever, if it beats the base model (decided in an ADR) |
| **C** | **Field-extraction model**: token classification (NER) for amount, section, period and due date vs LLM extraction | Sequence labelling, the right-sized-model argument | A fast, free first pass; the LLM is used only on low-confidence cases |
| **D** (stretch) | **LoRA fine-tune of a ~1B open LLM** (Unsloth notebook on Colab/Kaggle) for structured JSON extraction, compared with Groq | PEFT/LoRA, quantisation, LLM fine-tuning trade-offs | A write-up + comparison table (not deployed; too big for free hosting) |

Example resume bullet you're working towards: *"Fine-tuned a 33M-param encoder for notice classification: 0.96 macro-F1 at 12 ms/doc vs 0.93 for zero-shot LLM at 900 ms, at ₹0 inference cost."* (Your real numbers go here.)

---

## Week-by-week

### Week 1 (Dec 1–7) — ML fundamentals by doing + neural nets from scratch
- Karpathy **"[1hr Talk] Intro to Large Language Models"** (big picture).
- **Kaggle Learn: "Intro to Machine Learning"** (all lessons, do the exercises in Kaggle). Concepts: train/validation split, decision trees, under/overfitting, random forests.
- **StatQuest** (Josh Starmer, YouTube): Bias & Variance · Cross Validation · Confusion Matrix · ROC and AUC.
- **3Blue1Brown "Neural Networks"** Chapters 1–4 (what a neural network is, gradient descent, backpropagation intuition + calculus).
- Karpathy **"The spelled-out intro to neural networks and backpropagation: building micrograd"**: code along in Colab and build an autograd engine from scratch.
- **PyTorch "Learn the Basics"** tutorial (pytorch.org/tutorials): rebuild your micrograd MLP in PyTorch.
- ✅ Output (**ml-dl-from-scratch**): `notebooks/01_micrograd.ipynb`, `notebooks/02_pytorch_basics.ipynb`, README index started

### Week 2 — Classical ML properly + Project A (baseline)
- **Kaggle Learn: "Intermediate Machine Learning"**: missing values, categorical variables, **pipelines**, cross-validation, XGBoost, data leakage.
- **scikit-learn User Guide**: "Working with text data" tutorial (CountVectorizer/TF-IDF → classifier), plus the model-evaluation pages.
- **From scratch in NumPy**: logistic regression with gradient descent (a common interview task). Compare with sklearn's.
- **Project A v1:** your synthetic-notice generator (Week 2 build) → ~1,000 labelled notices → TF-IDF + LogisticRegression pipeline, stratified split, 5-fold cross-validation, confusion matrix, macro-F1. Look at the errors one by one.
- ✅ Output: **ml-dl-from-scratch** → `notebooks/03_logreg_numpy.ipynb` · **noticedesk** → `ml/notebooks/10_notice_classifier_baseline.ipynb`

### Week 3 — Language modelling: from bigrams to a GPT you wrote yourself
- Karpathy **"Neural Networks: Zero to Hero"**: *makemore* Part 1 (bigram) → Part 2 (MLP) → Part 3 (activations, gradients, BatchNorm). Code along on Kaggle GPU.
- Karpathy **"Let's build GPT: from scratch, in code, spelled out"**: build a transformer and train it on a text corpus. (Fun option: train on GST circular text.)
- **3Blue1Brown Deep Learning Chapter 5 (Transformers) + Chapter 6 (Attention)**, and **Jay Alammar "The Illustrated Transformer"**. Watch or read these *after* coding, so they connect.
- ✅ Output (**ml-dl-from-scratch**): `notebooks/04_makemore.ipynb`, `notebooks/05_gpt_from_scratch.ipynb` (with a sample of generated text)

### Week 4 — The Hugging Face ecosystem + Project A v2 (fine-tuning)
- **Hugging Face LLM Course** (huggingface.co/learn), chapters 1–3: pipelines, tokenizers, models, fine-tuning with `Trainer`, the `datasets` library.
- Karpathy **"Let's build the GPT Tokenizer"** (the BPE part) + **"Deep Dive into LLMs like ChatGPT"** (pretraining → post-training → hallucinations → tool use).
- **Project A v2:** fine-tune a small encoder (a DistilBERT-size model) on your notices using a Kaggle GPU → compare 3 ways in one table: TF-IDF+LR / fine-tuned encoder / LLM zero-shot via your router — macro-F1, latency per doc, ₹ per 1,000 docs. Export the winner to ONNX if it's the encoder.
- ✅ Output (**noticedesk**): `ml/notebooks/11_notice_classifier_finetune.ipynb`, comparison table in `ml/README.md`, ADR for which classifier the Intake agent uses. HF course exercises → **ml-dl-from-scratch** `notebooks/06_hf_course.ipynb`

### Week 5 — Embeddings and contrastive learning + Project B
- **Sentence Transformers docs (sbert.net)**: "Training Overview", loss functions (MultipleNegativesRankingLoss), hard negatives, the Information Retrieval evaluator.
- Read: what contrastive learning is (in-batch negatives, temperature). Jay Alammar "The Illustrated Word2vec" for intuition.
- **Project B:** build (question, positive chunk) pairs from your eval-question generation (Week 4 build) → mine hard negatives with BM25 → fine-tune bge-small on Kaggle → measure **recall@5 / MRR on a held-out set never used for training** (base vs fine-tuned) → export to ONNX.
- ✅ Output: `12_embedding_finetune.ipynb`

### Week 6 — Rerankers + evaluation like a scientist
- Cross-encoders vs bi-encoders (sbert.net cross-encoder pages); how rerankers are trained.
- Evaluation rigour: bootstrap confidence intervals on your metrics, avoiding test-set leakage, error analysis by category.
- **Project B v2:** plug the fine-tuned embeddings + reranker into NoticeDesk's retrieval eval → keep the model only if the gain holds up (ADR). Note: the FastEmbed runtime needs the ONNX export; if it doesn't load cleanly, run it with ONNX Runtime directly (new ADR).
- ✅ Output: `13_retrieval_ablation.ipynb` (table: base / +fine-tuned / +reranker / +both)

### Week 7 — Sequence labelling + efficient deep learning
- HF LLM Course: **token classification** (NER) chapter.
- Efficiency theory: quantisation (int8/4-bit), ONNX export, distillation, KV cache, batching. These are common interview topics.
- **Project C:** generate token-labelled notices from your generator (you know where every field is, so the labels are free) → fine-tune a token-classification model → compare with LLM extraction on exact-match per field.
- ✅ Output: `14_field_ner.ipynb`

### Week 8 — LoRA / QLoRA + Project D (stretch)
- **Hugging Face PEFT docs** (LoRA conceptual guide) + skim the LoRA paper (abstract, method figure, results).
- **Unsloth** free Colab/Kaggle notebooks: QLoRA fine-tune a ~1B instruct model on (notice text → JSON fields) pairs.
- Compare with Groq's model on your Project C test set: accuracy, JSON validity rate, latency.
- If you're behind on the main build, **skip Project D**. A–C are enough.
- ✅ Output: `15_lora_extraction.ipynb`

### Week 9 — Write-up
- **noticedesk** `ml/README.md`: one table per project (A–D), what failed, what you'd try next.
- **ml-dl-from-scratch** `README.md`: finish the index table and add a 3-line intro at the top ("what I built from scratch and why"). Pin both repos on your GitHub profile.
- Blog post: *"When a 33M-parameter model beat an LLM for GST notice triage"* (or whatever your numbers actually say).

### Weeks 10–12 — Interview hardening
Implement each one **from scratch in 20–30 min without notes** (common in AI/ML interviews), as plain `.py` files with a small pytest test each in **ml-dl-from-scratch/drills/**:
- Linear + logistic regression (NumPy, gradient descent) · k-means · softmax + cross-entropy
- A 2-layer MLP training loop in PyTorch · scaled dot-product attention + multi-head attention module
- Cosine similarity top-k search · BM25 scoring · precision/recall/F1 and recall@k / MRR

Explain on a whiteboard: backprop through one neuron, why attention is O(n²), BatchNorm vs LayerNorm, overfitting fixes, class imbalance, bias–variance, how LoRA reduces trainable parameters, why fine-tuning can't add fresh knowledge as well as RAG can.

Free references for revision: **Dive into Deep Learning** (d2l.ai), Aurélien Géron's free notebooks on GitHub (`ageron/handson-ml3`), Sebastian Raschka's `LLMs-from-scratch` repo, Stanford **CS229 / CS224N** lectures on YouTube for any concept that still feels shaky.

---

## Daily method for the ML/DL block
1. **Watch or read** (≤ 40 min). Pause and predict what comes next.
2. **Code along**, typing everything. Then **break it on purpose**: change the learning rate, remove a layer, shuffle the labels. Note what happens.
3. **One-line notebook log**: what you changed → what happened → why.
4. Ask Claude for **2 quiz questions** on today's topic. Answer them without notes.
