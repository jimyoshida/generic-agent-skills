// x-research: read one post and the author's own thread below it, in the original
// language (X may show an automatic translation on screen).
//
// Run with the browser's "execute JavaScript in page" tool while the tab is on
//   https://x.com/<username>/status/<id>
// It reads only data the page has already loaded; it calls no API endpoints.
// The page body is replaced with the result as JSON in <article><pre>: read it
// with the "get page text" tool. Returns a one-line summary.
await (async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const id = (location.pathname.match(/\/status\/(\d+)/) || [])[1];
  const postOf = (el) => {
    const key = Object.keys(el).find((k) => k.startsWith('__reactFiber$'));
    for (let f = key && el[key], i = 0; f && i < 40; f = f.return, i++) {
      const t = f.memoizedProps && f.memoizedProps.tweet;
      if (t && t.id_str && t.user) return t;
    }
    return null;
  };
  const textOf = (t) => (t.note_tweet && t.note_tweet.text) || t.full_text || t.text || '';
  const noQuery = (u) => (u || '').split('?')[0];
  // Long-form X Article attached to a post.
  const articleOf = (t, max) => {
    if (!t.article) return undefined;
    const blocks = Object.values((t.article.content_state || {}).blocks || {});
    const body = blocks.map((b) => b.text || '').filter(Boolean).join('\n');
    return {
      title: t.article.title || '',
      summary: t.article.summary_text || t.article.preview_text || '',
      body: body.slice(0, max),
      body_chars: body.length,
    };
  };
  const urlsOf = (t) => [
    ...((t.entities || {}).urls || []),
    ...(((t.note_tweet || {}).entity_set || {}).urls || []),
  ];
  const shape = (t) => ({
    id: t.id_str,
    text: textOf(t),
    article: articleOf(t, 15000),
    links: [...new Set(urlsOf(t).map((u) => noQuery(u.expanded_url)))],
    media: ((t.extended_entities || {}).media || []).map((m) => ({
      type: m.type,
      alt: m.ext_alt_text || '',
      seconds: m.video_info && m.video_info.duration_millis ? Math.round(m.video_info.duration_millis / 1000) : undefined,
    })),
    quoted: t.quoted_status && t.quoted_status.user
      ? { username: t.quoted_status.user.screen_name, text: textOf(t.quoted_status), article: articleOf(t.quoted_status, 3000) }
      : undefined,
  });

  // The thread is the unbroken run of posts by the same author from the main post.
  const thread = [];
  const seen = new Set();
  let author = null;
  let ended = false;
  let stall = 0;
  for (let i = 0; i < 15 && !ended && stall < 4; i++) {
    let added = 0;
    for (const el of document.querySelectorAll('article[data-testid="tweet"]')) {
      const t = postOf(el);
      if (!t || seen.has(t.id_str)) continue;
      if (!author) {
        if (t.id_str !== id) continue; // parent posts above the main one
        author = t.user.screen_name;
      } else if (t.user.screen_name !== author) { ended = true; break; }
      seen.add(t.id_str);
      thread.push(shape(t));
      added++;
    }
    stall = added ? 0 : stall + 1;
    if (!ended) { if (author) window.scrollBy(0, Math.round(window.innerHeight * 0.8)); await sleep(1200); }
  }
  if (!thread.length) return 'NOT FOUND: the post could not be read. Take a screenshot (deleted, login wall, or still loading).';
  const pre = document.createElement('pre');
  pre.textContent = JSON.stringify({ username: author, posts: thread.length, thread }, null, 1);
  const art = document.createElement('article');
  art.appendChild(pre);
  document.body.replaceChildren(art);
  return `DONE: @${author}, ${thread.length} post(s). Read the JSON with get_page_text.`;
})();
