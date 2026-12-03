# jobAgent

A job and PhD search pipeline for one person. Python fetches postings from public job APIs, filters
and dedupes them and stores them in a Notion database. [Claude Code](https://code.claude.com/docs/en/overview)
scores them against your profile, tailors a two-page LaTeX CV and prepares a plan for the cover letter.
**You write the letter yourself**; Claude only proofreads it. You review and apply by hand. Nothing is
submitted automatically and nothing runs on a timer.

No LLM API calls in Python: scoring and drafting run inside Claude Code (your Claude subscription).

**Who this is for**: you already use Claude Code (paid plan), your CV is in LaTeX, and you have a Notion account. Job sources focus on Germany / EU / UK, and the example keywords are tuned for engineering and simulation roles; other countries or fields need your own searches and keywords.

Contents: [0. Setup](#0-setup) · [Privacy](#privacy) · [Industry or PhD](#industry-or-phd-track-a--b) · [Where applications live](#where-applications-live) · [1. Every session](#1-every-session) ·
[2. After a run](#2-after-a-run-case-by-case) · [3. Iterating on the CV](#3-iterating-on-the-cv-with-claude-code) ·
[4. Writing the letter](#4-writing-the-letter) · [5. Cheat sheet](#5-cheat-sheet) · [6. How the agent improves](#6-how-the-agent-improves)

Agent-facing reference (sources, adapters, Notion schema): [`newusers.md`](newusers.md).

# 0. Setup

Needs: Docker, VS Code with the Dev Containers extension, a Notion account, a Claude subscription.

**On the host, once:**
```bash
git clone https://github.com/laloq11/jobAgent.git && cd jobAgent
```
```bash
cp .env.example .env
```
```bash
mkdir -p ~/.claude ~/.ssh && touch ~/.claude.json
```
The devcontainer mounts these three paths (Claude Code login, SSH keys for `git push`) and reads `.env`;
it does not start if one is missing.

**Notion:** duplicate the [Notion template](https://app.notion.com/p/6040006209cd827db8e6811839ea7e83?v=a700006209cd837199a908d6dea8e8c3&source=copy_link) into your workspace (or create a database with
the properties listed in [`newusers.md` → "What do I need from Notion"](newusers.md#what-do-i-need-from-notion)), create an
integration at [notion.so/my-integrations](https://www.notion.so/my-integrations), connect it to the
database, and put `NOTION_TOKEN` and `NOTION_DB_ID` into `.env`. Optional keys (Adzuna, SMTP for the
digest email) are explained in `.env.example`.

**In VS Code:** `Dev Containers: Reopen in Container`. Then, inside the container:
```bash
python3 -m jobs_agent.scripts.init_user
```
This creates your private, git-ignored `data/` folder from the examples and turns on the privacy
pre-commit hook. Then fill in:

| File | What |
|---|---|
| `data/private_patterns.txt` | Strings that must never be committed: your name, email, phone, student id |
| `data/info/me_ai_master.md` | Your profile: the only source of facts for scoring and drafting (template with §0–§15) |
| `data/info/cv_industry.tex`, `cv_academic.tex`, `letter_template.tex` | Your CV and letter layouts (fictional examples to replace) |
| `data/profile/*.yaml` | What to search for: keywords, locations, companies, feeds ([settings](#settings)) |

Check everything (files, LaTeX, Notion access and column types, and skill commands without a [permission rule](#permission-prompts)):
```bash
python3 -m jobs_agent.scripts.setup_check
```
```bash
python3 -m jobs_agent.scripts.run_ingest --dry-run
```
`--dry-run` fetches for real but writes nothing. Then start `claude`, log in once, and run `/jobs`.

# Privacy

Everything personal stays in `data/` and `logs/`, both git-ignored: profile, CVs, drafts, search
config, URL cache, posting texts. `.githooks/pre-commit` (enabled by `init_user`) refuses a commit that
stages anything under `data/` or `logs/`, a `.env`, a PDF / Word / image / `.db` file, or an added line
containing a string from `data/private_patterns.txt`. `git commit --no-verify` skips the hook, so
don't use it here.

## Personal folder in its own repo (optional)

`info/`, `applications/` and `seen.db` are read from `data/` by default. To track them in a private
repo of your own (e.g. as a git submodule), point the pipeline there in `data/profile/paths.yaml`:
```yaml
personal_dir: myPersonalRepo/data   # holds info/, applications/, seen.db
```
Everything else (`data/profile/`, `data/manual/`, `data/descriptions/`, ...) stays in `data/`.
`python3 -m jobs_agent.core.paths` prints the folders in use; the pre-commit hook also blocks files under
`personal_dir`. In the docs and skills, `data/info/`, `data/applications/` and `data/seen.db` then mean
the same folders under `personal_dir` (the skills write it as `<personal>`).
The rules in `.claude/settings.json` name `data/...`, so repeat the write rules for the new folder in
`.claude/settings.local.json`:
```json
{
  "permissions": {
    "allow": [
      "Read(myPersonalRepo/data/**)",
      "Write(myPersonalRepo/data/applications/00_drafts/**)",
      "Edit(myPersonalRepo/data/applications/00_drafts/**)",
      "Write(myPersonalRepo/data/info/build/**)",
      "Edit(myPersonalRepo/data/info/build/**)",
      "Write(myPersonalRepo/data/info/application_patterns.md)",
      "Write(myPersonalRepo/data/info/cl_paragraph_bank.md)"
    ],
    "ask": [
      "Edit(myPersonalRepo/data/info/me_ai_master.md)",
      "Write(myPersonalRepo/data/info/me_ai_master.md)"
    ]
  }
}
```

# Industry or PhD (Track A / B)

Every posting is one of two tracks, defined in `data/info/me_ai_master.md` §0:

| | Track A — Industry | Track B — PhD / academia |
|---|---|---|
| When | everything else | the posting says PhD, doctoral, Promotion, or research assistant at a university chair / institute (unclear → Claude asks) |
| Scored against | `me_ai_master.md` | `data/profile/phd.yaml` (topics, contract, location) |
| CV template | `data/info/cv_industry.tex` | `data/info/cv_academic.tex` |
| Letter | cover letter, about the company and role | motivation letter, about the group and its research |

To use another file as a track's CV template, set it in `data/profile/paths.yaml`; it overrides the §0 row:
```yaml
cv_template:
  A: data/info/my_cv_2026.tex   # path from the repo root
  B: data/info/my_cv_phd.tex
```

Only applying to industry? Delete Track B in §0 and ignore `phd.yaml`.

Two more terms from `me_ai_master.md` used below: **role families** (§3) are your own 2–3 kinds of job
(e.g. software, thermal / CFD, research), used for scoring and for what the CV puts first; the
**headline** options (§13) are the one-line positioning at the top of the CV.

# Where applications live

Everything is under `data/applications/` (private, git-ignored):

| Folder | Who writes there | Rules |
|---|---|---|
| `00_drafts/<date>_<company>_<role>/` | the pipeline (`/jobs`, `/cv-tailoring`) and you (the letter) | Keep it here while the row is `write_letter` or `needs_final_review`: Notion `cv_path` / `cover_letter_path` point into it, and the email flags missing files for those statuses |
| any other folder, e.g. `phd/`, `industry/`, `2026/`, `archive/` | you | Your own archive, organised however you like. Move or rename folders at any time, also between tracks |

- **Past applications** (written before you used this repo): copy each one into its own folder anywhere
  under `data/applications/`, with the CV as `cv_*.tex` / `CV_*.tex` and the letter as `cl_*.tex`,
  `CL_*.tex` or `CoverLetter*.tex`.
- **Moving after you applied** is safe: once a row is `submitted`, nothing checks its paths any more.
  Moving a folder that is still `write_letter` / `needs_final_review` → update `cv_path` in Notion.
- **Folder names don't matter to the pipeline.** `/learn-applications` scans all of `data/applications/`
  and weights applications by file date (recent = closer to your current profile). To weight by folder
  instead, create `data/info/application_folders.md`, one line per folder, e.g.:
  ```
  phd/        high   (Track B examples)
  industry/   high
  archive/    low    (student-era applications)
  ```

# 1. Every session

| Where | Command | What it does |
|---|---|---|
| Host | VS Code → `Dev Containers: Reopen in Container` | Start the devcontainer |
| Container | `claude` | Start Claude Code in the repo |
| Claude Code | `/jobs` | Full run: ingest → close expired → score → draft → report + email |
| Claude Code | `/jobs --skip-ingest` | Same without fetching new postings (score + draft what is in Notion) |
| Claude Code | `/jobs --no-drafts` | Ingest + score only, no CV / letter brief |
| Claude Code | `/cl-polish <draft folder>` | After you wrote the letter: light proofread + PDF (section 4) |
| Claude Code | `/jobs --phd-search` | Also run the PhD web search (uses subscription usage, at most once per 7 days; guide: `jobs_agent/websearch/README.md`) |

Then: read the email and go through Notion with section 2. The email has, top to bottom:
1. **Run report** (Claude): what was checked, why the scores, what you need to decide.
2. **Your todos (whole pipeline)**: letters to write, drafts to review, postings to decide, failed drafts, applications to send, applications without answer for 14+ days.
3. **Backlog**: unscored rows left and how many more `/jobs` runs that takes; `approved_draft` rows waiting for a draft.
4. **Missing files**: drafts in Notion whose CV PDF (or, after `/cl-polish`, letter PDF) is not on disk.
5. **Jobs from this run**: table with posting and Notion links.

The subject line sums it up: `N letter(s) to write · N draft(s) to review · N to decide · N unscored left`.

# 2. After a run: case by case

Work top to bottom. "Next run" = the next `/jobs` or `/jobs --skip-ingest`.

### Before any draft exists

| Case | In Notion | Then |
|---|---|---|
| `needs_review` (score 5–6) and you want it | Status → `approved_draft` | Drafted next run. Want it now: `/cv-tailoring <Notion page id>` |
| `needs_review` and you don't want it | Status → `low_fit` | Nothing. It is never drafted |
| `approved_draft` (score ≥ 7) but you don't want it | Status → `low_fit` **before the next run** | Only `approved_draft` rows are drafted |
| `low_fit` but you actually want it | Status → `approved_draft` | Drafted next run |
| Never this company again | Status → `low_fit` | Add the name to `data/profile/ignore_companies.yaml` with a comment why. Its other open rows become `ignore` at the next run |
| Never this kind of job (e.g. a title word) | Status → `low_fit` | Add the word to `block:` in `data/profile/filter.yaml`. Matches title + start of description, so use words that only appear in titles |
| Posting is gone / expired | Status → `closed` | Nothing (the next run also closes rows older than 60 days) |
| Found a job yourself (LinkedIn, company site) | Nothing, or a row with Source `manual` | Save the posting as a text file in `data/manual/`, or paste it into the row's Notes → see "A job you found yourself" below |
| Scores keep being wrong in the same way | Change the status by hand | Tell Claude the pattern ("rates X too high") so the rubric in `.claude/skills/jobs/SKILL.md` or `phd.yaml` gets fixed |

### A job you found yourself

Keep the posting text out of Notion: every scoring run would send it to Claude again. Two ways, same result:

1. **Text file** (preferred): save the posting as `data/manual/<company>_<role>.txt`, e.g.
   `data/manual/acme_thermal-design-engineer.txt`. Free text; paste the page as it is, and keep the
   **posting link** in it (best on the first line). No Notion row needed.
   Keep the name short: company 1–2 words, role up to 3 words, lowercase, `-` between words,
   `_` between company and role. The full job title belongs in the text (first line after the link),
   which is also what the matching reads. Names the pipeline creates follow the same rule
   (max 15 + 25 characters, legal forms like GmbH dropped).
2. **Notion row**: add a row with Source `manual` and paste the text into **Notes**.

At the next `/jobs` (step 0a, or by hand: `python3 -m jobs_agent.scripts.manual_sync --confirm`):
- a file is matched to its Notion row by the link, else by company + role from the file name; with no
  match a new `manual` row is created from it (company from the file name or the link, role from the
  first short line, location from the next one);
- Notes of a `manual` row are moved into a new file `data/manual/<company>_<role>.txt`;
- the row's Notes then says `located on data/manual/<file>.txt`, and the text is copied to
  `data/descriptions/` so scoring and drafting read it like any other posting;
- edit the file later → the next run picks up the new text.

The run report lists files it could not link (no link and no `<company>_<role>` name): fix the file
and run again. The same company + role from a job board is not inserted twice (duplicate check).

Example: Notion shows "Account Manager Simulation – Score 7". Not for you → set `low_fit`; and if
these keep coming, add `Account Manager` to `block:` in `filter.yaml`.

### CV ready, letter to write (`write_letter`)

| Case | In Notion | Then |
|---|---|---|
| CV + letter plan ready | — | Open the folder from `cv_path` (without `/build/...`): `build/cv_*.pdf`, `questions.md`, **`cl_brief.md`** |
| CV needs changes / CV questions | — | Section 3 |
| Write the letter | — | Section 4: follow the checklist at the end of `cl_brief.md`, write in `cl_*.tex`, then `/cl-polish <folder>` |
| After reading the brief you don't want the job | Status → `low_fit` | The folder in `00_drafts/` can stay or be deleted |
| `drafting` + `todo: draft failed …` | Read `todo` | Fix the reason, then status → `approved_draft` (retry next run) or `/cv-tailoring <Notion page id>` now |

### CV + your proofread letter ready (`needs_final_review`)

| Case | In Notion | Then |
|---|---|---|
| Ready | — | Open `build/cv_*.pdf` and `build/cl_*.pdf`; read Claude's before → after list from `/cl-polish` |
| You changed the letter again | — | Run `/cl-polish <folder>` again (your version is saved each time) |
| Happy with it | Status → `ready_to_submit` | — |

### After applying

| Case | In Notion | Then |
|---|---|---|
| Applied on the company site | Status → `submitted`, fill `Application Date` | Optional: move the folder from `00_drafts/` to your own archive folder in `data/applications/` |
| They answer | `1st answer` = Yes / No | — |
| Interview | Status → `interview_scheduled`, fill `1st interview` | — |
| Rejected | Status → `rejected` | Rejected several times by one company → `ignore_companies.yaml` |
| No answer after 2–3 weeks | Status → `follow_up` | Send a short follow-up email yourself |

# 3. Iterating on the CV with Claude Code

The CV is tailored by Claude. Start revise mode with the draft folder (the path is in Notion `cv_path`, without `/build/...`):

```
/cv-tailoring data/applications/00_drafts/2026-11-17_acme_simulation-engineer
```

Claude lists the open questions from `questions.md`. Then ask for changes in plain words, one at a time,
in the same session. Each change is applied, the CV PDF is rebuilt and checked (2 pages, no Overfull boxes),
and Claude says what changed. Examples:

| Goal | What you type |
|---|---|
| Answer open questions | `Q1: yes, the test automation was mine. Q3: no publications.` |
| Reorder CV content | `CV: put the thesis project first in Key Projects.` |
| Different positioning | `CV: use the thermal / CFD-forward headline from §13.` |
| Wrong track | `This is a PhD position: switch to the Track B template and redo cl_brief.md as a motivation-letter brief.` |
| Different letter plan | `cl_brief.md: plan P2 around the thesis instead of my first job.` (the plan only, never letter text) |
| Too long | `CV: make it fit two pages; drop the weakest bullet of my oldest job.` |
| Keyword from the posting missing | `Mention the Python automation in my first job, it is in the posting.` |
| New true fact about you | Claude proposes a line for `me_ai_master.md`; answer `yes` to add it, so future drafts use it |

Rules that still apply: nothing invented (only `me_ai_master.md` §0–§14, or facts you confirm in the
chat), two pages, the CV structure of the template, and the fixed rules in `me_ai_master.md` §0.
When it looks right: Notion status → `ready_to_submit`.

New posting that is not in Notion (pasted description or URL): `/cv-tailoring` + paste it; Claude asks
its questions first, then tailors the CV and writes the letter brief.

# 4. Writing the letter

Claude never writes the letter. It prepares the plan, you write, Claude only proofreads. Why: the letter
must read like you (AI-written letters are easy to spot and are often filtered), and you get better at it
every time.

**What Claude prepares** (in the draft folder, during `/jobs` or `/cv-tailoring`):
- `cl_brief.md` — header facts (recipient, reference, deadline, language), the 3–4 things the posting asks
  for (quoted), a plan per paragraph (goal, requirement it answers, your facts to use with a pointer into
  `me_ai_master.md`, questions to ask yourself, word budget), your own past paragraphs that fit (word for word,
  from `data/info/cl_paragraph_bank.md`), the fixed wordings to respect, and **your todo checklist**.
- `cl_<company>.tex` — the skeleton: header, recipient, subject, salutation and sign-off filled in; one
  `% P1 — <goal>` block per paragraph with `WRITE HERE`.

**Your steps** (the same checklist is at the end of every `cl_brief.md`):
1. Read the posting once (link at the top of the brief).
2. Write each paragraph in `cl_<company>.tex`, replacing `WRITE HERE`. Use the plan; copy and adapt your past paragraphs if they fit.
3. Answer the "ask yourself" questions in your own words.
4. Check your facts against `me_ai_master.md` (fixed wordings are listed in the brief).
5. Run `/cl-polish data/applications/00_drafts/<folder>`.
6. Read the before → after table; undo what you don't want.
7. Notion: `ready_to_submit` when CV + letter are fine.

**What `/cl-polish` does:**
- saves your version first in `versions/cl_<company>.<date-time>.tex` (every run, nothing is deleted);
- fixes only spelling, grammar, punctuation, clearly wrong words, and small cuts if it runs over one page;
- never adds sentences or claims, never reorders, never changes your tone;
- **flags** (does not fix): facts not in `me_ai_master.md`, posting requirements you did not answer,
  AI-sounding patterns in your text (with a local `humanizer` skill in `.claude/skills/humanizer/`, if you
  have one; it is git-ignored), and a letter still too long;
- shows every change as before → after, builds the PDF, and sets Notion to `needs_final_review`.

Iterating, in the same session after `/cl-polish`:

| Goal | What you type |
|---|---|
| Reject one correction | `Undo change 3.` |
| Keep your wording | `Keep my original sentence in P2, only fix the comma.` |
| You rewrote a paragraph | edit `cl_<company>.tex`, then `/cl-polish <folder>` again |
| Too long | `Which paragraph should I shorten?` (Claude names it; you shorten it yourself) |
| A flag is wrong | `That fact is true — add it to me_ai_master.md §5.` (Claude asks before writing) |

The paragraph bank gets better over time: letters written this way carry `% written-by: me`, and
`/learn-applications` lists your own paragraphs first.

# 5. Cheat sheet

## Commands (occasionally)

| Where | Command | What it does |
|---|---|---|
| Host | VS Code → `Dev Containers: Rebuild Container` | After any `.devcontainer/Dockerfile` or `requirements.txt` change |
| Container | `python3 -m jobs_agent.scripts.setup_check` | Check files, LaTeX, Notion columns |
| Container | `python3 -m pytest -q` | Offline tests |
| Claude Code | `/cv-tailoring <Notion page id \| draft folder \| pasted posting>` | CV + letter brief for one posting, or revise an existing CV |
| Claude Code | `/cl-polish <draft folder>` | Light proofread of the letter you wrote + PDF |
| Claude Code | `/learn-applications` | Learn from past applications → `application_patterns.md`, `cl_paragraph_bank.md` + §15 questions (monthly) |
| Container | `python3 -m jobs_agent.scripts.cl_paragraphs` | List your past letter paragraphs word for word (input for the bank) |
| Container | `python3 -m jobs_agent.scripts.run_ingest --dry-run` | Show what would be inserted, write nothing |
| Container | `bash jobs_agent/scripts/phd_websearch.sh` | PhD web search by hand (`--force` ignores the 7-day guard); then `run_ingest --adapters websearch [--dry-run]` (a plain `run_ingest` never includes it) |
| Container | `python3 -m jobs_agent.scripts.run_ingest --adapters greenhouse --dry-run` | Test one source |
| Container | `python3 -m jobs_agent.scripts.run_ingest` | Ingest only (no scoring), writes to Notion |
| Container | `python3 -m jobs_agent.scripts.close_stale` | List expired / ignored rows (dry-run); `--confirm` writes |
| Container | `python3 -m jobs_agent.scripts.manual_sync` | Show how `data/manual/` files and manual Notes would be linked (dry-run); `--confirm` writes (also step 0a of `/jobs`) |
| Container | `python3 -m jobs_agent.scripts.pending unscored --limit 5` | See rows still waiting for a score |
| Container | `python3 -m jobs_agent.scripts.run_notify --send-empty` | Send the digest email now (last 24 h) |
| Container | `python3 -m jobs_agent.scripts.probe_greenhouse` / `probe_ashby` | Check which `companies.yaml` names have a job board |
| Container | `python3 -m jobs_agent.scripts.cleanup_notion` | List `not_started` rows to trash (dry-run); `--confirm` trashes |

`pending`, `update_row`, `build_pdf` are called by `/jobs` itself.

## When to come back

| When | What |
|---|---|
| 2–3× per week | `/jobs`, then section 2 |
| After the email | `write_letter` and `needs_final_review` first, `Deadline` column first |
| Weekly | `submitted` rows older than 2–3 weeks → `follow_up` |
| Monthly / after many new applications | `/learn-applications`, then answer the §15 questions in `me_ai_master.md` |

Tip: one Notion view per step (`write_letter`, `needs_final_review`, `needs_review`, `ready_to_submit`, `submitted`,
`follow_up`), sorted by `Deadline`, then `Fit Score`.

## Usage and batch size

Scoring, drafting, `/cl-polish`, `/learn-applications` and the PhD web search run in Claude Code on your
Claude plan: no per-token bill, but they count against your plan's usage limits.
`data/profile/run.yaml` caps each `/jobs` run:

| Setting | Start with | Why |
|---|---|---|
| `max_score_per_run` | 15 | Check that the scores make sense before scoring a large backlog: a wrong rubric means re-scoring every row. Each scored row also means reading one posting. |
| `max_drafts_per_run` | 1–2 | A draft (CV + letter brief + PDF build) costs much more than a score. |

- Raise `max_score_per_run` to 40–50 once you agree with the scores; after the backlog is cleared, each
  run only scores what is new.
- Keep runs small also for quality: one `/jobs` run is one conversation, and a very long one gets
  compacted, so the last rows are scored with less context.
- The email's **Backlog** line tells you how many runs the remaining rows need.
- Expensive, so on purpose not part of a normal run: `/jobs --phd-search` (at most once per 7 days,
  cap in `websearch.yaml`) and `/learn-applications` (monthly, reads every past application).
- Never set a limit to `0`: use `--no-drafts` to skip drafting.

## Permission prompts

Claude Code asks before it runs a command or writes a file, unless a rule allows it
([docs](https://code.claude.com/docs/en/permissions)). Reading files never asks. The rules for this repo are
in `.claude/settings.json` and are meant to let a normal run go through without stopping, while
everything about you stays protected:

| Without asking | Always asks |
|---|---|
| CV, letter skeleton, brief, `/cl-polish` versions in `data/applications/00_drafts/` | `data/info/me_ai_master.md` (explicit `ask` rule) |
| Notion rows (`update_row`), ingest, scoring, `close_stale`, the email | your templates in `data/info/`, your search settings in `data/profile/` |
| `logs/run_report.md`, build files, `application_patterns.md`, `cl_paragraph_bank.md` | your own folders in `data/applications/` |
| | the PhD web search (`/jobs --phd-search`): one click before it spends usage |
| | git, anything outside the repo; reading `.env` is blocked |

- Your own extra rules go into `.claude/settings.local.json` (only for you, not committed;
  [settings docs](https://code.claude.com/docs/en/settings)). Rules from all files are combined; `deny`
  is checked first, then `ask`, then `allow`, so a personal `allow` cannot undo a shared `ask`.
- A Bash rule allows the command, not where its output goes (`cmd > file` also needs a write rule),
  and `a && b` runs without asking only if both parts are allowed.
- Leave the permission mode at its default. `acceptEdits` would let Claude write every file,
  including your profile and templates.
- `setup_check` warns about pipeline commands in `.claude/skills/` that no rule covers (it does not
  check file writes): run it after adding or changing a skill.

## Settings

| File | Controls |
|---|---|
| `data/profile/run.yaml` | `score_threshold` (7), `review_threshold` (5), `max_score_per_run`, `max_drafts_per_run` |
| `data/profile/filter.yaml` | `allow` / `block` keywords, matched over title + first 500 chars of description + notes |
| `data/profile/ignore_companies.yaml` | Companies never shown again |
| `data/profile/phd.yaml` | PhD aims: topics, exclusions, location, contract (Track B scoring) |
| `data/profile/feeds.yaml` | RSS job feeds (e.g. a university job portal) |
| `data/profile/watch.yaml` | Dream-target group pages watched for changes |
| `data/profile/cea.yaml` | CEA theses: categories / title keywords that get a detail-page fetch |
| `data/profile/jobsacuk.yaml` | jobs.ac.uk PhD searches (one keyword per search) |
| `data/profile/websearch.yaml` | PhD web search: model, usage cap, limits, 7-day guard, portals, Indeed countries, sites that need the original page (guide: `jobs_agent/websearch/README.md`) |
| `data/profile/companies.yaml` | `allow:` companies watched on Greenhouse / Ashby (all their jobs, any location) |
| `data/profile/searches.yaml` | Adzuna / Bundesagentur searches: keyword + city + radius |
| `data/info/me_ai_master.md` | Only source of facts for scoring and drafting |

## Statuses

| Status | Meaning | Set by |
|---|---|---|
| `not_started` | New, not scored | ingest |
| `approved_draft` | Score ≥ 7, will be drafted (or set by hand) | AI / you |
| `needs_review` | Score 5–6, you decide | AI |
| `low_fit` | Score ≤ 4, or you dropped it | AI / you |
| `drafting` | Draft started; if it stays there, `todo` says why it failed | AI |
| `write_letter` | CV ready, letter brief + skeleton ready: you write the letter | AI |
| `needs_final_review` | CV + your proofread letter ready for a last check | `/cl-polish` |
| `ready_to_submit` → `submitted` → … | Your manual steps | you |
| `rejected` | Company rejected you | you |
| `closed` / `ignore` | Posting expired or duplicate of another row / company on ignore list | `close_stale` / you |

# 6. How the agent improves

Solid arrows: one `/jobs` run and your steps. Dotted arrows: where your feedback goes so the next run is better.

```mermaid
flowchart TD
    subgraph RUN["/jobs run"]
        A["Ingest<br/>Adzuna · Bundesagentur · Arbeitnow<br/>Greenhouse · Ashby · RSS feeds · group pages<br/>CEA · jobs.ac.uk · NA-Digest"] --> B["Cheap filter + dedup<br/>filter.yaml · ignore_companies.yaml"]
        WS["PhD web search<br/>--phd-search only · claude -p"] -.->|"websearch adapter"| B
        B --> C["Notion: not_started"]
        C --> D["close_stale<br/>closed · ignore"]
        D --> E{"AI score 1–10"}
        E -->|"≥ 7"| F["approved_draft"]
        E -->|"5–6"| G["needs_review"]
        E -->|"≤ 4"| H["low_fit"]
        F --> I["CV + letter brief<br/>cv-tailoring · build_pdf"]
        I --> W["write_letter<br/>cl_brief.md + skeleton"]
        I -.->|"build failed"| K["drafting + todo"]
        W --> M["Email digest"]
    end

    subgraph ME["You"]
        G -->|"worth it"| F
        G -->|"no"| H
        W --> X["You write the letter"]
        X --> Y["/cl-polish<br/>light fixes + PDF"]
        Y --> J["needs_final_review"]
        J --> N["Review CV + letter<br/>answer questions.md"]
        N --> O["ready_to_submit"]
        O --> P["Apply by hand → submitted"]
        P --> Q{"Company answer"}
        Q -->|"interview"| R["interview_scheduled"]
        Q -->|"no"| S["rejected"]
        Q -->|"silence 2–3 wks"| T["follow_up"]
    end

    subgraph LEARN["What the agent learns from"]
        L1["me_ai_master.md §0–§14<br/>only source of facts"]
        L5["§15 statements from past<br/>applications: re-confirm"]
        L2["filter.yaml · ignore_companies.yaml<br/>searches.yaml · companies.yaml"]
        L3["Scoring rubric<br/>/jobs skill · run.yaml"]
        L4["application_patterns.md"]
        L6["/learn-applications<br/>reads data/applications/"]
        L7["cl_paragraph_bank.md<br/>your own paragraphs"]
    end

    N -.->|"your answers = new facts"| L1
    L6 -.-> L4
    L6 -.-> L5
    L6 -.-> L7
    L7 -.->|"past paragraphs"| I
    L5 -.->|"you say yes"| L1
    O -.->|"new applications"| L6
    H -.->|"recurring junk = block terms"| L2
    S -.->|"company keeps rejecting = ignore"| L2
    G -.->|"your overrides = rubric fixes"| L3
    L1 -.-> E
    L1 -.-> I
    L2 -.-> B
    L3 -.-> E
    L4 -.-> I
```

Four loops: **facts** (answers and re-confirmed statements go into `me_ai_master.md`), **input quality** (block terms, ignored companies), **scoring** (your overrides fix the rubric), **style** (`/learn-applications` turns your past applications into `application_patterns.md` and your own letter paragraphs into `cl_paragraph_bank.md`).

# License

MIT, see [`LICENSE`](LICENSE).
