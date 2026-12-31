# Redraw Figure 3 with agreement among counties that have a report in either collection
# status: succeeded | started: 2026-12-31T12:53:33.859Z

import os, re, json, numpy as np, pandas as pd, scipy.stats as st
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
FOUR = {'48': 'Texas', '40': 'Oklahoma', '05': 'Arkansas', '22': 'Louisiana'}
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo_ = np.array([p[2] for p in polys]); hi_ = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo_[:, 0] <= x) & (hi_[:, 0] >= x) & (lo_[:, 1] <= y) & (hi_[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
ball = pd.read_csv('/home/claude/build/bfro_sightings.csv'); ball = ball[(ball.year >= 1970) & (ball.year <= 2021)]
b = ball[ball.state.isin(FOUR.values())].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]; b = b[b.fips.notna()]
nw = pd.DataFrame(json.load(open(R + 'nawac_history.json'))['rows']); nw = nw[nw.state.isin(FOUR.values())].copy(); nw['case'] = nw.id.str.replace('nawac-', ''); nw['fips'] = [county_of(x, y) for x, y in zip(nw.lon, nw.lat)]; nw = nw.dropna(subset=['fips'])
IX = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}); IX = IX[IX.fips.str[:2].isin(FOUR)].fips.values
dj = json.load(open(C + 'nawac_bfro_duplicates.json')); drops = [set(), set(dj['likely_duplicates']), set(dj['same_county_same_year'])]
cnt = lambda fips: pd.Series(list(fips)).value_counts().reindex(IX).fillna(0).values
rng = np.random.default_rng(20261231); G0 = []
for tag, dr in zip(['all', 'likely duplicates removed', 'every same-county same-year removed'], drops):
    q = nw[~nw.case.isin(dr)]; x, y = cnt(b.fips), cnt(q.fips); m = (x > 0) | (y > 0); r = st.spearmanr(x[m], y[m])[0]
    k = rng.integers(0, m.sum(), (2000, m.sum())); ci = np.nanpercentile([st.spearmanr(x[m][i], y[m][i])[0] for i in k], [2.5, 97.5]); G0.append((r, ci[0], ci[1], int(m.sum())))
    print('%s: NAWAC %d | all-county rho %.3f | counties with a report in either %d: rho %.3f (%.3f to %.3f)' % (tag, len(q), st.spearmanr(x, y)[0], m.sum(), r, *ci))
d5 = json.load(open(R + 'fifth_pass_tests.json'))
if not any('Every same-county' in r_['label'] for r_ in d5['rows']):
    d5['rows'].append(dict(id='v5-%02d' % (len(d5['rows']) + 1), group='Agreement without counties empty in both collections', label='Every same-county, same-year NAWAC report removed: counties with a report in either collection', value=round(float(G0[2][0]), 3), expected=None, n=G0[2][3], p=None, reading='Rank correlation of BFRO and NAWAC county counts; 95%% interval %.3f to %.3f from 2,000 resamples of counties' % (G0[2][1], G0[2][2])))
    json.dump(d5, open(R + 'fifth_pass_tests.json', 'w'), indent=1)
