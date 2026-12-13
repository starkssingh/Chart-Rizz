/* Chart Rizz Monte Carlo engine (fixed-fractional risk, trade-by-trade).
   Works in the browser (window.CRMC) and in Node (module.exports) for testing. */
(function (root) {
  "use strict";

  // Seeded PRNG (mulberry32) so a run can be reproduced
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function gauss(r) {
    let u = 0;
    while (u === 0) u = r();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r());
  }
  // Linear-interpolated quantile of a sorted array
  function q(sorted, p) {
    const n = sorted.length;
    if (!n) return NaN;
    const i = (n - 1) * p, lo = Math.floor(i), hi = Math.ceil(i);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo);
  }

  /**
   * p = { capital, riskPct, winRate (0..1), winR, lossR, trades, runs,
   *       ruinPct (fall from the running peak that counts as ruin), rSd (R noise), seed,
   *       points (chart resolution), samples (paths kept for drawing) }
   */
  function simulate(p) {
    const capital = +p.capital, f = p.riskPct / 100, W = p.winRate;
    const trades = Math.max(1, p.trades | 0), runs = Math.max(1, p.runs | 0);
    const ruinDD = p.ruinPct / 100; // ruin = a fall of this size from the running peak
    const rSd = p.rSd || 0, samples = Math.min(p.samples ?? 30, runs);
    const points = Math.min(p.points || 200, trades);
    const r = rng(p.seed ?? 7);

    // checkpoints along the run for the chart
    const steps = [];
    for (let k = 0; k <= points; k++) steps.push(Math.round((k * trades) / points));
    const S = steps.length;
    const grid = new Float64Array(runs * S);
    const finals = new Float64Array(runs), mdd = new Float64Array(runs), streak = new Float64Array(runs);
    const paths = [];
    let ruined = 0, wins = 0;

    for (let i = 0; i < runs; i++) {
      let e = capital, peak = capital, dd = 0, s = 0, sMax = 0, dead = false, si = 1;
      const keep = i < samples ? new Float64Array(S) : null;
      grid[i * S] = e;
      if (keep) keep[0] = e;
      for (let t = 1; t <= trades; t++) {
        if (!dead) {
          const win = r() < W;
          let R = win ? p.winR : -p.lossR;
          if (rSd > 0) R += gauss(r) * rSd;
          e = Math.max(0, e * (1 + f * R));
          if (win) { s = 0; wins++; } else if (++s > sMax) sMax = s;
          if (e > peak) peak = e;
          const d = peak > 0 ? (peak - e) / peak : 1;
          if (d > dd) dd = d;
          if (dd >= ruinDD) { dead = true; ruined++; }
        }
        if (t === steps[si]) {
          grid[i * S + si] = e;
          if (keep) keep[si] = e;
          si++;
        }
      }
      finals[i] = e; mdd[i] = dd; streak[i] = sMax;
      if (keep) paths.push(keep);
    }

    // percentile bands at each checkpoint
    const Q = [0.05, 0.25, 0.5, 0.75, 0.95];
    const bands = Q.map(() => new Float64Array(S));
    const col = new Float64Array(runs);
    for (let k = 0; k < S; k++) {
      for (let i = 0; i < runs; i++) col[i] = grid[i * S + k];
      col.sort();
      Q.forEach((qq, j) => (bands[j][k] = q(col, qq)));
    }
    const fs = Float64Array.from(finals).sort();
    const ds = Float64Array.from(mdd).sort();
    const ls = Float64Array.from(streak).sort();
    let inProfit = 0;
    for (let i = 0; i < runs; i++) if (finals[i] > capital) inProfit++;

    const rr = p.winR / p.lossR;
    return {
      steps, bands, paths, mdd, capital,
      expectancyR: W * p.winR - (1 - W) * p.lossR,
      kellyPct: Math.max(0, (W - (1 - W) / rr) / p.lossR) * 100,
      probProfit: inProfit / runs,
      riskOfRuin: ruined / runs,
      final: { p5: q(fs, 0.05), p50: q(fs, 0.5), p95: q(fs, 0.95) },
      drawdown: { p50: q(ds, 0.5), p95: q(ds, 0.95) },
      streak: { p50: q(ls, 0.5), p95: q(ls, 0.95) },
      runs, trades
    };
  }

  // ₹ formatting the Indian way: 1,50,000 / 1.5 L / 2.3 Cr
  function inr(x, short) {
    if (!isFinite(x)) return "–";
    if (short) {
      const a = Math.abs(x);
      if (a >= 1e7) return "₹" + (x / 1e7).toFixed(a >= 1e8 ? 0 : 1) + " Cr";
      if (a >= 1e5) return "₹" + (x / 1e5).toFixed(a >= 1e6 ? 0 : 1) + " L";
      if (a >= 1e3) return "₹" + (x / 1e3).toFixed(0) + "k";
    }
    return "₹" + Math.round(x).toLocaleString("en-IN");
  }
  // never show 100% or 0% for something that merely rounds there
  const pct = (x, d = 0) => {
    if (!isFinite(x)) return "–";
    const step = Math.pow(10, -d), lim = (0.5 * step) / 100;
    if (x > 0 && x < lim) return "<" + step.toFixed(d) + "%";
    if (x < 1 && x > 1 - lim) return ">" + (100 - step).toFixed(d) + "%";
    return (x * 100).toFixed(d) + "%";
  };

  const api = { simulate, inr, pct, rng };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.CRMC = api;
})(typeof window !== "undefined" ? window : globalThis);
