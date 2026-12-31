# Version 0.9 checks, part 2: left-out forest counties against satellite cover, agreement between the two collections
# status: failed | started: 2026-12-31T14:35:08.197Z

import json as _json, os as _os
MATCHED = _json.load(open(_os.environ['CS_WORKDIR'] + '/.cache/nawac_matched_cases.json'))   # NAWAC case numbers judged to match a BFRO report; kept out of the public archive, available on request
# after the full duplicate review (ordinary and spatial block resampling, two-part comparison), and simulated reference for county outliers
import time
t0 = time.time(); rows = json.load(open(R + 'eighth_pass_tests.json'))['rows']; rows = [r for r in rows if r['id'].startswith('v9-') and int(r['id'][3:]) <= 32]
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v9-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
# ---------- 1. the 159 left-out counties, by satellite cover
sat = (d.decid + d.everg + d.mixed).reindex(miss.index); grp = np.where(miss.state_abbr.isin(['VA']), 'Virginia independent cities and counties', np.where(miss.state_abbr.isin(['CT']), 'Connecticut', 'other states'))
print('1. LEFT-OUT FOREST COUNTIES against satellite forest share (deciduous + evergreen + mixed, %); median for all 3,100 counties %.1f' % (d.decid + d.everg + d.mixed).median())
for gname in ['Virginia independent cities and counties', 'Connecticut', 'other states']:
    s_ = sat[grp == gname]; print('   %-42s n %3d | in the land cover model %3d | satellite forest median %.1f, 90th percentile %.1f, share under 5%%: %.2f | reports %d' % (gname, len(s_), s_.notna().sum(), s_.median(), s_.quantile(0.9), (s_ < 5).mean(), miss.bfro[grp == gname].sum()))
    add('Forest inventory audit', 'Left-out counties, %s: median satellite forest share (%%)' % gname, s_.median(), round(float((d.decid + d.everg + d.mixed).median()), 1), len(s_), None, '%d of them are in the land cover model; 90th percentile %.1f%%; %.0f%% have under 5%% forest; %d reports' % (s_.notna().sum(), s_.quantile(0.9), 100 * (s_ < 5).mean(), miss.bfro[grp == gname].sum()))
# ---------- 2. agreement after the full duplicate review
FOUR = {'48': 'Texas', '40': 'Oklahoma', '05': 'Arkansas', '22': 'Louisiana'}
b4 = ball[ball.state.isin(FOUR.values())].copy(); b4['fips'] = [county_of(x, y) for x, y in zip(b4.lon, b4.lat)]; b4 = b4[b4.fips.notna()]
nh = pd.DataFrame(json.load(open(R + 'nawac_history.json'))['rows']); nh = nh[nh.state.isin(FOUR.values())].copy(); nh['case'] = nh.id.str.replace('nawac-', ''); nh['fips'] = [county_of(x, y) for x, y in zip(nh.lon, nh.lat)]; nh = nh.dropna(subset=['fips'])
IX = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}); IX = IX[IX.fips.str[:2].isin(FOUR)].fips.values
clear8 = MATCHED['clear_first_review']; prob4 = MATCHED['probable_first_review']
clear_new = MATCHED['clear_title_search']
prob_new = MATCHED['probable_title_search']
print('\n2. DUPLICATES: new clear %d (present in table %d), new probable %d (present %d) | NAWAC cases in four states %d' % (len(clear_new), nh.case.isin(clear_new).sum(), len(prob_new), nh.case.isin(prob_new).sum(), len(nh)))
cen = {}
for ft in gj['features']:
    rings = [np.asarray(p[0]) for p in ([ft['geometry']['coordinates']] if ft['geometry']['type'] == 'Polygon' else ft['geometry']['coordinates'])]; cen[ft['id']] = max(rings, key=len).mean(0)
blk = pd.factorize([('%d_%d' % (np.floor(cen[f_][0]), np.floor(cen[f_][1]))) for f_ in IX])[0]; nb = blk.max() + 1; print('   spatial blocks (one-degree cells): %d for %d counties' % (nb, len(IX)))
cnt = lambda fips: pd.Series(list(fips)).value_counts().reindex(IX).fillna(0).values; xb = cnt(b4.fips)
def boots(x, y, m):
    xi, yi = x[m], y[m]; k = rng.integers(0, m.sum(), (2000, m.sum())); c1 = np.nanpercentile([st.spearmanr(xi[i], yi[i])[0] for i in k], [2.5, 97.5]); bm = blk[m]; ub = np.unique(bm); idx = [np.where(bm == u)[0] for u in ub]; out = []
    for _ in range(2000):
        i = np.concatenate([idx[j] for j in rng.integers(0, len(ub), len(ub))]); out.append(st.spearmanr(xi[i], yi[i])[0])
    return c1, np.nanpercentile(out, [2.5, 97.5])
