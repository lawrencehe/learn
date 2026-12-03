/* 学习记录：先写本机，再发到服务器；发不出去就留在本机，下次打开补发 */
const WY = (() => {
  const API = /^https?:$/.test(location.protocol) ? '/api/wenyan' : null;
  const K = 'wy150-state', Q = 'wy150-pending';
  const EMPTY = () => ({ done: {}, quiz: {}, wrong: {}, hist: {} });
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  let S = { ...EMPTY(), ...store.get(K, {}) }, mem = store.get(Q, []), busy = false;
  const subs = [];
  const pend = () => store.get(Q, mem), setPend = v => { mem = v; store.set(Q, v); };
  const changed = () => { store.set(K, S); subs.forEach(f => f()); };
  const adopt = st => { S = { ...EMPTY(), ...st }; pend().forEach(op => wyReduce(S, JSON.parse(JSON.stringify(op)))); changed(); };
  async function flush() {
    if (!API || busy) return;
    busy = true;
    try {
      let ops;
      while ((ops = pend().slice(0, 100)).length) {
        const r = await fetch(API + '/ops', { method: 'POST', redirect: 'error', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops }) });
        if (!r.ok) throw 0;
        const st = (await r.json()).state, sent = new Set(ops.map(o => o.uid));
        setPend(pend().filter(o => !sent.has(o.uid)));
        adopt(st);
      }
    } catch (e) {}
    busy = false;
  }
  async function pull() {
    if (!API) return;
    await flush();
    try { const r = await fetch(API + '/state', { cache: 'no-store', redirect: 'error' }); if (r.ok) adopt(await r.json()); } catch (e) {}
  }
  function send(...ops) {
    ops = ops.map(o => ({ uid: uid(), day: today(), at: Date.now(), ...o }));
    ops.forEach(o => wyReduce(S, JSON.parse(JSON.stringify(o))));
    // 同一次做题只需要补发最新的一份
    const runs = new Set(ops.filter(o => o.op === 'run').map(o => o.run.id));
    if (API) setPend([...pend().filter(o => busy || o.op !== 'run' || !runs.has(o.run.id)), ...ops]);
    changed(); flush();
  }
  if (!store.get('wy150-merged', 0)) {
    store.set('wy150-merged', 1);
    const done = store.get('wy150-done', []), quiz = store.get('wy150-quiz', {});
    if (done.length || Object.keys(quiz).length) send({ op: 'merge', done, quiz });
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) pull(); });
  window.addEventListener('online', pull);
  return { get s() { return S; }, send, pull, uid, today, on: f => subs.push(f) };
})();
/* 错题列表（两个页面共用） */
const wyMd = s => s ? `${+s.slice(5, 7)}月${+s.slice(8)}日` : '';
const wyWrongHTML = mode => {
  const s = WY.s, ids = Object.keys(s.hist).filter(id => !!s.wrong[id] === (mode === 'in'));
  ids.sort((a, b) => (s.hist[b].last || '').localeCompare(s.hist[a].last || '') || s.hist[b].n - s.hist[a].n);
  return ids.length ? ids.map(id => { const h = s.hist[id], l = h.label; return `<details class="wi"><summary><b class="wiw">${esc(l.w)}</b><span>${esc(l.type === '相同一项' ? '意思相同的一项：' + l.ans : l.q)}</span><small>错 ${h.n} 次${s.wrong[id] ? ` · 还要答对 ${s.wrong[id].left} 次` : ''}</small></summary><div class="wib"><p>正确答案：<b>${esc(l.ans)}</b></p>${h.picked.length ? `<p>我选过：${h.picked.map(esc).join('；')}</p>` : ''}<p class="muted">${esc(l.why)}</p><p class="muted">最近一次错：${wyMd(h.last)}${h.cleared ? ` · ${wyMd(h.cleared)}掌握` : ''}</p></div></details>`; }).join('')
    : `<p class="muted">${mode === 'in' ? '错题本是空的。' : '还没有已掌握的错题。'}</p>`;
};
