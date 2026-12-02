# Progress Log

> Add one entry per day, newest at the TOP. Takes 10 minutes. Paste Claude's "handoff" block here.

## Entry template
```
### Day N — <date>
- Done:
- Blocked / confused by:
- Learned (3 bullets, in my own words):
- DSA solved (name + pattern):
- Decisions made (→ ADR numbers):
- Tomorrow's first task:
```

---

### Day 2 — 2026-12-02 (Wed) — disk update
- Space investigation: dev tools = ~8.4 GB (normal). The missing ~10 GB was a staged macOS update (MSUPrepareUpdate snapshot). Installed the update → **~55 GB free**.
- Decisions made: ADR-015 (supersedes ADR-014). ADR-016: learning notebooks → separate repo `ml-dl-from-scratch`; applied Projects A–D stay in `noticedesk/ml/`.

### Day 1 — 2026-12-01 (Tue)
- Done: all 11 LEARN setup steps (Xcode CLT, Homebrew, git, GitHub SSH, VS Code, uv, Colima + docker, Claude Desktop/Code).
- Disk: ~34 GB before → **~15 GB after** (~19 GB used, ~2× the estimate) → ADR-014.
- To do first thing on Day 2 (15 min): find where the space went:
  1. `ls -d /Applications/Xcode.app` (full Xcode by mistake? ~12 GB+) and `xcode-select -p` (should print /Library/Developer/CommandLineTools)
  2. `du -sh /Library/Developer/CommandLineTools ~/Library/Caches/Homebrew "$(brew --prefix)" ~/.colima ~/.lima ~/Library/Caches/colima ~/.cache/uv ~/.local/share/uv /Applications/Claude.app "/Applications/Visual Studio Code.app" 2>/dev/null`
  3. `brew list | grep -iE "qemu|lima"` and `tmutil listlocalsnapshots /`
  4. Cleanup: `brew cleanup --prune=all && brew autoremove`, then recreate Colima with `--disk 8`
  5. `df -h /` again → write the number here: ___ GB

### Day 1 prep — 2026-12-01 (Tue)
- Decisions made: ADR-012 (Mac M2 + 34 GB disk → Colima with a 15 GB disk cap, FastEmbed instead of PyTorch, no local LLMs, Docling deferred). ADR-004 and ADR-011 updated.
- Free disk before installs: ___ GB (fill in from `df -h /`)
- Added the hands-on ML/DL track (ML_DL_TRACK.md, 90 min/day, 4 applied models A–D) + ADR-013 (training on Kaggle/Colab). LLM-theory videos moved to ML/DL Weeks 3–4.

### Day 0 — 2026-11-30 (Mon)
- Done: finalised the 12-week plan, project (NoticeDesk), ₹0 stack, and the memory system.
- Decisions made: ADR-001 → ADR-011.
- Tomorrow's first task: install the toolchain (Day 1, LEARN block).
