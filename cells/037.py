# Draw the three paper figures: state map, land cover effects, agreement across eras
# status: succeeded | started: 2026-12-31T03:28:09.023Z

import os
try:  # load Claude Science's figure helpers
    exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print("figure helpers not loaded")
    apply_figure_style = set_frame = panel_letter = goodness_arrow = check_figure = render_check = panel_crops = lambda *a, **k: {}
import json, glob, numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib as mpl
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
apply_figure_style(sizes=(9, 8, 7))
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache')
s = pd.read_csv(cache + '/fig_state_ratios.csv').set_index('state_abbr'); k = pd.read_csv(cache + '/fig_landcover.csv'); e = pd.read_csv(cache + '/fig_eras.csv')
uc = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); uc['fips'] = uc.fips.str.zfill(5); ab = dict(zip(uc.fips.str[:2], uc.state_abbr))

# ---------------- figure 1: state map
def albers(lon, lat, lon0=-96.0, lat0=37.5, p1=29.5, p2=45.5):
    lon, lat, lon0, lat0, p1, p2 = map(np.radians, (lon, lat, lon0, lat0, p1, p2)); n = (np.sin(p1) + np.sin(p2)) / 2; C = np.cos(p1) ** 2 + 2 * n * np.sin(p1)
    rho = np.sqrt(C - 2 * n * np.sin(lat)) / n; rho0 = np.sqrt(C - 2 * n * np.sin(lat0)) / n; th = n * (lon - lon0); return np.c_[rho * np.sin(th), rho0 - rho * np.cos(th)]
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys, st_of = [], []
for f in gj['features']:
    a2 = ab.get(f['id'][:2])
    if a2 is None or a2 in ('AK', 'HI', 'PR'): continue
    g = f['geometry']; rings = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    for r in rings:
        a = np.asarray(r[0]); polys.append(albers(a[:, 0], a[:, 1])); st_of.append(a2)
norm = mpl.colors.TwoSlopeNorm(vmin=-3, vcenter=0, vmax=3); cmap = mpl.colormaps['PuOr_r']
col = [cmap(norm(np.log2(s.ratio[a]))) if a in s.index else (0.85, 0.85, 0.85, 1) for a in st_of]
# Shows: Bigfoot reports against expectation by state: map of the 48 contiguous states shaded by observed over expected reports on a log scale centred on 1. Washington is highest at 4.14 and Maine lowest at 0.12; Minnesota is 0.55.
# Methods:
# 1. BFRO reports dated 1970 to 2021 were counted per county (3,863 reports in 2,950 counties with forest data).
# 2. A negative binomial model predicted each county's count from population, land area, water share, relief, distance to a city and forest share, with no state terms.
# 3. Observed and expected counts were summed by state, and the ratio is shaded on a log scale centred on 1.
# 4. Counties with no forest inventory value, including all of Connecticut, are left grey and are not in the model.
# 5. Five states named in the text are labelled with their ratio.
fig, ax = plt.subplots(figsize=(7.2, 4.3), layout='constrained')
ax.add_collection(PolyCollection(polys, facecolors=col, edgecolors=col, linewidths=0.25)); ax.autoscale(); ax.set_aspect('equal'); set_frame(ax, 'none'); ax.set_xticks([]); ax.set_yticks([])
cen = {}
for a2 in ['WA', 'OH', 'IL', 'MN', 'ME']:
    pts = np.vstack([p for p, q in zip(polys, st_of) if q == a2]); cen[a2] = (pts[:, 0].min() + pts[:, 0].max()) / 2, (pts[:, 1].min() + pts[:, 1].max()) / 2
for a2, (x, y) in cen.items():
    dark = abs(np.log2(s.ratio[a2])) > 1.4
    ax.text(x, y, '%s %.2f' % (a2, s.ratio[a2]) if s.ratio[a2] < 1 else '%s %.1f' % (a2, s.ratio[a2]), ha='center', va='center', fontsize=8, color='white' if dark else 'black')
sm_ = mpl.cm.ScalarMappable(norm=norm, cmap=cmap); cb = fig.colorbar(sm_, ax=ax, orientation='horizontal', shrink=0.5, aspect=30, pad=0.02)
cb.set_ticks([-3, -2, -1, 0, 1, 2, 3]); cb.set_ticklabels(['1/8', '1/4', '1/2', '1', '2', '4', '8']); cb.set_label('Reports observed, as a multiple of reports expected from people, land and forest')
ax.legend(handles=[mpl.patches.Patch(facecolor=(0.85, 0.85, 0.85), label='No forest data, not modelled')], loc='lower left', fontsize=8)
fig.savefig('fig1_state_report_ratio_map.png'); check_figure(fig, 'fig1_state_report_ratio_map.png', final_width_in=7.2, min_pt=7); plt.close(fig)

