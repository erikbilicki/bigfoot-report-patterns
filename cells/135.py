# Map of the county neighbor effect from the spatial model (main priors, exact zero mean within each state), and what it goes with
# status: succeeded | started: 2026-12-31T16:00:52.315Z

import os, sys, json, numpy as np, pandas as pd, scipy.stats as st
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch
C = os.environ['CS_WORKDIR'] + '/.cache/'
src = open(C + 'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0])
z_ = np.load(C + 'icar_v9_main.npz', allow_pickle=True); sig = z_['sigma_s'][:, ::20].reshape(-1); phi = z_['phi_thin'].reshape(len(sig), -1).astype(float); re = sig[:, None] * phi / np.sqrt(float(z_['sf'])); rm = re.mean(0); mult = np.exp(rm)
nsl = {}; sys.argv = ['landcover_model.py', C, '/tmp/unused.json']; exec(open(C + 'landcover_model.py').read().split('rows = []')[0], nsl); dd = nsl['d']; assert len(dd) == len(rm)
eff = pd.Series(rm, index=dd.index); cls = np.digitize(mult, EDGES) - 1; print('neighbor effect, posterior mean from %d thinned draws | counties per class:' % len(sig), dict(zip([b.replace('\n', ' ') for b in BINLAB], np.bincount(cls, minlength=7))))
print('share of counties between 0.8 and 1.25: %.2f | below 0.5: %.2f | above 2: %.2f | largest %.1f, smallest %.2f' % (((mult >= 0.8) & (mult < 1.25)).mean(), (mult < 0.5).mean(), (mult >= 2).mean(), mult.max(), mult.min()))
top = eff.sort_values(ascending=False).head(12); print('highest:', ['%s %s %.1f' % (dd.county[i].replace(' County', ''), dd.state_abbr[i], np.exp(v)) for i, v in top.items()])
e = pd.read_csv(C + 'forest_edge_by_county.csv', dtype={'fips': str}).set_index('fips').reindex(dd.index); br = pd.read_csv(C + 'bear_range_by_county.csv', dtype={'fips': str}).set_index('fips').bear_range_share.reindex(dd.index).fillna(0)
cw = lambda s: s - s.groupby(dd.state_abbr).transform('mean')
for lab, v in [('edge next to developed land (share of county)', e.edge_dev / e['all']), ('all forest edge (share of county)', e.edge / e['all']), ('bear range share', br), ('population (log)', np.log(dd.population_2020.clip(lower=1))), ('distance to a city (log)', np.log1p(dd.city_mi)), ('reports (log count plus one)', np.log1p(dd.bfro))]:
    ok = v.notna(); r_ = st.spearmanr(cw(v[ok]), eff[ok]); print('   rank correlation of the neighbor effect with %-46s %.2f (p %.2g), both centered within state' % (lab, r_[0], r_[1]))
gjc = json.load(open('/home/claude/nawac/counties.geojson')); cpoly, ccol = [], []; pos = {f_: i for i, f_ in enumerate(dd.index)}
for ft in gjc['features']:
    if ft['id'] not in pos: continue
    for p_ in ([ft['geometry']['coordinates']] if ft['geometry']['type'] == 'Polygon' else ft['geometry']['coordinates']): cpoly.append(albers(*np.asarray(p_[0])[:, :2].T)); ccol.append(COLS[cls[pos[ft['id']]]])
social = False; style(social)
# Shows: County neighbor effect from the spatial model: map of 3,100 counties in seven shaded classes of the multiplier on reports that the model assigns to place, after land cover, people, terrain and state. Each state averages 1 by construction, so the map shows where within a state reports run above or below what the covariates predict.
# Methods:
# 1. BFRO reports dated 1970 to 2021 (by the data file) were counted in 3,100 counties.
# 2. A negative binomial model was fitted by MCMC with six land covers, population, land area, relief, city distance, a term for each state and a neighbor effect shared between bordering counties (scaled intrinsic CAR, mean zero within each state).
# 3. The neighbor effect was averaged over 200 posterior draws (every 20th of 4,000) and exponentiated, so 1 means no departure, 2 means twice the reports the covariates predict.
# 4. Counties were shaded in seven classes around 1; state outlines are drawn in white.
fig, ax = canvas(social, 4.6, None, None, [0.03, 0.2, 0.94, 0.56])
ax.add_collection(PolyCollection(cpoly, facecolors=ccol, edgecolors='none', linewidths=0)); ax.add_collection(PolyCollection(polys, facecolors='none', edgecolors='white', linewidths=0.6))
ax.autoscale(); ax.set_aspect('equal'); set_frame(ax, 'none'); ax.set_xticks([]); ax.set_yticks([])
h = [Patch(facecolor=c_, edgecolor='white', label=l_) for c_, l_ in zip(COLS, ['under 1/4', '1/4 to 1/2', '1/2 to 0.8', '0.8 to 1.25', '1.25 to 2', '2 to 4', 'over 4'])]
fig.legend(handles=h, loc='outside lower center', ncols=7, handlelength=1.3, handleheight=1.0, columnspacing=1.0, handletextpad=0.5, title='Multiplier on reports from the neighbor effect (1 = what land cover, people, terrain and state predict)', title_fontsize=9)
save(fig, 'figS1_neighbor_effect_map.png', social)
