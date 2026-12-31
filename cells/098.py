# Redraw Figures 2 and 4 with state-clustered intervals and the same-county, effort-adjusted models
# status: succeeded

import sys, os, re, json, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'; R='/home/claude/results/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
import statsmodels.api as sm
EX=['decid','everg','mixed','woodwet','marsh','water']
ct=pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv',dtype={'fips':str}); ct['fips']=ct.fips.str.zfill(5); ct=ct[~ct.state_abbr.isin(['AK','HI','PR'])]
gd=pd.read_csv(G+'gadm_counties.csv'); st2=dict(zip(ct.state,ct.state_abbr))
def norm(s):
    s=str(s).lower().replace('saint ','st ').replace('st. ','st ').replace('ste. ','ste ').replace('sainte ','ste ')
    s=re.sub(r' (county|parish|city and borough|borough|census area|municipality)$','',s); s=re.sub(r"[^a-z ]",'',s); return re.sub(r'\s+','',s)
ct['key']=ct.state_abbr+'|'+ct.county.map(norm); gd['abb']=gd.state.map(st2); gd=gd.dropna(subset=['abb']).copy(); gd['key']=gd.abb+'|'+gd.county.map(norm)
m=gd.merge(ct.loc[~ct.key.duplicated(keep=False),['key','fips']],on='key',how='left'); g2f=m.dropna(subset=['fips']).drop_duplicates('gid').set_index('gid').fips
def cnt(tag):
    f=pd.read_csv(G+'facet_%s.csv'%tag); f=f[f.gid.str.count(r'\.')==2]; f['fips']=f.gid.map(g2f); return f.dropna(subset=['fips']).groupby('fips').n.sum()
for tag,col in [('inat_all','eff'),('bear','bear'),('cougar','cougar'),('coyote','coyote'),('deer','deer')]: d[col]=cnt(tag).reindex(d.index).fillna(0)
d['leff']=np.log1p(d.eff)
def fitc(y,X,groups):
    p0=sm.Poisson(y,X).fit(disp=0,maxiter=200)
    return sm.NegativeBinomial(y,X).fit(start_params=np.r_[p0.params.values,0.5],method='bfgs',maxiter=3000,disp=0,cov_type='cluster',cov_kwds={'groups':groups})
def model(col,dd,eff=True):
    X=design(dd,EX)
    if eff: X['leff']=z(dd.leff)
    return fitc(dd[col],X,pd.factorize(dd.state_abbr)[0])
# ---- Figure 2 data: BFRO land cover model, intervals clustered by state; NAWAC rows as before
mB=model('bfro',d,eff=False); ciB=np.exp(mB.conf_int()); k=pd.read_csv(C+'fig_landcover.csv'); print(k.to_string())
LC={'decid':'Deciduous forest share','everg':'Evergreen forest share','mixed':'Mixed forest share','woodwet':'Woody wetlands share','marsh':'Open marsh share','water':'Open water share'}
for v,lab in LC.items():
    i=k.index[(k.who=='BFRO')&(k.label==lab)]; assert len(i)==1,(lab,len(i)); assert abs(k.value[i[0]]-np.exp(mB.params[v]))<0.01,(lab,k.value[i[0]],np.exp(mB.params[v]))
    k.loc[i,['lo','hi','p']]=[ciB.loc[v,0],ciB.loc[v,1],mB.pvalues[v]]
k.to_csv(C+'fig_landcover_clustered.csv',index=False); print('\nFigure 2, BFRO rows with clustered intervals:'); print(k[k.who=='BFRO'].round(3).to_string())
# ---- Figure 4 data: same counties for Bigfoot and bear; each other animal on its own states; effort in every model; clustered
tab=[]; COV=[('decid','Deciduous forest'),('everg','Evergreen forest'),('mixed','Mixed forest'),('woodwet','Wooded wetland'),('marsh','Open marsh'),('water','Open water')]
def take(mm,name):
    ci=np.exp(mm.conf_int())
    for v,nm in COV: tab.append((name,nm,float(np.exp(mm.params[v])),float(ci.loc[v,0]),float(ci.loc[v,1])))
sets={}
for sp in ['bear','deer','coyote','cougar']:
    stt=d.groupby('state_abbr')[sp].sum(); sets[sp]=d[d.state_abbr.isin(stt[stt>=20].index)].copy()