sets = [('none removed', set()), ('74 by wording', dup), ('82: plus 8 clear (25 miles, 2 years)', dup | set(clear8)), ('86: plus 4 probable', dup | set(clear8) | set(prob4)), ('107: plus 21 clear by title, any year', dup | set(clear8) | set(prob4) | set(clear_new)), ('117: plus 10 probable', dup | set(clear8) | set(prob4) | set(clear_new) | set(prob_new))]
for tag, dr in sets:
    q = nh[~nh.case.isin(dr)]; y = cnt(q.fips); m = (xb > 0) | (y > 0); m2 = (xb > 0) & (y > 0); allm = np.ones(len(IX), bool); ra = st.spearmanr(xb, y)[0]; rm = st.spearmanr(xb[m], y[m])[0]; rb = st.spearmanr(xb[m2], y[m2])[0]; ca, cb = boots(xb, y, allm); ea, eb = boots(xb, y, m)
    print('   %-40s removed %3d (%.0f%%) | all %d counties %.3f (counties %.3f to %.3f; blocks %.3f to %.3f) | %d with a report in either %.3f (counties %.3f to %.3f; blocks %.3f to %.3f) | %d with both %.3f' % (tag, len(nh) - len(q), 100 * (len(nh) - len(q)) / len(nh), len(IX), ra, *ca, *cb, m.sum(), rm, *ea, *eb, m2.sum(), rb))
    add('Agreement after the full duplicate review', 'Shared reports removed: ' + tag + '; all counties', ra, None, len(IX), None, '%d NAWAC reports removed (%.0f%%); 95%% interval %.3f to %.3f resampling counties, %.3f to %.3f resampling one-degree blocks' % (len(nh) - len(q), 100 * (len(nh) - len(q)) / len(nh), *ca, *cb))
    add('Agreement after the full duplicate review', 'Shared reports removed: ' + tag + '; counties with a report in either', rm, None, m.sum(), None, '95%% interval %.3f to %.3f resampling counties, %.3f to %.3f resampling one-degree blocks; among the %d counties with reports in both: %.3f' % (*ea, *eb, m2.sum(), rb))
# two-part comparison: presence, then intensity
q = nh[~nh.case.isin(sets[-1][1])]; y = cnt(q.fips); dd = d.reindex(IX); Z = design(dd.assign(bfro=0), B6, fe=False) if False else None
cov = pd.DataFrame({'pop': np.log(dd.population_2020.clip(lower=1)), 'land': np.log(dd.land_area_sqmi), **{v: np.sqrt(dd[v].astype(float)) for v in B6}}, index=IX); ok = cov.notna().all(1).values; cov = (cov - cov[ok].mean()) / cov[ok].std()
for tag, Xp in [('alone', pd.DataFrame({'bfro_any': (xb > 0).astype(float)}, index=IX)), ('with people, land and land cover held fixed', pd.concat([pd.DataFrame({'bfro_any': (xb > 0).astype(float)}, index=IX), cov], axis=1))]:
    lg = sm.Logit((y > 0).astype(float)[ok], sm.add_constant(Xp[ok])).fit(disp=0); ci = np.exp(lg.conf_int().loc['bfro_any']); print('   presence: odds of any NAWAC report where BFRO has any, %-45s x%.2f (%.2f to %.2f) p %.2g' % (tag, np.exp(lg.params['bfro_any']), ci[0], ci[1], lg.pvalues['bfro_any']))
    add('Two-part comparison of the collections', 'Presence: odds of any NAWAC report in a county where BFRO has any, ' + tag, np.exp(lg.params['bfro_any']), 1.0, int(ok.sum()), lg.pvalues['bfro_any'], '117 shared reports removed; 95%% interval %.2f to %.2f; %d counties with any NAWAC report, %d with any BFRO report, %d with both' % (ci[0], ci[1], (y > 0).sum(), (xb > 0).sum(), ((y > 0) & (xb > 0)).sum()))
