# Unpack the NHGIS county land cover file into scratch space and look at it beside the county table
# status: succeeded | started: 2026-12-31T03:20:36.920Z

import os, zipfile, hashlib, pandas as pd, subprocess
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache')
U = '/mnt/user-data/uploads/'
z = [U + 'd2ad26e9-nhgis_county2020_tl2020_nlcd_timebycolumn_1.zip', U + '41df9e48-nhgis_county2020_tl2020_nlcd_timebycolumn.zip']
for p in z: print(os.path.basename(p), os.path.getsize(p), hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16])
dest = os.path.join(cache, 'nhgis-landcover'); os.makedirs(dest, exist_ok=True)
with zipfile.ZipFile(z[1]) as f:
    for i in f.infolist(): print(' ', i.filename, i.file_size)
    names = [i for i in f.infolist() if not i.is_dir() and '..' not in i.filename and not i.filename.startswith('/')]
    for i in names:
        out = os.path.join(dest, os.path.basename(i.filename)); open(out, 'wb').write(f.read(i))
print(subprocess.run(['find', dest, '-type', 'l', '-ls'], capture_output=True, text=True).stdout or 'no links')
csvs = [x for x in os.listdir(dest) if x.endswith('.csv')]; print(csvs)
lc = pd.read_csv(os.path.join(dest, csvs[0]), dtype={'GEOID': str, 'GISJOIN': str}); print(lc.shape); print(lc.iloc[:3, :6]); print([c for c in lc.columns if c.endswith('_2021')])
print(lc[[c for c in lc.columns if c.endswith('_2021')]].sum(axis=1).describe())
uc = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', nrows=3); print(list(uc.columns)); print(uc.T)
t = pd.read_csv(cache + '/county_model_table.csv', dtype={'fips': str}); print(len(t), t.fips.isin(lc.GEOID.str.zfill(5)).sum(), 'of county table found in land cover')
print(open(cache + '/county_forest.py').read()[:2500])

