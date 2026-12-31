# Spatial model, main priors: scaled intrinsic CAR with exact zero mean within each state, by MCMC, with convergence diagnostics
import os, sys, json, time, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
import numpyro; numpyro.set_host_device_count(2); numpyro.enable_x64()
import jax, jax.numpy as jnp, numpyro.distributions as dist
from numpyro.infer import MCMC, NUTS, init_to_value
import statsmodels.api as sm, scipy.sparse as sp, scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; t0 = time.time(); P = lambda *a: print(*a, flush=True)
ns = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], ns); d = ns['d']; B6 = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
Xd = ns['design'](d, B6); Xd = Xd.drop(columns=[c for c in Xd.columns if c == 'const']); names = list(Xd.columns); X = Xd.values.astype(float); y = d.bfro.values.astype(int); n, p = X.shape
gj = json.load(open('/home/claude/nawac/counties.geojson')); pos = {f: i for i, f in enumerate(d.index)}; vert = {}; cen = np.zeros((n, 2))
for f in gj['features']:
    if f['id'] not in pos: continue
    i = pos[f['id']]; rings = [np.asarray(q[0]) for q in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates'])]; cen[i] = max(rings, key=len).mean(0)
    for a in rings:
        for v in map(tuple, np.round(a, 4)): vert.setdefault(v, set()).add(i)
E = set()
for s in vert.values():
    if len(s) > 1:
        s = sorted(s); E.update((a, b) for k, a in enumerate(s) for b in s[k + 1:])
lon, lat = np.radians(cen[:, 0]), np.radians(cen[:, 1]); P3 = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]; tree = cKDTree(P3)
deg = np.bincount(np.array(sorted(E)).ravel(), minlength=n); iso = np.where(deg == 0)[0]
for i in iso: j = int(tree.query(P3[i], 2)[1][1]); E.add((min(i, j), max(i, j)))
comp = lambda: cg.connected_components(sp.coo_matrix((np.ones(len(E)), (np.array(sorted(E))[:, 0], np.array(sorted(E))[:, 1])), shape=(n, n)), directed=False)
nc, lab = comp(); joined = 0
while nc > 1:                                   # join each smaller component to its nearest county outside it
    small = np.where(lab == np.argmin(np.bincount(lab)))[0]; rest = np.where(~np.isin(np.arange(n), small))[0]; dd, jj = cKDTree(P3[rest]).query(P3[small]); a = small[np.argmin(dd)]; b_ = rest[jj[np.argmin(dd)]]; E.add((min(a, b_), max(a, b_))); joined += 1; nc, lab = comp()
E = np.array(sorted(E)); P('counties %d | columns %d | adjacency pairs %d | isolated counties joined %d | extra joins to make one component %d | cpus %s' % (n, p, len(E), len(iso), joined, os.cpu_count()))
Xc = sm.add_constant(Xd); p0 = sm.Poisson(y, Xc).fit(disp=0, maxiter=300); m0 = sm.NegativeBinomial(y, Xc).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=5000, disp=0)
ei, ej = jnp.array(E[:, 0]), jnp.array(E[:, 1]); Xj = jnp.array(X); yj = jnp.array(y)
TAG = 'main'; WARM, DRAW = 1000, 1000
st = pd.factorize(d.state_abbr.values)[0]; nS = st.max() + 1; nst = np.bincount(st); stj = jnp.array(st)
A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)); A = (A + A.T).toarray(); Q = np.diag(A.sum(1)) - A
sf = float(np.exp(np.mean(np.log(np.diag(np.linalg.pinv(Q)))))); del A, Q
P('states %d | scaling factor of the neighbor graph %.3f' % (nS, sf))
PRI = dict(main=dict(b0=10.0, beta=3.0, sig=1.0), tight=dict(b0=10.0, beta=1.0, sig=0.5))[TAG]
cnt_s = jnp.array(nst, dtype=float)
def center(raw): return raw - (jnp.zeros(nS).at[stj].add(raw) / cnt_s)[stj]      # exact zero mean within each state
def model():
    b0 = numpyro.sample('b0', dist.Normal(0, PRI['b0'])); beta = numpyro.sample('beta', dist.Normal(0, PRI['beta']).expand([p]).to_event(1))
    sig = numpyro.sample('sigma_s', dist.HalfNormal(PRI['sig'])); conc = numpyro.sample('conc', dist.Gamma(2.0, 0.5))
    raw = numpyro.sample('raw', dist.ImproperUniform(dist.constraints.real_vector, (), (n,)))
    phi = numpyro.deterministic('phi', center(raw))
    numpyro.factor('icar', -0.5 * jnp.sum((phi[ei] - phi[ej]) ** 2)); numpyro.factor('pin', dist.Normal(0, 1.0).log_prob(jnp.zeros(nS).at[stj].add(raw) / cnt_s).sum())   # the state means of raw do not enter the likelihood; this keeps them proper
    numpyro.sample('y', dist.NegativeBinomial2(jnp.exp(b0 + Xj @ beta + sig * phi / jnp.sqrt(sf)), conc), obs=yj)
