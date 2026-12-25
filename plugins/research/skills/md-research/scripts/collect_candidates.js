// md-research: collect candidate articles from a Medium search results page.
//
// Run with the browser's "execute JavaScript in page" tool while the tab is on
//   https://medium.com/search?q=<theme>
// Set the number of candidates first by prepending a line such as
//   window.__MDR_TARGET = 80;
// (default 80).
//
// What it does:
//   1. Clicks "Show more" until TARGET results are listed or no more load.
//   2. Reads each result's metadata (claps, responses, publish date, reading
//      time, member-only flag, author, publication) from the page's Apollo cache.
//   3. Fetches each author's public profile page (https://medium.com/@<username>)
//      and reads the follower count from it. No API endpoints are called.
//   4. Replaces the page body with the result as JSON inside <article><pre>, so it
//      can be read in full with the "get page text" tool (the JS tool's return
//      value is too short for it). Returns a one-line summary.
//
// Reload the search page if you need to run it again. The leading `await` relies
// on the tool's top-level-await (REPL) evaluation, so the summary is returned
// only after collection finishes.
await (async () => {
  const TARGET = window.__MDR_TARGET || 80;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  for (let i = 0; i < 20 && document.querySelectorAll('article').length === 0; i++) await sleep(500);

  // 1. Load more results.
  let stall = 0;
  while (document.querySelectorAll('article').length < TARGET && stall < 3) {
    const before = document.querySelectorAll('article').length;
    const btn = [...document.querySelectorAll('button')].find((b) => b.innerText.trim() === 'Show more');
    if (btn) btn.click(); else window.scrollTo(0, document.body.scrollHeight);
    await sleep(2000);
    stall = document.querySelectorAll('article').length > before ? 0 : stall + 1;
  }

  // 2. Post ids in result order, then metadata from the Apollo cache.
  const ids = [];
  for (const a of document.querySelectorAll('article')) {
    for (const link of a.querySelectorAll('a[href]')) {
      const m = link.pathname.match(/-([0-9a-f]{8,12})$/) || link.pathname.match(/^\/p\/([0-9a-f]{8,12})$/);
      if (m) { if (!ids.includes(m[1])) ids.push(m[1]); break; }
    }
  }
  let cache = {};
  try { cache = window.__APOLLO_CLIENT__.cache.extract(); } catch (e) { /* fall back to SSR state */ }
  cache = Object.assign({}, window.__APOLLO_STATE__ || {}, cache);
  const ref = (r) => (r && r.__ref ? cache[r.__ref] : null);

  const items = [];
  for (const id of ids.slice(0, TARGET)) {
    const p = cache['Post:' + id];
    if (!p) { items.push({ id, error: 'not in cache' }); continue; }
    const u = ref(p.creator) || {};
    const c = ref(p.collection);
    items.push({
      id,
      url: (p.mediumUrl || '').split('?')[0],
      title: p.title || '',
      author: u.name || '',
      username: u.username || '',
      publication: c ? c.name || '' : '',
      claps: p.clapCount ?? null,
      responses: p.postResponses ? p.postResponses.count ?? null : null,
      published: p.firstPublishedAt ? new Date(p.firstPublishedAt).toISOString().slice(0, 10) : null,
      reading_min: p.readingTime ? Math.round(p.readingTime * 10) / 10 : null,
      member_only: !!p.isLocked,
      followers: null,
    });
  }

  // 3. Follower counts from public profile pages (4 at a time).
  const users = [...new Set(items.map((x) => x.username).filter(Boolean))];
  const followers = {};
  const readFollowers = async (name) => {
    try {
      const res = await fetch('/@' + encodeURIComponent(name), { credentials: 'include' });
      if (!res.ok) return null;
      const html = await res.text();
      const start = html.indexOf('window.__APOLLO_STATE__');
      if (start < 0) return null;
      const from = html.indexOf('{', start);
      const end = html.indexOf('</script>', from);
      const st = JSON.parse(html.slice(from, end).trim().replace(/;$/, ''));
      const user = Object.values(st).find((v) => v && v.__typename === 'User'
        && (v.username || '').toLowerCase() === name.toLowerCase() && v.socialStats);
      return user ? user.socialStats.followerCount ?? null : null;
    } catch (e) {
      return null;
    }
  };
  for (let i = 0; i < users.length; i += 4) {
    const batch = users.slice(i, i + 4);
    const got = await Promise.all(batch.map(readFollowers));
    batch.forEach((n, k) => { followers[n] = got[k]; });
    await sleep(300);
  }
  for (const x of items) if (x.username) x.followers = followers[x.username] ?? null;

  // 4. Hand the result over through the page text.
  const q = new URLSearchParams(location.search).get('q') || '';
  const out = { query: q, collected_at: new Date().toISOString(), requested: TARGET, found: items.length, candidates: items };
  const pre = document.createElement('pre');
  pre.textContent = JSON.stringify(out);
  const art = document.createElement('article');
  art.appendChild(pre);
  document.body.replaceChildren(art);
  const noF = items.filter((x) => x.followers == null).length;
  return `md-research: ${items.length} candidates, ${noF} without follower count. Read the JSON with get_page_text.`;
})();
