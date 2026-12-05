"""quercus-prep helper. Stdlib only (pypdf or pdftotext used for PDFs when present).

Run with `python -I` and pass every path as an argument, never from inside the source folder.

  python -I qp.py explode   <crawl.json> <outdir>    crawl JSON -> readable markdown + manifest
  python -I qp.py download  <crawl.json> <srcdir>    download every course file in the crawl
  python -I qp.py fetch     <urls.txt>   <srcdir>    download a list of URLs (course websites)
  python -I qp.py extract   <srcdir>     <textdir>   PDFs, slides, docs, notebooks, zips -> text
  python -I qp.py coverage  <textdir>    <guidedir>  list sources the guide never cites
"""

import concurrent.futures
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path

UA = "Mozilla/5.0 (study-guide-downloader)"
TEXT_EXT = {".txt", ".md", ".py", ".java", ".c", ".h", ".cpp", ".hpp", ".js", ".ts", ".rkt", ".hs",
            ".ml", ".sql", ".csv", ".tsv", ".json", ".xml", ".yaml", ".yml", ".tex", ".r", ".m",
            ".s", ".asm", ".v", ".sv", ".vhd", ".scm", ".lisp", ".go", ".rs", ".kt", ".swift", ".sh"}


def slug(s, n=80):
    s = re.sub(r"[^\w.\- ]+", "", str(s or "untitled")).strip().replace(" ", "-")
    return (s or "untitled")[:n]


# ---------------------------------------------------------------- html -> text
class _Text(HTMLParser):
    BLOCK = {"p", "div", "section", "article", "br", "tr", "table", "ul", "ol", "blockquote", "hr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.href, self.pre, self.skip = [], [], 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.out.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag == "li":
            self.out.append("\n- ")
        elif tag in ("td", "th"):
            self.out.append(" | ")
        elif tag == "pre":
            self.pre += 1
            self.out.append("\n```\n")
        elif tag == "code" and not self.pre:
            self.out.append("`")
        elif tag == "a":
            self.href.append(a.get("href"))
        elif tag == "img":
            latex = a.get("data-equation-content")
            alt = a.get("alt") or ""
            if latex:
                self.out.append(f" ${latex}$ ")
            elif alt.startswith("LaTeX:"):
                self.out.append(f" ${alt[6:].strip()}$ ")
            else:
                self.out.append(f" [image: {alt}] ")
        elif tag in ("iframe", "embed"):
            self.out.append(f" [embedded: {a.get('src') or a.get('title') or ''}] ")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag == "pre":
            self.pre = max(0, self.pre - 1)
            self.out.append("\n```\n")
        elif tag == "code" and not self.pre:
            self.out.append("`")
        elif tag == "a":
            h = self.href.pop() if self.href else None
            if h and not h.startswith("#"):
                self.out.append(f" ({h})")
        elif tag in self.BLOCK or tag.startswith("h"):
            self.out.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d if self.pre else re.sub(r"\s+", " ", d))


def h2t(s):
    if not s:
        return ""
    p = _Text()
    p.feed(s)
    return re.sub(r"\n{3,}", "\n\n", "".join(p.out)).strip()


