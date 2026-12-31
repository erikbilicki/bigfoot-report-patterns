# Redraw the state map with Maine's label moved off the state
# status: succeeded | started: 2026-12-31T03:28:34.694Z

# Shows: Bigfoot reports against expectation by state: map of the 48 contiguous states shaded by observed over expected reports on a log scale centred on 1. Washington is highest at 4.14 and Maine lowest at 0.12; Minnesota is 0.55.
# Changed: Maine's label now sits off the coast with a leader line instead of on the state.
# Methods:
# 1. BFRO reports dated 1970 to 2021 were counted per county (3,863 reports in 2,950 counties with forest data).
# 2. A negative binomial model predicted each county's count from population, land area, water share, relief, distance to a city and forest share, with no state terms.
# 3. Observed and expected counts were summed by state, and the ratio is shaded on a log scale centred on 1.
# 4. Counties with no forest inventory value, including all of Connecticut, are left grey and are not in the model.
# 5. Five states named in the text are labelled with their ratio.
fig, ax = plt.subplots(figsize=(7.2, 4.3), layout='constrained')
ax.add_collection(PolyCollection(polys, facecolors=col, edgecolors=col, linewidths=0.25)); ax.autoscale(); ax.set_aspect('equal'); set_frame(ax, 'none'); ax.set_xticks([]); ax.set_yticks([])
for a2, (x, y) in cen.items():
    txt = '%s %.2f' % (a2, s.ratio[a2]) if s.ratio[a2] < 1 else '%s %.1f' % (a2, s.ratio[a2])
    if a2 == 'ME':
        ax.annotate(txt, xy=(x + 0.004, y - 0.012), xytext=(x + 0.03, y - 0.075), ha='center', va='center', fontsize=8, arrowprops=dict(arrowstyle='-', lw=0.6, color='#6B6B6B', shrinkA=2, shrinkB=0))
    else:
        ax.text(x, y, txt, ha='center', va='center', fontsize=8, color='white' if abs(np.log2(s.ratio[a2])) > 1.4 else 'black')
x0, x1 = ax.get_xlim(); ax.set_xlim(x0, x1 + 0.03)
cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, orientation='horizontal', shrink=0.5, aspect=30, pad=0.02)
cb.set_ticks([-3, -2, -1, 0, 1, 2, 3]); cb.set_ticklabels(['1/8', '1/4', '1/2', '1', '2', '4', '8']); cb.set_label('Reports observed, as a multiple of reports expected from people, land and forest')
ax.legend(handles=[mpl.patches.Patch(facecolor=(0.85, 0.85, 0.85), label='No forest data, not modelled')], loc='lower left', fontsize=8)
fig.savefig('fig1_state_report_ratio_map.png'); check_figure(fig, 'fig1_state_report_ratio_map.png', final_width_in=7.2, min_pt=7); plt.close(fig)

