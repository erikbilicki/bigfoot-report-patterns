# Rerun the weather comparison using only reports that have a precipitation reading, with an era check
# status: succeeded | started: 2026-12-31T00:12:25.567Z

import subprocess, sys, os, json
wd_ = os.environ.get('CS_WORKDIR','.'); sp = os.path.join(wd_,'.cache','calendar_tests.py'); s = open(sp).read()
old = '''w = d.dropna(subset=["temperature_high"]).copy()
w["wet"] = w.precip_intensity.fillna(0) > 0'''
new = '''w = d.dropna(subset=["temperature_high", "precip_intensity"]).copy()   # a missing precipitation reading is not a dry day
w["wet"] = w.precip_intensity > 0'''
assert old in s; s = s.replace(old, new)
old2 = '''print("Sat+Sun %.1f%%; Oct+Nov %.1f%%"'''
new2 = '''for lo, hi in [(1970, 1999), (2000, 2021)]:
    g = w[(w.date.dt.year >= lo) & (w.date.dt.year <= hi)]
    print("era %d-%d: wet share exact %.1f%% (n=%d), placeholder %.1f%% (n=%d)" % (lo, hi, 100 * g[~g.placeholder].wet.mean(), (~g.placeholder).sum(), 100 * g[g.placeholder].wet.mean(), g.placeholder.sum()))
top = w.state.value_counts().head(6).index
for s_ in top:
    g = w[w.state == s_]
    print("%s: exact %.1f%% (n=%d), placeholder %.1f%% (n=%d)" % (s_, 100 * g[~g.placeholder].wet.mean(), (~g.placeholder).sum(), 100 * g[g.placeholder].wet.mean(), g.placeholder.sum()))
print("Sat+Sun %.1f%%; Oct+Nov %.1f%%"'''
assert old2 in s; s = s.replace(old2, new2); open(sp,'w').write(s)
r = subprocess.run([sys.executable, sp, '/home/claude/bfro_data/bfro_reports_geocoded.csv', 'calendar_tests.json'], capture_output=True, text=True)
print(r.stdout[:3500], r.stderr[-1200:])

