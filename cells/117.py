# Spatial model, tighter priors (coefficients Normal(0,1), neighbor scale HalfNormal(0.5)): prior sensitivity run, 4 chains of 1,000 draws
# status: cancelled | started: 2026-12-31T14:26:04.851Z

# Same script as the main run, .cache/spatial_model_v9.py, with the prior set and run length switched
import os
src = open(os.environ['CS_WORKDIR'] + '/.cache/spatial_model_v9.py').read()
old = "TAG = 'main'; WARM, DRAW = 2000, 2000"; assert old in src
exec(src.replace(old, "TAG = 'tight'; WARM, DRAW = 1000, 1000"))
