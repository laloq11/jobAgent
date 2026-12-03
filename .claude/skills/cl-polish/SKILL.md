---
name: cl-polish
description: Polish the cover / motivation letter I wrote myself in a draft folder - fix errors and trim to one page with as few changes as possible, show every change, build the PDF. Use when I run /cl-polish or ask to correct my own letter.
disable-model-invocation: true
argument-hint: "<draft folder>"
---

# /cl-polish — light-touch polish of my own letter

`<personal>` = `personal_dir` in `data/profile/paths.yaml` (file or key missing → `data`). It holds `info/`, `applications/` and `seen.db`; everything else stays in `data/`.

I wrote this letter myself, on purpose: it has to read like me. Your job is an editor's proofread, not a rewrite.

## 1. Read
- `<folder>/cl_<slug>.tex` (my text), `<folder>/cl_brief.md` (plan and requirements), first line of `<folder>/questions.md` (page_id, url).
- `<personal>/info/me_ai_master.md` §0–§14 — only to check facts, never as a source for new text.
- `.claude/skills/humanizer/SKILL.md` if it exists (a local skill, not part of this repo) — only as a checklist of AI-sounding patterns for step 4. If it does not exist, skip that check and say so in the report.

## 2. Is it written?
If any `WRITE HERE` is left or a paragraph block is empty: list which paragraphs are missing and stop. Do not fill them.

## 3. Keep my version
Before any edit, copy the current file to `<folder>/versions/cl_<slug>.<YYYYMMDD-HHMM>.tex` (create `versions/`). Never delete files there.

## 4. Check and edit
**Allowed (apply directly):**
- spelling, grammar, punctuation, capitalisation, LaTeX escapes (`%`, `&`, `\times`, quotes)
- a word that is clearly wrong (wrong preposition, false friend, wrong tense)
- small cuts only if the PDF is over one page: filler words, doubled words, the shortest possible change first

**Not allowed:**
- new sentences, new claims, new facts, new adjectives that sell
- reordering sentences or paragraphs
- changing my tone, my word choice when it is correct, or my sentence length
- "improving" a sentence that is already correct

**Flag only (never fix), in the report:**
- facts that contradict `me_ai_master.md` or are not in it (incl. the fixed wording rules and scope limits there)
- requirements from `cl_brief.md` → "What the posting asks for" that no paragraph answers
- AI-sounding patterns in my own text (quote the phrase + pattern name, from the humanizer checklist if present); I decide
- anything still over one page after small cuts: name the longest paragraph and stop; do not cut sentences

Keep the `% written-by: me` line and the `% P<n>` comments.

## 5. Build
```
python3 -m jobs_agent.scripts.build_pdf <folder>/cl_<slug>.tex --pages 1
```
`ok` fails on compile errors, more than one page, or Overfull boxes. Underfull boxes are warnings only: mention them in the report, do not edit my text for them.

## 6. Report in chat
- Table of **every** change: paragraph | before | after | why (spelling / grammar / wrong word / fit page). If more than ~10% of the words changed, say so first.
- Flags (facts, uncovered requirements, AI patterns, length).
- Build result.
Then wait: I may answer "undo change 3", "keep my sentence in P2", or edit the file and run `/cl-polish` again (new version saved again in step 3).

## 7. Notion
- Build `ok` and no fact flags → `python3 -m jobs_agent.scripts.update_row <page_id> --status needs_final_review --cl-path <folder>/build/cl_<slug>.pdf --todo "letter polished: check changes, then ready_to_submit"`
- Otherwise keep `write_letter` and set `--todo` to the open flags in one line.
