# Full spatial model, second run: intrinsic CAR neighbor effect by MCMC with step diagnostics
# status: succeeded | started: 2026-12-31T13:27:26.955Z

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
def model():
    b0 = numpyro.sample('b0', dist.Normal(0, 5)); beta = numpyro.sample('beta', dist.Normal(0, 3).expand([p]).to_event(1))
    sig = numpyro.sample('sigma_s', dist.HalfNormal(1.0)); conc = numpyro.sample('conc', dist.Gamma(2.0, 0.5))
    phi = numpyro.sample('phi', dist.ImproperUniform(dist.constraints.real_vector, (), (n,)))
    numpyro.factor('icar', -0.5 * jnp.sum((phi[ei] - phi[ej]) ** 2)); numpyro.factor('sum0', dist.Normal(0, 0.001 * n).log_prob(phi.sum()))
    numpyro.sample('y', dist.NegativeBinomial2(jnp.exp(b0 + Xj @ beta + sig * phi), conc), obs=yj)
init = dict(b0=float(m0.params['const']), beta=jnp.array(m0.params[names].values), sigma_s=0.3, conc=float(1 / m0.params['alpha']), phi=jnp.zeros(n))
mc = MCMC(NUTS(model, init_strategy=init_to_value(values=init), target_accept_prob=0.85, max_tree_depth=10), num_warmup=1000, num_samples=1000, num_chains=4, chain_method='sequential', progress_bar=False)
t1 = time.time(); mc.run(jax.random.PRNGKey(20270103), extra_fields=('diverging', 'num_steps', 'accept_prob')); S = {k: np.asarray(v) for k, v in mc.get_samples(group_by_chain=True).items()}; ex = {k: np.asarray(v) for k, v in mc.get_extra_fields().items()}
P('sampling took %.0f s | draws per chain %d | mean leapfrog steps %.0f | mean acceptance %.2f | divergent %d' % (time.time() - t1, S['b0'].shape[1], ex['num_steps'].mean(), ex['accept_prob'].mean(), ex['diverging'].sum()))
def rhat(x):                                     # split r_hat over chains; x is chains by draws by ...
    h = x.shape[1] // 2; z = np.concatenate([x[:, :h], x[:, h:2 * h]], 0); W = z.var(1, ddof=1).mean(0); Bv = z.mean(1).var(0, ddof=1); return np.sqrt((W * (h - 1) / h + Bv) / W)
def ess(x):                                      # crude effective size from lag-1 autocorrelation, per chain summed
    out = 0
    for c in x: c = c - c.mean(); r1 = (c[1:] * c[:-1]).sum() / (c * c).sum(); out += len(c) * (1 - r1) / (1 + r1)
    return out
rb = rhat(S['beta']); rp = rhat(S['phi']); P('r_hat: sigma_s %.3f | conc %.3f | b0 %.3f | coefficients max %.3f | neighbor effects: median %.3f, 95th percentile %.3f, max %.3f | rough effective draws: sigma_s %.0f, woody wetlands %.0f' % (rhat(S['sigma_s']), rhat(S['conc']), rhat(S['b0']), rb.max(), np.median(rp), np.percentile(rp, 95), rp.max(), ess(S['sigma_s']), ess(S['beta'][:, :, names.index('woodwet')])))
flat = {k: v.reshape(-1, *v.shape[2:]) for k, v in S.items()}; rows = []
def add(label, value, expected, pv, reading): rows.append(dict(id='v8s-%02d' % (len(rows) + 1), group='Land cover model with a neighbor effect (intrinsic CAR)', label=label, value=round(float(value), 3), expected=expected, n=n, p=pv, reading=reading))
LAB = {'decid': 'Deciduous forest', 'everg': 'Evergreen forest', 'mixed': 'Mixed forest', 'woodwet': 'Woody wetlands', 'marsh': 'Open marsh', 'water': 'Open water', 'pop': 'Population (log)', 'land': 'Land area (log)', 'relief': 'Local relief (log)', 'city': 'Miles to a city (log)'}
for v in B6 + ['pop', 'land', 'relief', 'city']:
    k = names.index(v); dr = np.exp(flat['beta'][:, k]); q = np.percentile(dr, [50, 2.5, 97.5]); base = float(np.exp(m0.params[v])); pr = float((dr > 1).mean())
    P('   %-22s spatial model %.2f (%.2f to %.2f) | ordinary model %.2f | share of draws above 1: %.3f | r_hat %.3f' % (LAB[v], q[0], q[1], q[2], base, pr, rb[k]))
    add(LAB[v], q[0], round(base, 3), None, 'Posterior median multiplier per standard deviation, state held fixed, with a spatial effect shared between bordering counties; expected column is the model without it; 95%% credible interval %.2f to %.2f; share of draws above 1 is %.3f; r_hat %.3f' % (q[1], q[2], pr, rb[k]))
eff = (flat['sigma_s'][:, None] * flat['phi']).std(1); es = np.percentile(eff, [50, 2.5, 97.5]); cc = float(np.median(flat['conc']))
mu = np.zeros(n)
for a in range(0, len(flat['b0']), 500): mu += np.exp(flat['b0'][a:a + 500, None] + flat['beta'][a:a + 500] @ X.T + flat['sigma_s'][a:a + 500, None] * flat['phi'][a:a + 500]).sum(0)
mu /= len(flat['b0']); mu0 = np.asarray(m0.predict(Xc)); nb6 = tree.query(P3, 7)[1][:, 1:]; rng = np.random.default_rng(5)
def moran(e):
    e = e - e.mean(); f = lambda v: (v * v[nb6].mean(1)).sum() / (v * v).sum(); o = f(e); return o, (1 + sum(f(rng.permutation(e)) >= o for _ in range(999))) / 1000
I1 = moran((y - mu) / np.sqrt(mu + mu ** 2 / cc)); I0 = moran((y - mu0) / np.sqrt(mu0 + m0.params['alpha'] * mu0 ** 2))
P('spatial effect: sd across counties on the log scale %.2f (%.2f to %.2f) | dispersion %.2f against %.2f without | residual Moran I %.3f (p %.3f) against %.3f (p %.3f)' % (es[0], es[1], es[2], 1 / cc, m0.params['alpha'], I1[0], I1[1], I0[0], I0[1]))
add('Spread of the neighbor effect across counties (log scale)', es[0], None, None, 'Posterior median of the standard deviation of the spatial effect; 95%% interval %.2f to %.2f; dispersion %.2f against %.2f without the effect' % (es[1], es[2], 1 / cc, m0.params['alpha']))
add('Residual Moran I, six nearest counties', I1[0], round(float(I0[0]), 3), float(I1[1]), 'Expected column is the model without the neighbor effect; %d adjacency pairs; 4 chains of %d draws after 1,000 warm-up; largest r_hat over coefficients %.3f and over neighbor effects %.3f; divergent transitions %d; mean leapfrog steps %.0f' % (len(E), S['b0'].shape[1], rb.max(), rp.max(), ex['diverging'].sum(), ex['num_steps'].mean()))
json.dump({'rows': rows}, open(R + 'seventh_pass_spatial.json', 'w'), indent=1); P('saved', len(rows), '| total %.0f s' % (time.time() - t0))
