# Event dates and filing dates read from BFRO's own report pages, against the dates in the geocoded data file
# Raw pages were read once (one request per second) and are kept in .cache/bfro_pages; they are not redistributed.
import os, re, html, gzip, glob, json, numpy as np, pandas as pd, scipy.stats as st
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; rng = np.random.default_rng(20270106); rows = []; P = lambda *a: print(*a, flush=True)
def add(group, label, value, expected, n, p, reading): rows.append(dict(id='v9d-%02d' % (len(rows) + 1), group=group, label=label, value=round(float(value), 3), expected=expected, n=int(n), p=None if p is None else float(p), reading=reading))
MON = {m: i + 1 for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'])}
def parse(i, raw):
    x = re.sub(r'[\s\xa0]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', raw)))
    m = re.search(r'Submitted by (.{0,80}?) on (\w+day, \w+ \d{1,2}, \d{4})', x)
    f = lambda k, stop, n=60: (lambda q: q.group(1).strip() if q else None)(re.search(k + r' (.{0,%d}?) (?:%s)' % (n, stop), x))
    return dict(report=i, by=m.group(1).strip() if m else None, sub=m.group(2) if m else None, pyear=f('YEAR:', 'SEASON:|MONTH:|STATE:'), pseason=f('SEASON:', 'MONTH:|DATE:|STATE:', 20), pmonth=f('MONTH:', 'DATE:|STATE:', 20), pdate=f(r'(?<!TO )DATE:', 'STATE:'),
                tcond=f('TIME AND CONDITIONS:', 'ENVIRONMENT:|Follow-up|About BFRO', 300), followup='Follow-up investigation' in x)
recs = [parse(int(os.path.basename(f).split('.')[0]), gzip.open(f, 'rb').read().decode('latin-1')) for f in sorted(glob.glob(C + 'bfro_pages/*.html.gz'))]
r = pd.DataFrame(recs).set_index('report'); b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021)].set_index('report'); r = r.join(b[['date', 'year', 'season', 'cls', 'state', 'county', 'lat', 'lon']], how='inner')
r['fdate'] = pd.to_datetime(r.date, errors='coerce'); r['sdate'] = pd.to_datetime(r['sub'], format='%A, %B %d, %Y', errors='coerce'); r['py'] = pd.to_numeric(r.pyear.astype(str).str.extract(r'((?:19|20)\d\d)')[0], errors='coerce')
r['pm'] = r.pmonth.astype(str).str.lower().str.extract(r'([a-z]+)')[0].map(MON)
def day(s, y, m):
    s = str(s).strip().lower()
    q = re.fullmatch(r'(\d{1,2})(?:st|nd|rd|th)?\.?', s)
    if q: return int(q.group(1))
    q = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', s)
    if q: return int(q.group(2))
    q = re.search(r'(?:%s)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?,? (?:19|20)\d\d' % '|'.join(k[:3] for k in MON), s)
    return int(q.group(1)) if q else np.nan
