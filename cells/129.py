# Figure 3 redrawn for version 0.9: third row is now the full duplicate review (117 shared reports), intervals for the triangles from one-degree blocks
# status: succeeded | started: 2026-12-31T15:04:07.639Z

import os, numpy as np
C = os.environ['CS_WORKDIR'] + '/.cache/'
src = open(C + 'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0])
# values printed by the cell "Version 0.9 checks part 2 continued" (all counties; counties with a report in either, with block intervals) and, for the diamonds and the bottom group, by the cells behind the version 0.8 figure
G1 = [('All reports', 0.543, 0.496), ('74 shared reports removed\n(matched wording)', 0.476, 0.422), ('117 shared reports removed\n(full review, clear or probable)', 0.441, None)]
G0 = [(0.255, 0.087, 0.398, 234), (0.161, -0.024, 0.309, 234), (0.103, -0.077, 0.255, 234)]
G2 = [('All reports', 0.086, 0.014, 0.156), ('74 shared reports removed', 0.044, -0.042, 0.132), ('Every same-county,\nsame-year report removed', 0.023, -0.072, 0.125)]
def draw_era(social):
    style(social)
    # Shows: BFRO and NAWAC county agreement: dot plot, six rows in two groups, rank correlation across. Across all 470 counties agreement is 0.54, 0.48 with 74 shared reports removed and 0.44 with 117 removed; among the 234 counties with a report in either it is 0.26, 0.16 and 0.10, and the last two intervals include zero. The same-era advantage falls from 0.09 to 0.04.
    # Changed: the third row of the top group is now the full duplicate review (117 shared reports removed) in place of "every same-county, same-year report removed"; the triangles' intervals now come from resampling one-degree blocks of counties, not single counties; no adjusted value (diamond) was computed for the third row.
    # Methods:
    # 1. BFRO and NAWAC reports in Texas, Oklahoma, Arkansas and Louisiana were counted per county (470 counties), 1970 to 2020.
    # 2. Top group, circles: Spearman rank correlation of the two collections' county counts; open diamonds: the same after removing population and the county model's expectation by rank regression (first two rows only).
    # 3. Top group, triangles: the same rank correlation using only the counties with at least one report in either collection; bars are 95% intervals from 2,000 resamples of one-degree blocks of counties.
    # 4. Shared reports: 74 NAWAC reports matched to a BFRO report by county, year and wording; 117 after reading every candidate within 25 miles and two years and searching titles with no limit on year (107 clear, 10 probable).
    # 5. Bottom group: every era (before 2000, 2000 to 2005, 2006 on) was thinned at random to the same number of reports per collection; the point is the mean of three same-era correlations minus the mean of six cross-era ones, with 95% intervals from 2,000 resamples of counties. These rows use the dates in the data file and were not recomputed for this version.
    fig, ax = canvas(social, 3.9, "Two Bigfoot databases agree on which counties\nhave reports, and little on how many", 'Agreement between BFRO and NAWAC county report counts in Texas,\nOklahoma, Arkansas and Louisiana. 0 is none, 1 is perfect.', [0.36, 0.2, 0.58, 0.54])
    y1 = np.array([7.0, 5.8, 4.6]); y2 = np.array([2.4, 1.4, 0.4]); ms = 10 if social else 7; lw = 2.2 if social else 1.5; fsv = 12 if social else 8
    ax.axhspan(3.9, 8.3, color='#F5F6F7', zorder=0); ax.axhspan(-0.3, 3.5, color='#FBF3EA', zorder=0)
    v = [g[1] for g in G1]; ya = [y + 0.2 for g, y in zip(G1, y1) if g[2] is not None]; a = [g[2] for g in G1 if g[2] is not None]
    ax.hlines(y1 + 0.2, 0, v, color='#B8C0C7', lw=lw * 0.7, zorder=1); ax.plot(a, ya, 'D', color=NAVY, mfc='white', mew=lw, ms=ms * 0.8, zorder=3, ls='none'); ax.plot(v, y1 + 0.2, 'o', color=NAVY, ms=ms, zorder=4, ls='none')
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
    if social: fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.05, 0.045), ncols=1)
    else: fig.legend(handles=h, loc='outside lower center', ncols=2)
    save(fig, 'linkedin_era_agreement.png' if social else 'fig3_era_agreement.png', social)
for social in (False, True): draw_era(social)
