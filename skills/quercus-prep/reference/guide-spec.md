# Study guide spec

The standard every part of the guide meets. Subagents get the relevant section of this file pasted into their brief.

## Writing rules (apply everywhere, including inside the HTML)

- Plain ASCII punctuation. No emojis, no em dashes, no filler captions, taglines or "In this section we will" openers. Headings state the point.
- Course notation wins. Use the instructor's symbols, names, function signatures, pseudocode style and terminology exactly as the slides use them, so nothing in the guide looks foreign on the exam.
- Cite sources inline as `[src:<file id or page slug>, p.<page>]` (for example `[src:48213377, p.12]`, `[src:page/week-5-notes]`, `[src:assignment/9912]`). Every claim that came from course material carries one. Content you derived yourself is marked `[derived]`; content checked by running code or a numeric test is marked `[verified]`.
- Paraphrase and re-teach. Quote course material only for a definition or problem statement that must be exact, and keep quotes short.
- Never leave a placeholder, "TODO", "similar to above", or "left as an exercise" in place of a solution.

## Section 1: Exam intel

- Date, time, room, duration, weight in the final grade, allowed aids, format (MC / short answer / proofs / code tracing / code writing), number of questions if known, and what is explicitly in and out of scope. Quote or cite the announcement, syllabus line or calendar event each fact came from.
- Instructor signals: anything said in announcements, discussion replies, review sessions or "this will be on the exam" notes. Every such hint gets listed with its source.
- Past-assessment analysis: for each midterm, past exam, quiz or term test available, a table of question -> topic -> marks -> question style. From it, the topic frequency and point distribution the final most likely follows.
- The user's own record: scores and grader feedback from `feedback.md`, mapped to topics. Weak topics get flagged and get extra practice later.

## Section 2: Topic map and plan

- Every topic in the course as one table: topic | lectures / weeks | readings | problem sets, labs, tutorials, worksheets | appeared on past assessments | priority (A must master, B likely, C possible) | my past performance.
- A prerequisite graph (mermaid or SVG) showing the bottom-up order the lessons follow.
- A day-by-day study schedule from today to the exam date: what to read, which practice tier, when to take each mock exam, spaced review of earlier topics, and the last 48 hours plan. Weak and priority-A topics get the most time.

## Section 3: Lessons (one per topic, in prerequisite order)

Each lesson teaches the topic bottom-up as if to someone who missed every lecture:

1. Why it exists: the problem it solves, in two or three sentences.
2. Prerequisites with one-line refreshers and links to their lessons.
3. Intuition first: a concrete small example or picture before any formalism.
4. Formal definitions, theorems, invariants, complexity results, rules and algorithms, in the course's notation, each cited.
5. Derivations and proofs the course gave, reconstructed step by step with the reason for every step. If the course expects proofs, show the proof structure and the template to reuse.
6. Worked examples, at least three, easy to exam level, every step shown with the reasoning, not only the result. Traces for code and algorithms (tables of variable state, stack frames, memory diagrams, recursion trees, as the course draws them).
7. Empirical proof: every claim that can be tested is tested. Code is run and its real output pasted. Formulas are checked numerically on several inputs, including edge cases. Complexity claims are checked by timing or counting operations at growing n. A failed check is fixed before it reaches the guide. Mark these `[verified]`.
8. Abstract thinking: how this topic connects to the others, what changes if an assumption is dropped, the general pattern behind the examples, and two or three "explain why" questions with answers.
9. Common mistakes and traps: what students get wrong, what graders deduct for (use rubrics and the user's feedback), and look-alike concepts to tell apart.
10. Exam patterns: how this topic has been and will likely be asked, with a recipe for each question type.
11. One-screen summary: the facts to memorize.

## Section 4: Practice ladder (per topic)

- Four tiers: Warm-up (recall and definitions), Core (standard applications), Challenge (multi-step, combined topics), Exam-level (the course's own style and difficulty, or harder). At least 3 problems per tier for priority-A topics, at least 2 for B, at least 1 for C.
- Every problem has a full worked solution hidden behind a reveal, with marks allocation for exam-level ones and the most common wrong answer explained.
- Original problems are new, not copies of posted ones, but match the course's style, notation and difficulty.

## Section 5: Every posted problem, solved

- Every problem set, lab, tutorial activity, worksheet, practice exam, past exam, quiz question that is visible, and in-lecture exercise found in the sources, grouped by source in course order.
- Each problem: short restatement (or exact statement when short), full worked solution, the concept it tests linked to its lesson.
- Where an official solution exists, follow it and note any alternative method. Where the guide's answer disagrees with an official answer, check twice, run it if possible, and state the disagreement plainly.

## Section 6: Mock exams

- At least two full mock exams for a midterm, three for a final. Each matches the real exam's length, format, question types, mark distribution and topic weighting from Section 1, and is harder than average by about one notch.
- A cover sheet with the time limit and rules, then the questions, then the answer key on a separate view with full solutions, the marking scheme per question, partial-credit rules and common deductions.
- Every key is checked by an independent blind solve (see SKILL.md, phase 7). Disagreements are resolved before publishing.
- A short "how did it go" self-scoring table mapping each question to its lesson for review.

## Section 7: Final review kit

- Formula / fact sheet for everything that must be memorized. If the exam allows an aid sheet, a ready-to-print version that fits the allowed size.
- Flashcards: 40 to 150 question / answer pairs across all topics, tagged by topic and priority.
- A last-hour checklist: the ten things most likely to cost marks.

## HTML artifact

- Built per the claude-artifacts `pages` and `design` guides (call them first). Multi-file is fine: `index.html` plus one HTML file per major section, published with `publish_files`.
- Navigation: a section bar plus a topic index; hash routes for each section and lesson.
- Math with KaTeX and code with highlight.js, both from cdnjs and pinned to exact versions.
- Solutions inside `<details>` so practice is honest. Mock exams get a start / stop timer and the key on its own route.
- Per-problem "done" checkboxes and flashcard progress in localStorage, wrapped in try / catch.
- Print styles so the fact sheet and mock exams print cleanly.
- Do not embed downloaded PDFs or long verbatim slabs of course material. Do not include file download URLs or verifier tokens anywhere.
