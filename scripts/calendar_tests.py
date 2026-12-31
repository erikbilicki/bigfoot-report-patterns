# calendar_tests.py: when reports happen, and whether moon or weather stands out
import json, sys
import numpy as np, pandas as pd, scipy.stats as st
raw_path, out_path = sys.argv[1:3]
raw = pd.read_csv(raw_path)
d = raw.dropna(subset=["date"]).copy()
d["date"] = pd.to_datetime(d.date)
d = d[d.date.dt.year >= 1970]
d["placeholder"] = d.date.dt.day.isin([1, 15])     # 1st and 15th stand in for an unknown day
e = d[~d.placeholder].copy()
rows = []
def add(group, label, value, expected, n, p, reading, order):
    rows.append({"id": "%s-%02d" % (group[:3].lower(), order), "group": group, "label": label,
                 "value": None if value is None else round(float(value), 1),
                 "expected": None if expected is None else round(float(expected), 1),
                 "n": int(n), "p": None if p is None else float("%.3g" % p), "reading": reading})
# day of week
wd = e.date.dt.dayofweek.value_counts().sort_index()
chi, p = st.chisquare(wd.values)
for i, name in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]):
    add("Day of week", name, 100 * wd[i] / wd.sum(), 100 / 7, wd[i], p if i == 0 else None,
        "Share of reports, %; test is across all seven days" if i == 0 else "", i + 1)
# month
mo = e.date.dt.month.value_counts().sort_index()
days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
chi, p = st.chisquare(mo.values, mo.sum() * days / days.sum())
for i, name in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]):
    add("Month", name, 100 * mo[i + 1] / mo.sum(), 100 * days[i] / days.sum(), mo[i + 1], p if i == 0 else None,
        "Share of reports, %; test is across all twelve months" if i == 0 else "", i + 1)
# moon phase, 8 bins centred on new, quarters and full
m = e.moon_phase.dropna()
ob = np.bincount(np.floor(((m + 1 / 16) % 1) * 8).astype(int), minlength=8)
chi, p = st.chisquare(ob)
for i, name in enumerate(["New moon", "Waxing crescent", "First quarter", "Waxing gibbous", "Full moon", "Waning gibbous", "Last quarter", "Waning crescent"]):
    add("Moon phase", name, 100 * ob[i] / ob.sum(), 12.5, ob[i], p if i == 0 else None,
        "Share of reports, %; test is across all eight phases" if i == 0 else "", i + 1)
# sightings against sound-and-track reports, by season
e["season4"] = pd.cut(e.date.dt.month % 12, [-1, 2, 5, 8, 11], labels=["Winter", "Spring", "Summer", "Fall"])
ct = pd.crosstab(e.season4, e.classification.isin(["Class A"]))
chi, p, _, _ = st.chi2_contingency(ct)
for i, s in enumerate(ct.index):
    add("Class A share by season", str(s), 100 * ct.loc[s, True] / ct.loc[s].sum(), 100 * ct[True].sum() / ct.values.sum(),
        ct.loc[s].sum(), p if i == 0 else None, "Clear sightings as % of the season's reports; test is across seasons" if i == 0 else "", i + 1)
# weather: exact-dated reports against placeholder-dated ones, which act as ordinary days at similar places and months
d["season4"] = pd.cut(d.date.dt.month % 12, [-1, 2, 5, 8, 11], labels=["Winter", "Spring", "Summer", "Fall"])
w = d.dropna(subset=["temperature_high", "precip_intensity"]).copy()   # a missing precipitation reading is not a dry day
w["wet"] = w.precip_intensity > 0
def mh(flag):                                         # Mantel-Haenszel odds ratio over seasons
    num = den = 0.0
    for s, g in w.groupby("season4", observed=True):
        a = ((~g.placeholder) & g[flag]).sum(); b = ((~g.placeholder) & ~g[flag]).sum()
        c = (g.placeholder & g[flag]).sum(); dd = (g.placeholder & ~g[flag]).sum(); n = len(g)
        num += a * dd / n; den += b * c / n
    return num / den
ex, ph = w[~w.placeholder], w[w.placeholder]
tab = pd.crosstab(w.placeholder, w.wet); chi, p, _, _ = st.chi2_contingency(tab)
add("Weather on the day", "Any precipitation, % of reports", 100 * ex.wet.mean(), 100 * ph.wet.mean(), len(ex), p,
    "Expected is the share on placeholder dates; odds ratio across seasons %.2f" % mh("wet"), 1)
for k, (col, label, scale) in enumerate([("cloud_cover", "Cloud cover, %", 100), ("visibility", "Visibility, miles", 1), ("temperature_high", "Daily high, F", 1)], 2):
    a, b = ex[col].dropna() * scale, ph[col].dropna() * scale
    add("Weather on the day", label, a.mean(), b.mean(), len(a), st.mannwhitneyu(a, b).pvalue,
        "Expected is the mean on placeholder dates" if k > 2 else "Expected is the mean on placeholder dates", k)
# firearm deer season: reports inside the season against the same number of days before and after it
import datetime as dt
def thanksgiving(y):
    d = dt.date(y, 11, 1); return d + dt.timedelta(days=(3 - d.weekday()) % 7 + 21)
