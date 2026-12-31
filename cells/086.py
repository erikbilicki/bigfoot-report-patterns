# Fix the legend overlap and data credit on the social version of the known-animal figure
# status: succeeded | started: 2026-12-31T05:43:38.265Z

import os, re, json, numpy as np, pandas as pd
C=os.environ['CS_WORKDIR']+'/.cache/'; R='/home/claude/results/'
src=open(C+'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0])
FOOT='Data: BFRO reports 1970 to 2021; iNaturalist research-grade records via GBIF. Analysis: Erik Bilicki.'
rows=json.load(open(R+'known_animal_tests.json'))['rows']
def pick(group,label):
    r=[x for x in rows if x['group'].startswith(group) and x['label']==label][0]; lo,hi=map(float,re.search(r'95% interval ([\d.]+) to ([\d.]+)',r['reading']).groups()); return r['value'],lo,hi
COV=[('Deciduous forest share','Deciduous forest'),('Evergreen forest share','Evergreen forest'),('Woody wetlands share','Wooded wetland'),('Open water share','Open water')]
SER=[('Bigfoot reports, county model','Bigfoot reports',NAVY,'o',NAVY),('Black bear records, county model','Black bear',ORANGE,'s',ORANGE),('White-tailed deer records, county model','White-tailed deer','#6B6B6B','^','white'),('Coyote records, county model','Coyote','#6B6B6B','D','white'),('Cougar records, county model','Cougar','#6B6B6B','v','#6B6B6B')]
T=pd.DataFrame([(gl,nm,*pick(g,lab)) for g,gl,col,mk,mfc in SER for lab,nm in COV],columns=['series','cover','value','lo','hi'])
def draw(social):
    style(social)
    # Shows: Land cover and record counts for Bigfoot reports and four known mammals: dot-and-interval plot, four land cover types down the side, multiplier across on a log scale. Bigfoot reports (deciduous 1.92, evergreen 1.72) sit beside black bear records (1.72, 1.48); deer are 1.25 and 1.22 and coyote 0.96 and 1.06.
    # Changed: social version only: the plot area is shorter so the three-column legend sits clear of the axis label, and the data credit now names iNaturalist records via GBIF in place of NAWAC.
    # Methods:
    # 1. County counts of iNaturalist research-grade records for black bear, white-tailed deer, coyote and cougar were taken from GBIF on 2026-12-31; Bigfoot counts are BFRO reports dated 1970 to 2021.
    # 2. Each set of counts was fitted with the same negative binomial county model: population, land area, relief, distance to a city, six land cover shares on a square-root scale, and a term for each state.
    # 3. Animal models use the states with 20 or more records of that animal.
    # 4. Each point is how much records multiply for one standard deviation more of that land cover; bars are 95% confidence intervals.
    # 5. The vertical line at 1 marks no effect.
    fig, ax = canvas(social, 3.6, "Bigfoot reports follow forest the way\nblack bear records do", "How much a county's records multiply as each land cover increases,\nfor Bigfoot reports and for four known mammals.", [0.25, 0.27, 0.69, 0.49] if social else [0.25, 0.2, 0.69, 0.56])
    n=len(COV); yy=np.arange(n)[::-1]*1.0; ms=9 if social else 6; lw=2.0 if social else 1.3; offs=np.linspace(0.32,-0.32,len(SER)); hs=[]
    for i in range(n):
        if i%2==0: ax.axhspan(yy[i]-0.5,yy[i]+0.5,color='#F5F6F7',zorder=0)
    for (g,gl,col,mk,mfc),off in zip(SER,offs):
        q=T[T.series==gl].set_index('cover').loc[[c[1] for c in COV]]
        ax.hlines(yy+off,q.lo,q.hi,color=col,lw=lw,zorder=2); ax.plot(q.value,yy+off,mk,color=col,mfc=mfc,ms=ms,mew=lw,ls='none',zorder=3); hs.append(Line2D([],[],color=col,marker=mk,mfc=mfc,mew=lw,ms=ms,lw=lw,label=gl))
    ax.axvline(1,color=INK,lw=0.9,zorder=1); ax.text(1.02,n-0.52,'no effect',ha='left',va='bottom',fontsize=12 if social else 7,color=MUTED)
    ax.set_xscale('log'); ax.set_xlim(0.38,2.6); ax.set_xticks([0.4,0.6,0.8,1,1.5,2,2.5]); ax.set_xticklabels(['0.4×','0.6×','0.8×','1×','1.5×','2×','2.5×']); ax.minorticks_off()
    ax.set_yticks(yy); ax.set_yticklabels([c[1] for c in COV],fontsize=15 if social else 9); ax.set_ylim(-0.5,n-0.5+0.3); ax.tick_params(axis='y',length=0); ax.grid(axis='x',color=GRID,lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Change in records for one step more of the land cover' if social else 'Records multiply by this for one standard deviation more of the land cover (95% interval)')
    if social: fig.legend(handles=hs,loc='lower left',bbox_to_anchor=(0.05,0.065),ncols=3)
    else: fig.legend(handles=hs,loc='outside lower center',ncols=5)
    save(fig,'linkedin_known_animals.png' if social else 'fig4_known_animals.png',social)
draw(True)
