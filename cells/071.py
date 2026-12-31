# Weekday by class, primary-test correction, save second-pass results, redraw Figure 3 and its social version
# status: succeeded | started: 2026-12-31T05:15:12.844Z

import os, re, json, numpy as np, pandas as pd, scipy.stats as st
from statsmodels.stats.multitest import multipletests
C=os.environ['CS_WORKDIR']+'/.cache/'; R='/home/claude/results/'
B=pd.read_csv('/home/claude/build/bfro_sightings.csv'); B=B[(B.year>=1970)&(B.year<=2021)].copy(); B['dt']=pd.to_datetime(B.date,errors='coerce')
E=B[B.dt.notna()&~B.dt.dt.day.isin([1,15])&B.cls.isin(['A','B'])].copy(); E['wd']=E.dt.dt.dayofweek; E['mo']=E.dt.dt.month
cal={}
for c_,g in E.groupby('cls'):
    cal[c_]=dict(n=int(len(g)),saturday=float(100*(g.wd==5).mean()),weekend=float(100*(g.wd>=5).mean()),october=float(100*(g.mo==10).mean()),summer=float(100*g.mo.isin([6,7,8]).mean()))
    print('Class %s exact-dated reports %d | Saturday %.1f%% | Sat+Sun %.1f%% | October %.1f%% | June-Aug %.1f%%'%(c_,*cal[c_].values()))
p_wd=st.chi2_contingency(pd.crosstab(E.cls,E.wd))[1]; p_mo=st.chi2_contingency(pd.crosstab(E.cls,E.mo))[1]; print('class by weekday p %.3g | class by month p %.3g'%(p_wd,p_mo)); cal['p_weekday']=float(p_wd); cal['p_month']=float(p_mo)
prim=[('Forest share raises county reports',1.957,2.7e-71),('Population raises county reports',1.718,1.82e-38),('Woody wetlands raise county reports',1.302,7.5e-08),('Open water raises county reports',1.154,1.2e-05),
 ('Reports sit nearer to major roads than random points',0.81,2.8e-26),('Seasonal north-south shift, all states',-1.3,0.759),('Drift north within states over 50 years',0.026,0.106),('Reports cluster in time within map squares',36,0.009),
 ('Day of week differs from even',None,2.5e-48),('Moon phase differs from even',None,0.319),('BFRO and NAWAC county agreement, duplicates removed',0.476,5.7e-28),('State report rate follows black bear numbers',0.172,0.264)]
q=multipletests([x[2] for x in prim],method='fdr_bh')[1]
print('\nPrimary tests, Benjamini-Hochberg across 12:')
for (l,v,p),qq in zip(prim,q): print('  %-55s p %.3g  q %.3g  %s'%(l,p,qq,'holds' if qq<0.05 else 'not detected'))
part=json.load(open(C+'second_pass_part1.json')); part['calendar_by_class']=cal; part['primary']=[dict(test=l,value=v,p=p,q=float(qq),holds=bool(qq<0.05)) for (l,v,p),qq in zip(prim,q)]
part['meta']=dict(made='2026-12-30',note='Second-pass review tests; model results only, no source rows')
json.dump(part,open(R+'second_pass_tests.json','w'),indent=1)
# ---------------- Figure 3
src=open(C+'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0])
G1=[('All reports',0.543,0.496),('Shared reports removed\n(74 likely duplicates)',0.476,0.422),('Every same-county,\nsame-year report removed',0.469,0.416)]
G2=[('All reports',0.086,0.014,0.156),('Shared reports removed',0.044,-0.042,0.132),('Every same-county,\nsame-year report removed',0.023,-0.072,0.125)]
def draw_era(social):
    style(social)
    # Shows: BFRO and NAWAC county agreement with shared reports removed: dot plot, six rows in two groups, rank correlation across. Agreement is 0.54 with all reports and 0.48 with 74 likely duplicates removed; the same-era advantage falls from 0.09 to 0.04 and its 95% interval then includes zero.
    # Changed: replaces the six era comparisons with (top) overall agreement before and after removing shared reports and (bottom) the same-era minus cross-era difference with intervals; the earlier headline that agreement holds within eras and not across them is withdrawn.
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
    ax.set_xlabel('Agreement (rank correlation)' if social else 'Rank correlation of BFRO and NAWAC county report counts, or difference of correlations (470 counties)')
    h=[Line2D([],[],color=NAVY,marker='o',ms=ms,ls='none',label='County report counts'),Line2D([],[],color=NAVY,marker='D',mfc='white',mew=lw,ms=ms*0.8,ls='none',label='After adjusting for population'+('' if social else ' and model expectation')),Line2D([],[],color=ORANGE,marker='s',ms=ms*0.85,lw=lw,label='Same-era minus cross-era, 95% interval')]
    if social: fig.legend(handles=h,loc='lower left',bbox_to_anchor=(0.05,0.06),ncols=2)
    else: fig.legend(handles=h,loc='outside lower center',ncols=2)
    save(fig,'linkedin_era_agreement.png' if social else 'fig3_era_agreement.png',social)
for social in (False,True): draw_era(social)
