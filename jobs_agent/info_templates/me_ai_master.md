# <Your Name> — AI Master Profile

> The only source of facts about you for scoring and drafting. Skills cite sections by
> number (§0, §2, §3, …), so keep the numbering. Replace every <placeholder>.
> Agents may never add facts that are not in §0–§14.

## 0. Application tracks — READ FIRST
Decide the track before tailoring anything. Delete Track B if you only apply to industry.

| | Track A — Industry | Track B — Academia / PhD |
|---|---|---|
| CV template | `data/info/cv_industry.tex` | `data/info/cv_academic.tex` |
| Reader | recruiter / hiring manager | professor / PI / research group |
| Letter | cover letter, specific to company and role | motivation letter, specific to the group's research |
| Role family (see §3) | <e.g. 1 or 2> | <e.g. 3> |

<Optional: **Optional CV variant (Track A, <role type>):** `data/info/<file>.tex`. Used only when you ask for it for a job; otherwise the agent asks in `questions.md`.>

### Track detection
- Track B if the posting says: PhD, doctoral, doctorate, Promotion, research assistant at a university chair or research institute.
- Otherwise Track A.
- If unclear, ask me.

### Stop rule
- <e.g. If the posting says it is not eligible for visa sponsorship, stop and flag it.>

### Track A rules (industry)
- <layout (fixed, as in the template): which sections on page 1 and page 2; how many bullets per job>

### Track B rules (academia / PhD)
- <layout (fixed, as in the template), research-interests line, grades, teaching, references>

### Shared rules (both tracks)
- Never create experience, metrics, publications, or technologies. Ask instead.
- Respect the scope limits in §7a. They are hard limits.
- <fixed employment order, fixed wordings, header location>
- Keep the template's structure (sections, order, layout, page break, design); tailor content only.
- Two pages. The build step (`build_pdf`) fails on a different page count or on Overfull boxes (Underfull boxes are warnings only).

---

## 1. Purpose
Master source for adapting my CV and cover / motivation letter to one posting.
Keep everything truthful, two pages, adapt emphasis, wording and ordering to the role.

---

## 2. Identity and positioning
- Name: <Your Name>
- Location (header): <City, Country>
- Preferred job locations: <e.g. City area, Country, remote-EU>
- Work permit / visa: <status>
- Positioning: <one or two sentences>

---

## 3. Target role families
Scoring and drafting refer to these numbers.

### 1) <Family 1, e.g. Software / Scientific Computing>
- Typical titles: <…>
- Emphasise: <projects / skills>

### 2) <Family 2>
- Typical titles: <…>
- Emphasise: <…>

### 3) <Family 3>
- Typical titles: <…>
- Emphasise: <…>

---

## 4. Priority project bank
### Project 1 — <name>
- Context: <employer / university, dates>
- What I did: <facts>
- Results: <metrics, exact wording to use>
- Tech: <tools, languages>

---

## 5. Experience bank
### <Employer> — <role> (<from> – <to>)
- <bullet>
- <bullet>

---

## 6. Education
- <Degree, university, dates, grade, thesis title>

---

## 7. Skills bank
### <Category>
- <skill>: <level / where used>

---

## 7a. Scope limits — hard limits, never exceed
- <e.g. Never claim production experience with X.>

---

## 8. Languages
- <Language>: <level>

## 8a. References
- <Name, role, contact> or "Available upon request". Never invent names.

---

## 9. Writing rules for the CV
- Keep to two pages unless I explicitly request otherwise.
- Results-oriented but truthful; concise bullets with strong verbs; no generic buzzwords.
- Do not exaggerate experience beyond what is in this file.

---

## 10. Writing rules for cover / motivation letters
- Base the letter on my actual experience only.
- Specific to the company and role (Track A) or to the group and its research (Track B).
- Do not repeat the CV bullet by bullet.
- <language, LaTeX layout rules, style rules>

### Gap handling
- Surface real gaps clearly; do not invent gaps; do not self-screen me out.

---

## 11. Questions to ask me before major tailoring
Ask only the most useful missing questions:
1. Which track is this? (only if §0 detection is unclear)
2. Which role family is this closest to?
3. Which project should be the main highlight?
4. Are there metrics I can quantify more precisely?
5. Which posting keywords must appear?

---

## 12. Open items — verify before high-stakes applications
- <facts you still need to check>

---

## 13. Reusable one-line positioning options
### General
<one line>

---

## 14. Final instruction to the assistant
- Identify the track first (§0).
- Preserve truth and technical credibility; respect §7a.
- Stay concise; ask follow-up questions only when they materially improve the result.

---

## 15. Statements from past applications — to re-confirm
> Filled by `/learn-applications`. Never used without my yes.

### Declined (never ask again, never use)