take(model('bfro',sets['bear']),'Bigfoot reports'); take(model('bear',sets['bear']),'Black bear'); take(model('deer',sets['deer']),'White-tailed deer'); take(model('coyote',sets['coyote']),'Coyote'); take(model('cougar',sets['cougar']),'Cougar')
T=pd.DataFrame(tab,columns=['series','cover','value','lo','hi']); T.to_csv(C+'fig_known_animals_clustered.csv',index=False)
print('\nFigure 4 values:'); print(T.pivot(index='cover',columns='series',values='value').round(2).to_string()); print('counties:',{s:len(v) for s,v in sets.items()}); print('range of interval ends: %.2f to %.2f'%(T.lo.min(),T.hi.max()))
src=open(C+'figure_helpers_cell.py').read(); exec(src.split('def draw_map')[0]); exec('\n'.join(l for l in src.split('\n') if re.match(r'(ORDER|NAMES|ELAB)\s*=', l)))
k=pd.read_csv(C+'fig_landcover_clustered.csv')
def draw_lc(social):
    style(social)
    # Shows: Land cover and report counts: dot-and-interval plot, six land cover types down the side ordered by BFRO effect, report multiplier across on a log scale, for BFRO (48 states) and NAWAC (four states). Deciduous forest is highest for BFRO at 1.92 (1.65 to 2.24); open marsh is 1.00.
    # Changed: BFRO intervals are now clustered by state and so are wider; BFRO points, NAWAC points and intervals, layout and style are unchanged.
    # Methods:
    # 1. County report counts were modelled with a negative binomial model on 2021 land cover shares (square-root scale) from the NHGIS summaries of the National Land Cover Database.
    # 2. Population, land area, relief, distance to a city and state were held fixed.
    # 3. Each point is how much reports multiply for one standard deviation more of that land cover; bars are 95% confidence intervals.
    # 4. BFRO covers 3,100 counties in 48 states, and its intervals use standard errors clustered by state.
    # 5. NAWAC covers 470 counties in Texas, Oklahoma, Arkansas and Louisiana; four states are too few to cluster, so its intervals treat counties as independent.
    # 6. The vertical line at 1 marks no effect.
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
SER=[('Bigfoot reports',NAVY,'o',NAVY),('Black bear',ORANGE,'s',ORANGE),('White-tailed deer','#6B6B6B','^','white'),('Coyote','#6B6B6B','D','white'),('Cougar','#6B6B6B','v','#6B6B6B')]
def draw(social):
    style(social)
    # Shows: Land cover and record counts for Bigfoot reports and four known mammals: dot-and-interval plot, six land cover types down the side, multiplier across on a log scale. Bigfoot reports (deciduous 1.97, evergreen 1.67, wooded wetland 1.35) sit beside black bear records (1.82, 1.39, 1.93) with overlapping intervals; deer are 1.11 and 1.07 and coyote 0.87 and 0.84 for the two forest types.
    # Changed: every model now includes observer effort and uses intervals clustered by state; Bigfoot reports and black bear records are fitted on the same 2,404 counties; mixed forest and open marsh are added; the axis runs to 3.3 to hold the wider intervals.
    # Methods:
    # 1. County counts of iNaturalist research-grade records for black bear, white-tailed deer, coyote and cougar were taken from GBIF on 2026-12-31; Bigfoot counts are BFRO reports dated 1970 to 2021.
    # 2. Each set of counts was fitted with the same negative binomial county model: population, land area, relief, distance to a city, six land cover shares on a square-root scale, observer effort (log of all iNaturalist records in the county) and a term for each state.
    # 3. Bigfoot reports and black bear records use the same counties, those in states with 20 or more bear records; deer, coyote and cougar each use the states with 20 or more of their own records.
    # 4. Each point is how much records multiply for one standard deviation more of that land cover; bars are 95% confidence intervals from standard errors clustered by state.
    # 5. Intervals that run past the axis are cut at its edge.
    # 6. The vertical line at 1 marks no effect.
    fig, ax = canvas(social, 4.7, "Bigfoot reports follow forest the way\nblack bear records do", "How much a county's records multiply as each land cover increases,\nfor Bigfoot reports and for four known mammals.", [0.25, 0.17, 0.69, 0.63])
    n=len(COV); yy=np.arange(n)[::-1]*1.0; ms=9 if social else 6; lw=2.0 if social else 1.3; offs=np.linspace(0.32,-0.32,len(SER))
    for i in range(n):
        if i%2==0: ax.axhspan(yy[i]-0.5,yy[i]+0.5,color='#F5F6F7',zorder=0)
    hs=[]
    for (gl,col,mk,mfc),off in zip(SER,offs):
        q=T[T.series==gl].set_index('cover').loc[[c[1] for c in COV]]
        ax.hlines(yy+off,q.lo.clip(lower=0.36),q.hi.clip(upper=3.3),color=col,lw=lw,zorder=2); ax.plot(q.value,yy+off,mk,color=col,mfc=mfc,ms=ms,mew=lw,ls='none',zorder=3)
        hs.append(Line2D([],[],color=col,marker=mk,mfc=mfc,mew=lw,ms=ms,lw=lw,label=gl))
    ax.axvline(1,color=INK,lw=0.9,zorder=1); ax.text(1.02,n-0.52,'no effect',ha='left',va='bottom',fontsize=12 if social else 7,color=MUTED)
    ax.set_xscale('log'); ax.set_xlim(0.36,3.3); ax.set_xticks([0.4,0.6,0.8,1,1.5,2,3]); ax.set_xticklabels(['0.4×','0.6×','0.8×','1×','1.5×','2×','3×']); ax.minorticks_off()
    ax.set_yticks(yy); ax.set_yticklabels([c[1] for c in COV],fontsize=15 if social else 9); ax.set_ylim(-0.5,n-0.5+0.3); ax.tick_params(axis='y',length=0); ax.grid(axis='x',color=GRID,lw=0.7); ax.set_axisbelow(True); ax.spines['left'].set_visible(False)
    ax.set_xlabel('Change in records for one step more of the land cover' if social else 'Records multiply by this for one standard deviation more of the land cover (95% interval)')
    if social: fig.legend(handles=hs,loc='lower left',bbox_to_anchor=(0.05,0.045),ncols=3)
    else: fig.legend(handles=hs,loc='outside lower center',ncols=5)
    save(fig,'linkedin_known_animals.png' if social else 'fig4_known_animals.png',social)
for s in (False,True): draw_lc(s)
for s in (False,True): draw(s)