init = dict(b0=float(m0.params['const']), beta=jnp.array(m0.params[names].values), sigma_s=0.3, conc=float(1 / m0.params['alpha']), raw=jnp.zeros(n))
t1 = time.time(); parts_ = []; exs = []
for ch in range(4):
    mc = MCMC(NUTS(model, init_strategy=init_to_value(values=init), target_accept_prob=0.9, max_tree_depth=10), num_warmup=WARM, num_samples=DRAW, num_chains=1, progress_bar=False)
    mc.run(jax.random.PRNGKey(20270104 + ch), extra_fields=('diverging', 'num_steps', 'accept_prob')); parts_.append({k: np.asarray(v) for k, v in mc.get_samples().items() if k != 'raw'}); exs.append({k: np.asarray(v) for k, v in mc.get_extra_fields().items()})
    P('   chain %d done at %.0f s | mean steps %.0f | divergent %d' % (ch + 1, time.time() - t1, exs[-1]['num_steps'].mean(), exs[-1]['diverging'].sum()))
S = {k: np.stack([q[k] for q in parts_]) for k in parts_[0]}; ex = {k: np.concatenate([q[k] for q in exs]) for k in exs[0]}
try: np.savez_compressed(C + 'icar_v9_%s.npz' % TAG, b0=S['b0'], beta=S['beta'], sigma_s=S['sigma_s'], conc=S['conc'], phi_mean=S['phi'].mean((0, 1)), phi_sd=S['phi'].std((0, 1)), phi_thin=S['phi'][:, ::20].astype('float32'), sf=sf, names=np.array(names))
except Exception as e: P('save failed', e)
P('sampling took %.0f s | chains 4 | warm-up %d | draws per chain %d | mean leapfrog steps %.0f | share at max tree depth %.3f | mean acceptance %.2f | divergent %d' % (time.time() - t1, WARM, DRAW, ex['num_steps'].mean(), (ex['num_steps'] >= 1023).mean(), ex['accept_prob'].mean(), ex['diverging'].sum()))
from numpyro.diagnostics import split_gelman_rubin as RH, effective_sample_size as ES
def tail(x):
    q = np.quantile(x.reshape(-1, *x.shape[2:]), [0.05, 0.95], axis=0); return np.minimum(ES((x <= q[0]).astype(float)), ES((x <= q[1]).astype(float)))
def diag(k):
    x = S[k]; return np.atleast_1d(RH(x)), np.atleast_1d(ES(x)), np.atleast_1d(tail(x))
D = {k: diag(k) for k in ['b0', 'beta', 'sigma_s', 'conc', 'phi']}
for k in ['b0', 'sigma_s', 'conc']: P('   %-8s r_hat %.3f | bulk effective draws %.0f | tail %.0f' % (k, D[k][0][0], D[k][1][0], D[k][2][0]))
ix6 = [names.index(v) for v in B6]; oth = [i for i in range(p) if i not in ix6]
P('   land cover coefficients: r_hat max %.3f | bulk min %.0f | tail min %.0f' % (D['beta'][0][ix6].max(), D['beta'][1][ix6].min(), D['beta'][2][ix6].min()))
P('   other coefficients (%d, state terms included): r_hat max %.3f, 95th pct %.3f | bulk min %.0f | tail min %.0f | worst: %s' % (len(oth), D['beta'][0][oth].max(), np.percentile(D['beta'][0][oth], 95), D['beta'][1][oth].min(), D['beta'][2][oth].min(), names[int(np.argmax(D['beta'][0]))]))
P('   neighbor effects (%d): r_hat median %.3f, 99th pct %.3f, max %.3f | share above 1.01: %.3f | bulk min %.0f, median %.0f | tail min %.0f' % (n, np.median(D['phi'][0]), np.percentile(D['phi'][0], 99), D['phi'][0].max(), (D['phi'][0] > 1.01).mean(), D['phi'][1].min(), np.median(D['phi'][1]), D['phi'][2].min()))
flat = {k: v.reshape(-1, *v.shape[2:]) for k, v in S.items()}; rows = []
def add(label, value, expected, pv, reading): rows.append(dict(id='v9%s-%02d' % ('s' if TAG == 'main' else 't', len(rows) + 1), group='Spatial model, %s priors (scaled intrinsic CAR, exact zero mean within each state)' % TAG, label=label, value=round(float(value), 3), expected=expected, n=n, p=pv, reading=reading))
LAB = {'decid': 'Deciduous forest', 'everg': 'Evergreen forest', 'mixed': 'Mixed forest', 'woodwet': 'Woody wetlands', 'marsh': 'Open marsh', 'water': 'Open water', 'pop': 'Population (log)', 'land': 'Land area (log)', 'relief': 'Local relief (log)', 'city': 'City distance'}
for v in B6 + ['pop', 'land', 'relief', 'city']:
    if v not in names: continue
    k = names.index(v); dr = np.exp(flat['beta'][:, k]); q = np.percentile(dr, [50, 2.5, 97.5]); base = float(np.exp(m0.params[v])); mcse = float(dr.std() / np.sqrt(D['beta'][1][k]))
    P('   %-22s %.2f (%.2f to %.2f) | ordinary model %.2f | r_hat %.3f | bulk %.0f | tail %.0f | Monte Carlo error %.4f' % (LAB[v], q[0], q[1], q[2], base, D['beta'][0][k], D['beta'][1][k], D['beta'][2][k], mcse))
    add(LAB[v], q[0], round(base, 3), None, '95%% credible interval %.2f to %.2f; r_hat %.3f; bulk effective draws %.0f; tail %.0f; Monte Carlo error %.4f' % (q[1], q[2], D['beta'][0][k], D['beta'][1][k], D['beta'][2][k], mcse))
