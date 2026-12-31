/* The Missing Remains: math for the calculator. No page code in this file, so it can be tested alone. */
var RM = (function () {
  'use strict';
  var LN10 = Math.LN10;

  /* Demography. In a stationary population, deaths per year = N / life expectancy at birth. */
  function mortalityFromLifespan(lifeYears) { return lifeYears > 0 ? Math.min(1, 1 / lifeYears) : 1; }

  /* Sum over years t = 0..Y-1 of (1+g)^t: the "population-years" multiplier for a population changing by g a year. */
  function yearSum(g, years) {
    if (years <= 0) return 0;
    if (Math.abs(g) < 1e-12) return years;
    return Math.expm1(years * Math.log1p(g)) / g;
  }
  function totalDeaths(pop, mort, g, years) { return pop * mort * yearSum(g, years); }

  /* Year by year: population at the start of each year, deaths in it, cumulative deaths. */
  function series(pop, mort, g, years) {
    var out = [], cum = 0, n = pop;
    for (var t = 0; t < years; t++) {
      var d = n * mort; cum += d;
      out.push({ year: t + 1, pop: n, deaths: d, cumDeaths: cum });
      n = n * (1 + g);
    }
    return out;
  }

  function clamp01(x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
  /* Chain rule: P(all stages) = product of each stage's probability given the stages before it. */
  function stageProduct(stages) { var p = 1; for (var i = 0; i < stages.length; i++) p *= clamp01(stages[i]); return p; }

  function expectedRecoveries(deaths, p) { return deaths * p; }
  function pZero(lambda) { return Math.exp(-lambda); }
  function pAny(lambda) { return -Math.expm1(-lambda); }          /* accurate when lambda is tiny */
  function log10PZero(lambda) { return -lambda / LN10; }          /* usable when exp(-lambda) underflows */

  /* Reverse calculator, for "zero finds has at least probability q". */
  function maxExpected(q) { return -Math.log(q); }
  function maxRecoveryProb(q, deaths) { return deaths > 0 ? Math.min(1, maxExpected(q) / deaths) : 1; }
  function populationBound(q, mort, g, years, p) {
    var denom = mort * yearSum(g, years) * p;
    return denom > 0 ? maxExpected(q) / denom : Infinity;
  }
  function yearsBound(q, pop, mort, g, p) {
    var rate = pop * mort * p, K = maxExpected(q);
    if (!(rate > 0)) return Infinity;
    if (Math.abs(g) < 1e-12) return K / rate;
    var arg = 1 + g * K / rate;
    return arg > 0 ? Math.log(arg) / Math.log1p(g) : Infinity;    /* a shrinking population may never reach K */
  }

  /* Random numbers: seeded, so a run can be repeated. */
  function rng(seed) {
    var a = (seed >>> 0) || 1;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function lgamma(x) {
    var c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    var y = x, tmp = x + 5.5; tmp -= (x + 0.5) * Math.log(tmp);
    var ser = 1.000000000190015;
    for (var j = 0; j < 6; j++) ser += c[j] / ++y;
    return -tmp + Math.log(2.5066282746310005 * ser / x);
  }
  /* Poisson draw: multiplication method below 10, Hormann's transformed rejection (PTRS) from 10 up. */
  function poisson(rand, lam) {
    if (!(lam > 0)) return 0;
    if (lam < 10) {
      var L = Math.exp(-lam), k = 0, p = 1;
      do { k++; p *= rand(); } while (p > L);
      return k - 1;
    }
    var slam = Math.sqrt(lam), loglam = Math.log(lam), b = 0.931 + 2.53 * slam, a = -0.059 + 0.02483 * b;
    var invalpha = 1.1239 + 1.1328 / (b - 3.4), vr = 0.9277 - 3.6224 / (b - 2);
    for (;;) {
      var U = rand() - 0.5, V = rand(), us = 0.5 - Math.abs(U);
      var kk = Math.floor((2 * a / us + b) * U + lam + 0.43);
      if (us >= 0.07 && V <= vr) return kk;
      if (kk < 0 || (us < 0.013 && V > us)) continue;
      if (Math.log(V) + Math.log(invalpha) - Math.log(a / (us * us) + b) <= -lam + kk * loglam - lgamma(kk + 1)) return kk;
    }
  }
  function draw(rand, r) {
    if (!(r.hi > r.lo)) return r.lo;
    if (r.log && r.lo > 0) return Math.exp(Math.log(r.lo) + rand() * (Math.log(r.hi) - Math.log(r.lo)));
    return r.lo + rand() * (r.hi - r.lo);
  }
  function mid(r) { return (r.log && r.lo > 0) ? Math.sqrt(r.lo * r.hi) : (r.lo + r.hi) / 2; }

  function quantile(sorted, q) {
    if (!sorted.length) return NaN;
    var pos = (sorted.length - 1) * q, lo = Math.floor(pos), hi = Math.ceil(pos);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
  }
  function ranks(a) {
    var idx = a.map(function (v, i) { return [v, i]; }).sort(function (x, y) { return x[0] - y[0]; }), r = new Array(a.length), i = 0;
    while (i < idx.length) {
      var j = i; while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++;
      var avg = (i + j) / 2 + 1; for (var k = i; k <= j; k++) r[idx[k][1]] = avg;
      i = j + 1;
    }
    return r;
  }
  function pearson(x, y) {
    var n = x.length, mx = 0, my = 0, i; for (i = 0; i < n; i++) { mx += x[i]; my += y[i]; } mx /= n; my /= n;
    var sxy = 0, sxx = 0, syy = 0; for (i = 0; i < n; i++) { var dx = x[i] - mx, dy = y[i] - my; sxy += dx * dy; sxx += dx * dx; syy += dy * dy; }
    return (sxx > 0 && syy > 0) ? sxy / Math.sqrt(sxx * syy) : 0;
  }
  function spearman(x, y) { return pearson(ranks(x), ranks(y)); }

  /* Simulation. cfg = { pop, mort, growth: {lo,hi,log}, years, factors: [{name, lo, hi, log}] }.
     Each run draws the uncertain inputs (parameter uncertainty), then draws how many deaths were and were not
     recovered (process randomness). Recovered and unrecovered counts are independent Poisson draws, which is exact
     when deaths are Poisson and each is recovered independently with the same probability. */
  function simulate(cfg, n, seed) {
    var rand = rng(seed), lam = new Array(n), deaths = new Array(n), rec = new Array(n), zero = 0, i, j;
    var names = ['Population', 'Mortality', 'Growth'].concat(cfg.factors.map(function (f) { return f.name; }));
    var ranges = [cfg.pop, cfg.mort, cfg.growth].concat(cfg.factors);
    var draws = ranges.map(function () { return new Array(n); });
    for (i = 0; i < n; i++) {
      var N = draw(rand, cfg.pop), m = clamp01(draw(rand, cfg.mort)), g = draw(rand, cfg.growth), p = 1;
      draws[0][i] = N; draws[1][i] = m; draws[2][i] = g;
      for (j = 0; j < cfg.factors.length; j++) { var f = clamp01(draw(rand, cfg.factors[j])); draws[3 + j][i] = f; p *= f; }
      var D = totalDeaths(N, m, g, cfg.years), l = D * p;
      var r = poisson(rand, l), u = poisson(rand, D - l);
      lam[i] = l; rec[i] = r; deaths[i] = r + u; if (r === 0) zero++;
    }
    var sl = lam.slice().sort(function (a, b) { return a - b; }), sd = deaths.slice().sort(function (a, b) { return a - b; }), sr = rec.slice().sort(function (a, b) { return a - b; });
    var meanLam = 0, pz = 0; for (i = 0; i < n; i++) { meanLam += lam[i]; pz += Math.exp(-lam[i]); } meanLam /= n; pz /= n;
    var varLam = 0; for (i = 0; i < n; i++) varLam += (lam[i] - meanLam) * (lam[i] - meanLam); varLam /= Math.max(1, n - 1);
    var sens = [];
    for (j = 0; j < ranges.length; j++) if (ranges[j].hi > ranges[j].lo) sens.push({ name: names[j], rho: spearman(draws[j], lam) });
    var maxBin = Math.min(Math.max(10, Math.ceil(quantile(sr, 0.99))), 60), hist = new Array(maxBin + 2).fill(0);
    for (i = 0; i < n; i++) hist[Math.min(rec[i], maxBin + 1)]++;
    return {
      n: n, seed: seed, pZeroSim: zero / n, pZeroSimSE: Math.sqrt(Math.max(zero / n * (1 - zero / n), 0) / n), pZeroAnalytic: pz,
      deaths: { median: quantile(sd, 0.5), lo: quantile(sd, 0.025), hi: quantile(sd, 0.975) },
      rec: { median: quantile(sr, 0.5), lo: quantile(sr, 0.025), hi: quantile(sr, 0.975) },
      lambda: { median: quantile(sl, 0.5), lo: quantile(sl, 0.025), hi: quantile(sl, 0.975), mean: meanLam },
      /* Var(count) = E[lambda] (process) + Var(lambda) (parameters) */
      processShare: (meanLam + varLam) > 0 ? meanLam / (meanLam + varLam) : 1,
      sens: sens.sort(function (a, b) { return Math.abs(b.rho) - Math.abs(a.rho); }), hist: hist, histMax: maxBin
    };
  }

  /* One-at-a-time swing: expected recoveries with one input at its low or high end and the rest at their middle. */
  function tornado(cfg) {
    var names = ['Population', 'Mortality', 'Growth'].concat(cfg.factors.map(function (f) { return f.name; }));
    var ranges = [cfg.pop, cfg.mort, cfg.growth].concat(cfg.factors);
    function lam(v) { var p = 1; for (var j = 3; j < v.length; j++) p *= clamp01(v[j]); return totalDeaths(v[0], clamp01(v[1]), v[2], cfg.years) * p; }
    var base = ranges.map(mid), out = [];
    ranges.forEach(function (r, j) {
      if (!(r.hi > r.lo)) return;
      var a = base.slice(), b = base.slice(); a[j] = r.lo; b[j] = r.hi;
      out.push({ name: names[j], lo: lam(a), hi: lam(b) });
    });
    out.sort(function (x, y) { return Math.abs(Math.log(y.hi / y.lo)) - Math.abs(Math.log(x.hi / x.lo)); });
    return { base: lam(base), bars: out };
  }

  /* Checks that run in the page and under node. */
  function selfTest() {
    var T = [];
    function near(a, b, tol) { return Math.abs(a - b) <= (tol || 1e-9) * Math.max(1, Math.abs(b)); }
    function add(name, pass, detail) { T.push({ name: name, pass: !!pass, detail: detail }); }
    var D = totalDeaths(2000, 0.05, 0, 50), L = expectedRecoveries(D, 0.001);
    add('Reference case: expected deaths 5,000', near(D, 5000), D);
    add('Reference case: expected recoveries 5', near(L, 5), L);
    add('Reference case: P(zero) 0.6738%', near(pZero(L), 0.006737946999, 1e-9), pZero(L));
    add('Reference case: P(at least one) 99.3262%', near(pAny(L), 0.993262053001, 1e-9), pAny(L));
    add('Zero detection probability gives P(zero) = 1', pZero(expectedRecoveries(D, 0)) === 1 && pAny(0) === 0, pZero(0));
    add('Zero population gives no deaths', totalDeaths(0, 0.05, 0, 50) === 0, 0);
    var s = series(1500, 0.07, -0.02, 80), sum = s[s.length - 1].cumDeaths;
    add('Changing population: closed form matches year-by-year sum', near(totalDeaths(1500, 0.07, -0.02, 80), sum, 1e-10), sum);
    var s2 = series(300, 0.04, 0.03, 200);
    add('Growing population over 200 years matches year-by-year sum', near(totalDeaths(300, 0.04, 0.03, 200), s2[199].cumDeaths, 1e-10), s2[199].cumDeaths);
    add('Very small recovery probability keeps precision', near(pAny(5000 * 1e-12), 5e-9, 1e-6), pAny(5e-9));
    add('Extreme case: huge expectation handled on the log scale', pZero(1e6) === 0 && near(log10PZero(1e6), -434294.4819, 1e-9), log10PZero(1e6));
    add('Mortality from a 20-year life expectancy is 5%', near(mortalityFromLifespan(20), 0.05), mortalityFromLifespan(20));
    add('Stage product 0.5 x 0.2 x 0.1 x 0.5 x 0.5 x 0.8 x 0.5 = 0.001', near(stageProduct([0.5, 0.2, 0.1, 0.5, 0.5, 0.8, 0.5]), 0.001), stageProduct([0.5, 0.2, 0.1, 0.5, 0.5, 0.8, 0.5]));
    var pmax = maxRecoveryProb(0.05, 5000);
    add('Reverse: recovery probability for 5% chance of zero is 0.0599%', near(pmax, 0.000599146454711, 1e-9), pmax);
    add('Reverse: that probability returns P(zero) = 5%', near(pZero(5000 * pmax), 0.05), pZero(5000 * pmax));
    var nb = populationBound(0.05, 0.05, 0, 50, 0.001);
    add('Reverse: population bound returns P(zero) = 5%', near(pZero(totalDeaths(nb, 0.05, 0, 50) * 0.001), 0.05), nb);
    var yb = yearsBound(0.10, 2000, 0.05, 0.01, 0.0005);
    add('Reverse: years bound with growth returns P(zero) = 10%', near(pZero(totalDeaths(2000, 0.05, 0.01, yb) * 0.0005), 0.10, 1e-9), yb);
    add('Reverse: shrinking population that never reaches the bound gives no limit', yearsBound(0.01, 10, 0.05, -0.2, 0.001) === Infinity, 'Infinity');
    var r1 = rng(42), r2 = rng(42), same = true; for (var i = 0; i < 50; i++) if (r1() !== r2()) same = false;
    add('Same seed gives the same random numbers', same, '');
    [0.5, 5, 9.9, 10, 40, 5000].forEach(function (mu) {
      var r = rng(7), n = 40000, m = 0, v = 0, x = []; for (var i = 0; i < n; i++) { var k = poisson(r, mu); x.push(k); m += k; } m /= n;
      for (i = 0; i < n; i++) v += (x[i] - m) * (x[i] - m); v /= n - 1;
      add('Poisson draws at mean ' + mu + ': mean and variance match', Math.abs(m - mu) < 5 * Math.sqrt(mu / n) && Math.abs(v / mu - 1) < 0.05, 'mean ' + m.toFixed(3) + ', variance ' + v.toFixed(3));
    });
    var fixed = { pop: { lo: 2000, hi: 2000 }, mort: { lo: 0.05, hi: 0.05 }, growth: { lo: 0, hi: 0 }, years: 50, factors: [{ name: 'p', lo: 0.001, hi: 0.001 }] };
    var sim = simulate(fixed, 20000, 123);
    add('Simulation with fixed inputs matches the formula for P(zero)', Math.abs(sim.pZeroSim - Math.exp(-5)) < 4 * Math.sqrt(Math.exp(-5) * (1 - Math.exp(-5)) / 20000), sim.pZeroSim);
    add('Simulation with fixed inputs: median deaths near 5,000', Math.abs(sim.deaths.median - 5000) < 15, sim.deaths.median);
    add('Simulation with fixed inputs: all spread is process randomness', near(sim.processShare, 1, 1e-6), sim.processShare);
    var sim2 = simulate(fixed, 20000, 123);
    add('Simulation repeats exactly with the same seed', sim2.pZeroSim === sim.pZeroSim && sim2.rec.hi === sim.rec.hi, '');
    var wide = { pop: { lo: 500, hi: 5000, log: true }, mort: { lo: 0.03, hi: 0.08 }, growth: { lo: -0.01, hi: 0.01 }, years: 50, factors: [{ name: 'p', lo: 1e-5, hi: 1e-2, log: true }] };
    var sw = simulate(wide, 20000, 9);
    add('Simulation with uncertain inputs: simulated and averaged P(zero) agree', Math.abs(sw.pZeroSim - sw.pZeroAnalytic) < 4 * sw.pZeroSimSE + 1e-4, sw.pZeroSim + ' vs ' + sw.pZeroAnalytic);
    add('Sensitivity ranks the widest input first', sw.sens[0].name === 'p', sw.sens[0].name);
    var tor = tornado(wide);
    add('Tornado puts the widest input first', tor.bars[0].name === 'p', tor.bars[0].name);
    return T;
  }

  return {
    mortalityFromLifespan: mortalityFromLifespan, yearSum: yearSum, totalDeaths: totalDeaths, series: series, stageProduct: stageProduct,
    expectedRecoveries: expectedRecoveries, pZero: pZero, pAny: pAny, log10PZero: log10PZero, maxExpected: maxExpected,
    maxRecoveryProb: maxRecoveryProb, populationBound: populationBound, yearsBound: yearsBound, rng: rng, poisson: poisson,
    simulate: simulate, tornado: tornado, quantile: quantile, selfTest: selfTest, clamp01: clamp01, mid: mid
  };
})();
if (typeof module !== 'undefined') module.exports = RM;
