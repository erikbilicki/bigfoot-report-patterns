# USGS GAP black bear known range (2001 conditions): share of each county's area inside the range; and a first look at the land cover raster
# status: succeeded | started: 2026-12-31T14:39:25.415Z

import os, json, numpy as np, pandas as pd, shapefile, rasterio, pyproj, time, shapely
from shapely.geometry import shape
from shapely import STRtree
C = os.environ['CS_WORKDIR'] + '/.cache/'; t0 = time.time()
sf = shapefile.Reader(C + 'gap/mABBEx_CONUS_Range_2001v1.shp'); crs = pyproj.CRS.from_wkt(open(C + 'gap/mABBEx_CONUS_Range_2001v1.prj').read())
parts = []
for sr in sf.shapeRecords():
    g = shape(sr.shape.__geo_interface__).buffer(0)
    parts += [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and not p.is_empty]
print('range file: 1 record (year-round, known/extant, breeding) | polygons', len(parts), '| projection', crs.name, '| %.0f s' % (time.time() - t0))
tree = STRtree(parts); T = pyproj.Transformer.from_crs('EPSG:4326', crs, always_xy=True)
def proj(g): return shapely.transform(g, lambda xy: np.column_stack(T.transform(xy[:, 0], xy[:, 1]))).buffer(0)
gj = json.load(open('/home/claude/nawac/counties.geojson')); out = []
for ft in gj['features']:
    g = proj(shape(ft['geometry'])); a = g.area; inter = sum(g.intersection(parts[i]).area for i in tree.query(g)); out.append((ft['id'], a / 2.59e6, min(1.0, inter / a) if a > 0 else np.nan))
r = pd.DataFrame(out, columns=['fips', 'area_sqmi', 'bear_range_share']); r.to_csv(C + 'bear_range_by_county.csv', index=False)
print('counties', len(r), '| with any range %.3f | over half in range %.3f | wholly in range %.3f | %.0f s' % ((r.bear_range_share > 0.001).mean(), (r.bear_range_share > 0.5).mean(), (r.bear_range_share > 0.99).mean(), time.time() - t0))
r['st'] = r.fips.str[:2]; print('states with no county touching the range (FIPS):', sorted(r.groupby('st').bear_range_share.max().loc[lambda s: s < 0.001].index))
with rasterio.open(C + 'nlcd/Annual_NLCD_LndCov_2021_CU_C1V1.tif') as ds: print('land cover raster:', ds.width, 'x', ds.height, '| crs', ds.crs.to_string()[:80], '| pixel', ds.res, '| blocks', ds.block_shapes[0], '| compression', ds.compression, '| dtype', ds.dtypes[0], '| nodata', ds.nodata, '| bounds', ds.bounds)
