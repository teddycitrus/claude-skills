<a id="readme-top"></a>

<!-- PROJECT SHIELDS -->
<div align="center">

[![Contributors][contributors-shield]][contributors-url]
[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]
[![MIT License][license-shield]][license-url]

</div>

<!-- PROJECT LOGO -->
<br />
<div align="center">
  <h3 align="center">claude-skills</h3>
  <p align="center">
    Custom Claude Code skills for studying, UI design and production engineering
    <br />
    <a href="https://github.com/teddycitrus/claude-skills"><strong>Explore the docs »</strong></a>
    <br />
    <br />
    <a href="https://github.com/teddycitrus/claude-skills/issues/new?labels=bug">Report Bug</a>
    &middot;
    <a href="https://github.com/teddycitrus/claude-skills/issues/new?labels=enhancement">Request Feature</a>
  </p>
</div>

<!-- TABLE OF CONTENTS -->
<details>
  <summary>Table of Contents</summary>
  <ol>
    <li>
      <a href="#about-the-project">About The Project</a>
      <ul>
        <li><a href="#built-with">Built With</a></li>
      </ul>
    </li>
    <li><a href="#architecture">Architecture</a></li>
    <li>
      <a href="#getting-started">Getting Started</a>
      <ul>
        <li><a href="#prerequisites">Prerequisites</a></li>
        <li><a href="#installation">Installation</a></li>
      </ul>
    </li>
    <li>
      <a href="#usage">Usage</a>
      <ul>
        <li><a href="#quercus-prep">quercus-prep</a></li>
        <li><a href="#vineer-ui">vineer-ui</a></li>
        <li><a href="#vineer-prod">vineer-prod</a></li>
      </ul>
    </li>
    <li><a href="#contributing">Contributing</a></li>
    <li><a href="#license">License</a></li>
    <li><a href="#contact">Contact</a></li>
  </ol>
</details>

<!-- ABOUT THE PROJECT -->
## About The Project

