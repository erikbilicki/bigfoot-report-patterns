# Version 0.9 checks, part 2 continued (the first lines ran in the cell before): forest model with the zero-forest counties restored,
# status: succeeded | started: 2026-12-31T14:36:37.641Z

# agreement between the two collections after the full duplicate review, two-part comparison, simulated reference for county outliers
plains = miss.index[(grp == 'other states') & (sat.fillna(99) < 5).values]; c3 = c.copy(); c3.loc[plains, 'forest'] = sat[plains].clip(lower=0); d3 = c3[c3.forest.notna()]; (m4, _), sd4 = forest_fit(d3); ci = np.exp(m4.conf_int().loc['forest'])
print('   forest model with %d low-forest counties restored at their satellite share: counties %d reports %d | x%.2f per SD (%.1f points) (%.2f to %.2f) | paper value x%.2f on %d counties' % (len(plains), len(d3), d3.bfro.sum(), np.exp(m4.params['forest']), sd4, ci[0], ci[1], np.exp(m1.params['forest']), len(dF)))
add('Forest inventory audit', 'Forest multiplier per standard deviation with the low-forest counties restored', np.exp(m4.params['forest']), round(float(np.exp(m1.params['forest'])), 3), len(d3), m4.pvalues['forest'], '%d counties with no inventory row and under 5 percent satellite forest entered at their satellite share; expected column is the paper value on %d counties; 95 percent interval %.2f to %.2f clustered by state; one standard deviation is %.1f points' % (len(plains), len(dF), ci[0], ci[1], sd4))
X3 = pd.DataFrame({'pop': z(np.log(d3.population_2020.clip(lower=1))), 'land': z(np.log(d3.land_area_sqmi)), 'water': z(np.log1p(d3.water_pct)), 'relief': z(np.log1p(d3.relief_ft)), 'city': z(np.log1p(d3.city_mi)), 'f1': d3.forest / 100, 'f2': (d3.forest / 100) ** 2}); mq, _ = nbfit(d3.bfro, pd.concat([X3, pd.get_dummies(d3.state_abbr, drop_first=True, dtype=float)], axis=1), pd.factorize(d3.state_abbr.values)[0])
step = lambda a, b_: np.exp(mq.params['f1'] * (b_ - a) + mq.params['f2'] * (b_ ** 2 - a ** 2)); print('   curved forest effect with those counties restored: 10 to 25 pct x%.2f | 25 to 50 x%.2f | 50 to 75 x%.2f | 75 to 90 x%.2f (paper: 1.81, 2.05, 1.47, 1.07)' % (step(.10, .25), step(.25, .50), step(.50, .75), step(.75, .90)))
add('Forest inventory audit', 'Curved forest effect with the low-forest counties restored: 75 to 90 percent step', step(.75, .90), 1.07, len(d3), None, 'Steps 10 to 25: %.2f; 25 to 50: %.2f; 50 to 75: %.2f; paper values 1.81, 2.05, 1.47 and 1.07' % (step(.10, .25), step(.25, .50), step(.50, .75)))
cen = {}
for ft in gj['features']:
    rings = [np.asarray(p[0]) for p in ([ft['geometry']['coordinates']] if ft['geometry']['type'] == 'Polygon' else ft['geometry']['coordinates'])]; cen[ft['id']] = max(rings, key=len).mean(0)
blk = pd.factorize(np.array(['%d_%d' % (np.floor(cen[f_][0]), np.floor(cen[f_][1])) for f_ in IX]))[0]; print('   spatial blocks (one-degree cells): %d for %d counties' % (blk.max() + 1, len(IX)))
cnt = lambda fips: pd.Series(list(fips)).value_counts().reindex(IX).fillna(0).values; xb = cnt(b4.fips)
def boots(x, y, m):
    xi, yi = x[m], y[m]; k = rng.integers(0, m.sum(), (2000, m.sum())); c1 = np.nanpercentile([st.spearmanr(xi[i], yi[i])[0] for i in k], [2.5, 97.5]); bm = blk[m]; ub = np.unique(bm); idx = [np.where(bm == u)[0] for u in ub]; out = []
    for _ in range(2000):
        i = np.concatenate([idx[j] for j in rng.integers(0, len(ub), len(ub))]); out.append(st.spearmanr(xi[i], yi[i])[0])
    return c1, np.nanpercentile(out, [2.5, 97.5])