def nearest_saturday(d):
    return min((d + dt.timedelta(days=k) for k in range(-3, 4)), key=lambda x: (x.weekday() != 5, abs((x - d).days)))
SEASONS = {   # state: (rule in words, function year -> (first day, number of days), rule confirmed for every year?)
 "Michigan": ("November 15 to 30", lambda y: (dt.date(y, 11, 15), 16), True),
 "Wisconsin": ("nine days from the Saturday before Thanksgiving", lambda y: (thanksgiving(y) - dt.timedelta(days=5), 9), True),
 "Ohio": ("seven days from the Monday after Thanksgiving", lambda y: (thanksgiving(y) + dt.timedelta(days=4), 7), False),
 "Minnesota": ("nine days from the Saturday nearest November 6", lambda y: (nearest_saturday(dt.date(y, 11, 6)), 9), False),
}
wshare = (wd / wd.sum()).to_dict()                       # national weekday pattern, so weekends are not counted as a season effect
ok = lambda day: day.day not in (1, 15)                   # placeholder days are out of the data, so out of the windows too
tot_obs = tot_n = 0; ps = []
rng = np.random.default_rng(7)
for k, (state, (rule, fn, sure)) in enumerate(SEASONS.items(), 1):
    g = e[e.state == state]; obs = n = 0; wi = wa = 0.0
    for y in range(1970, 2022):
        first, length = fn(y)
        season = [first + dt.timedelta(days=i) for i in range(length)]
        around = [first - dt.timedelta(days=i) for i in range(1, length + 1)] + [first + dt.timedelta(days=length + i) for i in range(length)]
        season, around = [x for x in season if ok(x)], [x for x in around if ok(x)]
        days = set(g[g.date.dt.year == y].date.dt.date)
        dates = list(g[g.date.dt.year == y].date.dt.date)
        o = sum(x in set(season) for x in dates); a = sum(x in set(around) for x in dates)
        obs += o; n += o + a
        wi += sum(wshare[x.weekday()] for x in season); wa += sum(wshare[x.weekday()] for x in around)
    p0 = wi / (wi + wa)
    pv = float(st.binomtest(obs, n, p0).pvalue) if n else None
    add("Firearm deer season", state, 100 * obs / n if n else None, 100 * p0, n, pv,
        "Share of reports in the season, out of season plus equal spans before and after; season taken as %s%s" % (rule, "" if sure else " (rule not confirmed for every year)"), k)
    tot_obs += obs; tot_n += n; ps.append((n, p0))
    print(state, "in season", obs, "of", n, "expected share %.1f%%" % (100 * p0), "p", pv)
sim = sum(rng.binomial(n, p0, 20000) for n, p0 in ps)
exp_tot = sum(n * p0 for n, p0 in ps)
p_pool = float(min(1.0, 2 * min((sim >= tot_obs).mean(), (sim <= tot_obs).mean())))
add("Firearm deer season", "All four states", 100 * tot_obs / tot_n, 100 * exp_tot / tot_n, tot_n, p_pool, "Pooled; p from 20,000 simulated draws", 5)
print("pooled in season", tot_obs, "of", tot_n, "expected %.1f" % exp_tot, "p", p_pool)
meta = [
 {"label": "calendar_tests.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
 {"label": "Input", "value": "bfro_reports_geocoded.csv (TidyTuesday 2022-09-13 copy), %d dated reports from 1970; %d dated the 1st or 15th are treated as placeholders" % (len(d), int(d.placeholder.sum()))},
 {"label": "Weather comparison", "value": "%d exact-dated and %d placeholder-dated reports with weather attached" % (len(ex), len(ph))},
]
json.dump({"rows": rows, "meta": meta}, open(out_path, "w"), allow_nan=False)
for r in rows:
    if r["p"] is not None or r["group"].startswith("Weather"): print(r["group"], "|", r["label"], r["value"], "vs", r["expected"], "n", r["n"], "p", r["p"], "|", r["reading"])
for lo, hi in [(1970, 1999), (2000, 2021)]:
    g = w[(w.date.dt.year >= lo) & (w.date.dt.year <= hi)]
    print("era %d-%d: wet share exact %.1f%% (n=%d), placeholder %.1f%% (n=%d)" % (lo, hi, 100 * g[~g.placeholder].wet.mean(), (~g.placeholder).sum(), 100 * g[g.placeholder].wet.mean(), g.placeholder.sum()))
top = w.state.value_counts().head(6).index
for s_ in top:
    g = w[w.state == s_]
    print("%s: exact %.1f%% (n=%d), placeholder %.1f%% (n=%d)" % (s_, 100 * g[~g.placeholder].wet.mean(), (~g.placeholder).sum(), 100 * g[g.placeholder].wet.mean(), g.placeholder.sum()))
print("Sat+Sun %.1f%%; Oct+Nov %.1f%%" % (100 * wd.loc[[5, 6]].sum() / wd.sum(), 100 * mo.loc[[10, 11]].sum() / mo.sum()))
print(ct.to_string())
print(pd.crosstab(w.placeholder, w.season4, normalize="index").round(3).to_string())
