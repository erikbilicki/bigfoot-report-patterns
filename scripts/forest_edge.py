# Forest edge by county from the 2021 Annual NLCD land cover raster (30 m pixels)
# Wooded = deciduous, evergreen, mixed forest and woody wetlands (classes 41, 42, 43, 90).
# An edge pixel is a wooded pixel with at least one of its four neighbors not wooded.
# Counts per county: all pixels, wooded pixels, edge pixels, edge pixels touching developed land (21-24),
# edge pixels touching crops or pasture (81, 82), edge pixels touching open water (11).
import os, json, time, numpy as np, pandas as pd, rasterio, pyproj, shapely
from rasterio.windows import Window
from rasterio.features import rasterize
from shapely.geometry import shape
from shapely import STRtree, box
C = os.environ['CS_WORKDIR'] + '/.cache/'; t0 = time.time(); P = lambda *a: print(*a, flush=True)
ds = rasterio.open(C + 'nlcd/Annual_NLCD_LndCov_2021_CU_C1V1.tif'); W, H = ds.width, ds.height
T = pyproj.Transformer.from_crs('EPSG:4326', ds.crs.to_wkt(), always_xy=True)
gj = json.load(open('/home/claude/nawac/counties.geojson')); fips = [f['id'] for f in gj['features']]
geoms = [shapely.transform(shape(f['geometry']), lambda xy: np.column_stack(T.transform(xy[:, 0], xy[:, 1]))).buffer(0) for f in gj['features']]
tree = STRtree(geoms); n = len(geoms); P('counties', n, '| raster', W, 'x', H, '| %.0f s' % (time.time() - t0))
lut_w = np.zeros(256, bool); lut_w[[41, 42, 43, 90]] = True
lut_d = np.zeros(256, bool); lut_d[[21, 22, 23, 24]] = True
lut_a = np.zeros(256, bool); lut_a[[81, 82]] = True
lut_o = np.zeros(256, bool); lut_o[11] = True
lut_v = np.ones(256, bool); lut_v[[0, 250, 255]] = False
keys = ['all', 'wooded', 'edge', 'edge_dev', 'edge_ag', 'edge_water']; acc = {k: np.zeros(n + 1) for k in keys}
STEP = 2048
def neigh(m):                                    # any of the four neighbors true, for the inner rows of a strip with one halo row each side
    out = m[:-2, :] | m[2:, :]; inner = m[1:-1, :]; out[:, 1:] |= inner[:, :-1]; out[:, :-1] |= inner[:, 1:]; return out
for r0 in range(0, H, STEP):
    r1 = min(H, r0 + STEP); a0, a1 = max(0, r0 - 1), min(H, r1 + 1); arr = ds.read(1, window=Window(0, a0, W, a1 - a0))
    if a0 == r0: arr = np.vstack([arr[:1], arr])
    if a1 == r1: arr = np.vstack([arr, arr[-1:]])
    inner = arr[1:-1]; valid = lut_v[inner]
    if not valid.any(): continue
    tf = ds.window_transform(Window(0, r0, W, r1 - r0)); x0, y1_ = tf * (0, 0); x1, y0_ = tf * (W, r1 - r0)
    idx = tree.query(box(x0, y0_, x1, y1_)); cid = rasterize([(geoms[i], int(i) + 1) for i in idx], out_shape=(r1 - r0, W), transform=tf, fill=0, dtype='uint16') if len(idx) else np.zeros((r1 - r0, W), 'uint16')
    wood = lut_w[arr]; w_in = wood[1:-1] & valid; notw = ~wood; notw &= lut_v[arr]
    edge = w_in & neigh(notw); e_dev = w_in & neigh(lut_d[arr]); e_ag = w_in & neigh(lut_a[arr]); e_wat = w_in & neigh(lut_o[arr])
    for k, m in zip(keys, [valid, w_in, edge, e_dev, e_ag, e_wat]): acc[k] += np.bincount(cid[m], minlength=n + 1)[:n + 1]
    if (r0 // STEP) % 5 == 0:
        P('rows %d of %d | %.0f s' % (r1, H, time.time() - t0))
        try: pd.DataFrame({k: acc[k][1:] for k in keys}, index=fips).to_csv(C + 'forest_edge_by_county_partial.csv')
        except Exception as e: P('partial save failed', e)
out = pd.DataFrame({k: acc[k][1:] for k in keys}, index=pd.Index(fips, name='fips')); out.to_csv(C + 'forest_edge_by_county.csv')
P('done | counties with pixels %d | wooded share of all land pixels %.3f | edge share of wooded pixels %.3f | %.0f s' % ((out['all'] > 0).sum(), out.wooded.sum() / out['all'].sum(), out.edge.sum() / out.wooded.sum(), time.time() - t0))
P(out.describe().round(0).to_string())