A collection of skills for [Claude Code](https://docs.claude.com/en/docs/claude-code/skills). A skill is a folder with a `SKILL.md` file (and optional scripts and references) that Claude Code loads when a task matches its description or when you type `/<skill-name>`.

| Skill | What it does |
|---|---|
| [`quercus-prep`](skills/quercus-prep) | Crawls a Quercus (Canvas LMS) course, downloads and reads every file, and builds a complete exam study guide: exam intel, bottom-up lessons, an easy-to-hard practice ladder, every posted problem solved, mock exams checked by independent blind solves, and a study schedule. Runs unattended. |
| [`vineer-ui`](skills/vineer-ui) | Front-end design rules that turn "make it clean" into concrete decisions: one hierarchy, an 8-point grid, a 1.25 type scale, neutral greys plus one accent, WCAG AA contrast. Has a build mode and an audit mode, plus a contrast checker script. |
| [`vineer-prod`](skills/vineer-prod) | Production engineering rules for features, bug fixes, refactors and tests: idempotency keys, named invariants, seams for external services, backoff with jitter, golden and property-based tests. Has build, audit and review modes. |

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Built With

* [![Markdown][Markdown-badge]][Markdown-url]
* [![Python][Python-badge]][Python-url]
* [![JavaScript][JavaScript-badge]][JavaScript-url]
* [![Node.js][Node-badge]][Node-url]
* [![Canvas LMS][Canvas-badge]][Canvas-url]

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- ARCHITECTURE -->
## Architecture

Each skill is self-contained under `skills/<name>/`. Claude Code reads the frontmatter (`name`, `description`, `argument-hint`) of every installed skill, and loads the full `SKILL.md` only when a request matches or the skill is invoked by name. Scripts beside it run on demand.

```mermaid
flowchart LR
  User([You])
  CC["Claude Code<br/><sub>matches request to skill descriptions</sub>"]
  subgraph Skills["~/.claude/skills"]
    QP["quercus-prep<br/><sub>SKILL.md + reference/guide-spec.md</sub>"]
    UI["vineer-ui<br/><sub>SKILL.md</sub>"]
    PR["vineer-prod<br/><sub>SKILL.md</sub>"]
  end
  Crawl["scripts/crawl.js<br/><sub>runs in the course tab</sub>"]
  Py["scripts/qp.py<br/><sub>explode, download, extract, coverage</sub>"]
  Contrast["scripts/contrast.mjs<br/><sub>WCAG contrast check</sub>"]

  User -- "/quercus-prep, /vineer-ui, /vineer-prod" --> CC
  CC --> QP
  CC --> UI
  CC --> PR
  QP --> Crawl
  QP --> Py
  UI -. "audit and verify" .-> Contrast
```

`quercus-prep` is the only skill with a multi-stage pipeline. Its parts and data flow:

```mermaid
flowchart LR
  Chrome(["Chrome tab<br/><sub>signed-in Quercus session</sub>"])
  Canvas(["Canvas REST API<br/><sub>/api/v1, GET only</sub>"])
  Sites(["Course websites<br/><sub>notes, slides, past tests</sub>"])
  Crawl["crawl.js<br/><sub>modules, pages, assignments,<br/>announcements, discussions, files</sub>"]
  JSON[("crawl JSON<br/><sub>local only</sub>")]
  Py["qp.py<br/><sub>explode, download, extract</sub>"]
  Text[("site/ + src/ + text/")]
  Agents["Parallel subagents<br/><sub>unit notes, lessons, problems, mocks</sub>"]
  Blind["Blind solvers<br/><sub>check every mock key</sub>"]
  Guide(["Private artifact<br/><sub>study guide</sub>"])

  Chrome --> Crawl
  Crawl -- "same-origin fetch" --> Canvas
  Crawl -- "one JSON download" --> JSON
  JSON --> Py
  Sites -. "fetch urls.txt" .-> Py
  Py --> Text
  Text --> Agents
  Agents --> Blind
  Blind --> Guide
```

One `/quercus-prep` run end to end:

```mermaid
sequenceDiagram
  participant U as You
  participant C as Claude Code
  participant B as Chrome tab
  participant Q as Quercus API
  participant P as qp.py
  participant S as Subagents
  participant A as Artifact

  U->>C: /quercus-prep prep me for the final
  C->>B: open q.utoronto.ca in a new tab
  B->>Q: users/self/history (find the course)
  C->>B: run crawl.js
  B->>Q: modules, pages, assignments, announcements, files, public_url
  B-->>C: save crawl JSON
  C->>P: explode, download, fetch course sites, extract
  C->>S: one extraction agent per unit
  S-->>C: notes with [src:] citations
  C->>S: lesson writers, problem solvers, mock writer, blind solvers
  S-->>C: sections, keys reconciled against blind solves
  C->>P: coverage (every source cited)
  C->>A: publish private study guide
  Note over U,A: You come back to a link, exam facts and a decisions and gaps list
```

Rules `quercus-prep` always applies, in order:

1. Find the course from Quercus browsing history, crawl it with GET requests only, and save the crawl locally.
2. Download every reachable file (short-lived `public_url` links, so the downloader needs no cookies), plus material from the course's own websites.
3. Extract text from PDFs, slides, documents, notebooks and zips; flag scanned or thin pages for a visual read.
4. Write every section to the spec in `reference/guide-spec.md`, citing a source for each claim and running code or numeric checks for anything testable.
5. Check each mock exam key against a blind solve, then gate publishing on full source coverage and no placeholders, tokens or file URLs in the output.

Hard limits:

- Read-only on every site: no submits, posts, replies or setting changes. No passwords or CAPTCHAs; a sign-in wall is skipped and reported.
- The crawl JSON holds short-lived file tokens and never leaves the machine.
- Open, unsubmitted assignments get concept teaching and close analogues, not their solutions.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- GETTING STARTED -->
## Getting Started

### Prerequisites

* [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI, desktop app or IDE extension)
* For `quercus-prep`: the Claude in Chrome extension connected, a signed-in Quercus (or other Canvas) session in Chrome, and Python 3.10+. `pypdf` or `pdftotext` improves PDF extraction; without them the skill reads PDFs visually.
* For the `vineer-ui` contrast checker: Node.js 18+

### Installation

1. Clone the repo
   ```sh
   git clone https://github.com/teddycitrus/claude-skills.git
   ```

2. Copy the skills you want into your user skills folder

   macOS / Linux:
   ```sh
   mkdir -p ~/.claude/skills
   cp -r claude-skills/skills/* ~/.claude/skills/
   ```

   Windows (PowerShell):
   ```powershell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
   Copy-Item -Recurse -Force claude-skills\skills\* "$env:USERPROFILE\.claude\skills\"
   ```

   To scope a skill to one project instead, copy it into that project's `.claude/skills/` folder.

3. Start a new Claude Code session. The skills appear in the `/` menu.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- USAGE -->
## Usage

### quercus-prep

Open the course in Chrome, then run:

```
/quercus-prep prep me for the final
```

Arguments are optional: name the test (`final`, `midterm 2`, `quiz 4`) and anything to focus on. With no argument it picks the next upcoming exam. Work files go to `~/quercus-prep/<COURSE-CODE>/`, and later runs for the same course reuse them, including earlier guides as the base for a cumulative final.

The helper script also works on its own:

```sh
python -I skills/quercus-prep/scripts/qp.py explode  crawl.json site/
python -I skills/quercus-prep/scripts/qp.py download crawl.json src/
python -I skills/quercus-prep/scripts/qp.py fetch    urls.txt   src/
python -I skills/quercus-prep/scripts/qp.py extract  src/       text/
python -I skills/quercus-prep/scripts/qp.py coverage text/      guide/
```

### vineer-ui

```
/vineer-ui build the settings page
/vineer-ui audit src/components/Dashboard.tsx
```

Contrast checker (exits non-zero when body text fails WCAG AA):

```sh
node skills/vineer-ui/scripts/contrast.mjs "#1a1a1a" "#ffffff" "#6b7280" "#f9fafb"
```

### vineer-prod

```
/vineer-prod build retry handling for the payment webhook
/vineer-prod audit src/services/billing.ts
/vineer-prod review
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- CONTRIBUTING -->
## Contributing

Contributions are welcome. If you have a suggestion, please fork the repo and open a pull request, or file an issue with the `enhancement` label.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/my-feature`)
3. Commit your changes (`git commit -m 'Add my feature'`)
4. Push to the branch (`git push origin feature/my-feature`)
5. Open a pull request

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- LICENSE -->
## License

