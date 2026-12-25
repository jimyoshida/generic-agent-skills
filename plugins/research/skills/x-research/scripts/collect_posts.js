// x-research: collect posts from an X search results page and rank them by
// likes per author follower.
//
// Run with the browser's "execute JavaScript in page" tool while the tab is on
//   https://x.com/search?q=<query>&f=top
// Optional settings, prepended as a line before this script:
//   window.__XR = { target: 80, days: 90, top: 10, minViews: 10000 };
//
// It scrolls the results at a human-like pace and reads the post data the page has
// already loaded for display (original text, views, likes, author followers, ...).
// It calls no API endpoints itself. Run it ONCE: it returns immediately and keeps
// collecting in the page for a few minutes. Check on it with this line, repeated
// until the status is no longer RUNNING:
//   await new Promise((r) => setTimeout(r, 25000)); window.__XR_STATUS
// On DONE the page body is replaced with the ranked result as JSON in
// <article><pre>: read it with the "get page text" tool, because the JavaScript
// tool's return value is cut off at roughly 1,000 characters.
//
// Navigate to the search page again to start over.
(() => {
  if (window.__XR_STATUS) return window.__XR_STATUS;
  const cfg = Object.assign({ target: 80, days: 90, top: 10, minViews: 10000 }, window.__XR || {});
  cfg.days = Math.min(cfg.days, 90); // research is limited to the last 90 days
  const S = { posts: {}, unreadable: 0 };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const num = (v) => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v));

  // The post object sits in the props of a component above the <article>.
  const postOf = (el) => {
    const key = Object.keys(el).find((k) => k.startsWith('__reactFiber$'));
    for (let f = key && el[key], i = 0; f && i < 40; f = f.return, i++) {
      const t = f.memoizedProps && f.memoizedProps.tweet;
      if (t && t.id_str && t.user) return t;
    }
    return null;
  };
  const textOf = (t) => (t.note_tweet && t.note_tweet.text) || t.full_text || t.text || '';

  const read = () => {
    let added = 0;
    for (const el of document.querySelectorAll('article[data-testid="tweet"]')) {
      const t = postOf(el);
      if (!t) { S.unreadable++; continue; }
      if (S.posts[t.id_str]) continue;
      const media = ((t.extended_entities || {}).media || []).map((m) => m.type);
      S.posts[t.id_str] = {
        id: t.id_str,
        url: `https://x.com/${t.user.screen_name}/status/${t.id_str}`,
        author: t.user.name,
        username: t.user.screen_name,
        followers: num(t.user.followers_count),
        views: num(t.views && t.views.count),
        likes: num(t.favorite_count),
        reposts: num(t.retweet_count),
        quotes: num(t.quote_count),
        replies: num(t.reply_count),
        bookmarks: num(t.bookmark_count),
        posted: t.created_at ? new Date(t.created_at).toISOString() : null,
        lang: t.lang || '',
        media,
        promoted: !!t.promoted_content,
        article: t.article ? t.article.title || '' : undefined,
        text: textOf(t),
      };
      added++;
    }
    return added;
  };

  const collect = async () => {
    for (let stall = 0; stall < 6 && Object.keys(S.posts).length < cfg.target;) {
      stall = read() ? 0 : stall + 1;
      window.__XR_STATUS = `RUNNING: ${Object.keys(S.posts).length}/${cfg.target} posts`;
      window.scrollBy(0, Math.round(window.innerHeight * 1.2));
      await sleep(1500);
    }
    read();
  };

  const finish = () => {
    const all = Object.values(S.posts);
    if (!all.length) return `NO POSTS: 0 readable posts (${S.unreadable} unreadable). Take a screenshot: login wall, rate limit, no results, or changed page structure.`;

    // Rank. Too few posts over minViews -> lower the bar step by step.
    const cutoff = Date.now() - cfg.days * 86400000;
    const inWindow = all.filter((p) => !p.promoted && p.posted && Date.parse(p.posted) >= cutoff);
    const usable = inWindow.filter((p) => p.views != null && p.likes != null && p.followers > 0);
    let used = cfg.minViews;
    let eligible = [];
    for (const step of [cfg.minViews, 5000, 1000].filter((s, i) => i === 0 || s < cfg.minViews)) {
      used = step;
      eligible = usable.filter((p) => p.views >= step);
      if (eligible.length >= cfg.top) break;
    }
    for (const p of eligible) {
      p.ratio = Math.round((p.likes / p.followers) * 10000) / 10000; // likes / followers
      p.like_rate_pct = Math.round((p.likes / p.views) * 10000) / 100;
      p.reference_only = p.views < 5000 || p.followers < 100;
    }
    eligible.sort((a, b) => b.likes / b.followers - a.likes / a.followers);
    const top = eligible.slice(0, cfg.top).map((p, i) => Object.assign({ rank: i + 1 }, p));
    const out = {
      query: new URLSearchParams(location.search).get('q') || '',
      collected_at: new Date().toISOString(),
      cutoff: new Date(cutoff).toISOString().slice(0, 10),
      collected: all.length,
      ads_excluded: all.filter((p) => p.promoted).length,
      in_window: inWindow.length,
      missing_counts: inWindow.length - usable.length,
      min_views_requested: cfg.minViews,
      min_views_used: used,
      eligible: eligible.length,
      top,
      others: eligible.slice(cfg.top, cfg.top + 10).map((p) => ({
        url: p.url, views: p.views, likes: p.likes, followers: p.followers, ratio: p.ratio, text: (p.article || p.text).slice(0, 80),
      })),
    };
    const pre = document.createElement('pre');
    pre.textContent = JSON.stringify(out, null, 1);
    const art = document.createElement('article');
    art.appendChild(pre);
    document.body.replaceChildren(art);
    return `DONE: ${all.length} collected, ${eligible.length} eligible (views >= ${used}), top ${top.length}. Read the JSON with get_page_text.`;
  };

  window.__XR_STATUS = `RUNNING: 0/${cfg.target} posts`;
  collect().then(finish).then((m) => { window.__XR_STATUS = m; }, (e) => { window.__XR_STATUS = `ERROR: ${e.message}`; });
  return window.__XR_STATUS;
})();