s74 = set(dup); s82 = s74 | set(clear8); s86 = s82 | set(prob4); s107 = s86 | set(clear_new); s117 = s107 | set(prob_new)
sets = [('none removed', set()), ('74 by wording', s74), ('plus 8 clear (25 miles, 2 years)', s82), ('plus 4 probable', s86), ('plus 21 clear by title, any year', s107), ('plus 10 probable', s117)]
for tag, dr in sets:
    q = nh[~nh.case.isin(dr)]; y = cnt(q.fips); m = (xb > 0) | (y > 0); m2 = (xb > 0) & (y > 0); allm = np.ones(len(IX), bool); ra = st.spearmanr(xb, y)[0]; rm = st.spearmanr(xb[m], y[m])[0]; rb = st.spearmanr(xb[m2], y[m2])[0]; ca, cb = boots(xb, y, allm); ea, eb = boots(xb, y, m); nrem = len(nh) - len(q)
    print('   %-34s removed %3d (%.0f pct) | all %d counties %.3f (counties %.3f to %.3f; blocks %.3f to %.3f) | %d with a report in either %.3f (counties %.3f to %.3f; blocks %.3f to %.3f) | %d with both %.3f' % (tag, nrem, 100 * nrem / len(nh), len(IX), ra, ca[0], ca[1], cb[0], cb[1], m.sum(), rm, ea[0], ea[1], eb[0], eb[1], m2.sum(), rb), flush=True)
    add('Agreement after the full duplicate review', 'Shared reports removed: ' + tag + '; all counties', ra, None, len(IX), None, '%d NAWAC reports removed (%.0f percent); 95 percent interval %.3f to %.3f resampling counties, %.3f to %.3f resampling one-degree blocks' % (nrem, 100 * nrem / len(nh), ca[0], ca[1], cb[0], cb[1]))
    add('Agreement after the full duplicate review', 'Shared reports removed: ' + tag + '; counties with a report in either', rm, None, m.sum(), None, '95 percent interval %.3f to %.3f resampling counties, %.3f to %.3f resampling one-degree blocks; among the %d counties with reports in both: %.3f' % (ea[0], ea[1], eb[0], eb[1], m2.sum(), rb))
q = nh[~nh.case.isin(s117)]; y = cnt(q.fips); dd = d.reindex(IX)
cov = pd.DataFrame({'pop': np.log(dd.population_2020.clip(lower=1)), 'land': np.log(dd.land_area_sqmi), **{v: np.sqrt(dd[v].astype(float)) for v in B6}}, index=IX); ok = cov.notna().all(1).values; cov = (cov - cov[ok].mean()) / cov[ok].std(); ba = pd.DataFrame({'bfro_any': (xb > 0).astype(float)}, index=IX)
for tag, Xp in [('alone', ba), ('with people, land and land cover held fixed', pd.concat([ba, cov], axis=1))]:
    lg = sm.Logit((y > 0).astype(float)[ok], sm.add_constant(Xp[ok])).fit(disp=0); ci = np.exp(lg.conf_int().loc['bfro_any']); print('   presence: odds of any NAWAC report where BFRO has any, %-45s x%.2f (%.2f to %.2f) p %.2g' % (tag, np.exp(lg.params['bfro_any']), ci[0], ci[1], lg.pvalues['bfro_any']))
    add('Two-part comparison of the collections', 'Presence: odds of any NAWAC report in a county where BFRO has any, ' + tag, np.exp(lg.params['bfro_any']), 1.0, int(ok.sum()), lg.pvalues['bfro_any'], '117 shared reports removed; 95 percent interval %.2f to %.2f; %d counties with any NAWAC report, %d with any BFRO report, %d with both' % (ci[0], ci[1], (y > 0).sum(), (xb > 0).sum(), ((y > 0) & (xb > 0)).sum()))
