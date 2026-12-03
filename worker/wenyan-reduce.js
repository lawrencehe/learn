// 150 实词学习状态的唯一规则：Worker（wenyan-store.js）直接 import；两个页面里的同名函数由 scripts/wenyan-merge.py 从这里内嵌，勿在页面里改
//   done  {第几天: 打卡日期}   quiz {第几天: {first:[对,总], last:[对,总], n 做完几遍, day 最近日期}}
//   wrong {题目id: {left 还要答对几次, hit 最近一次答对的日期}}   同一天最多算答对一次
//   hist  {题目id: {n, first, last, picked:[选错的], label:{w,n,type,q,ans,why}, cleared}}  永久保留
export function wyReduce(s, op) {
  const day = op.day || '';
  if (op.op === 'check') { if (op.on) s.done[op.d] ||= day; else delete s.done[op.d]; }
  else if (op.op === 'clear') { if (op.what === 'done') s.done = {}; else if (op.what === 'quiz') s.quiz = {}; }
  else if (op.op === 'quiz') {
    const o = s.quiz[op.d] ||= { first: [op.r, op.t], n: 0 };
    o.last = [op.r, op.t]; o.n++; o.day = day;
  } else if (op.op === 'miss') {
    s.wrong[op.id] = { left: 2, hit: '' };
    const h = s.hist[op.id] ||= { n: 0, first: day, picked: [] };
    h.n++; h.last = day; h.label = op.label; delete h.cleared;
    if (op.picked && !h.picked.includes(op.picked)) h.picked = [...h.picked, op.picked].slice(-5);
  } else if (op.op === 'hit') {
    const w = s.wrong[op.id];
    if (w && w.hit !== day) {
      w.hit = day;
      if (--w.left <= 0) { delete s.wrong[op.id]; if (s.hist[op.id]) s.hist[op.id].cleared = day; }
    }
  } else if (op.op === 'merge') {                // 以前只存在浏览器里的记录，日期不详
    for (const d of op.done || []) s.done[d] ??= '';
    for (const [d, v] of Object.entries(op.quiz || {})) s.quiz[d] ||= { first: v, last: v, n: 1, day: '' };
  }
  return s;
}
