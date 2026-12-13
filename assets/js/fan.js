/* Draws Monte Carlo results as SVG: the equity fan and the drawdown histogram. */
(function (root) {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  function niceTicks(lo, hi, n) {
    const span = hi - lo || 1, raw = span / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n) || mag * 10;
    const out = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(v);
    return out;
  }

  /** opts: { log, animate, labels } */
  function fan(svg, res, opts = {}) {
    const W = svg.clientWidth || 600, H = svg.clientHeight || 320;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = "";
    const narrow = W < 460;
    const m = { l: narrow ? 46 : 58, r: opts.labels === false ? 10 : narrow ? 54 : 74, t: 12, b: 28 };
    const gold = css("--gold"), hi = css("--gold-hi"), muted = css("--muted"), line = css("--line"), ink = css("--ink");
    const { steps, bands, paths, capital } = res;
    const N = steps[steps.length - 1];
    let ymin = Math.min(capital, ...bands[0]), ymax = Math.max(capital, ...bands[4]);
    const log = !!opts.log && ymin > 0;
    const tf = log ? Math.log10 : (v) => v;
    if (!log) { ymin = Math.max(0, ymin - (ymax - ymin) * 0.05); ymax += (ymax - ymin) * 0.05; }
    const y0 = tf(log ? ymin * 0.95 : ymin), y1 = tf(log ? ymax * 1.05 : ymax);
    const X = (t) => m.l + (t / N) * (W - m.l - m.r);
    const Y = (v) => m.t + (1 - (tf(Math.max(v, 1e-9)) - y0) / (y1 - y0)) * (H - m.t - m.b);

    // grid + y axis
    const g = el("g", { "font-size": 12, fill: muted, "font-family": "IBM Plex Sans, sans-serif" }, svg);
    let ticks;
    if (log) {
      ticks = [];
      for (let e = Math.floor(y0); e <= Math.ceil(y1); e++) [1, 2, 5].forEach((k) => { const v = k * 10 ** e; if (tf(v) >= y0 && tf(v) <= y1) ticks.push(v); });
    } else ticks = niceTicks(ymin, ymax, 5);
    ticks.forEach((v) => {
      el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), stroke: line, "stroke-width": 1 }, g);
      el("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, g).textContent = CRMC.inr(v, true);
    });
    niceTicks(0, N, narrow ? 3 : 5).forEach((t) => {
      el("text", { x: X(t), y: H - 8, "text-anchor": "middle" }, g).textContent = t === 0 ? "trade 0" : t;
    });
    // starting capital
    el("line", { x1: m.l, x2: W - m.r, y1: Y(capital), y2: Y(capital), stroke: muted, "stroke-dasharray": "4 4", "stroke-width": 1 }, svg);

    // typed arrays' map() returns numbers, so convert to plain arrays first
    const pts = (arr) => Array.from(arr, (v, k) => `${X(steps[k]).toFixed(1)},${Y(v).toFixed(1)}`);
    const poly = (arr) => pts(arr).join(" ");
    const area = (lo, up) => pts(up).concat(pts(lo).reverse()).join(" ");
    const clipId = "c" + Math.random().toString(36).slice(2, 8);
    const clip = el("clipPath", { id: clipId }, el("defs", {}, svg));
    const cr = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b }, clip);
    const body = el("g", { "clip-path": `url(#${clipId})` }, svg);

    // sample paths, faint
    paths.forEach((p) => el("polyline", { points: poly(p), fill: "none", stroke: gold, "stroke-opacity": 0.16, "stroke-width": 1 }, body));
    // bands
    el("polygon", { points: area(bands[0], bands[4]), fill: gold, "fill-opacity": 0.14 }, body);
    el("polygon", { points: area(bands[1], bands[3]), fill: gold, "fill-opacity": 0.24 }, body);
    el("polyline", { points: poly(bands[2]), fill: "none", stroke: hi, "stroke-width": 2.5, "stroke-linejoin": "round" }, body);

    // labels at the right edge, in clear space
    if (opts.labels !== false) {
      const last = steps.length - 1, lx = W - m.r + 6;
      const items = [
        [bands[4][last], "95th pct", muted],
        [bands[2][last], "median", hi],
        [bands[0][last], "5th pct", muted]
      ].map(([v, t, c]) => ({ y: Y(v) + 4, t, c, v }));
      for (let i = 1; i < items.length; i++) if (items[i].y - items[i - 1].y < 28) items[i].y = items[i - 1].y + 28;
      items.forEach((it) => {
        const tx = el("text", { x: lx, y: it.y, fill: it.c, "font-size": 12, "font-family": "IBM Plex Sans, sans-serif" }, svg);
        tx.textContent = it.t;
        const vx = el("text", { x: lx, y: it.y + 13, fill: it.c === hi ? ink : muted, "font-size": 12, "font-weight": 600, "font-family": "IBM Plex Sans, sans-serif" }, svg);
        vx.textContent = CRMC.inr(it.v, true);
      });
    }

    // one orchestrated moment: the fan sweeps in from trade 0
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (opts.animate && !reduce) {
      const full = W - m.l - m.r, t0 = performance.now(), dur = 1400;
      cr.setAttribute("width", 0);
      const tick = (now) => {
        const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
        cr.setAttribute("width", full * e);
        if (k < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }
  }

  function histogram(svg, values, opts = {}) {
    const W = svg.clientWidth || 600, H = svg.clientHeight || 220;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = "";
    const m = { l: 40, r: 12, t: 10, b: 30 };
    const muted = css("--muted"), loss = css("--loss"), line = css("--line"), gold = css("--gold");
    const bins = 20, maxV = Math.min(1, Math.max(...values) * 1.02 || 0.1);
    const counts = new Array(bins).fill(0);
    values.forEach((v) => counts[Math.min(bins - 1, Math.floor((v / maxV) * bins))]++);
    const top = Math.max(...counts) || 1, bw = (W - m.l - m.r) / bins;
    const g = el("g", { "font-size": 12, fill: muted, "font-family": "IBM Plex Sans, sans-serif" }, svg);
    [0, 0.5, 1].forEach((f) => {
      const y = m.t + (1 - f) * (H - m.t - m.b);
      el("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, stroke: line }, g);
      el("text", { x: m.l - 6, y: y + 4, "text-anchor": "end" }, g).textContent = CRMC.pct((f * top) / values.length);
    });
    counts.forEach((c, i) => {
      const h = (c / top) * (H - m.t - m.b), lo = (i / bins) * maxV;
      const over = opts.mark != null && lo >= opts.mark;
      el("rect", { x: m.l + i * bw + 1, y: H - m.b - h, width: Math.max(1, bw - 2), height: h, rx: 2, fill: over ? loss : gold, "fill-opacity": over ? 0.85 : 0.7 }, svg);
    });
    for (let k = 0; k <= 4; k++) {
      const f = k / 4;
      el("text", { x: m.l + f * (W - m.l - m.r), y: H - 10, "text-anchor": k === 0 ? "start" : k === 4 ? "end" : "middle" }, g).textContent = CRMC.pct(f * maxV);
    }
  }

  root.CRFan = { fan, histogram };
})(window);