# ---------------- figure 2: land cover effects
order = ['Deciduous forest share', 'Evergreen forest share', 'Mixed forest share', 'Woody wetlands share', 'Open marsh share', 'Open water share']
names = ['Deciduous forest', 'Evergreen forest', 'Mixed forest', 'Woody wetlands', 'Open marsh', 'Open water']
# Shows: Land cover and report counts: dot-and-interval plot, land cover type down the side, report multiplier across on a log scale, for BFRO (48 states) and NAWAC (four states). Deciduous forest is highest (1.92 BFRO, 2.18 NAWAC); open marsh is 1.00 and 0.80.
# Methods:
# 1. County report counts were modelled with a negative binomial model on 2021 land cover shares (square-root scale) from the NHGIS summaries of the National Land Cover Database.
# 2. Population, land area, relief, distance to a city and state were held fixed.
# 3. Each point is how much reports multiply for one standard deviation more of that land cover; bars are 95% confidence intervals.
# 4. BFRO covers 3,100 counties in 48 states; NAWAC covers 470 counties in Texas, Oklahoma, Arkansas and Louisiana.
# 5. The dashed line at 1 marks no effect.
fig, ax = plt.subplots(figsize=(7.2, 3.0), layout='constrained')
sty = {'BFRO': dict(color='#1F3A5F', marker='o', mfc='#1F3A5F', off=0.16, lab='BFRO, 48 states (3,100 counties)'), 'NAWAC': dict(color='#B45F06', marker='s', mfc='white', off=-0.16, lab='NAWAC, four southern states (470 counties)')}
for who, v in sty.items():
    q = k[k.who == who].set_index('label').loc[order]; y = np.arange(len(order))[::-1] + v['off']
    ax.hlines(y, q.lo, q.hi, color=v['color'], lw=1.4); ax.plot(q.value, y, v['marker'], color=v['color'], mfc=v['mfc'], ms=6, mew=1.4, ls='none')
ax.axvline(1, color='#6B6B6B', lw=0.8, ls='--', zorder=0); ax.set_xscale('log'); ax.set_xlim(0.55, 3.1); ax.set_xticks([0.6, 0.8, 1, 1.5, 2, 3]); ax.set_xticklabels(['0.6', '0.8', '1', '1.5', '2', '3']); ax.minorticks_off()
ax.set_yticks(np.arange(len(order))[::-1]); ax.set_yticklabels(names); ax.set_ylim(-0.6, len(order) - 0.4); ax.grid(axis='x', color='#E5E5E5', lw=0.6); ax.set_axisbelow(True)
ax.set_xlabel('Reports multiply by this for one standard deviation more of the land cover (95% interval)')
fig.legend(handles=[Line2D([], [], color=v['color'], marker=v['marker'], mfc=v['mfc'], mew=1.4, ms=6, lw=1.4, label=v['lab']) for v in sty.values()], loc='outside lower center', ncols=2)
fig.savefig('fig2_landcover_effects.png'); check_figure(fig, 'fig2_landcover_effects.png', final_width_in=7.2, min_pt=7); plt.close(fig)

# ---------------- figure 3: agreement across eras
lab = ['All years, 1970 to 2020', '2003 to 2005 removed', 'Both before 2000', 'Both 2006 and later', 'BFRO before 2000,\nNAWAC 2006 and later', 'BFRO 2006 and later,\nNAWAC before 2000']
# Shows: Agreement of BFRO and NAWAC by era: dot plot, comparison down the side, rank correlation across, raw and adjusted values. Agreement is 0.51 for all years, 0.37 when both are before 2000, and 0.13 to 0.18 when the collections come from different eras.
# Methods:
# 1. BFRO and NAWAC reports in Texas, Oklahoma, Arkansas and Louisiana were counted per county (470 counties) for each era.
# 2. Each point is the Spearman rank correlation of the two collections' county counts.
# 3. Open points repeat the test after removing population and the county model's expectation by rank regression.
# 4. The top three rows compare the collections in the same years; the bottom two compare different eras.
fig, ax = plt.subplots(figsize=(7.2, 2.8), layout='constrained'); y = np.arange(len(e))[::-1]
ax.hlines(y, 0, e.value, color='#C8C8C8', lw=1.0, zorder=0)
ax.plot(e.value, y, 'o', color='#1F3A5F', ms=7, label='County counts'); ax.plot(e.adj, y, 'D', color='#1F3A5F', mfc='white', mew=1.4, ms=6, label='After removing population and model expectation')
ax.text(e.value.iloc[0] + 0.015, y[0], '%.2f' % e.value.iloc[0], va='center', fontsize=8)
ax.axhline(1.5, color='#6B6B6B', lw=0.6, ls=':'); ax.text(0.585, 1.62, 'same era above, different eras below', ha='right', va='bottom', fontsize=8, color='#6B6B6B')
ax.set_yticks(y); ax.set_yticklabels(lab); ax.set_xlim(0, 0.6); ax.set_ylim(-0.6, len(e) - 0.4); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]); ax.grid(axis='x', color='#E5E5E5', lw=0.6); ax.set_axisbelow(True)
ax.set_xlabel('Rank correlation of BFRO and NAWAC county report counts (470 counties)')
fig.legend(loc='outside lower center', ncols=2)
fig.savefig('fig3_era_agreement.png'); check_figure(fig, 'fig3_era_agreement.png', final_width_in=7.2, min_pt=7); plt.close(fig)

