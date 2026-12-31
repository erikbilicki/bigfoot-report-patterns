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

  /* Deliberate concealment (hypothetical). C = share of deaths concealed, E = how far concealment cuts the recovery chance,
     X = share of concealed remains later exposed, k = recovery chance after exposure relative to baseline.
     The factor is the share of the baseline recovery chance that is left: p_effective = p x factor. With X = 0 it is 1 - C x E. */
  function concealFraction(A, R, B) { return clamp01(A) * clamp01(R) * clamp01(B); }
  function concealFactor(C, E, X, k) {
    C = clamp01(C); E = clamp01(E); X = clamp01(X || 0); k = (k == null) ? 1 : Math.max(0, k);
    return (1 - C) + C * ((1 - X) * (1 - E) + X * k);
  }
  function effectiveP(p, C, E, X, k) { return clamp01(p * concealFactor(C, E, X, k)); }
  /* Share by which the recovery chance must fall for zero finds to have chance q. 0 means the baseline already meets it. */
  function requiredReduction(q, deaths, p) { var lam0 = deaths * p; return lam0 > 0 ? Math.max(0, 1 - maxExpected(q) / lam0) : 0; }
  /* Share of deaths that must be concealed at effectiveness E (or effectiveness at share C). Above 1 means it cannot be reached. */
  function neededOther(req, fixed) { if (req <= 0) return 0; return fixed > 0 ? req / fixed : Infinity; }
  /* Refuge before death (hypothetical). F = share of deaths in a refuge, Er = cut in the recovery chance there.
     Er below zero means the refuge makes eventual recovery more likely, as a dry cave can. */
  function normShares(w) {
    var s = 0, i; for (i = 0; i < w.length; i++) s += Math.max(0, w[i] || 0);
    return { w: w.map(function (v) { return s > 0 ? Math.max(0, v || 0) / s : 0; }), sum: s, ok: Math.abs(s - 1) < 5e-4 };   /* within 0.05 of a point, to allow rounding */
  }
  /* Cause-of-death model: each cause has a share of deaths and its own chance of warning, attempt and reaching a refuge. */
  function causeAggregate(w, warn, att, reach, red) {
    var n = normShares(w), F = 0, FE = 0, Fi = [];
    for (var i = 0; i < w.length; i++) { var f = clamp01(warn[i]) * clamp01(att[i]) * clamp01(reach[i]); Fi.push(f); F += n.w[i] * f; FE += n.w[i] * f * Math.max(-1, Math.min(1, red[i])); }
    return { F: F, Er: F > 0 ? FE / F : 0, Fi: Fi, w: n.w, sum: n.sum, ok: n.ok };
  }
  /* Refuge types: each has a share of refuge deaths, a discovery multiplier and a preservation multiplier. */
  function envReduction(share, disc, pres) {
    var n = normShares(share), mlt = 0; for (var i = 0; i < share.length; i++) mlt += n.w[i] * Math.max(0, disc[i]) * Math.max(0, pres[i]);
    return { Er: 1 - mlt, sum: n.sum, ok: n.ok };
  }
  /* Four pathways. C = share concealed after a death outside a refuge, rin = concealment inside a refuge relative to outside,
     g = share of the recovery chance left after concealment, iota = adjustment when a death is both in a refuge and concealed.
     With rin = 1 and iota = 1 the factor equals (1 - F x Er) x ((1 - C) + C x g), the simple multiplicative rule. */
  function pathways(F, Er, C, rin, g, iota) {
    F = clamp01(F); C = clamp01(C); var Cin = clamp01(C * (rin == null ? 1 : Math.max(0, rin))), r = Math.max(0, 1 - Er);
    var probs = [(1 - F) * (1 - C), (1 - F) * C, F * (1 - Cin), F * Cin], det = [1, Math.max(0, g), r, Math.max(0, r * g * (iota == null ? 1 : Math.max(0, iota)))], f = 0;
    for (var i = 0; i < 4; i++) f += probs[i] * det[i];
    return { probs: probs, det: det, factor: f, Cin: Cin };
  }
  function gauss(rand) { var u = Math.max(rand(), 1e-12), v = rand(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  /* Behaviour for the simulation: the uncertain inputs as ranges, and the factor they give for one draw. */
  function makeBehav(spec) {
    var c = spec.con || null, r = spec.ref || null, names = [], ranges = [];
    if (c) { if (c.detailed) { names.push('Awareness of death', 'Retrieval', 'Deliberate disposal'); ranges.push(c.A, c.R, c.B); } else { names.push('Share concealed'); ranges.push(c.C); }
      names.push('Concealment effectiveness', 'Later exposure'); ranges.push(c.E, c.X); }
    var nc = ranges.length;
    if (r) { if (r.mode === 'cause') { names.push('Shelter-seeking multiplier', 'Refuge effect multiplier'); ranges.push(r.mulF, r.mulE); } else { names.push('Refuge frequency', 'Refuge effectiveness'); ranges.push(r.F, r.Er); } }
    function factor(v, rand) {
      var C = 0, g = 1, F = 0, Er = 0;
      if (c) { if (c.detailed) { C = concealFraction(v[0], v[1], v[2]); g = (1 - clamp01(v[4])) * (1 - clamp01(v[3])) + clamp01(v[4]) * (c.k == null ? 1 : c.k); }
        else { C = clamp01(v[0]); g = (1 - clamp01(v[2])) * (1 - clamp01(v[1])) + clamp01(v[2]) * (c.k == null ? 1 : c.k); } }
      if (r) {
        if (r.mode === 'cause') {
          var w = r.w; if (rand && r.jitter > 0) w = w.map(function (x) { return x * Math.exp(r.jitter * gauss(rand)); });
          var a = causeAggregate(w, r.warn.map(function (x) { return x * v[nc]; }), r.att, r.reach, r.red.map(function (x) { return x * v[nc + 1]; }));
          F = a.F; Er = a.Er;
        } else { F = clamp01(v[nc]); Er = Math.max(-1, Math.min(1, v[nc + 1])); }
      }
      return pathways(F, Er, C, spec.rin, g, spec.iota).factor;
    }
    return { names: names, ranges: ranges, factor: factor, groups: spec.groups || 1, raw: true };
  }
  function behavRanges(b) { return b ? (b.detailed ? [b.A, b.R, b.B, b.E, b.X] : [b.C, b.E, b.X]) : []; }
  function behavNames(b) { return b ? (b.detailed ? ['Awareness of death', 'Retrieval', 'Deliberate disposal', 'Concealment effectiveness', 'Later exposure'] : ['Share concealed', 'Concealment effectiveness', 'Later exposure']) : []; }
  function behavFactor(b, v) { return b.detailed ? concealFactor(concealFraction(v[0], v[1], v[2]), v[3], v[4], b.k) : concealFactor(v[0], v[1], v[2], b.k); }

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
    var B = cfg.behav ? (cfg.behav.factor ? cfg.behav : makeBehav({ con: cfg.behav, groups: cfg.behav.groups })) : null, br = B ? B.ranges : [], nf = cfg.factors.length, G = B ? Math.max(1, Math.round(B.groups || 1)) : 1;
    var names = ['Population', 'Mortality', 'Growth'].concat(cfg.factors.map(function (f) { return f.name; }), B ? B.names : []);
    var ranges = [cfg.pop, cfg.mort, cfg.growth].concat(cfg.factors, br);
    var draws = ranges.map(function () { return new Array(n); });
    for (i = 0; i < n; i++) {
      var N = draw(rand, cfg.pop), m = clamp01(draw(rand, cfg.mort)), g = draw(rand, cfg.growth), p = 1;
      draws[0][i] = N; draws[1][i] = m; draws[2][i] = g;
      for (j = 0; j < cfg.factors.length; j++) { var f = clamp01(draw(rand, cfg.factors[j])); draws[3 + j][i] = f; p *= f; }
      if (B) {   /* with G > 1 each social group draws its own behaviour and the population is their average */
        var fsum = 0, acc = br.map(function () { return 0; });
        for (var gi = 0; gi < G; gi++) { var bv = br.map(function (rg) { return draw(rand, rg); }); fsum += B.factor(bv, rand); for (j = 0; j < bv.length; j++) acc[j] += bv[j]; }
        for (j = 0; j < br.length; j++) draws[3 + nf + j][i] = acc[j] / G;
        p = clamp01(p * fsum / G);
      }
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
    var B = cfg.behav ? (cfg.behav.factor ? cfg.behav : makeBehav({ con: cfg.behav, groups: cfg.behav.groups })) : null, br = B ? B.ranges : [], nf = cfg.factors.length;
    var names = ['Population', 'Mortality', 'Growth'].concat(cfg.factors.map(function (f) { return f.name; }), B ? B.names : []);
    var ranges = [cfg.pop, cfg.mort, cfg.growth].concat(cfg.factors, br);
    function lam(v) { var p = 1; for (var j = 3; j < 3 + nf; j++) p *= clamp01(v[j]); if (B) p = clamp01(p * B.factor(v.slice(3 + nf))); return totalDeaths(v[0], clamp01(v[1]), v[2], cfg.years) * p; }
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
    /* Deliberate concealment */
    [[0, 5, 0.006737947], [0.25, 3.75, 0.023517746], [0.5, 2.5, 0.082084999], [0.75, 1.25, 0.286504797], [0.9, 0.5, 0.60653066], [0.95, 0.25, 0.778800783], [0.99, 0.05, 0.951229425], [1, 0, 1]].forEach(function (c) {
      var l = 5000 * effectiveP(0.001, c[0], 1, 0, 1);
      add('Concealment ' + (c[0] * 100) + '% fully effective: ' + c[1] + ' expected finds', near(l, c[1], 1e-9) && near(pZero(l), c[2], 1e-8), l + ', ' + pZero(l));
    });
    var pe = effectiveP(0.001, 0.9, 0.5, 0, 1);
    add('Concealment 90% at 50% effective: reduction 45%, chance 0.055%, 2.75 finds, P(zero) 6.3928%', near(1 - concealFactor(0.9, 0.5, 0, 1), 0.45) && near(pe, 0.00055) && near(5000 * pe, 2.75) && near(pZero(5000 * pe), 0.063927861, 1e-8), pZero(5000 * pe));
    add('Concealment off or zero share leaves the calculator unchanged', concealFactor(0, 1, 0, 1) === 1 && effectiveP(0.001, 0, 0.7, 0.3, 1) === 0.001, concealFactor(0, 1, 0, 1));
    add('Zero effectiveness leaves the calculator unchanged', near(concealFactor(0.8, 0, 0, 1), 1) && near(concealFactor(0.8, 0, 0.5, 1), 1), concealFactor(0.8, 0, 0, 1));
    add('Zero deaths, zero population or zero baseline chance give no finds with concealment on', totalDeaths(2000, 0, 0, 50) * pe === 0 && totalDeaths(0, 0.05, 0, 50) * pe === 0 && effectiveP(0, 0.9, 0.5, 0, 1) === 0, 0);
    add('Detailed mode: awareness 0.8 x retrieval 0.5 x disposal 0.5 conceals 20%', near(concealFraction(0.8, 0.5, 0.5), 0.2), concealFraction(0.8, 0.5, 0.5));
    add('Later exposure: all concealed, fully effective, 20% exposed leaves 20% of the baseline chance', near(concealFactor(1, 1, 0.2, 1), 0.2), concealFactor(1, 1, 0.2, 1));
    add('Later exposure of everything at the baseline chance cancels concealment', near(concealFactor(0.9, 1, 1, 1), 1), concealFactor(0.9, 1, 1, 1));
    var req = requiredReduction(0.05, 5000, 0.001);
    add('Reverse: reduction needed for a 5% chance of zero is 40.09%', near(req, 1 - (-Math.log(0.05)) / 5, 1e-12) && near(pZero(5 * (1 - req)), 0.05), req);
    add('Reverse: no concealment needed when the baseline already meets the target', requiredReduction(0.001, 5000, 0.001) === 0 && neededOther(0, 0.5) === 0, requiredReduction(0.001, 5000, 0.001));
    add('Reverse: target out of reach is reported (share above 100%)', neededOther(req, 0.3) > 1 && neededOther(req, 0) === Infinity, neededOther(req, 0.3));
    add('Reverse: needed share at 80% effectiveness returns P(zero) = 5%', near(pZero(5000 * effectiveP(0.001, neededOther(req, 0.8), 0.8, 0, 1)), 0.05, 1e-9), neededOther(req, 0.8));
    var fb = { pop: { lo: 2000, hi: 2000 }, mort: { lo: 0.05, hi: 0.05 }, growth: { lo: 0, hi: 0 }, years: 50, factors: [{ name: 'p', lo: 0.001, hi: 0.001 }],
      behav: { detailed: false, C: { lo: 0.9, hi: 0.9 }, E: { lo: 0.5, hi: 0.5 }, X: { lo: 0, hi: 0 }, k: 1, groups: 1 } };
    var sb = simulate(fb, 20000, 77), ex = Math.exp(-2.75);
    add('Simulation with fixed concealment matches the formula', Math.abs(sb.pZeroSim - ex) < 4 * Math.sqrt(ex * (1 - ex) / 20000) && near(sb.pZeroAnalytic, ex, 1e-9), sb.pZeroSim);
    var fo = JSON.parse(JSON.stringify(fixed)); fo.behav = { detailed: true, A: { lo: 0, hi: 0 }, R: { lo: 1, hi: 1 }, B: { lo: 1, hi: 1 }, E: { lo: 1, hi: 1 }, X: { lo: 0, hi: 0 }, k: 1, groups: 1 };
    add('Simulation with concealment at zero matches the simulation without it', near(simulate(fo, 20000, 123).pZeroAnalytic, sim.pZeroAnalytic, 1e-12), '');
    var fg = JSON.parse(JSON.stringify(fb)); fg.behav.C = { lo: 0, hi: 1 }; fg.behav.E = { lo: 1, hi: 1 }; fg.behav.groups = 1; var one = simulate(fg, 20000, 5);
    fg.behav.groups = 200; var many = simulate(fg, 20000, 5);
    add('Many social groups average out: spread from inputs shrinks', (1 - many.processShare) < (1 - one.processShare) && Math.abs(many.lambda.median - 2.5) < 0.1, one.processShare + ' vs ' + many.processShare);
    add('Tornado includes behaviour and ranks the full-range share first', tornado(fg).bars[0].name === 'Share concealed', tornado(fg).bars[0].name);
    /* Refuge before death */
    [[0, 0, 5, 0.006737947], [0.25, 1, 3.75, 0.023517746], [0.5, 1, 2.5, 0.082084999], [0.6, 0.8, 2.6, 0.074273578], [0.75, 1, 1.25, 0.286504797], [0.9, 1, 0.5, 0.60653066], [1, 1, 0, 1]].forEach(function (c) {
      var l = 5000 * 0.001 * pathways(c[0], c[1], 0, 1, 1, 1).factor;
      add('Refuge ' + (c[0] * 100) + '% at ' + (c[1] * 100) + '% effective: ' + c[2] + ' expected finds', near(l, c[2], 1e-9) && near(pZero(l), c[3], 1e-8), l + ', ' + pZero(l));
    });
    var both = pathways(0.6, 0.8, 0.5, 1, 1 - 0.9, 1);
    add('Refuge 60% at 80% with concealment 50% at 90%: cut 71.4%, chance 0.0286%, 1.43 finds, P(zero) 23.93%', near(1 - both.factor, 0.714) && near(0.001 * both.factor, 0.000286) && near(5000 * 0.001 * both.factor, 1.43) && near(pZero(1.43), 0.239308921, 1e-8), both.factor);
    add('Simple multiplicative rule equals the four pathways when nothing interacts', near(both.factor, (1 - 0.6 * 0.8) * (1 - 0.5 * 0.9)), both.factor);
    var sums = true; [[0.3, 0.5, 0.7, 0.4, 0.2, 1.5], [1, 1, 1, 2, 0, 0], [0, -0.5, 0.9, 0.1, 1, 1], [0.62, 0.8, 0.5, 3, 0.1, 0.3]].forEach(function (a) { var pw = pathways.apply(null, a), s = pw.probs[0] + pw.probs[1] + pw.probs[2] + pw.probs[3]; if (!near(s, 1, 1e-12)) sums = false; });
    add('Pathway shares always sum to one, so no death is counted twice', sums, '');
    add('Refuge off, zero frequency or zero effectiveness leaves the calculator unchanged', pathways(0, 0.8, 0, 1, 1, 1).factor === 1 && near(pathways(0.7, 0, 0, 1, 1, 1).factor, 1) && near(pathways(0, 0, 0.5, 1, 0.1, 1).factor, concealFactor(0.5, 0.9, 0, 1)), pathways(0.7, 0, 0, 1, 1, 1).factor);
    add('Zero population, zero mortality or zero baseline chance give no finds with refuge on', totalDeaths(0, 0.05, 0, 50) * 0.001 * both.factor === 0 && totalDeaths(2000, 0, 0, 50) * 0.001 * both.factor === 0 && clamp01(0 * both.factor) === 0, 0);
    add('Overlap: less concealment inside refuges raises expected finds', pathways(0.6, 0.8, 0.5, 0.2, 0.1, 1).factor > both.factor, pathways(0.6, 0.8, 0.5, 0.2, 0.1, 1).factor);
    add('A refuge that preserves remains raises the recovery chance', pathways(0.5, -0.5, 0, 1, 1, 1).factor > 1 && near(pathways(0.5, -0.5, 0, 1, 1, 1).factor, 1.25), pathways(0.5, -0.5, 0, 1, 1, 1).factor);
    var ca = causeAggregate([0.5, 0.5], [1, 0], [1, 1], [0.8, 1], [0.5, 0.5]);
    add('Sudden deaths with no warning never reach a refuge', near(ca.Fi[1], 0) && near(ca.F, 0.4) && near(ca.Er, 0.5), ca.F);
    add('Cause shares that do not sum to 100% are flagged and scaled', !causeAggregate([0.5, 0.3], [1, 1], [1, 1], [1, 1], [1, 1]).ok && near(causeAggregate([0.5, 0.3], [1, 1], [1, 1], [1, 1], [1, 1]).F, 1) && causeAggregate([0.5, 0.5], [1, 1], [1, 1], [1, 1], [1, 1]).ok, '');
    var ev = envReduction([0.5, 0.5], [0.2, 0.5], [1, 3]);
    add('Refuge types: a hard-to-reach site that preserves bone can come out easier to recover from', near(ev.Er, 1 - (0.5 * 0.2 + 0.5 * 1.5)) && envReduction([1], [0.5], [3]).Er < 0, ev.Er);
    add('Changing population with refuge: closed form matches the yearly sum', near(totalDeaths(1500, 0.07, -0.02, 80) * 0.001 * both.factor, series(1500, 0.07, -0.02, 80)[79].cumDeaths * 0.001 * both.factor, 1e-10), '');
    var rr = 1 - (1 - requiredReduction(0.05, 5000, 0.001));
    add('Reverse: refuge frequency needed at 80% effectiveness returns P(zero) = 5%', near(pZero(5 * pathways(neededOther(rr, 0.8), 0.8, 0, 1, 1, 1).factor), 0.05, 1e-9), neededOther(rr, 0.8));
    var fr = { pop: { lo: 2000, hi: 2000 }, mort: { lo: 0.05, hi: 0.05 }, growth: { lo: 0, hi: 0 }, years: 50, factors: [{ name: 'p', lo: 0.001, hi: 0.001 }],
      behav: makeBehav({ con: { detailed: false, C: { lo: 0.5, hi: 0.5 }, E: { lo: 0.9, hi: 0.9 }, X: { lo: 0, hi: 0 }, k: 1 }, ref: { mode: 'simple', F: { lo: 0.6, hi: 0.6 }, Er: { lo: 0.8, hi: 0.8 } }, rin: 1, iota: 1, groups: 1 }) };
    var sr2 = simulate(fr, 20000, 31), e2 = Math.exp(-1.43);
    add('Simulation with fixed refuge and concealment matches the formula', Math.abs(sr2.pZeroSim - e2) < 4 * Math.sqrt(e2 * (1 - e2) / 20000) && near(sr2.pZeroAnalytic, e2, 1e-9), sr2.pZeroSim);
    var fc2 = JSON.parse(JSON.stringify(fixed)); fc2.behav = makeBehav({ ref: { mode: 'cause', w: [0.5, 0.5], warn: [1, 0], att: [1, 1], reach: [0.8, 1], red: [0.5, 0.5], mulF: { lo: 1, hi: 1 }, mulE: { lo: 1, hi: 1 }, jitter: 0 }, groups: 1 });
    add('Simulation with the cause-of-death model matches the formula', near(simulate(fc2, 5000, 3).pZeroAnalytic, Math.exp(-5 * (1 - 0.4 * 0.5)), 1e-9), '');
    fc2.behav = makeBehav({ ref: { mode: 'cause', w: [0.5, 0.5], warn: [1, 0], att: [1, 1], reach: [0.8, 1], red: [0.5, 0.5], mulF: { lo: 1, hi: 1 }, mulE: { lo: 1, hi: 1 }, jitter: 0.5 }, groups: 1 });
    var sj = simulate(fc2, 5000, 3);
    add('Uncertain cause shares add spread from the inputs', sj.processShare < 1 && sj.lambda.lo < sj.lambda.hi, sj.processShare);
    return T;
  }

  return {
    mortalityFromLifespan: mortalityFromLifespan, yearSum: yearSum, totalDeaths: totalDeaths, series: series, stageProduct: stageProduct,
    expectedRecoveries: expectedRecoveries, pZero: pZero, pAny: pAny, log10PZero: log10PZero, maxExpected: maxExpected,
    maxRecoveryProb: maxRecoveryProb, populationBound: populationBound, yearsBound: yearsBound, rng: rng, poisson: poisson,
    simulate: simulate, tornado: tornado, normShares: normShares, causeAggregate: causeAggregate, envReduction: envReduction, pathways: pathways, makeBehav: makeBehav, concealFraction: concealFraction, concealFactor: concealFactor, effectiveP: effectiveP, requiredReduction: requiredReduction, neededOther: neededOther, quantile: quantile, selfTest: selfTest, clamp01: clamp01, mid: mid
  };
})();
if (typeof module !== 'undefined') module.exports = RM;
