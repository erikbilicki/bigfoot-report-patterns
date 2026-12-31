# Full spatial model: negative binomial county model with an intrinsic CAR neighbor effect, fitted by MCMC
# status: cancelled | started: 2026-12-31T13:21:14.180Z

import os, sys, json, time, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
import numpyro; numpyro.set_host_device_count(4); numpyro.enable_x64()
import jax, jax.numpy as jnp, numpyro.distributions as dist
from numpyro.infer import MCMC, NUTS, init_to_value
from numpyro.diagnostics import summary
import statsmodels.api as sm
from scipy.spatial import cKDTree
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; t0 = time.time()
ns = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], ns); d = ns['d']; B6 = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
Xd = ns['design'](d, B6); Xd = Xd.drop(columns=[c for c in Xd.columns if c == 'const']); names = list(Xd.columns); X = Xd.values.astype(float); y = d.bfro.values.astype(int); n, p = X.shape
print('counties %d | columns %d | first columns %s | cpu count %s' % (n, p, names[:11], os.cpu_count()))
# ---- county adjacency from shared boundary vertices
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
deg = np.bincount(np.array(sorted(E)).ravel(), minlength=n); iso = np.where(deg == 0)[0]
lon, lat = np.radians(cen[:, 0]), np.radians(cen[:, 1]); P3 = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]; tree = cKDTree(P3)
for i in iso: j = int(tree.query(P3[i], 2)[1][1]); E.add((min(i, j), max(i, j)))
E = np.array(sorted(E)); deg = np.bincount(E.ravel(), minlength=n)
import scipy.sparse as sp, scipy.sparse.csgraph as cg
ncomp = cg.connected_components(sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)), directed=False)[0]
print('adjacency: %d pairs | mean neighbors %.1f | counties with no shared border joined to nearest: %d | connected components %d' % (len(E), deg.mean(), len(iso), ncomp))
# ---- starting values from the ordinary model
Xc = sm.add_constant(Xd); p0 = sm.Poisson(y, Xc).fit(disp=0, maxiter=300); m0 = sm.NegativeBinomial(y, Xc).fit(start_params=np.r_[p0.params, 0.5], method='bfgs', maxiter=5000, disp=0)
ei, ej = jnp.array(E[:, 0]), jnp.array(E[:, 1]); Xj = jnp.array(X); yj = jnp.array(y)
def model():
    b0 = numpyro.sample('b0', dist.Normal(0, 5)); beta = numpyro.sample('beta', dist.Normal(0, 3).expand([p]).to_event(1))
    sig = numpyro.sample('sigma_s', dist.HalfNormal(1.0)); conc = numpyro.sample('conc', dist.Gamma(2.0, 0.5))
    phi = numpyro.sample('phi', dist.ImproperUniform(dist.constraints.real_vector, (), (n,)))
    numpyro.factor('icar', -0.5 * jnp.sum((phi[ei] - phi[ej]) ** 2)); numpyro.factor('sum0', dist.Normal(0, 0.001 * n).log_prob(phi.sum()))
    numpyro.sample('y', dist.NegativeBinomial2(jnp.exp(b0 + Xj @ beta + sig * phi), conc), obs=yj)
