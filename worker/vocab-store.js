// 中考词汇（english/zhongkao-vocab.html）的学习记录，存在一个 Durable Object 里，所有设备共用一份：
//   state      { log: {批次日期: [各轮完成日期]}, wrong: {题目id: 还要答对几次}, open: {卷号: 待批改的纸质复习卷},
//                hist: {题目id: {n 错过几次, first, last, typed: [写错的答案], cleared 移出易错本的日期}}（永久保留，家长记录页用） }
//   ev:<日期>  当天的做题记录（屏幕复习、易错本、练习、纸质卷批改）
//   sheet:<卷号> 打印的纸质卷（题目、答案快照），批改时按题号对答案
// API（都在 /api/vocab/ 下，需要登录或管理口令）：
//   GET  state                    → state
//   GET  events?days=14           → {日期: [记录…]}
//   GET  sheet/<卷号>              → 纸质卷
//   POST ops {ops: [...]}          → 依次执行，返回 {state, id?}
//     {op:'miss', id, day?, typed?, retry?}  {op:'hit', id, day?}  {op:'histset', hist}  {op:'histpatch', patch: {id: 字段}}  {op:'log', batch, day, base}  {op:'merge', log, wrong}
//     {op:'event', event}    {op:'sheet', sheet} → 返回卷号    {op:'grade', id, wrong:[题号], typed:{题号:写的答案}, day?, force?}  {op:'cancel', id}
import { DurableObject } from 'cloudflare:workers';

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'Content-Type': 'application/json; charset=utf-8' } });
const EMPTY = () => ({ log: {}, wrong: {}, open: {}, hist: {} });
// 北京时间的日期（客户端没传日期时用）
const today = () => new Date(Date.now() + 8 * 3600e3).toISOString().slice(0, 10);