re = flat['sigma_s'][:, None] * flat['phi'] / np.sqrt(sf); eff = re.std(1); es = np.percentile(eff, [50, 2.5, 97.5]); sg = np.percentile(flat['sigma_s'], [50, 2.5, 97.5]); cc = float(np.median(flat['conc']))
P('neighbor effect: sigma %.2f (%.2f to %.2f) | sd across counties, log scale %.2f (%.2f to %.2f) | dispersion %.3f against %.3f without' % (sg[0], sg[1], sg[2], es[0], es[1], es[2], 1 / cc, m0.params['alpha']))
add('Spread of the neighbor effect across counties (log scale)', es[0], None, None, '95%% interval %.2f to %.2f; sigma %.2f (%.2f to %.2f); dispersion %.3f against %.3f without' % (es[1], es[2], sg[0], sg[1], sg[2], 1 / cc, m0.params['alpha']))
rng = np.random.default_rng(7); sel = rng.choice(len(flat['b0']), 400, replace=False); mu = np.exp(flat['b0'][sel, None] + flat['beta'][sel] @ X.T + re[sel]); cs = flat['conc'][sel, None]
yr = rng.negative_binomial(cs, cs / (cs + mu)); lo, hi = np.percentile(yr, [2.5, 97.5], axis=0)
def ppc(name, f): o = f(y); s_ = np.array([f(r) for r in yr]); P('   check, %-34s observed %.3f | replicated median %.3f (%.3f to %.3f) | share of replicates at or above observed %.3f' % (name, o, np.median(s_), *np.percentile(s_, [2.5, 97.5]), (s_ >= o).mean())); add('Posterior predictive check: ' + name, o, round(float(np.median(s_)), 3), float((s_ >= o).mean()), 'replicated 95%% range %.3f to %.3f over 400 draws; p column is the share of replicates at or above the observed value' % tuple(np.percentile(s_, [2.5, 97.5])))
ppc('share of counties with no report', lambda v: (v == 0).mean()); ppc('largest county count', lambda v: v.max()); ppc('99th percentile of counts', lambda v: np.percentile(v, 99)); ppc('standard deviation of counts', lambda v: v.std())
cov = ((y >= lo) & (y <= hi)).mean(); P('   coverage of 95%% predictive intervals over counties: %.3f' % cov); add('Share of counties inside their 95% predictive interval', cov, 0.95, None, 'in-sample')
mum = mu.mean(0); nb6 = tree.query(P3, 7)[1][:, 1:]
def moran(e):
    e = e - e.mean(); f = lambda v: (v * v[nb6].mean(1)).sum() / (v * v).sum(); o = f(e); return o, (1 + sum(f(rng.permutation(e)) >= o for _ in range(999))) / 1000
I1 = moran((y - mum) / np.sqrt(mum + mum ** 2 / cc)); P('residual Moran I %.3f (p %.3f)' % I1); add('Residual Moran I, six nearest counties', I1[0], None, float(I1[1]), '%d adjacency pairs; 4 chains of %d draws after %d warm-up; divergent %d' % (len(E), DRAW, WARM, ex['diverging'].sum()))
json.dump({'rows': rows}, open(R + 'eighth_pass_spatial_%s.json' % TAG, 'w'), indent=1); P('saved', len(rows), '| total %.0f s' % (time.time() - t0))