pos = ok & (y > 0); Xi = sm.add_constant(pd.concat([pd.DataFrame({'log_bfro': np.log1p(xb)}, index=IX), cov], axis=1)[pos]); pi = sm.GLM(y[pos] - 1, Xi, family=sm.families.Poisson()).fit(cov_type='HC1'); ci = np.exp(pi.conf_int().loc['log_bfro'])
print('   intensity: among %d counties with a NAWAC report, extra NAWAC reports per doubling of (BFRO count + 1): x%.2f (%.2f to %.2f) p %.2g' % (pos.sum(), np.exp(pi.params['log_bfro'] * np.log(2)), np.exp(pi.conf_int().loc['log_bfro', 0] * np.log(2)), np.exp(pi.conf_int().loc['log_bfro', 1] * np.log(2)), pi.pvalues['log_bfro']))
add('Two-part comparison of the collections', 'Intensity: NAWAC reports beyond the first, per doubling of BFRO count plus one', np.exp(pi.params['log_bfro'] * np.log(2)), 1.0, int(pos.sum()), pi.pvalues['log_bfro'], 'Counties with at least one NAWAC report; Poisson model with robust errors, people, land and land cover held fixed; 95%% interval %.2f to %.2f' % (np.exp(pi.conf_int().loc['log_bfro', 0] * np.log(2)), np.exp(pi.conf_int().loc['log_bfro', 1] * np.log(2))))
json.dump({'rows': rows}, open(R + 'eighth_pass_tests.json', 'w'), indent=1); print('saved', len(rows), '| %.0f s' % (time.time() - t0))
# ---------- 3. county outliers: simulated reference
Xd = design(d, B6); mL, XL = nbfit(d.bfro, Xd); mu = mL.predict(XL).values; al = mL.params['alpha']; kk = 1 / al; up = st.nbinom.ppf(0.975, kk, kk / (kk + mu)); n_out = int((d.bfro.values > up).sum()); exact = st.nbinom.sf(up, kk, kk / (kk + mu)).sum()
print('\n3. COUNTY OUTLIERS: observed above own 97.5%% bound %d | 2.5%% of counties %.0f | expected allowing for whole-number counts %.1f' % (n_out, 0.025 * len(d), exact))
top = ['06109', '53059', '12021']; ti = [list(d.index).index(t) for t in top]; sim_out = []; draws = {t: [] for t in top}; B = 200
for r in range(B):
    ys = rng.negative_binomial(kk, kk / (kk + mu))
    try: ms, Xs = nbfit(pd.Series(ys, index=d.index), Xd)
    except Exception as e: continue
    mus = ms.predict(Xs).values; ks = 1 / ms.params['alpha']; ups = st.nbinom.ppf(0.975, ks, ks / (ks + mus)); sim_out.append(int((ys > ups).sum()))
    for t, i in zip(top, ti): draws[t].append(rng.gamma(ks + d.bfro.values[i], 1 / (ks + mus[i]), 50))
    if r % 50 == 0: print('   refit', r, '%.0f s' % (time.time() - t0), flush=True)
so = np.array(sim_out); print('   simulated and refitted %d times: counties above their bound median %d, 95%% range %d to %d | share of simulations with %d or fewer: %.3f' % (len(so), np.median(so), *np.percentile(so, [2.5, 97.5]), n_out, (so <= n_out).mean()))
add('County outliers against a simulated reference', 'Counties above their own 97.5% predictive bound', n_out, round(float(np.median(so)), 1), len(d), float((so <= n_out).mean()), 'Expected column is the median over %d data sets simulated from the fitted model and refitted; 95%% range %d to %d; %.1f expected from whole-number counts with the model taken as known; 2.5%% of counties is %.0f; p is the share of simulations with this few or fewer' % (len(so), *np.percentile(so, [2.5, 97.5]), exact, 0.025 * len(d)))
for t, i in zip(top, ti):
    g_ = np.concatenate(draws[t]); lo, hi = np.percentile(g_, [2.5, 97.5]); l0, h0 = st.gamma.ppf([0.025, 0.975], kk + d.bfro.values[i], scale=1 / (kk + mu[i])); nm = '%s, %s' % (d.county.values[i], d.state_abbr.values[i])
    print('   %-28s shrunken ratio %.2f | interval with the model taken as known %.2f to %.2f | with model uncertainty %.2f to %.2f' % (nm, (kk + d.bfro.values[i]) / (kk + mu[i]), l0, h0, lo, hi)); add('County outliers against a simulated reference', nm + ': shrunken ratio', (kk + d.bfro.values[i]) / (kk + mu[i]), None, int(d.bfro.values[i]), None, '95%% interval %.2f to %.2f with the fitted model taken as known; %.2f to %.2f when the model is refitted to %d simulated data sets' % (l0, h0, lo, hi, len(so)))
np.save(C + 'outlier_sim_counts.npy', so); json.dump({'rows': rows}, open(R + 'eighth_pass_tests.json', 'w'), indent=1); print('saved', len(rows), '| %.0f s' % (time.time() - t0))
