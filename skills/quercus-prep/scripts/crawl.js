// quercus-prep crawler for Quercus (Canvas LMS).
// Paste this whole file into the Chrome javascript tool while a page inside the course is
// open (the URL contains /courses/<id>). It only issues GET requests to the Canvas API with
// the user's existing session, starts the crawl in the background, and returns at once.
//
//   Progress:   window.__qp.status + ' ' + window.__qp.step
//   Summary:    window.__qp.summary            (compact; safe to read in one call)
//   Save all:   window.__qpSave()              (one JSON file into Chrome's Downloads folder)
//   Fallback:   window.__qpChunk(n)            (n-th 40000-char slice of the full JSON)
//
// The full JSON contains file download URLs with per-file verifier tokens. Keep it local.
(() => {
  const m = location.pathname.match(/\/courses\/(\d+)/);
  if (!m) return 'ERROR: open a page inside the course first (URL must contain /courses/<id>)';
  const courseId = m[1];
  const origin = location.origin;
  const api = origin + '/api/v1';
  const c = `/courses/${courseId}`;
  const qp = (window.__qp = {
    status: 'running', step: 'start', courseId, origin,
    startedAt: new Date().toISOString(), errors: [], data: {}, files: [], links: [], summary: null,
  });
  let cachedJson = null;

  const parse = (t) => JSON.parse(t.replace(/^while\(1\);/, ''));
  async function get(path) {
    let url = path.startsWith('http') ? path : api + path;
    let all = null;
    while (url) {
      let r;
      try {
        r = await fetch(url, { credentials: 'same-origin', headers: { Accept: 'application/json' } });
      } catch (e) {
        qp.errors.push({ path, error: String(e) });
        return all;
      }
      if (!r.ok) { qp.errors.push({ path, status: r.status }); return all; }
      const body = parse(await r.text());
      if (!Array.isArray(body)) return body;
      all = (all || []).concat(body);
      const next = (r.headers.get('Link') || '').split(',').find((s) => /rel="next"/.test(s));
      url = next ? next.match(/<([^>]+)>/)[1] : null;
    }
    return all;
  }
  async function pool(items, n, fn) {
    const out = [];
    let i = 0;
    const worker = async () => { while (i < items.length) { const k = i++; out[k] = await fn(items[k], k); } };
    await Promise.all(Array.from({ length: Math.min(n, items.length) }, worker));
    return out;
  }

  const fileRefs = new Map(); // file id -> Set(where)
  const linkRefs = new Map(); // external url -> Set(where)
  const note = (map, key, where) => { if (!map.has(key)) map.set(key, new Set()); map.get(key).add(where); };
  function scan(html, where) {
    if (!html) return;
    const doc = new DOMParser().parseFromString(html, 'text/html');
    doc.querySelectorAll('a[href], iframe[src], img[src], embed[src], object[data], [data-api-endpoint]').forEach((el) => {
      const raw = el.getAttribute('href') || el.getAttribute('src') || el.getAttribute('data') || el.getAttribute('data-api-endpoint');
      if (!raw || raw.startsWith('#') || raw.startsWith('mailto:') || raw.startsWith('data:')) return;
      let u;
      try { u = new URL(raw, origin); } catch { return; }
      const fm = u.pathname.match(/\/files\/(\d+)/);
      if (u.origin === origin && fm) note(fileRefs, fm[1], where);
      else if (u.origin !== origin && /^https?:$/.test(u.protocol)) note(linkRefs, u.href, where);
    });
  }

  (async () => {
    const D = qp.data;
    const step = (s) => { qp.step = s; };

    step('course');
    D.course = await get(`${c}?include[]=syllabus_body&include[]=term&include[]=public_description&include[]=teachers`);
    D.tabs = await get(`${c}/tabs`);
    D.frontPage = await get(`${c}/front_page`);

    step('modules');
    D.modules = (await get(`${c}/modules?include[]=items&include[]=content_details&per_page=100`)) || [];
    for (const mod of D.modules) {
      if (!mod.items && mod.items_url) {
        const sep = mod.items_url.includes('?') ? '&' : '?';
        mod.items = (await get(`${mod.items_url}${sep}per_page=100&include[]=content_details`)) || [];
      }
    }

    step('assignments');
    D.assignmentGroups = await get(`${c}/assignment_groups?include[]=assignments&per_page=100`);
    D.assignments = (await get(`${c}/assignments?per_page=100&order_by=due_at&include[]=submission`)) || [];
    const graded = D.assignments.filter((a) => a.submission && (a.submission.score != null || a.submission.workflow_state === 'graded'));
    D.mySubmissions = await pool(graded, 6, (a) =>
      get(`${c}/assignments/${a.id}/submissions/self?include[]=submission_comments&include[]=rubric_assessment`));
    D.quizzes = await get(`${c}/quizzes?per_page=100`);

    step('pages');
    // The Pages index is often hidden from students (404), but module items still link pages.
    D.pagesIndex = (await get(`${c}/pages?per_page=100`)) || [];
    const slugs = new Set(D.pagesIndex.map((p) => p.url));
    D.modules.forEach((mod) => (mod.items || []).forEach((it) => { if (it.type === 'Page' && it.page_url) slugs.add(it.page_url); }));
    D.pages = await pool([...slugs], 6, (s) => get(`${c}/pages/${encodeURIComponent(s)}`));
    // Follow links between pages (and from the syllabus, front page, assignments) two levels deep.
    const pageRe = new RegExp(`/courses/${courseId}/pages/([^"'?#/<>\\s]+)`, 'g');
    for (let round = 0; round < 2; round++) {
      const html = [D.course && D.course.syllabus_body, D.frontPage && D.frontPage.body,
        ...D.pages.map((p) => p && p.body), ...D.assignments.map((a) => a.description)].join(' ');
      const fresh = [...new Set([...html.matchAll(pageRe)].map((x) => decodeURIComponent(x[1])))].filter((s) => !slugs.has(s));
      if (!fresh.length) break;
      fresh.forEach((s) => slugs.add(s));
      D.pages = D.pages.concat(await pool(fresh, 6, (s) => get(`${c}/pages/${encodeURIComponent(s)}`)));
    }

    step('announcements');
    D.announcements = await get(`/announcements?context_codes[]=course_${courseId}&start_date=2000-01-01&end_date=2100-01-01&per_page=100`);

    step('discussions');
    D.discussions = (await get(`${c}/discussion_topics?per_page=100`)) || [];
    const busy = D.discussions.filter((t) => (t.discussion_subentry_count || 0) > 0).slice(0, 80);
    D.discussionViews = await pool(busy, 4, async (t) => ({ topicId: t.id, view: await get(`${c}/discussion_topics/${t.id}/view`) }));

    step('calendar');
    D.calendar = await get(`/calendar_events?context_codes[]=course_${courseId}&all_events=true&per_page=100`);
    D.calendarAssignments = await get(`/calendar_events?type=assignment&context_codes[]=course_${courseId}&all_events=true&per_page=100`);

    step('files index');
    D.filesIndex = await get(`${c}/files?per_page=100`); // often 401/403 for students; that is fine
    D.folders = await get(`${c}/folders?per_page=100`);

    step('scanning html');
    scan(D.course && D.course.syllabus_body, 'syllabus');
    scan(D.frontPage && D.frontPage.body, 'front page');
    (D.pages || []).forEach((p) => p && scan(p.body, `page: ${p.title}`));
    D.assignments.forEach((a) => scan(a.description, `assignment: ${a.name}`));
    (D.quizzes || []).forEach((q) => scan(q.description, `quiz: ${q.title}`));
    (D.announcements || []).forEach((a) => scan(a.message, `announcement: ${a.title}`));
    D.discussions.forEach((t) => scan(t.message, `discussion: ${t.title}`));
    (D.discussionViews || []).forEach((v) => {
      const walk = (es) => (es || []).forEach((e) => { scan(e.message, `discussion reply: ${v.topicId}`); walk(e.replies); });
      walk(v.view && v.view.view);
    });
    (D.mySubmissions || []).forEach((s) => s && (s.submission_comments || []).forEach((cm) =>
      (cm.attachments || []).forEach((at) => note(fileRefs, String(at.id), `feedback: assignment ${s.assignment_id}`))));
    for (const mod of D.modules) {
      for (const it of mod.items || []) {
        const where = `module: ${mod.name} > ${it.title}`;
        if (it.type === 'File' && it.content_id) note(fileRefs, String(it.content_id), where);
        if ((it.type === 'ExternalUrl' || it.type === 'ExternalTool') && (it.external_url || it.html_url)) note(linkRefs, it.external_url || it.html_url, where);
      }
    }
    const folderPath = new Map((D.folders || []).map((f) => [f.id, f.full_name]));
    const known = new Map((D.filesIndex || []).map((f) => [String(f.id), f]));
    for (const f of known.values()) note(fileRefs, String(f.id), `files: ${folderPath.get(f.folder_id) || f.folder_id}`);

    step('file metadata');
    const ids = [...fileRefs.keys()];
    const metas = await pool(ids, 6, async (id) => known.get(id) || (await get(`${c}/files/${id}`)) || (await get(`/files/${id}`)));
    qp.files = ids.map((id, k) => {
      const f = metas[k] || {};
      return {
        id, name: f.display_name || null, filename: f.filename || null, size: f.size || null,
        contentType: f['content-type'] || null, updatedAt: f.updated_at || null, url: f.url || null,
        locked: !!f.locked_for_user, foundIn: [...fileRefs.get(id)],
      };
    });
    // Quercus /files/<id>/download URLs need the browser session. public_url gives a short-lived
    // inst-fs link that works without cookies, so the Python downloader can fetch it directly.
    step('public urls');
    await pool(qp.files.filter((f) => !f.locked), 6, async (f) => {
      const r = await get(`/files/${f.id}/public_url`);
      f.publicUrl = (r && r.public_url) || null;
    });
    qp.urlsFetchedAt = new Date().toISOString();
    qp.links = [...linkRefs.entries()].map(([url, w]) => ({ url, foundIn: [...w] }));

    step('summary');
    const course = D.course || {};
    const now = Date.now();
    qp.summary = {
      course: { id: courseId, name: course.name, code: course.course_code, term: course.term && course.term.name,
        teachers: (course.teachers || []).map((t) => t.display_name) },
      tabs: (D.tabs || []).map((t) => `${t.label}${t.type === 'external' ? ' (external tool)' : ''}`),
      counts: {
        modules: D.modules.length, moduleItems: D.modules.reduce((n, m) => n + (m.items || []).length, 0),
        pages: (D.pages || []).length, assignments: D.assignments.length, quizzes: (D.quizzes || []).length,
        announcements: (D.announcements || []).length, discussions: D.discussions.length,
        files: qp.files.length, lockedFiles: qp.files.filter((f) => f.locked).length,
        filesWithoutUrl: qp.files.filter((f) => !f.url).length,
        totalMB: +(qp.files.reduce((n, f) => n + (f.size || 0), 0) / 1048576).toFixed(1),
        externalLinks: qp.links.length,
      },
      weights: (D.assignmentGroups || []).map((g) => ({ group: g.name, weight: g.group_weight })),
      upcoming: D.assignments.filter((a) => a.due_at && Date.parse(a.due_at) > now)
        .map((a) => ({ name: a.name, due: a.due_at, points: a.points_possible })),
      examMentions: [
        ...D.assignments.filter((a) => /exam|midterm|final|test|quiz/i.test(a.name)).map((a) => ({ kind: 'assignment', name: a.name, due: a.due_at })),
        ...(D.calendar || []).filter((e) => /exam|midterm|final|test/i.test(e.title || '')).map((e) => ({ kind: 'event', name: e.title, start: e.start_at, where: e.location_name })),
        ...(D.announcements || []).filter((a) => /exam|midterm|final|test|review/i.test(a.title || '')).map((a) => ({ kind: 'announcement', name: a.title, posted: a.posted_at })),
      ],
      linkHosts: Object.entries(qp.links.reduce((acc, l) => { const h = new URL(l.url).host; acc[h] = (acc[h] || 0) + 1; return acc; }, {}))
        .sort((a, b) => b[1] - a[1]).slice(0, 25),
      errors: qp.errors.length,
    };
    qp.finishedAt = new Date().toISOString();
    qp.status = 'done';
  })().catch((e) => { qp.status = 'failed'; qp.fatal = String((e && e.stack) || e); });

  const full = () => cachedJson || (cachedJson = JSON.stringify({ ...qp, summary: qp.summary }));
  window.__qpSave = (name) => {
    const blob = new Blob([full()], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name || `quercus-crawl-${courseId}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    return { saved: a.download, bytes: blob.size };
  };
  window.__qpChunk = (n, size = 40000) => {
    const s = full();
    return { n, total: Math.ceil(s.length / size), text: s.slice(n * size, (n + 1) * size) };
  };
  return `crawl started for course ${courseId}; poll window.__qp.status`;
})();