# ---------------------------------------------------------------- explode
def explode(crawl_path, outdir):
    qp = json.loads(Path(crawl_path).read_text(encoding="utf-8"))
    D, out = qp["data"], Path(outdir)
    for sub in ("pages", "assignments", "discussions"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    w = lambda p, t: (out / p).write_text(t, encoding="utf-8")

    course = D.get("course") or {}
    lines = [f"# {course.get('name')} ({course.get('course_code')})",
             f"Term: {(course.get('term') or {}).get('name')}",
             f"Teachers: {', '.join(t.get('display_name', '') for t in course.get('teachers') or [])}",
             "", "## Tabs"] + [f"- {t.get('label')} ({t.get('type')}) {t.get('full_url') or t.get('html_url')}" for t in D.get("tabs") or []]
    lines += ["", "## Grade weights"] + [f"- {g.get('name')}: {g.get('group_weight')}%" for g in D.get("assignmentGroups") or []]
    lines += ["", "## Assignments (by due date)", "", "| Due | Name | Points | My score | Types |", "|---|---|---|---|---|"]
    for a in D.get("assignments") or []:
        s = a.get("submission") or {}
        lines.append(f"| {a.get('due_at') or '-'} | {a.get('name')} | {a.get('points_possible')} | {s.get('score', '-')} | {','.join(a.get('submission_types') or [])} |")
    lines += ["", "## Calendar events"]
    for e in (D.get("calendar") or []) + (D.get("calendarAssignments") or []):
        lines.append(f"- {e.get('start_at')} | {e.get('title')} | {e.get('location_name') or ''} | {h2t(e.get('description'))[:300]}")
    lines += ["", "## Quizzes"] + [f"- {q.get('title')} | due {q.get('due_at')} | {q.get('question_count')} questions | {q.get('points_possible')} pts" for q in D.get("quizzes") or []]
    w("course.md", "\n".join(lines) + "\n")

    w("syllabus.md", "# Syllabus\n\n" + h2t(course.get("syllabus_body")) + "\n")
    fp = D.get("frontPage") or {}
    w("front_page.md", f"# {fp.get('title', 'Front page')}\n\n" + h2t(fp.get("body")) + "\n")

    mod = ["# Modules (course order)"]
    for m in D.get("modules") or []:
        mod.append(f"\n## {m.get('name')}  (unlock {m.get('unlock_at') or '-'})")
        for it in m.get("items") or []:
            ref = it.get("content_id") or it.get("page_url") or it.get("external_url") or ""
            mod.append(f"{'  ' * (it.get('indent') or 0)}- [{it.get('type')}] {it.get('title')}  {ref}")
    w("modules.md", "\n".join(mod) + "\n")

    for p in D.get("pages") or []:
        if p:
            w(f"pages/{slug(p.get('url'))}.md", f"# {p.get('title')}\n\nUpdated {p.get('updated_at')}\n\n{h2t(p.get('body'))}\n")
    for a in D.get("assignments") or []:
        w(f"assignments/{a['id']}-{slug(a.get('name'), 60)}.md",
          f"# {a.get('name')}\n\nDue {a.get('due_at')} | {a.get('points_possible')} pts\n\n{h2t(a.get('description'))}\n")

    fb = ["# My graded feedback"]
    for s in D.get("mySubmissions") or []:
        if not s:
            continue
        fb.append(f"\n## Assignment {s.get('assignment_id')}: score {s.get('score')} grade {s.get('grade')}")
        for cm in s.get("submission_comments") or []:
            fb.append(f"- {cm.get('author_name')}: {cm.get('comment')}")
        for crit, r in (s.get("rubric_assessment") or {}).items():
            fb.append(f"- rubric {crit}: {r.get('points')} {r.get('comments') or ''}")
    w("feedback.md", "\n".join(fb) + "\n")

    ann = ["# Announcements (newest first)"]
    for a in sorted(D.get("announcements") or [], key=lambda x: x.get("posted_at") or "", reverse=True):
        ann.append(f"\n## {a.get('title')}\nPosted {a.get('posted_at')} by {(a.get('author') or {}).get('display_name')}\n\n{h2t(a.get('message'))}")
    w("announcements.md", "\n".join(ann) + "\n")

    views = {v["topicId"]: v.get("view") for v in D.get("discussionViews") or [] if v}
    for t in D.get("discussions") or []:
        body = [f"# {t.get('title')}", f"Posted {t.get('posted_at')}", "", h2t(t.get("message"))]
        view = views.get(t["id"]) or {}
        names = {p["id"]: p.get("display_name") for p in view.get("participants") or []}

        def walk(es, depth=0):
            for e in es or []:
                body.append(f"{'  ' * depth}- {names.get(e.get('user_id'), 'user')}: {h2t(e.get('message'))}")
                walk(e.get("replies"), depth + 1)
        walk(view.get("view"))
        w(f"discussions/{t['id']}-{slug(t.get('title'), 60)}.md", "\n".join(body) + "\n")

    links = ["# External links (where found)"] + [f"- {l['url']}  <- {'; '.join(l['foundIn'][:3])}" for l in qp.get("links") or []]
    w("links.md", "\n".join(links) + "\n")

    files = qp.get("files") or []
    man = ["| id | name | KB | type | locked | found in |", "|---|---|---|---|---|---|"]
    for f in files:
        man.append(f"| {f['id']} | {f.get('name')} | {round((f.get('size') or 0) / 1024)} | {f.get('contentType')} | {f.get('locked')} | {'; '.join(f['foundIn'][:2])} |")
    w("files.md", "# Course files\n\n" + "\n".join(man) + "\n")
    w("errors.json", json.dumps(qp.get("errors") or [], indent=1))
    print(f"explode: {len(D.get('pages') or [])} pages, {len(D.get('assignments') or [])} assignments, "
          f"{len(D.get('announcements') or [])} announcements, {len(files)} files, {len(qp.get('links') or [])} links -> {out}")


# ---------------------------------------------------------------- download
def _fetch(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return "exists", dest.stat().st_size
    tmp = dest.with_name(dest.name + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as fh:
            shutil.copyfileobj(r, fh)
    except Exception:  # noqa: BLE001  (often SSL store issues on Windows Python; curl uses the OS store)
        sys_curl = r"C:\Windows\System32\curl.exe"
        curl = sys_curl if os.path.exists(sys_curl) else shutil.which("curl")
        if not curl:
            raise
        res = subprocess.run([curl, "-fsSL", "--retry", "2", "--max-time", "300", "-A", UA, "-o", str(tmp), url],
                             capture_output=True, timeout=330)
        if res.returncode != 0:
            tmp.unlink(missing_ok=True)
            raise RuntimeError(f"curl exit {res.returncode}: {res.stderr.decode('utf-8', 'ignore')[:150]}")
    tmp.replace(dest)
    return "ok", dest.stat().st_size


def _run(jobs, srcdir):
    srcdir.mkdir(parents=True, exist_ok=True)
    log = []

    def one(job):
        key, url, dest = job
        try:
            st, n = _fetch(url, dest)
            return {"key": key, "file": dest.name, "status": st, "bytes": n}
        except Exception as e:  # noqa: BLE001
            return {"key": key, "file": dest.name, "status": "failed", "error": str(e)[:200]}

    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for res in ex.map(one, jobs):
            log.append(res)
            print(f"{res['status']:7} {res['file']}")
    prev = srcdir / "_download_log.json"
    old = json.loads(prev.read_text(encoding="utf-8")) if prev.exists() else []
    prev.write_text(json.dumps(old + log, indent=1), encoding="utf-8")
    bad = [r for r in log if r["status"] == "failed"]
    print(f"download: {len(log) - len(bad)} ok, {len(bad)} failed (see {prev})")


def download(crawl_path, srcdir):
    qp = json.loads(Path(crawl_path).read_text(encoding="utf-8"))
    src, jobs, skipped = Path(srcdir), [], []
    for f in qp.get("files") or []:
        url = f.get("publicUrl") or f.get("url")
        if not url or f.get("locked"):
            skipped.append(f"{f['id']} {f.get('name')} ({'locked' if f.get('locked') else 'no url'})")
            continue
        jobs.append((f["id"], url, src / f"{f['id']}_{slug(f.get('name') or f.get('filename'), 120)}"))
    if skipped:
        (src.mkdir(parents=True, exist_ok=True), (src / "_skipped.txt").write_text("\n".join(skipped), encoding="utf-8"))
        print(f"skipped {len(skipped)} (see _skipped.txt)")
    _run(jobs, src)


def fetch(urls_path, srcdir):
    src, jobs = Path(srcdir), []
    for line in Path(urls_path).read_text(encoding="utf-8").splitlines():
        url = line.strip()
        if not url or url.startswith("#"):
            continue
        u = urllib.parse.urlparse(url)
        name = slug(u.netloc + "_" + urllib.parse.unquote(u.path).strip("/").replace("/", "_"), 150)
        jobs.append((url, url, src / f"web_{name}"))
    _run(jobs, src)


# ---------------------------------------------------------------- extract
def _xml_text(data, tag_text, para_tag):
    s = data.decode("utf-8", "ignore")
    s = re.sub(rf"</{para_tag}>", "\n", s)
    parts = re.findall(rf"<{tag_text}(?: [^>]*)?>(.*?)</{tag_text}>|(\n)", s, flags=re.S)
    return html.unescape("".join(a if a else b for a, b in parts))


def _pdf(path):
    try:
        import pypdf  # noqa: PLC0415
        r = pypdf.PdfReader(str(path))
        pages = [(p.extract_text() or "") for p in r.pages]
        return pages
    except Exception:  # noqa: BLE001
        pass
    exe = shutil.which("pdftotext")
    if not exe:  # Git for Windows ships one that is not on PowerShell's PATH
        for c in (r"C:\Program Files\Git\mingw64\bin\pdftotext.exe", r"C:\Program Files (x86)\Git\mingw64\bin\pdftotext.exe"):
            if os.path.exists(c):
                exe = c
                break
    if exe:
        out = subprocess.run([exe, "-layout", str(path), "-"], capture_output=True, timeout=300)
        pages = out.stdout.decode("utf-8", "ignore").split("\f")
        return pages[:-1] if len(pages) > 1 and not pages[-1].strip() else pages
    return None


def _unzip(path, dest):
    dest.mkdir(parents=True, exist_ok=True)
    total = 0
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if not str(target).startswith(str(dest.resolve())) or info.is_dir():
                continue
            total += info.file_size
            if total > 300 * 1024 * 1024:
                break
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as s, open(target, "wb") as d:
                shutil.copyfileobj(s, d)


def extract(srcdir, textdir):
    src, out = Path(srcdir), Path(textdir)
    out.mkdir(parents=True, exist_ok=True)
    for z in list(src.rglob("*.zip")):
        d = z.with_name(z.name + "_unzipped")
        if not d.exists():
            try:
                _unzip(z, d)
            except Exception as e:  # noqa: BLE001
                print(f"unzip failed {z.name}: {e}")
    index = ["| source | pages | chars | note |", "|---|---|---|---|"]
    for p in sorted(src.rglob("*")):
        if not p.is_file() or p.name.startswith("_") or p.suffix == ".part":
            continue
        rel = p.relative_to(src)
        ext = p.suffix.lower()
        dest = out / (str(rel).replace(os.sep, "__") + ".txt")
        text, pages, note = None, "", ""
        try:
            if ext == ".pdf":
                pg = _pdf(p)
                if pg is None:
                    note = "NO PDF TOOL: read with the Read tool"
                else:
                    pages = len(pg)
                    text = "".join(f"\n\n--- page {i + 1} ---\n{t}" for i, t in enumerate(pg))
                    thin = [str(i + 1) for i, t in enumerate(pg) if len(t.strip()) < 80]
                    if thin:
                        note = f"VISUAL READ NEEDED pages {','.join(thin[:40])}{'...' if len(thin) > 40 else ''}"
            elif ext == ".pptx":
                with zipfile.ZipFile(p) as z:
                    slides = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                                    key=lambda n: int(re.findall(r"\d+", n)[-1]))
                    notes = {int(re.findall(r"\d+", n)[-1]): n for n in z.namelist() if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n)}
                    chunks = []
                    for n in slides:
                        k = int(re.findall(r"\d+", n)[-1])
                        chunks.append(f"\n\n--- slide {k} ---\n" + _xml_text(z.read(n), "a:t", "a:p"))
                        if k in notes:
                            chunks.append("\n[speaker notes]\n" + _xml_text(z.read(notes[k]), "a:t", "a:p"))
                    text, pages = "".join(chunks), len(slides)
                    note = "diagrams: read visually if text is thin"
            elif ext == ".docx":
                with zipfile.ZipFile(p) as z:
                    text = _xml_text(z.read("word/document.xml"), "w:t", "w:p")
            elif ext == ".ipynb":
                nb = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
                text = "\n\n".join(f"[{c.get('cell_type')}]\n" + "".join(c.get("source") or []) for c in nb.get("cells") or [])
            elif ext in (".html", ".htm"):
                text = h2t(p.read_text(encoding="utf-8", errors="ignore"))
            elif ext in TEXT_EXT or ext == "":
                text = p.read_text(encoding="utf-8", errors="ignore")
            elif ext in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
                note = "IMAGE: read with the Read tool"
            elif ext in (".ppt", ".doc", ".xls", ".xlsx", ".key", ".pages"):
                note = "UNSUPPORTED OFFICE FORMAT: use the pdf/docx/xlsx skills or Read"
            elif ext == ".zip":
                note = "unzipped next to it"
            else:
                note = f"skipped ({ext})"
        except Exception as e:  # noqa: BLE001
            note = f"FAILED: {str(e)[:120]}"
        if text is not None:
            dest.write_text(f"SOURCE: {rel}\n{text}", encoding="utf-8")
        index.append(f"| {rel} | {pages} | {len(text or '')} | {note} |")
    (out / "_index.md").write_text("# Extracted sources\n\n" + "\n".join(index) + "\n", encoding="utf-8")
    print(f"extract: {len(index) - 2} files indexed -> {out / '_index.md'}")


# ---------------------------------------------------------------- coverage
def coverage(textdir, guidedir):
    guide = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in Path(guidedir).rglob("*.md"))
    guide += "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in Path(guidedir).rglob("*.html"))
    missing = []
    for p in sorted(Path(textdir).glob("*.txt")):
        base = p.name[:-4]
        m = re.match(r"(\d+)_", base)
        keys = [base, base.split("__")[-1]] + ([m.group(1)] if m else [])
        if not any(k and k in guide for k in keys):
            missing.append(base)
    print(f"coverage: {len(missing)} source(s) never cited")
    for b in missing:
        print("  " + b)


if __name__ == "__main__":
    cmds = {"explode": explode, "download": download, "fetch": fetch, "extract": extract, "coverage": coverage}
    if len(sys.argv) != 4 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]](sys.argv[2], sys.argv[3])