r['pd_'] = [day(s, y, m) for s, y, m in zip(r.pdate, r.py, r.pm)]
r['pdate_full'] = pd.to_datetime(dict(year=r.py, month=r.pm, day=r.pd_), errors='coerce')
P('1. COVERAGE: reports in the analysis file %d | pages read %d | with a filing date %d | with an event year on the page %d | month %d | exact day %d' % (len(b), len(r), r.sdate.notna().sum(), r.py.notna().sum(), r.pm.notna().sum(), r.pdate_full.notna().sum()))
add('BFRO pages', 'Pages read', len(r), len(b), len(b), None, '%d with a filing date, %d with an event year, %d with a month, %d with an exact day that parses' % (r.sdate.notna().sum(), r.py.notna().sum(), r.pm.notna().sum(), r.pdate_full.notna().sum()))
k = r[r.py.notna()].copy(); k['dy'] = k.year - k.py; eq = (k.dy == 0)
P('\n2. EVENT YEAR, data file against BFRO page (%d reports): same year %d (%.1f%%) | differs by 1: %d | by 2 to 4: %d | by 5 to 9: %d | by 10 or more: %d | file later than page %d, earlier %d' % (len(k), eq.sum(), 100 * eq.mean(), (k.dy.abs() == 1).sum(), k.dy.abs().between(2, 4).sum(), k.dy.abs().between(5, 9).sum(), (k.dy.abs() >= 10).sum(), (k.dy > 0).sum(), (k.dy < 0).sum()))
x = k[~eq]; P('   among the %d that differ: file year equals the filing year %d, or the year after %d | median gap %.0f years | page gives a range or uncertain year (text beyond four digits) %d' % (len(x), (x.year == x.sdate.dt.year).sum(), (x.year == x.sdate.dt.year + 1).sum(), x.dy.abs().median(), (x.pyear.astype(str).str.len() > 4).sum()))
add('Event year: data file against BFRO page', 'Share of reports whose file year equals the page year (percent)', 100 * eq.mean(), 100.0, len(k), None, '%d differ; %d by 10 years or more; in %d the file is later than the page; among those that differ the file year equals the filing year in %d and the year after in %d' % ((~eq).sum(), (k.dy.abs() >= 10).sum(), (k.dy > 0).sum(), (x.year == x.sdate.dt.year).sum(), (x.year == x.sdate.dt.year + 1).sum()))
fe = r[r.fdate.notna() & ~r.fdate.dt.day.isin([1, 15])]; both = fe[fe.pdate_full.notna()]; same = (both.fdate == both.pdate_full)
P('   exact dates: file dates not on the 1st or 15th %d | of those the page gives a parsable exact day for %d | identical date %d (%.1f%%) | same month and day, other year %d' % (len(fe), len(both), same.sum(), 100 * same.mean(), ((both.fdate.dt.month == both.pdate_full.dt.month) & (both.fdate.dt.day == both.pdate_full.dt.day) & ~same).sum()))
add('Event year: data file against BFRO page', 'Exact dates in the file that match the page (percent)', 100 * same.mean(), 100.0, len(both), None, 'File dates not on the 1st or 15th of a month for which the page gives a parsable exact day; %d of %d such file dates could be checked' % (len(both), len(fe)))
se = r[r.pseason.notna() & r.season.notna()]; P('   season: file equals page in %.1f%% of %d' % (100 * (se.season.str.lower() == se.pseason.str.lower()).mean(), len(se)))
# ---------- lag from event to filing
k['lag'] = k.sdate.dt.year - k.py; L = k[k.lag.notna() & (k.lag >= 0)]
P('\n3. YEARS FROM EVENT TO FILING (%d reports): same year %.1f%% | 1 to 4 years %.1f%% | 5 to 9: %.1f%% | 10 to 19: %.1f%% | 20 or more: %.1f%% | median %.0f, mean %.1f, 90th percentile %.0f | negative gaps left out %d' % (len(L), 100 * (L.lag == 0).mean(), 100 * L.lag.between(1, 4).mean(), 100 * L.lag.between(5, 9).mean(), 100 * L.lag.between(10, 19).mean(), 100 * (L.lag >= 20).mean(), L.lag.median(), L.lag.mean(), L.lag.quantile(0.9), (k.lag < 0).sum()))
for lab, lo, hi in [('filed in the year of the event', 0, 0), ('1 to 4 years later', 1, 4), ('5 to 9 years later', 5, 9), ('10 to 19 years later', 10, 19), ('20 or more years later', 20, 999)]: add('Years from event to filing', 'Share ' + lab + ' (percent)', 100 * L.lag.between(lo, hi).mean(), None, len(L), None, 'Filing year from the page minus event year from the page; median %.0f years, mean %.1f, 90th percentile %.0f' % (L.lag.median(), L.lag.mean(), L.lag.quantile(0.9)))
for c_ in ['A', 'B']: g_ = L[L.cls == c_]; P('   Class %s: n %d, filed in the event year %.1f%%, 10 or more years later %.1f%%, median %.0f' % (c_, len(g_), 100 * (g_.lag == 0).mean(), 100 * (g_.lag >= 10).mean(), g_.lag.median()))
fy = k.sdate.dt.year.value_counts().sort_index(); ey = k.py.value_counts().sort_index(); fl = k.year.value_counts().sort_index()
P('   filings by year (page):', {int(a): int(v) for a, v in fy.items()})
P('   events by year, 1995 on, page:', {int(a): int(v) for a, v in ey[ey.index >= 1995].items()}); P('   events by year, 1995 on, data file:', {int(a): int(v) for a, v in fl[fl.index >= 1995].items()})
for lab, s_ in [('page event year', k.py), ('data file year', k.year), ('filing year', k.sdate.dt.year)]: P('   share in 2003 to 2005, %-16s %.1f%% | before 1995: %.1f%% | before 1970: %.1f%%' % (lab + ':', 100 * s_.between(2003, 2005).mean(), 100 * (s_ < 1995).mean(), 100 * (s_ < 1970).mean()))
add('Event year: data file against BFRO page', 'Share of reports dated 2003 to 2005: page event year (percent)', 100 * k.py.between(2003, 2005).mean(), round(float(100 * k.year.between(2003, 2005).mean()), 1), len(k), None, 'Expected column is the share by the data file year; by filing year it is %.1f percent' % (100 * k.sdate.dt.year.between(2003, 2005).mean()))
add('Event year: data file against BFRO page', 'Share of reports with an event before 1995: page event year (percent)', 100 * (k.py < 1995).mean(), round(float(100 * (k.year < 1995).mean()), 1), len(k), None, 'Expected column is the share by the data file year; %.1f percent have a page event year before 1970 and fall outside the study window' % (100 * (k.py < 1970).mean()))
# ---------- calendar retests on dates confirmed by the page
def moon(dts): jd = dts.map(pd.Timestamp.toordinal).values + 1721424.5; return ((jd - 2451550.1) / 29.530588853) % 1
def cal(dts, tag, grp):
    wd = dts.dt.dayofweek.value_counts().reindex(range(7)).fillna(0); pw = st.chisquare(wd.values)[1]; mo = dts.dt.month.value_counts().reindex(range(1, 13)).fillna(0); days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]); pm_ = st.chisquare(mo.values, mo.sum() * days / days.sum())[1]
    ph = moon(dts); ob = np.bincount(np.floor(((ph + 1 / 16) % 1) * 8).astype(int), minlength=8); pmoon = st.chisquare(ob)[1]; n = len(dts); ci = st.binomtest(int(wd[5]), n).proportion_ci(); cf = st.binomtest(int(ob[4]), n).proportion_ci()
    P('   %-52s n %4d | Saturday %.1f%% (%.1f to %.1f), Sunday %.1f%%, weekday test p %.2g | October %.1f%%, February %.1f%%, month test p %.2g | full moon %.1f%% (%.1f to %.1f), eight-phase test p %.2f' % (tag, n, 100 * wd[5] / n, 100 * ci.low, 100 * ci.high, 100 * wd[6] / n, pw, 100 * mo[10] / n, 100 * mo[2] / n, pm_, 100 * ob[4] / n, 100 * cf.low, 100 * cf.high, pmoon))
    add(grp, tag + ': Saturday share (percent)', 100 * wd[5] / n, 14.3, n, pw, '95%% interval %.1f to %.1f; Sunday %.1f; p is the test across seven days' % (100 * ci.low, 100 * ci.high, 100 * wd[6] / n)); add(grp, tag + ': October share (percent)', 100 * mo[10] / n, 8.5, n, pm_, 'February %.1f; p is the test across twelve months' % (100 * mo[2] / n)); add(grp, tag + ': full-moon share (percent)', 100 * ob[4] / n, 12.5, n, pmoon, '95%% interval %.1f to %.1f; p is the test across eight phases; phase computed from the date with a mean lunar month' % (100 * cf.low, 100 * cf.high))
