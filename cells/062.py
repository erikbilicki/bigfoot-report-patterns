# Repeat the equal-sample era test with duplicate incidents removed, and count duplicates by era
# status: succeeded | started: 2026-12-31T05:01:19.189Z

assert all(k in globals() for k in ['b', 'nw', 'drop_hi', 'drop_all', 'pairs', 'cnt', 'rho', 'rng', 'rows', 'add', 'IX', 'hi_']), 'kernel was reset'
import json, numpy as np
era = lambda y: 'early' if y < 2000 else ('mid' if y <= 2005 else 'late')
dup = nw[nw.case.isin(drop_hi)]; print('likely duplicates by era of the NAWAC report:', dup.year.map(era).value_counts().to_dict(), '| all NAWAC by era:', nw.year.map(era).value_counts().to_dict())
print('likely duplicates by year:', dup.year.astype(int).value_counts().sort_index().to_dict())
print('text overlap of the %d likely duplicate pairs: at or above 0.9 in %d, 0.5 to 0.9 in %d, below 0.5 in %d' % (len(hi_), (hi_.jaccard >= 0.9).sum(), ((hi_.jaccard >= 0.5) & (hi_.jaccard < 0.9)).sum(), (hi_.jaccard < 0.5).sum()))
def era_test(drop, tag):
    q = nw[~nw.case.isin(drop)]
    B = {'early': b[b.year < 2000].fips.values, 'mid': b[b.year.between(2000, 2005)].fips.values, 'late': b[b.year >= 2006].fips.values}
    N = {'early': q[q.year < 2000].fips.values, 'mid': q[q.year.between(2000, 2005)].fips.values, 'late': q[q.year >= 2006].fips.values}
    m = min(len(v) for v in list(B.values()) + list(N.values())); res = {pq: [] for pq in pairs}; bd = []
    for _ in range(2000):
        k = rng.integers(0, len(IX), len(IX)); tb = {e: cnt(rng.choice(v, m, replace=False)) for e, v in B.items()}; tn = {e: cnt(rng.choice(v, m, replace=False)) for e, v in N.items()}
        for pq in pairs: res[pq].append(rho(tb[pq[0]], tn[pq[1]]))
        r = {pq: rho(tb[pq[0]][k], tn[pq[1]][k]) for pq in pairs}; bd.append(np.mean([r[pq] for pq in pairs[:3]]) - np.mean([r[pq] for pq in pairs[3:]]))
    bd = np.array(bd); print('\n%s | NAWAC by era %s | thinned to %d' % (tag, {e: len(v) for e, v in N.items()}, m))
    print('   same era: early %.3f, mid %.3f, late %.3f | different eras, mean of six %.3f (range %.3f to %.3f)' % (*[np.mean(res[pq]) for pq in pairs[:3]], np.mean([np.mean(res[pq]) for pq in pairs[3:]]), min(np.mean(res[pq]) for pq in pairs[3:]), max(np.mean(res[pq]) for pq in pairs[3:])))
    print('   same-era mean minus different-era mean: %.3f, 95%% interval %.3f to %.3f, share at or below zero %.3f' % (bd.mean(), *np.percentile(bd, [2.5, 97.5]), (bd <= 0).mean()))
    add('Era agreement at equal sample size, duplicates removed', tag + ': same-era mean minus different-era mean', bd.mean(), 0.0, len(IX), float((bd <= 0).mean()), 'Every era thinned to %d reports per collection; 95%% interval %.3f to %.3f from 2,000 resamples of counties; same-era means early %.3f, mid %.3f, late %.3f' % (m, *np.percentile(bd, [2.5, 97.5]), *[np.mean(res[pq]) for pq in pairs[:3]]))
era_test(set(), 'All NAWAC reports'); era_test(drop_hi, 'Likely duplicates removed'); era_test(drop_all, 'Every NAWAC report sharing a county and year with a BFRO report removed')
d = json.load(open('review_tests.json')); d['rows'] = rows; json.dump(d, open('review_tests.json', 'w'), indent=1); print('rows saved', len(rows))

