# Fix the legend overlap in the social version of Figure 3
# status: succeeded | started: 2026-12-31T12:54:03.840Z

assert all(k in globals() for k in ['G0', 'G1', 'G2', 'canvas', 'save', 'style', 'NAVY', 'ORANGE']), 'kernel was reset'
def draw_era(social):
    style(social)
    # Shows: BFRO and NAWAC county agreement: dot plot, six rows in two groups, rank correlation across. Across all 470 counties agreement is 0.54, and 0.48 with 74 likely duplicates removed; among counties with a report in either collection it is 0.26 and 0.16. The same-era advantage falls from 0.09 to 0.04 and its interval then includes zero.
    # Changed: the social version's plot area is shorter so that the four-line key sits below the axis label; values and the paper version are unchanged.
    # Methods:
    # 1. BFRO and NAWAC reports in Texas, Oklahoma, Arkansas and Louisiana were counted per county (470 counties), 1970 to 2020.
    # 2. Top group, circles: Spearman rank correlation of the two collections' county counts; open diamonds: the same after removing population and the county model's expectation by rank regression.
    # 3. Top group, triangles: the same rank correlation using only counties with at least one report in either collection, which leaves out the counties that are empty in both; bars are 95% intervals from 2,000 resamples of counties.
    # 4. Shared reports are NAWAC reports with a BFRO report in the same county within a year and matching wording; the last row removes every NAWAC report with a BFRO report in the same county and year.
    # 5. Bottom group: every era (before 2000, 2000 to 2005, 2006 on) was thinned at random to the same number of reports per collection; the point is the mean of three same-era correlations minus the mean of six cross-era ones, with 95% intervals from 2,000 resamples of counties.
    fig, ax = canvas(social, 3.9, "Two Bigfoot databases agree on which counties\nhave reports, and much less on how many", 'Agreement between BFRO and NAWAC county report counts in Texas,\nOklahoma, Arkansas and Louisiana. 0 is none, 1 is perfect.', [0.36, 0.31, 0.58, 0.43])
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
    fs = 11 if social else 7; ax.text(-0.09, 8.2, 'AGREEMENT, ALL YEARS', ha='left', va='top', fontsize=fs, color=MUTED, fontweight='bold'); ax.text(-0.09, 3.4, 'EXTRA AGREEMENT WHEN BOTH ARE FROM THE SAME ERA', ha='left', va='top', fontsize=fs, color='#8A4A08', fontweight='bold')
    ax.set_yticks(np.r_[y1, y2]); ax.set_yticklabels([g[0] for g in G1] + [g[0] for g in G2], fontsize=13 if social else 8.99); ax.set_xlim(-0.1, 0.62); ax.set_ylim(-0.3, 8.3); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]); ax.tick_params(axis='y', length=0)
    ax.grid(axis='x', color=GRID, lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Agreement (rank correlation)' if social else 'Rank correlation of BFRO and NAWAC county report counts, or difference of correlations')
    h = [Line2D([], [], color=NAVY, marker='o', ms=ms, ls='none', label='All 470 counties'), Line2D([], [], color=NAVY, marker='D', mfc='white', mew=lw, ms=ms * 0.8, ls='none', label='All 470, after adjusting for population' + ('' if social else ' and model expectation')),
         Line2D([], [], color=NAVY, marker='^', mfc='#9FB3C8', mew=lw * 0.8, ms=ms * 0.95, lw=lw * 0.8, label='Only the %d counties with a report in either, 95%% interval' % G0[0][3]), Line2D([], [], color=ORANGE, marker='s', ms=ms * 0.85, lw=lw, label='Same-era minus cross-era, 95% interval')]
    if social: fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.05, 0.05), ncols=1)
    else: fig.legend(handles=h, loc='outside lower center', ncols=2)
    save(fig, 'linkedin_era_agreement.png' if social else 'fig3_era_agreement.png', social)
draw_era(True)