P('\n4. CALENDAR TESTS'); G = 'Calendar tests on page dates'
cal(fe.fdate, 'data file dates, not on the 1st or 15th (as in the paper)', G); cal(both.fdate[same], 'file date identical to the page date', G); pg = r[r.pdate_full.notna() & r.py.between(1970, 2021)]; cal(pg.pdate_full, 'page dates, every report with an exact day', G); cal(pg.pdate_full[pg.py >= 1995], 'page dates, events from 1995 on', G); cal(r.sdate.dropna(), 'filing dates (when the report was submitted)', 'Filing dates')
pmn = r[r.pm.notna() & r.py.between(1970, 2021)]; mo = pmn.pm.value_counts().reindex(range(1, 13)).fillna(0); P('   month from the page for every report that gives one (%d): October %.1f%%, July %.1f%%, August %.1f%%, February %.1f%%' % (len(pmn), 100 * mo[10] / len(pmn), 100 * mo[7] / len(pmn), 100 * mo[8] / len(pmn), 100 * mo[2] / len(pmn)))
add(G, 'Month given on the page, all reports with one: October share (percent)', 100 * mo[10] / len(pmn), 8.5, len(pmn), None, 'July %.1f, August %.1f, February %.1f' % (100 * mo[7] / len(pmn), 100 * mo[8] / len(pmn), 100 * mo[2] / len(pmn)))
# ---------- tests in time, with the page year in place of the file year
P('\n5. TESTS IN TIME, data file year against page year (reports with a page year from 1970 to 2021: %d of %d)' % (k.py.between(1970, 2021).sum(), len(k)))
WEST = ['Washington', 'Oregon', 'California', 'Idaho', 'Montana', 'Wyoming', 'Nevada', 'Utah', 'Colorado', 'Arizona', 'New Mexico']
def timetests(df, col, tag):
    df = df[df[col].between(1970, 2021) & df.lat.between(24, 50) & df.lon.between(-125, -66)].copy(); c_ = lambda s: s - s.groupby(df.state).transform('mean'); rl = st.spearmanr(c_(df[col]), c_(df.lat)); ro = st.spearmanr(c_(df[col]), c_(df.lon)); rn = st.spearmanr(df[col], df.lon)
    dec = (df[col] // 10 * 10).astype(int); ws = df.state.isin(WEST).groupby(dec).mean()
    cell = (np.floor(df.lat * 4).astype(int).astype(str) + '_' + np.floor(df.lon * 4).astype(int).astype(str)).values; cnt = pd.Series(cell).value_counts(); big = set(cnt[cnt >= 5].index); m = np.isin(cell, list(big)); cc = cell[m]; dd_ = dec.values[m]; ss = df.state.values[m]
    span = lambda dv: (pd.Series(dv).groupby(cc).nunique() >= 4).sum(); obs = span(dd_); sims = []
    idx = [np.where(ss == s_)[0] for s_ in np.unique(ss)]
    for _ in range(1000):
        dv = dd_.copy()
        for ii in idx: dv[ii] = rng.permutation(dd_[ii])
        sims.append(span(dv))
    sims = np.array(sims); p2 = min(1, 2 * min((sims <= obs).mean(), (sims >= obs).mean()))
    P('   %-14s n %d | within-state drift: latitude %.3f (p %.2g), longitude %.3f (p %.2g) | national longitude trend %.3f (p %.2g) | western share by decade %s | cells with 5+ reports %d, spanning 4+ decades %d against %.1f expected (two-sided p %.3f)' % (tag, len(df), rl[0], rl[1], ro[0], ro[1], rn[0], rn[1], {int(a): round(float(v), 2) for a, v in ws.items()}, len(big), obs, sims.mean(), p2))
    for lab, v, pv in [('within-state latitude drift (rank correlation)', rl[0], rl[1]), ('within-state longitude drift (rank correlation)', ro[0], ro[1]), ('national longitude trend (rank correlation)', rn[0], rn[1])]: add('Tests in time: data file year against page year', tag + ': ' + lab, v, 0.0, len(df), pv, '')
    add('Tests in time: data file year against page year', tag + ': quarter-degree cells with five or more reports that span four or more decades', obs, round(float(sims.mean()), 1), len(big), p2, 'Expected column is the mean of 1,000 shuffles of decades within states; two-sided p; western share of reports by decade %s' % {int(a): round(float(v), 2) for a, v in ws.items()})
timetests(k, 'year', 'data file year'); timetests(k, 'py', 'page year')
lib = k[(k.state == 'Texas') & (k.county.astype(str).str.startswith('Liberty'))]; P('   Liberty County, Texas: %d reports | data file years %s | page event years %s | filing years %s' % (len(lib), lib.year.value_counts().sort_index().to_dict(), {int(a): int(v) for a, v in lib.py.value_counts().sort_index().items()}, {int(a): int(v) for a, v in lib.sdate.dt.year.value_counts().sort_index().items()}))
add('Tests in time: data file year against page year', 'Liberty County, Texas: reports dated 2004 to 2005 by page event year', lib.py.between(2004, 2005).sum(), int(lib.year.between(2004, 2005).sum()), len(lib), None, 'Expected column is the count by the data file year; %d were filed in 2004 to 2005' % lib.sdate.dt.year.between(2004, 2005).sum())
r.drop(columns=['tcond']).assign(tcond=r.tcond.astype(str).str[:120]).to_csv(C + 'bfro_page_dates.csv'); json.dump({'rows': rows}, open(R + 'eighth_pass_dates.json', 'w'), indent=1); P('\nsaved', len(rows), 'rows')
