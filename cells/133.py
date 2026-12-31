# Spatial model, tighter priors (coefficients Normal(0,1), neighbor scale HalfNormal(0.5)): prior sensitivity run of the second design
# status: cancelled | started: 2026-12-31T15:29:48.844Z

import os
src = open(os.environ['CS_WORKDIR'] + '/.cache/spatial_model_v9.py').read()
old = "TAG = 'main'; WARM, DRAW = 1000, 1000"; assert old in src
exec(src.replace(old, "TAG = 'tight'; WARM, DRAW = 1000, 1000"))