pos = ok & (y > 0); Xi = sm.add_constant(pd.concat([pd.DataFrame({'log_bfro': np.log1p(xb)}, index=IX), cov], axis=1)[pos]); pi = sm.GLM(y[pos] - 1, Xi, family=sm.families.Poisson()).fit(cov_type='HC1'); cl = np.exp(pi.conf_int().loc['log_bfro'].values * np.log(2)); ce = np.exp(pi.params['log_bfro'] * np.log(2))
print('   intensity: among %d counties with a NAWAC report, NAWAC reports beyond the first per doubling of (BFRO count + 1): x%.2f (%.2f to %.2f) p %.2g' % (pos.sum(), ce, cl[0], cl[1], pi.pvalues['log_bfro']))
add('Two-part comparison of the collections', 'Intensity: NAWAC reports beyond the first, per doubling of BFRO count plus one', ce, 1.0, int(pos.sum()), pi.pvalues['log_bfro'], 'Counties with at least one NAWAC report; Poisson model with robust errors, people, land and land cover held fixed; 95 percent interval %.2f to %.2f' % (cl[0], cl[1]))
json.dump({'rows': rows}, open(R + 'eighth_pass_tests.json', 'w'), indent=1); print('saved', len(rows), '| %.0f s' % (time.time() - t0), flush=True)
Xd = design(d, B6); mL, XL = nbfit(d.bfro, Xd); mu = mL.predict(XL).values; al = mL.params['alpha']; kk = 1 / al; up = st.nbinom.ppf(0.975, kk, kk / (kk + mu)); n_out = int((d.bfro.values > up).sum()); exact = st.nbinom.sf(up, kk, kk / (kk + mu)).sum()
print('\n3. COUNTY OUTLIERS: observed above own 97.5 pct bound %d | 2.5 pct of counties %.0f | expected allowing for whole-number counts %.1f' % (n_out, 0.025 * len(d), exact), flush=True)
top = ['06109', '53059', '12021']; ti = [list(d.index).index(t) for t in top]; sim_out = []; draws = {t: [] for t in top}
for r in range(200):
    ys = rng.negative_binomial(kk, kk / (kk + mu))
    try: ms, Xs = nbfit(pd.Series(ys, index=d.index), Xd)
    except Exception as e: continue
    mus = ms.predict(Xs).values; ks = 1 / ms.params['alpha']; ups = st.nbinom.ppf(0.975, ks, ks / (ks + mus)); sim_out.append(int((ys > ups).sum()))
    for t, i in zip(top, ti): draws[t].append(rng.gamma(ks + d.bfro.values[i], 1 / (ks + mus[i]), 50))
    if r % 50 == 0: print('   refit', r, '%.0f s' % (time.time() - t0), flush=True)
so = np.array(sim_out); pr = np.percentile(so, [2.5, 97.5]); print('   simulated and refitted %d times: counties above their bound median %d, 95 pct range %d to %d | share of simulations with %d or fewer: %.3f' % (len(so), np.median(so), pr[0], pr[1], n_out, (so <= n_out).mean()))
add('County outliers against a simulated reference', 'Counties above their own 97.5 percent predictive bound', n_out, round(float(np.median(so)), 1), len(d), float((so <= n_out).mean()), 'Expected column is the median over %d data sets simulated from the fitted model and refitted; 95 percent range %d to %d; %.1f expected from whole-number counts with the model taken as known; 2.5 percent of counties is %.0f; p is the share of simulations with this few or fewer' % (len(so), pr[0], pr[1], exact, 0.025 * len(d)))
for t, i in zip(top, ti):
    g_ = np.concatenate(draws[t]); lo, hi = np.percentile(g_, [2.5, 97.5]); l0, h0 = st.gamma.ppf([0.025, 0.975], kk + d.bfro.values[i], scale=1 / (kk + mu[i])); nm = '%s, %s' % (d.county.values[i], d.state_abbr.values[i]); sh = (kk + d.bfro.values[i]) / (kk + mu[i])
    print('   %-28s shrunken ratio %.2f | interval with the model taken as known %.2f to %.2f | with model uncertainty %.2f to %.2f' % (nm, sh, l0, h0, lo, hi)); add('County outliers against a simulated reference', nm + ': shrunken ratio', sh, None, int(d.bfro.values[i]), None, '95 percent interval %.2f to %.2f with the fitted model taken as known; %.2f to %.2f when the model is refitted to %d simulated data sets' % (l0, h0, lo, hi, len(so)))
np.save(C + 'outlier_sim_counts.npy', so); json.dump({'rows': rows}, open(R + 'eighth_pass_tests.json', 'w'), indent=1); print('saved', len(rows), '| %.0f s' % (time.time() - t0))
