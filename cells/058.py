# Redraw the land cover and era figures with the rerun NAWAC values
# status: succeeded | started: 2026-12-31T04:21:18.925Z

import os, re, json, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
# figure data: NAWAC rows and era rows refreshed from the rerun result tables
k = pd.read_csv(C + 'before_full_nawac/fig_landcover.csv') if os.path.exists(C + 'before_full_nawac/fig_landcover.csv') else pd.read_csv(C + 'fig_landcover.csv')
if not os.path.exists(C + 'before_full_nawac/fig_landcover.csv'): k.to_csv(C + 'before_full_nawac/fig_landcover.csv', index=False); pd.read_csv(C + 'fig_eras.csv').to_csv(C + 'before_full_nawac/fig_eras.csv', index=False)
lc = {r['label']: r for r in json.load(open(R + 'landcover_model.json'))['rows'] if r['group'] == 'Land cover: NAWAC, four states'}
for i in k.index[k.who == 'NAWAC']:
    r = lc[k.label[i]]; lo, hi = map(float, re.search(r'95% interval ([\d.]+) to ([\d.]+)', r['reading']).groups()); k.loc[i, ['value', 'lo', 'hi', 'p']] = [r['value'], lo, hi, r['p']]
e = pd.read_csv(C + 'before_full_nawac/fig_eras.csv'); fo = {r['label']: r for r in json.load(open(R + 'followup_tests.json'))['rows'] if r['group'].startswith('Agreement across eras')}
for i in e.index: r = fo[e.label[i]]; e.loc[i, 'value'] = r['value']; e.loc[i, 'adj'] = float(re.search(r'model expectation (-?[\d.]+)', r['reading']).group(1))
k.to_csv(C + 'fig_landcover.csv', index=False); e.to_csv(C + 'fig_eras.csv', index=False); print(k[k.who == 'NAWAC'].to_string()); print(e.to_string())
src = open(C + 'figure_helpers_cell.py').read()
exec(src.split('def draw_map')[0])                                             # style, canvas, save, colours; reloads k and e from the files just written
exec('\n'.join(l for l in src.split('\n') if re.match(r'(ORDER|NAMES|ELAB)\s*=', l)))
def draw_lc(social):
    style(social)
    # Shows: Land cover and report counts: dot-and-interval plot, six land cover types down the side ordered by BFRO effect, report multiplier across on a log scale, for BFRO (48 states) and NAWAC (four states). Deciduous forest is highest (1.92 BFRO, 2.20 NAWAC); open marsh is 1.00 and 0.81.
    # Changed: NAWAC points and intervals now come from the full public list (482 reports to 2020, read directly) in place of the 455-report copy; BFRO points, layout and style are unchanged.
    # Methods:
    # 1. County report counts were modelled with a negative binomial model on 2021 land cover shares (square-root scale) from the NHGIS summaries of the National Land Cover Database.
    # 2. Population, land area, relief, distance to a city and state were held fixed.
    # 3. Each point is how much reports multiply for one standard deviation more of that land cover; bars are 95% confidence intervals.
    # 4. BFRO covers 3,100 counties in 48 states; NAWAC covers 470 counties in Texas, Oklahoma, Arkansas and Louisiana.
    # 5. The vertical line at 1 marks no effect.
    fig, ax = canvas(social, 3.1, "More forest, swamp and open water\nmeans more Bigfoot reports", 'How much a county\'s reports multiply as each land cover increases.\nOpen marsh, which has no trees, shows no effect.', [0.27, 0.2, 0.67, 0.56])
    n = len(ORDER); yy = np.arange(n)[::-1]; ms = 9 if social else 6; lw = 2.2 if social else 1.5
    for i in yy[::2]: ax.axhspan(i - 0.5, i + 0.5, color='#F5F6F7', zorder=0)
    for who, col, mk, mfc, off in [('BFRO', NAVY, 'o', NAVY, 0.17), ('NAWAC', ORANGE, 's', 'white', -0.17)]:
        q = k[k.who == who].set_index('label').loc[ORDER]; ax.hlines(yy + off, q.lo, q.hi, color=col, lw=lw, zorder=2); ax.plot(q.value, yy + off, mk, color=col, mfc=mfc, ms=ms, mew=lw, ls='none', zorder=3)
        if social and who == 'BFRO':
            for v, hi, y in zip(q.value, q.hi, yy + off): ax.text(hi * 1.035, y, '%.2f' % v, va='center', ha='left', fontsize=12, color=NAVY, fontweight='medium')
    ax.axvline(1, color=INK, lw=0.9, zorder=1); ax.text(1.02, n - 0.45, 'no effect', ha='left', va='bottom', fontsize=12 if social else 7, color=MUTED)
    ax.set_xscale('log'); ax.set_xlim(0.55, 3.2); ax.set_xticks([0.6, 0.8, 1, 1.5, 2, 3]); ax.set_xticklabels(['0.6×', '0.8×', '1×', '1.5×', '2×', '3×']); ax.minorticks_off()
    ax.set_yticks(yy); ax.set_yticklabels(NAMES, fontsize=15 if social else 9); ax.set_ylim(-0.5, n - 0.5 + 0.4); ax.tick_params(axis='y', length=0); ax.grid(axis='x', color=GRID, lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Change in reports for one step more of the land cover' if social else 'Reports multiply by this for one standard deviation more of the land cover (95% interval)')
    h = [Line2D([], [], color=NAVY, marker='o', mfc=NAVY, mew=lw, ms=ms, lw=lw, label='BFRO, 48 states' + ('' if social else ' (3,100 counties)')), Line2D([], [], color=ORANGE, marker='s', mfc='white', mew=lw, ms=ms, lw=lw, label='NAWAC, four southern states' + ('' if social else ' (470 counties)'))]
    if social: fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.05, 0.075), ncols=2)
    else: fig.legend(handles=h, loc='outside lower center', ncols=2)
    save(fig, 'linkedin_land_cover.png' if social else 'fig2_landcover_effects.png', social)
