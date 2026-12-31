# Add a firearm deer season test for Michigan, Wisconsin, Ohio and Minnesota to the calendar table
# status: succeeded | started: 2026-12-31T00:31:24.160Z

import subprocess, sys, os
wd_ = os.environ.get('CS_WORKDIR','.'); sp = os.path.join(wd_,'.cache','calendar_tests.py'); s = open(sp).read()
if 'Firearm deer season' not in s:
    old = "meta = [\n {\"label\": \"calendar_tests.py\""
    assert old in s
    new = r'''# firearm deer season: reports inside the season against the same number of days before and after it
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
 {"label": "calendar_tests.py"'''
    s = s.replace(old, new); open(sp,'w').write(s)
r = subprocess.run([sys.executable, sp, '/home/claude/bfro_data/bfro_reports_geocoded.csv', 'calendar_tests.json'], capture_output=True, text=True)
out = r.stdout; print(out[out.find('Michigan in season') if 'Michigan in season' in out else 0:][:1500], r.stderr[-1500:])

