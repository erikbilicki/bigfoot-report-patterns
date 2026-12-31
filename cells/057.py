# Find the figure helper cell in the notebook record and the figure data files
# status: succeeded | started: 2026-12-31T04:20:38.117Z

import os, json, glob, pandas as pd
W = os.environ['CS_WORKDIR']; C = W + '/.cache/'
nbs = glob.glob(W + '/**/notebook.ipynb', recursive=True) + glob.glob(W + '/*.ipynb'); print(nbs)
nb = json.load(open(nbs[0])); cells = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']; print('code cells', len(cells))
hit = [i for i, s in enumerate(cells) if 'def canvas' in s]; print('cells defining canvas:', hit, [len(cells[i]) for i in hit])
src = cells[hit[-1]]; open(C + 'figure_helpers_cell.py', 'w').write(src); print(src[:7000])
print(pd.read_csv(C + 'fig_landcover.csv').to_string()); print(pd.read_csv(C + 'fig_eras.csv').to_string())