init = dict(b0=float(m0.params['const']), beta=jnp.array(m0.params[names].values), sigma_s=0.3, conc=float(1 / m0.params['alpha']), phi=jnp.zeros(n))
mc = MCMC(NUTS(model, init_strategy=init_to_value(values=init), target_accept_prob=0.85, max_tree_depth=9), num_warmup=700, num_samples=700, num_chains=4, chain_method='parallel', progress_bar=False)
mc.run(jax.random.PRNGKey(20270103)); S = mc.get_samples(group_by_chain=True); print('sampling done in %.0f s' % (time.time() - t0))
sm_ = summary({k: np.asarray(v) for k, v in S.items() if k != 'phi'}); bsum = sm_['beta']; flat = {k: np.asarray(v).reshape(-1, *v.shape[2:]) for k, v in S.items()}
div = int(np.asarray(mc.get_extra_fields(group_by_chain=False).get('diverging', np.zeros(1))).sum()) if hasattr(mc, 'get_extra_fields') else -1
phis = np.asarray(S['phi']); rh_phi = summary({'phi': phis})['phi']['r_hat']
print('r_hat: sigma_s %.3f, conc %.3f, max over coefficients %.3f, 95th percentile over the 3,100 neighbor effects %.3f | effective samples: sigma_s %.0f, min over coefficients %.0f' % (sm_['sigma_s']['r_hat'], sm_['conc']['r_hat'], bsum['r_hat'].max(), np.percentile(rh_phi, 95), sm_['sigma_s']['n_eff'], bsum['n_eff'].min()))
rows = []
def add(group, label, value, expected, nn, pv, reading): rows.append(dict(id='v8s-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(nn), p=pv, reading=reading))
LAB = {'decid': 'Deciduous forest', 'everg': 'Evergreen forest', 'mixed': 'Mixed forest', 'woodwet': 'Woody wetlands', 'marsh': 'Open marsh', 'water': 'Open water'}; other = [c for c in names[:12] if c not in LAB and len(c) < 12]
for v in B6 + [c for c in names if c in ('pop', 'area', 'relief', 'city')]:
    k = names.index(v); dr = np.exp(flat['beta'][:, k]); q = np.percentile(dr, [50, 2.5, 97.5]); base = float(np.exp(m0.params[v])); pr = float((dr > 1).mean())
    print('   %-10s spatial model %.2f (%.2f to %.2f) | ordinary model %.2f | share of draws above 1: %.3f | r_hat %.3f' % (v, q[0], q[1], q[2], base, pr, bsum['r_hat'][k]))
    add('Land cover model with a neighbor effect (intrinsic CAR)', LAB.get(v, v), q[0], round(base, 3), n, None, 'Posterior median multiplier per standard deviation, state held fixed, with a spatial effect shared between bordering counties; expected column is the model without it; 95%% credible interval %.2f to %.2f; share of draws above 1 is %.3f; r_hat %.3f' % (q[1], q[2], pr, bsum['r_hat'][k]))
phim = flat['phi'].mean(0); sg = np.percentile(flat['sigma_s'], [50, 2.5, 97.5]); eff = (flat['sigma_s'][:, None] * flat['phi']).std(1); es = np.percentile(eff, [50, 2.5, 97.5])
mu = np.exp(flat['b0'][:, None] + flat['beta'] @ X.T + flat['sigma_s'][:, None] * flat['phi']).mean(0); mu0 = m0.predict(Xc); cc = float(np.median(flat['conc']))
nb6 = tree.query(P3, 7)[1][:, 1:]; rng = np.random.default_rng(5)
def moran(e):
    e = e - e.mean(); f = lambda v: (v * v[nb6].mean(1)).sum() / (v * v).sum(); o = f(e); return o, (1 + sum(f(rng.permutation(e)) >= o for _ in range(999))) / 1000
I1 = moran((y - mu) / np.sqrt(mu + mu ** 2 / cc)); I0 = moran((y - mu0) / np.sqrt(mu0 + m0.params['alpha'] * mu0 ** 2))
print('spatial effect: sd across counties on the log scale %.2f (%.2f to %.2f) | dispersion 1/conc %.2f against %.2f without | residual Moran I %.3f (p %.3f) against %.3f (p %.3f) | divergent transitions %s' % (es[0], es[1], es[2], 1 / cc, m0.params['alpha'], I1[0], I1[1], I0[0], I0[1], div))
add('Land cover model with a neighbor effect (intrinsic CAR)', 'Spread of the neighbor effect across counties (log scale)', es[0], None, n, None, 'Posterior median of the standard deviation of the spatial effect; 95%% interval %.2f to %.2f; a value of 0.5 means neighboring areas differ by a factor of about 1.6 beyond the covariates; dispersion %.2f against %.2f without the effect' % (es[1], es[2], 1 / cc, m0.params['alpha']))
add('Land cover model with a neighbor effect (intrinsic CAR)', 'Residual Moran I, six nearest counties', I1[0], round(float(I0[0]), 3), n, float(I1[1]), 'Expected column is the model without the neighbor effect; %d adjacency pairs; 4 chains of 700 draws after 700 warm-up; largest r_hat over coefficients %.3f; divergent transitions %s' % (len(E), bsum['r_hat'].max(), div))
json.dump({'rows': rows}, open(R + 'seventh_pass_spatial.json', 'w'), indent=1); np.save(C + 'icar_phi_mean.npy', phim); print('saved', len(rows), '| total %.0f s' % (time.time() - t0))