# ---------------- Figure 3
src = open(C + 'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0])
G1 = [('All reports', 0.543, 0.496), ('Shared reports removed\n(74 likely duplicates)', 0.476, 0.422), ('Every same-county,\nsame-year report removed', 0.469, 0.416)]
G2 = [('All reports', 0.086, 0.014, 0.156), ('Shared reports removed', 0.044, -0.042, 0.132), ('Every same-county,\nsame-year report removed', 0.023, -0.072, 0.125)]
def draw_era(social):
    style(social)
    # Shows: BFRO and NAWAC county agreement: dot plot, six rows in two groups, rank correlation across. Across all 470 counties agreement is 0.54, and 0.48 with 74 likely duplicates removed; among counties with a report in either collection it is 0.26 and 0.16. The same-era advantage falls from 0.09 to 0.04 and its interval then includes zero.
    # Changed: adds, in the top group, the agreement among only the counties that have a report in either collection (triangles with 95% intervals); the social title no longer says the databases agree "even without their shared reports".
    # Methods:
    # 1. BFRO and NAWAC reports in Texas, Oklahoma, Arkansas and Louisiana were counted per county (470 counties), 1970 to 2020.
    # 2. Top group, circles: Spearman rank correlation of the two collections' county counts; open diamonds: the same after removing population and the county model's expectation by rank regression.
    # 3. Top group, triangles: the same rank correlation using only counties with at least one report in either collection, which leaves out the counties that are empty in both; bars are 95% intervals from 2,000 resamples of counties.
    # 4. Shared reports are NAWAC reports with a BFRO report in the same county within a year and matching wording; the last row removes every NAWAC report with a BFRO report in the same county and year.
    # 5. Bottom group: every era (before 2000, 2000 to 2005, 2006 on) was thinned at random to the same number of reports per collection; the point is the mean of three same-era correlations minus the mean of six cross-era ones, with 95% intervals from 2,000 resamples of counties.
    fig, ax = canvas(social, 3.9, "Two Bigfoot databases agree on which counties\nhave reports, and much less on how many", 'Agreement between BFRO and NAWAC county report counts in Texas,\nOklahoma, Arkansas and Louisiana. 0 is none, 1 is perfect.', [0.36, 0.2, 0.58, 0.54])
    y1 = np.array([7.0, 5.8, 4.6]); y2 = np.array([2.4, 1.4, 0.4]); ms = 10 if social else 7; lw = 2.2 if social else 1.5; fsv = 12 if social else 8
    ax.axhspan(3.9, 8.3, color='#F5F6F7', zorder=0); ax.axhspan(-0.3, 3.5, color='#FBF3EA', zorder=0)
    v = [g[1] for g in G1]; a = [g[2] for g in G1]
    ax.hlines(y1 + 0.2, 0, v, color='#B8C0C7', lw=lw * 0.7, zorder=1); ax.plot(a, y1 + 0.2, 'D', color=NAVY, mfc='white', mew=lw, ms=ms * 0.8, zorder=3, ls='none'); ax.plot(v, y1 + 0.2, 'o', color=NAVY, ms=ms, zorder=4, ls='none')
    for x, y in zip(v, y1 + 0.2): ax.text(x + 0.02, y, '%.2f' % x, va='center', fontsize=fsv, fontweight='medium', color=NAVY)
    ax.hlines(y1 - 0.25, [g[1] for g in G0], [g[2] for g in G0], color=NAVY, lw=lw * 0.8, zorder=2); ax.plot([g[0] for g in G0], y1 - 0.25, '^', color=NAVY, mfc='#9FB3C8', mew=lw * 0.8, ms=ms * 0.95, zorder=4, ls='none')
    for g, y in zip(G0, y1 - 0.25): ax.text(g[2] + 0.02, y, '%.2f' % g[0], va='center', fontsize=fsv, fontweight='medium', color=NAVY)
    d_ = [g[1] for g in G2]; lo = [g[2] for g in G2]; hi = [g[3] for g in G2]
    ax.hlines(y2, lo, hi, color=ORANGE, lw=lw, zorder=2); ax.plot(d_, y2, 's', color=ORANGE, ms=ms * 0.85, zorder=4, ls='none')
    for x, h_, y in zip(d_, hi, y2): ax.text(h_ + 0.02, y, '%.2f' % x, va='center', fontsize=fsv, fontweight='medium', color='#8A4A08')
    ax.axvline(0, color=INK, lw=0.9, zorder=1)
    fs = 12 if social else 7; ax.text(-0.09, 8.2, 'AGREEMENT, ALL YEARS', ha='left', va='top', fontsize=fs, color=MUTED, fontweight='bold'); ax.text(-0.09, 3.4, 'EXTRA AGREEMENT WHEN BOTH ARE FROM THE SAME ERA', ha='left', va='top', fontsize=fs, color='#8A4A08', fontweight='bold')
    ax.set_yticks(np.r_[y1, y2]); ax.set_yticklabels([g[0] for g in G1] + [g[0] for g in G2], fontsize=13 if social else 8.99); ax.set_xlim(-0.1, 0.62); ax.set_ylim(-0.3, 8.3); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]); ax.tick_params(axis='y', length=0)
    ax.grid(axis='x', color=GRID, lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Agreement (rank correlation)' if social else 'Rank correlation of BFRO and NAWAC county report counts, or difference of correlations')
    h = [Line2D([], [], color=NAVY, marker='o', ms=ms, ls='none', label='All 470 counties'), Line2D([], [], color=NAVY, marker='D', mfc='white', mew=lw, ms=ms * 0.8, ls='none', label='All 470, after adjusting for population' + ('' if social else ' and model expectation')),
         Line2D([], [], color=NAVY, marker='^', mfc='#9FB3C8', mew=lw * 0.8, ms=ms * 0.95, lw=lw * 0.8, label='Only the %d counties with a report in either, 95%% interval' % G0[0][3]), Line2D([], [], color=ORANGE, marker='s', ms=ms * 0.85, lw=lw, label='Same-era minus cross-era, 95% interval')]
    if social: fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.05, 0.045), ncols=1 if social else 2)
    else: fig.legend(handles=h, loc='outside lower center', ncols=2)
    save(fig, 'linkedin_era_agreement.png' if social else 'fig3_era_agreement.png', social)
for social in (False, True): draw_era(social)