Distributed under the MIT License. See `LICENSE` for more information.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- CONTACT -->
## Contact

Project Link: [https://github.com/teddycitrus/claude-skills](https://github.com/teddycitrus/claude-skills)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- MARKDOWN LINKS & BADGES -->
[contributors-shield]: https://img.shields.io/github/contributors/teddycitrus/claude-skills.svg?style=for-the-badge&cacheSeconds=60
[contributors-url]: https://github.com/teddycitrus/claude-skills/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/teddycitrus/claude-skills.svg?style=for-the-badge&cacheSeconds=60
[forks-url]: https://github.com/teddycitrus/claude-skills/network/members
[stars-shield]: https://img.shields.io/github/stars/teddycitrus/claude-skills.svg?style=for-the-badge&cacheSeconds=60
[stars-url]: https://github.com/teddycitrus/claude-skills/stargazers
[issues-shield]: https://img.shields.io/github/issues/teddycitrus/claude-skills.svg?style=for-the-badge&cacheSeconds=60
[issues-url]: https://github.com/teddycitrus/claude-skills/issues
[license-shield]: https://img.shields.io/github/license/teddycitrus/claude-skills.svg?style=for-the-badge&cacheSeconds=60
[license-url]: https://github.com/teddycitrus/claude-skills/blob/main/LICENSE

[Markdown-badge]: https://img.shields.io/badge/Markdown-000000?style=for-the-badge&logo=markdown&logoColor=white
[Markdown-url]: https://www.markdownguide.org/
[Python-badge]: https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white
[Python-url]: https://www.python.org/
[JavaScript-badge]: https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black
[JavaScript-url]: https://developer.mozilla.org/en-US/docs/Web/JavaScript
[Node-badge]: https://img.shields.io/badge/Node.js-339933?style=for-the-badge&logo=nodedotjs&logoColor=white
[Node-url]: https://nodejs.org/
[Canvas-badge]: https://img.shields.io/badge/Canvas_LMS-E72429?style=for-the-badge&logo=instructure&logoColor=white
[Canvas-url]: https://canvas.instructure.com/doc/api/
