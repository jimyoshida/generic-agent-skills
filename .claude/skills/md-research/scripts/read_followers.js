// md-research: read the follower count of the Medium author whose profile page
// the tab is on. Use it for authors collect_candidates.js could not read
// (typically authors on their own <name>.medium.com subdomain): navigate the tab
// to https://medium.com/@<username> (Medium redirects as needed), then run this.
// Returns a short JSON string: {"username": ..., "followers": N} or {"error": ...}.
(() => {
  const st = window.__APOLLO_STATE__ || {};
  const m = location.pathname.match(/^\/@([^/]+)/);
  const host = location.hostname;
  const name = decodeURIComponent(m ? m[1] : host.endsWith('.medium.com') ? host.split('.')[0] : '').toLowerCase();
  const users = Object.values(st).filter((v) => v && v.__typename === 'User' && v.socialStats);
  const u = users.find((v) => (v.username || '').toLowerCase() === name);
  return JSON.stringify(u
    ? { username: u.username, followers: u.socialStats.followerCount ?? null }
    : { error: 'not found', page: name, users: users.map((v) => v.username).slice(0, 5) });
})();