export class VocabStore extends DurableObject {
  async fetch(req) {
    const url = new URL(req.url);
    const p = url.pathname.replace(/^\/api\/vocab/, '');
    const st = this.ctx.storage;
    const state = async () => ({ ...EMPTY(), ...((await st.get('state')) || {}) });

    if (req.method === 'GET' && p === '/state') return json(await state());
    if (req.method === 'GET' && p === '/events') {
      const days = Math.max(1, Math.min(90, Number(url.searchParams.get('days')) || 14));
      const m = await st.list({ prefix: 'ev:', reverse: true, limit: days });
      return json(Object.fromEntries([...m].map(([k, v]) => [k.slice(3), v])));
    }
    if (req.method === 'GET' && p.startsWith('/sheet/')) {
      const s = await st.get('sheet:' + decodeURIComponent(p.slice(7)));
      return s ? json(s) : json({ error: '没有这个卷号' }, 404);
    }
    if (req.method === 'POST' && p === '/ops') {
      const body = await req.json().catch(() => null);
      if (!body || !Array.isArray(body.ops)) return json({ error: '格式不对' }, 400);
      const s = await state(), out = {};
      const addEvent = async ev => {
        const k = 'ev:' + ev.day, arr = (await st.get(k)) || [];
        arr.push({ ...ev, at: Date.now() });
        await st.put(k, arr.slice(-300));
      };
      const miss = (id, day = today(), typed = '', count = true) => {
        s.wrong[id] = 2;
        const h = s.hist[id] ||= { n: 0, first: day, typed: [] };
        if (count) h.n++;                                // 同一次复习里重做又错，不重复计数
        if (h.first && day < h.first) h.first = day;      // first 为空 = 早于记录开始，保持不变
        if (!h.last || day > h.last) h.last = day;
        delete h.cleared;
        if (typed && !h.typed.includes(typed)) h.typed = [...h.typed, typed].slice(-5);
      };
      const hit = (id, day = today()) => {
        if (s.wrong[id] && --s.wrong[id] <= 0) { delete s.wrong[id]; if (s.hist[id]) s.hist[id].cleared = day; }
      };
      const release = batch => {                       // 这批的这一轮已经完成：从还没批改的旧复习卷里拿掉
        for (const [id, o] of Object.entries(s.open)) {
          o.batches = o.batches.filter(b => b !== batch);
          if (!o.batches.length) delete s.open[id];
        }
      };
      const log = (batch, day, base) => {
        const arr = s.log[batch] || base || [];
        if (arr[arr.length - 1] !== day) arr.push(day);
        s.log[batch] = arr;
        release(batch);
      };
      for (const op of body.ops) {
        if (op.op === 'miss') miss(op.id, op.day, op.typed, !op.retry);
        else if (op.op === 'hit') hit(op.id, op.day);
        else if (op.op === 'histpatch') { for (const [id, p] of Object.entries(op.patch || {})) if (s.hist[id]) Object.assign(s.hist[id], p); }
        else if (op.op === 'histset') { for (const [id, h] of Object.entries(op.hist || {})) if (!s.hist[id]) s.hist[id] = h; }
        else if (op.op === 'log') log(op.batch, op.day, op.base);
        else if (op.op === 'merge') {
          for (const [b, arr] of Object.entries(op.log || {})) if (!s.log[b] || arr.length > s.log[b].length) s.log[b] = arr;
          for (const [id, n] of Object.entries(op.wrong || {})) s.wrong[id] = Math.max(s.wrong[id] || 0, n);
        } else if (op.op === 'event') await addEvent(op.event);
        else if (op.op === 'sheet') {
          const sh = op.sheet, seqKey = 'seq:' + sh.day, seq = (await st.get(seqKey)) || 0;
          const pre = `${sh.day.slice(5, 7)}${sh.day.slice(8, 10)}-`, sig = JSON.stringify([sh.kind, sh.items.map(it => it.id)]);
          // 同一天重复打印同一张卷（比如打印对话框取消后重打）：沿用原来的卷号
          for (let i = seq; i >= 1 && !out.id; i--) {
            const old = await st.get('sheet:' + pre + i);
            if (old && !old.graded && JSON.stringify([old.kind, old.items.map(it => it.id)]) === sig) out.id = old.id;
          }
          if (!out.id) {
            await st.put(seqKey, seq + 1);
            sh.id = pre + (seq + 1);
            sh.created = Date.now();
            await st.put('sheet:' + sh.id, sh);
            out.id = sh.id;
          }
          const fresh = await st.get('sheet:' + out.id);
          if (fresh.kind === 'review' && fresh.mark.length) {
            fresh.mark.forEach(m => release(m.batch));     // 新卷接管这些批次，旧的未批改卷不再占着
            s.open[fresh.id] = { day: fresh.day, batches: fresh.mark.map(m => m.batch) };
          }
        } else if (op.op === 'cancel') {
          delete s.open[op.id];                          // 打印了但不做的复习卷：撤销后批次重新显示到期
        } else if (op.op === 'grade') {
          const sh = await st.get('sheet:' + op.id);
          if (!sh) return json({ error: `没有卷号 ${op.id}` }, 404);
          if (sh.graded && !op.force) return json({ error: `卷 ${op.id} 已经批改过（${sh.graded.day}）` }, 409);
          const wrongNos = new Set((op.wrong || []).map(Number)), typed = op.typed || {}, day = op.day || sh.day;
          const wrong = [];
          sh.items.forEach((it, i) => {
            if (wrongNos.has(i + 1)) { miss(it.id, day, typed[i + 1] || ''); wrong.push({ no: i + 1, id: it.id, label: it.label, q: it.q, ans: it.ans, typed: typed[i + 1] || '' }); }
            else hit(it.id, day);
          });
          // 只记这张卷还占着的批次（被后来的复习接管过的批次不重复记轮次）
          const still = s.open[sh.id]?.batches || [];
          if (sh.kind === 'review') sh.mark.filter(m => still.includes(m.batch)).forEach(m => log(m.batch, day, m.base));
          delete s.open[sh.id];
          sh.graded = { day, wrong: [...wrongNos], typed, at: Date.now() };
          await st.put('sheet:' + sh.id, sh);
          await addEvent({ kind: sh.kind, src: 'paper', day, sheet: sh.id, title: sh.title, total: sh.items.length, right: sh.items.length - wrong.length, wrong, finished: true });
          out.graded = { id: sh.id, total: sh.items.length, wrong };
        }
      }
      await st.put('state', s);
      return json({ state: s, ...out });
    }
    return json({ error: 'not found' }, 404);
  }
}
