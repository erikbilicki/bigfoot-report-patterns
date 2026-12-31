# Fix the legend overlap and data credit on the social version of the known-animal figure
# status: succeeded

assert 'T' in globals() and len(T)==30 and 'SER' in globals()
FOOT='Data: BFRO reports 1970 to 2021; iNaturalist research-grade records via GBIF. Analysis: Erik Bilicki.'
def draw_social():
    social=True; style(social)
    # Shows: Land cover and record counts for Bigfoot reports and four known mammals: dot-and-interval plot, six land cover types down the side, multiplier across on a log scale. Bigfoot reports (deciduous 1.97, evergreen 1.67, wooded wetland 1.35) sit beside black bear records (1.82, 1.39, 1.93) with overlapping intervals; deer are 1.11 and 1.07 and coyote 0.87 and 0.84 for the two forest types.
    # Changed: social version only: the plot area is shorter so the three-column legend sits clear of the axis label, the "no effect" label sits beside the line inside the plot, and the data credit names iNaturalist records via GBIF in place of NAWAC.
    # Methods:
    # 1. County counts of iNaturalist research-grade records for black bear, white-tailed deer, coyote and cougar were taken from GBIF on 2026-12-31; Bigfoot counts are BFRO reports dated 1970 to 2021.
    # 2. Each set of counts was fitted with the same negative binomial county model: population, land area, relief, distance to a city, six land cover shares on a square-root scale, observer effort (log of all iNaturalist records in the county) and a term for each state.
    # 3. Bigfoot reports and black bear records use the same counties, those in states with 20 or more bear records; deer, coyote and cougar each use the states with 20 or more of their own records.
    # 4. Each point is how much records multiply for one standard deviation more of that land cover; bars are 95% confidence intervals from standard errors clustered by state.
    # 5. The vertical line at 1 marks no effect.
    fig, ax = canvas(social, 4.7, "Bigfoot reports follow forest the way\nblack bear records do", "How much a county's records multiply as each land cover increases,\nfor Bigfoot reports and for four known mammals.", [0.25, 0.25, 0.69, 0.50])
    n=len(COV); yy=np.arange(n)[::-1]*1.0; ms=9; lw=2.0; offs=np.linspace(0.32,-0.32,len(SER)); hs=[]
    for i in range(n):
        if i%2==0: ax.axhspan(yy[i]-0.5,yy[i]+0.5,color='#F5F6F7',zorder=0)
    for (gl,col,mk,mfc),off in zip(SER,offs):
        q=T[T.series==gl].set_index('cover').loc[[c[1] for c in COV]]
        ax.hlines(yy+off,q.lo.clip(lower=0.36),q.hi.clip(upper=3.3),color=col,lw=lw,zorder=2); ax.plot(q.value,yy+off,mk,color=col,mfc=mfc,ms=ms,mew=lw,ls='none',zorder=3); hs.append(Line2D([],[],color=col,marker=mk,mfc=mfc,mew=lw,ms=ms,lw=lw,label=gl))
    ax.axvline(1,color=INK,lw=0.9,zorder=1); ax.text(0.97,-0.42,'no effect',ha='right',va='bottom',fontsize=12,color=MUTED)
    ax.set_xscale('log'); ax.set_xlim(0.36,3.3); ax.set_xticks([0.4,0.6,0.8,1,1.5,2,3]); ax.set_xticklabels(['0.4×','0.6×','0.8×','1×','1.5×','2×','3×']); ax.minorticks_off()
    ax.set_yticks(yy); ax.set_yticklabels([c[1] for c in COV],fontsize=15); ax.set_ylim(-0.5,n-0.5); ax.tick_params(axis='y',length=0); ax.grid(axis='x',color=GRID,lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Change in records for one step more of the land cover')
    fig.legend(handles=hs,loc='lower left',bbox_to_anchor=(0.05,0.065),ncols=3)
    save(fig,'linkedin_known_animals.png',social)
draw_social()