def draw_era(social):
    style(social)
    # Shows: Agreement of BFRO and NAWAC by era: dot plot, six comparisons down the side in two groups, rank correlation across, raw and adjusted values. Agreement is 0.54 for all years, 0.41 when both are before 2000, and 0.17 and 0.21 when the collections come from different eras.
    # Changed: every value now uses the full NAWAC public list (450 reports placed in the four states, up from 431); layout and style are unchanged.
    # Methods:
    # 1. BFRO and NAWAC reports in Texas, Oklahoma, Arkansas and Louisiana were counted per county (470 counties) for each era.
    # 2. Each filled point is the Spearman rank correlation of the two collections' county counts.
    # 3. Open points repeat the test after removing population and the county model's expectation by rank regression.
    # 4. The upper group compares the collections in the same years; the lower group compares different eras.
    fig, ax = canvas(social, 3.3, "Two Bigfoot databases point to the same\ncounties in the same years, not across eras", 'Agreement between BFRO and NAWAC county report counts in Texas,\nOklahoma, Arkansas and Louisiana. 0 is none, 1 is perfect.', [0.36, 0.2, 0.58, 0.54])
    yy = np.array([6.3, 5.3, 4.3, 3.3, 1.2, 0.2]); ms = 10 if social else 7; lw = 2.2 if social else 1.5
    ax.axhspan(2.75, 7.4, color='#F5F6F7', zorder=0); ax.axhspan(-0.35, 2.3, color='#FBF3EA', zorder=0)
    ax.hlines(yy, 0, e.value, color='#B8C0C7', lw=lw * 0.7, zorder=1)
    ax.plot(e.adj, yy, 'D', color=NAVY, mfc='white', mew=lw, ms=ms * 0.8, zorder=3, ls='none'); ax.plot(e.value, yy, 'o', color=NAVY, ms=ms, zorder=4, ls='none')
    for v, y in list(zip(e.value, yy))[:None if social else 1]: ax.text(v + 0.018, y, '%.2f' % v, va='center', fontsize=12 if social else 8, fontweight='medium', color=NAVY)
    fs = 12 if social else 7; ax.text(0.008, 7.3, 'SAME YEARS', ha='left', va='top', fontsize=fs, color=MUTED, fontweight='bold'); ax.text(0.008, 2.2, 'DIFFERENT ERAS', ha='left', va='top', fontsize=fs, color=ORANGE, fontweight='bold')
    ax.set_yticks(yy); ax.set_yticklabels(ELAB, fontsize=13 if social else 8.99); ax.set_xlim(0, 0.62); ax.set_ylim(-0.35, 7.4); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]); ax.tick_params(axis='y', length=0)
    ax.grid(axis='x', color=GRID, lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Agreement (rank correlation)' if social else 'Rank correlation of BFRO and NAWAC county report counts (470 counties)')
    h = [Line2D([], [], color=NAVY, marker='o', ms=ms, ls='none', label='County report counts'), Line2D([], [], color=NAVY, marker='D', mfc='white', mew=lw, ms=ms * 0.8, ls='none', label='After adjusting for population' + ('' if social else ' and model expectation'))]
    if social: fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.05, 0.075), ncols=2)
    else: fig.legend(handles=h, loc='outside lower center', ncols=2)
    save(fig, 'linkedin_era_agreement.png' if social else 'fig3_era_agreement.png', social)
for fn in (draw_lc, draw_era):
    for social in (False, True): fn(social)

