# Fix three label placements and redraw all six figures
# status: succeeded | started: 2026-12-31T03:35:40.573Z

def draw_map(social):
    style(social)
    # Shows: Bigfoot reports against expectation by state: map of the 48 contiguous states in seven shaded classes of observed over expected reports. Washington is highest at 4.14 and Maine lowest at 0.12; Minnesota is 0.55.
    # Changed: redrawn with state outlines, seven colour classes in place of a continuous scale, a new typeface, and labels for seven states; a square version with a headline was added for social media.
    # Methods:
    # 1. BFRO reports dated 1970 to 2021 were counted per county (3,863 reports in 2,950 counties with forest data).
    # 2. A negative binomial model predicted each county's count from population, land area, water share, relief, distance to a city and forest share, with no state terms.
    # 3. Observed and expected counts were summed by state, and the ratio was placed in one of seven classes around 1.
    # 4. Connecticut and the District of Columbia have no forest inventory value and are left white with a grey hatch.
    # 5. The three highest states, the three lowest and Minnesota are labelled with their ratio.
    fig, ax = canvas(social, 4.6, "Bigfoot reports vary 30-fold by state,\nafter accounting for people and forest", 'Reports per state as a multiple of what its population, land area\nand forest cover predict. A value of 1 means as expected.', [0.03, 0.2, 0.94, 0.56])
    ax.add_collection(PolyCollection(polys, facecolors=[shade(a) for a in st_of], edgecolors='white', linewidths=0.9 if social else 0.6))
    ax.add_collection(PolyCollection([p for p, a in zip(polys, st_of) if a not in s.index], facecolors='none', edgecolors='#9AA3AB', hatch='////', linewidths=0.4))
    ax.autoscale(); ax.set_aspect('equal'); set_frame(ax, 'none'); ax.set_xticks([]); ax.set_yticks([]); fs = 13 if social else 8
    for a2 in ['WA', 'IL', 'OH', 'MS', 'MN']:
        x, y = cen[a2]; x += 0.014 if a2 == 'WA' else 0; dark = s.ratio[a2] > 2 or s.ratio[a2] < 0.5
        ax.text(x, y, '%s\n%s' % (a2, ('%.1f' if s.ratio[a2] >= 1 else '%.2f') % s.ratio[a2]), ha='center', va='center', fontsize=fs, fontweight='medium', color='white' if dark else INK, linespacing=1.0)
    for a2, (dx, dy) in {'ME': (0.045, -0.055), 'VT': (-0.035, 0.055)}.items():
        x, y = cen[a2]; ax.annotate('%s %.2f' % (a2, s.ratio[a2]), xy=(x, y), xytext=(x + dx, y + dy), ha='center', va='center', fontsize=fs, fontweight='medium', arrowprops=dict(arrowstyle='-', lw=0.7, color=INK, shrinkA=3, shrinkB=0))
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); ax.set_xlim(x0, x1 + 0.03); ax.set_ylim(y0, y1 + 0.03)
    h = [Patch(facecolor=c, edgecolor='white', label=l) for c, l in zip(COLS, BINLAB)] + [Patch(facecolor='white', edgecolor='#9AA3AB', hatch='////', label='no forest\ndata')]
    if social: fig.legend(handles=h, loc='lower center', bbox_to_anchor=(0.5, 0.075), ncols=4, handlelength=1.6, handleheight=1.1, columnspacing=1.6, title='Reports observed, as a multiple of reports expected', title_fontsize=13, alignment='left')
    else: fig.legend(handles=h, loc='outside lower center', ncols=8, handlelength=1.3, handleheight=1.0, columnspacing=1.0, handletextpad=0.5, title='Reports observed, as a multiple of reports expected from people, land and forest', title_fontsize=9)
    save(fig, 'linkedin_state_map.png' if social else 'fig1_state_report_ratio_map.png', social)
def draw_lc(social):
    style(social)
    # Shows: Land cover and report counts: dot-and-interval plot, six land cover types down the side ordered by BFRO effect, report multiplier across on a log scale, for BFRO (48 states) and NAWAC (four states). Deciduous forest is highest (1.92 BFRO, 2.18 NAWAC); open marsh is 1.00 and 0.80.
    # Changed: rows reordered by size of effect, row bands and a new typeface added, BFRO values printed in the square version; a square version with a headline was added for social media.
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
    # Shows: Agreement of BFRO and NAWAC by era: dot plot, six comparisons down the side in two groups, rank correlation across, raw and adjusted values. Agreement is 0.51 for all years, 0.37 when both are before 2000, and 0.14 and 0.18 when the collections come from different eras.
    # Changed: same-era and different-era rows are now separated into two labelled groups, with a new typeface; the square version prints every raw value and has a headline.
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
for fn in (draw_map, draw_lc, draw_era):
    for social in (False, True): fn(social)

