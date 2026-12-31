# Spatial model, main priors, second design: scaled intrinsic CAR with an exact zero mean within each state, 4 chains run one at a time (1,000 warm-up + 1,000 draws each)
# status: succeeded | started: 2026-12-31T15:29:43.760Z

# The first design of this version used a soft constraint so tight that the sampler crawled; both runs of it were stopped after an hour with nothing saved.
# Model code: .cache/spatial_model_v9.py (kept with the archive as scripts/spatial_model_v9.py)
import os
exec(open(os.environ['CS_WORKDIR'] + '/.cache/spatial_model_v9.py').read())
