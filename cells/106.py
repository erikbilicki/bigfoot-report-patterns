# Forest effect with a curve: multipliers between 25, 50 and 75 percent forest, clustered by state
# status: succeeded | started: 2026-12-31T08:29:45.673Z

assert all(k in globals() for k in ['d', 'X', 'y', 'rows', 'add', 'zz']), 'kernel was reset'
f2 = d.forest ** 2; s1, s2 = d.forest.std(), f2.std(); X2 = X.copy(); X2['forest_sq'] = zz(f2)
p2 = sm.Poisson(y, X2).fit(disp=0, maxiter=200)
mq = sm.NegativeBinomial(y, X2).fit(start_params=np.r_[p2.params, 0.5], method='bfgs', maxiter=3000, disp=0, cov_type='cluster', cov_kwds={'groups': pd.factorize(d.state_abbr)[0]})
n1 = 'Forest share of county'; bq = mq.params[[n1, 'forest_sq']].values; V = mq.cov_params().loc[[n1, 'forest_sq'], [n1, 'forest_sq']].values
print('converged', mq.mle_retvals['converged'], '| linear term %.3f, squared term %.3f (clustered p %.3g)' % (bq[0], bq[1], mq.pvalues['forest_sq']))
for a, c_ in [(10, 25), (25, 50), (50, 75), (75, 90), (25, 75)]:
    g = np.array([(c_ - a) / s1, (c_ ** 2 - a ** 2) / s2]); est = g @ bq; se = np.sqrt(g @ V @ g); v = np.exp([est, est - 1.96 * se, est + 1.96 * se])
    print('  %d%% -> %d%%: x%.2f (%.2f to %.2f)' % (a, c_, *v))
    add('Forest effect in percentage terms, curved model', 'County at %d%% forest against one at %d%%' % (c_, a), v[0], 1.0, len(d), None, 'Expected reports multiply by this in a model with forest share and its square, other factors and state held fixed; 95%% interval %.2f to %.2f, errors clustered by state' % (v[1], v[2]))
peak = -bq[0] / s1 / (2 * bq[1] / s2); print('  curve peaks at %.0f%% forest | counties above 75%% forest: %d with %d reports' % (peak, (d.forest > 75).sum(), d.bfro[d.forest > 75].sum()))
json.dump({'rows': rows}, open(R + 'fifth_pass_tests.json', 'w'), indent=1); print('saved', len(rows))
