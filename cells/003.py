# Check Maine, then write the baseline table as a JSON file that carries its own code
# status: succeeded | started: 2026-12-30T23:44:32.531Z

print('Maine rows in file:', int((bf.state=='Maine').sum()), '| in window:', int(((bf.state=='Maine')&(bf.year>=Y0)&(bf.year<=Y1)).sum()))
print('Minnesota in window:', int(((bf.state=='Minnesota')&(bf.year>=Y0)&(bf.year<=Y1)).sum()))
script = r'''
# fit_baseline.py: state baseline for Bigfoot reports (bears, people, forest)
import json, sys, warnings
import numpy as np, pandas as pd, scipy.stats as st, statsmodels.api as sm
warnings.filterwarnings("ignore")
table_path, reports_path, out_path = sys.argv[1:4]
Y0, Y1 = 1997, 2015                      # window centred on the 2006 bear estimates
src = pd.read_excel(table_path)
bf = pd.read_csv(reports_path)
us = src[src.Abbreviation.str.startswith("US-")].copy()
obs = bf[(bf.year >= Y0) & (bf.year <= Y1)].groupby("state").size().rename("observed")
us = us.merge(obs, left_on="State", right_index=True, how="left").fillna({"observed": 0})
us["observed"] = us.observed.astype(int)
us["bears_k"] = us.Black_Bear_Population / 1000
us["lpop"] = np.log(us.Human_Population)
us["lforest"] = np.log(us.Forest_Area_Square_km)
us["note"] = ""
us.loc[us.Black_Bear_Population.isna(), "note"] = "No bear estimate in the source table"
us.loc[us.State == "Arizona", "note"] = "Forest area in the source table looks wrong"
us.loc[us.State.isin(["Alaska", "Hawaii"]), "note"] = "Outside the lower 48"
d = us[us.note == ""].copy()
cols = ["lpop", "lforest", "bears_k"]
full = sm.NegativeBinomial(d.observed, sm.add_constant(d[cols])).fit(disp=0, maxiter=200)
rows = []
for i in d.index:                        # leave-one-out: a state never sets its own expectation
    tr = d.drop(i)
    m = sm.NegativeBinomial(tr.observed, sm.add_constant(tr[cols])).fit(disp=0, maxiter=200)
    xi = np.array([1, d.loc[i, "lpop"], d.loc[i, "lforest"], d.loc[i, "bears_k"]])
    mu = float(np.exp(xi @ m.params[["const"] + cols].values))
    n = 1 / float(m.params["alpha"]); p = n / (n + mu); o = int(d.loc[i, "observed"])
    rows.append((i, mu, float(st.nbinom.sf(o - 1, n, p)), float(st.nbinom.cdf(o, n, p))))
loo = pd.DataFrame(rows, columns=["i", "expected", "p_high", "p_low"]).set_index("i")
us = us.join(loo)
us["ratio"] = us.observed / us.expected
us["flag"] = np.where(us.note != "", "not scored",
              np.where(us.p_high < 0.05, "above baseline",
              np.where(us.p_low < 0.05, "below baseline", "within baseline")))
out = []
for _, r in us.sort_values(["ratio", "observed"], ascending=False, na_position="last").iterrows():
    sc = r.note == ""
    out.append({"state": r.State, "observed": int(r.observed),
                "expected": round(float(r.expected), 1) if sc else None,
                "ratio": round(float(r.ratio), 2) if sc else None,
                "flag": r.flag, "note": r.note,
                "bears": None if pd.isna(r.Black_Bear_Population) else int(r.Black_Bear_Population),
                "people": int(r.Human_Population)})
b = full.params["bears_k"]; ci = full.conf_int().loc["bears_k"]
meta = [
 {"label": "fit_baseline.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
 {"label": "Inputs", "value": "Data.xlsx from github.com/FloeFoxon/Bigfoot-If-Its-There-Could-It-Be-A-Bear (2006 bears, people, forest); bfro_sightings.csv (geocoded BFRO reports)"},
 {"label": "Window", "value": "Reports with a sighting year from %d to %d" % (Y0, Y1)},
 {"label": "Bear effect", "value": "%.1f%% more reports per 1,000 bears (95%% CI %.1f%% to %.1f%%), %d states" % ((np.exp(b)-1)*100, (np.exp(ci[0])-1)*100, (np.exp(ci[1])-1)*100, len(d))},
]
json.dump({"rows": out, "meta": meta}, open(out_path, "w"), allow_nan=False)
print(len(out), "rows;", meta[3]["value"])
'''
import subprocess, sys
os.makedirs(os.path.join(os.environ.get('CS_WORKDIR','.'),'.cache'), exist_ok=True)
sp = os.path.join(os.environ.get('CS_WORKDIR','.'),'.cache','fit_baseline.py'); open(sp,'w').write(script.lstrip('\n'))
r = subprocess.run([sys.executable, sp, '/home/claude/base_data/foxon/Data.xlsx', '/home/claude/build/bfro_sightings.csv', 'baseline_by_state.json'], capture_output=True, text=True)
print(r.stdout, r.stderr[-800:])
j = json.load(open('baseline_by_state.json')); print(os.path.abspath('baseline_by_state.json'))
print([ (x['state'],x['observed'],x['expected'],x['ratio'],x['flag']) for x in j['rows'] if x['state'] in ('Washington','Minnesota','Michigan','Wisconsin','Maine','Ohio')])

