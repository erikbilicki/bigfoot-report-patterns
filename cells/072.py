# Fix legend overlap in the social version of the agreement figure
# status: succeeded | started: 2026-12-31T05:15:38.663Z

import os, numpy as np
C=os.environ['CS_WORKDIR']+'/.cache/'
src=open(C+'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0])
G1=[('All reports',0.543,0.496),('Shared reports removed\n(74 likely duplicates)',0.476,0.422),('Every same-county,\nsame-year report removed',0.469,0.416)]
G2=[('All reports',0.086,0.014,0.156),('Shared reports removed',0.044,-0.042,0.132),('Every same-county,\nsame-year report removed',0.023,-0.072,0.125)]
def draw_era(social):
    style(social)
    # Shows: BFRO and NAWAC county agreement with shared reports removed: dot plot, six rows in two groups, rank correlation across. Agreement is 0.54 with all reports and 0.48 with 74 likely duplicates removed; the same-era advantage falls from 0.09 to 0.04 and its 95% interval then includes zero.
    # Changed: in the social version the legend keeps two entries and the axis label says that bars are 95% intervals, so the legend no longer runs into the axis label; the paper version is unchanged from the last save.
    # Methods:
    # 1. BFRO and NAWAC reports in Texas, Oklahoma, Arkansas and Louisiana were counted per county (470 counties), 1970 to 2020.
    # 2. Top group: Spearman rank correlation of the two collections' county counts (filled), and the same after removing population and the county model's expectation by rank regression (open).
    # 3. Shared reports are NAWAC reports with a BFRO report in the same county within a year and matching wording; the last row removes every NAWAC report with a BFRO report in the same county and year.
    # 4. Bottom group: every era (before 2000, 2000 to 2005, 2006 on) was thinned at random to the same number of reports per collection; the point is the mean of three same-era correlations minus the mean of six cross-era ones.
    # 5. Bars in the bottom group are 95% intervals from 2,000 resamples of counties.
    fig, ax = canvas(social, 3.5, "Two Bigfoot databases point to the same\ncounties, even without their shared reports", 'Agreement between BFRO and NAWAC county report counts in Texas,\nOklahoma, Arkansas and Louisiana. 0 is none, 1 is perfect.', [0.36, 0.2, 0.58, 0.54])
    y1=np.array([6.6,5.6,4.6]); y2=np.array([2.4,1.4,0.4]); ms=10 if social else 7; lw=2.2 if social else 1.5
    ax.axhspan(4.0,7.9,color='#F5F6F7',zorder=0); ax.axhspan(-0.3,3.6,color='#FBF3EA',zorder=0)
    v=[g[1] for g in G1]; a=[g[2] for g in G1]
    ax.hlines(y1,0,v,color='#B8C0C7',lw=lw*0.7,zorder=1); ax.plot(a,y1,'D',color=NAVY,mfc='white',mew=lw,ms=ms*0.8,zorder=3,ls='none'); ax.plot(v,y1,'o',color=NAVY,ms=ms,zorder=4,ls='none')
    for x,y in zip(v,y1): ax.text(x+0.02,y,'%.2f'%x,va='center',fontsize=12 if social else 8,fontweight='medium',color=NAVY)
    d_=[g[1] for g in G2]; lo=[g[2] for g in G2]; hi=[g[3] for g in G2]
    ax.hlines(y2,lo,hi,color=ORANGE,lw=lw,zorder=2); ax.plot(d_,y2,'s',color=ORANGE,ms=ms*0.85,zorder=4,ls='none')
    for x,h_,y in zip(d_,hi,y2): ax.text(h_+0.02,y,'%.2f'%x,va='center',fontsize=12 if social else 8,fontweight='medium',color='#8A4A08')
    ax.axvline(0,color=INK,lw=0.9,zorder=1)
    fs=12 if social else 7; ax.text(-0.09,7.8,'AGREEMENT, ALL YEARS',ha='left',va='top',fontsize=fs,color=MUTED,fontweight='bold'); ax.text(-0.09,3.5,'EXTRA AGREEMENT WHEN BOTH ARE FROM THE SAME ERA',ha='left',va='top',fontsize=fs,color='#8A4A08',fontweight='bold')
    ax.set_yticks(np.r_[y1,y2]); ax.set_yticklabels([g[0] for g in G1]+[g[0] for g in G2],fontsize=13 if social else 8.99); ax.set_xlim(-0.1,0.62); ax.set_ylim(-0.3,7.9); ax.set_xticks([0,0.1,0.2,0.3,0.4,0.5,0.6]); ax.tick_params(axis='y',length=0)
    ax.grid(axis='x',color=GRID,lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Rank correlation (bars: 95% interval)' if social else 'Rank correlation of BFRO and NAWAC county report counts, or difference of correlations (470 counties)')
    h=[Line2D([],[],color=NAVY,marker='o',ms=ms,ls='none',label='County report counts'),Line2D([],[],color=NAVY,marker='D',mfc='white',mew=lw,ms=ms*0.8,ls='none',label='After adjusting for population'+('' if social else ' and model expectation')),Line2D([],[],color=ORANGE,marker='s',ms=ms*0.85,lw=lw,label='Same-era minus cross-era, 95% interval')]
    if social: fig.legend(handles=h[:2],loc='lower left',bbox_to_anchor=(0.05,0.075),ncols=2)
    else: fig.legend(handles=h,loc='outside lower center',ncols=2)
    save(fig,'linkedin_era_agreement.png' if social else 'fig3_era_agreement.png',social)
draw_era(True)
