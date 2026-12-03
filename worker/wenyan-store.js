// 150 实词（chinese/classical-150-words.html、classical-150-quiz.html）的学习记录，所有设备共用一份：
//   state      见 wenyan-reduce.js     seen 最近处理过的操作 uid（断网重发时去重）
//   ev:<日期>  打卡、取消打卡、清空     run:<日期>:<id> 一次做题（边做边更新）
// API：GET /api/wenyan/state    GET /api/wenyan/events?days=14 → {日期: {ev:[], runs:[]}}
//      POST /api/wenyan/ops {ops:[{uid, op, day, …}]} → {state}     op:'run' 存一次做题，其余见 wenyan-reduce.js
import { DurableObject } from 'cloudflare:workers';
import { wyReduce } from './wenyan-reduce.js';

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'Content-Type': 'application/json; charset=utf-8' } });
const DAY = /^\d{4}-\d\d-\d\d$/;

export class WenyanStore extends DurableObject {
  async fetch(req) {
    const url = new URL(req.url), p = url.pathname.replace(/^\/api\/wenyan/, ''), st = this.ctx.storage;
    const state = async () => ({ done: {}, quiz: {}, wrong: {}, hist: {}, ...((await st.get('state')) || {}) });
    if (req.method === 'GET' && p === '/state') return json(await state());
    if (req.method === 'GET' && p === '/events') {
      const days = Math.max(1, Math.min(120, Number(url.searchParams.get('days')) || 14));
      const out = {}, from = new Date(Date.now() + 8 * 3600e3 - (days - 1) * 864e5).toISOString().slice(0, 10);
      const at = d => (out[d] ||= { ev: [], runs: [] });
      for (const [k, v] of await st.list({ start: 'ev:' + from, end: 'ev;' })) at(k.slice(3)).ev = v;
      for (const [k, v] of await st.list({ start: 'run:' + from, end: 'run;' })) at(k.slice(4, 14)).runs.push(v);
      return json(out);
    }
    if (req.method === 'POST' && p === '/ops') {
      const body = await req.json().catch(() => null);
      if (!body || !Array.isArray(body.ops)) return json({ error: '格式不对' }, 400);
      // 先把要读的都读出来再改：全程在一个事务里，读写不会和别的请求交错
      const s = await st.transaction(async tx => {
        const s = { done: {}, quiz: {}, wrong: {}, hist: {}, ...((await tx.get('state')) || {}) };
        let seen = (await tx.get('seen')) || [];
        const has = new Set(seen);
        for (const op of body.ops) {
          if (!op || typeof op.uid !== 'string' || has.has(op.uid) || !DAY.test(op.day || '')) continue;
          has.add(op.uid); seen.push(op.uid);
          if (op.op === 'run') {
            if (op.run && typeof op.run.id === 'string') await tx.put(`run:${op.day}:${op.run.id.slice(0, 40)}`, op.run);
            continue;
          }
          wyReduce(s, op);
          if (op.op === 'check' || op.op === 'clear') {
            const k = 'ev:' + op.day, arr = (await tx.get(k)) || [];
            arr.push({ op: op.op, d: op.d, on: op.on, what: op.what, at: op.at });
            await tx.put(k, arr.slice(-300));
          }
        }
        await tx.put('state', s);
        await tx.put('seen', seen.slice(-1500));
        return s;
      });
      return json({ state: s });
    }
    return json({ error: 'not found' }, 404);
  }
}
