# USGS GAP black bear known range (2001 conditions): share of each county's area inside the range; and a first look at the land cover raster
# status: failed | started: 2026-12-31T14:38:59.151Z

import os, json, numpy as np, pandas as pd, shapefile, rasterio, pyproj, time
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import transform
from shapely import STRtree, make_valid
C = os.environ['CS_WORKDIR'] + '/.cache/'; t0 = time.time()
sf = shapefile.Reader(C + 'gap/mABBEx_CONUS_Range_2001v1.shp'); print('range file: records', len(sf), '| fields', [f[0] for f in sf.fields[1:]], '| first records', [list(r) for r in sf.records()[:6]])
prj = open(C + 'gap/mABBEx_CONUS_Range_2001v1.prj').read(); crs = pyproj.CRS.from_wkt(prj); print('projection:', crs.name)
csvr = pd.read_csv(C + 'gap/mABBEx_CONUS_Range_2001v1.csv', dtype={'strHUC12RNG': str}); print('sub-watersheds in range table', len(csvr)); print(csvr.groupby(['Presence', 'Reproduction', 'Season']).size().to_string())
parts = []
for sr in sf.shapeRecords():
    g = make_valid(shape(sr.shape.__geo_interface__)); rec = list(sr.record)
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if p.geom_type == 'Polygon' and not p.is_empty: parts.append((p, rec))
print('range polygons', len(parts), '| %.0f s' % (time.time() - t0))
tree = STRtree([p for p, _ in parts]); tr = pyproj.Transformer.from_crs('EPSG:4326', crs, always_xy=True).transform
gj = json.load(open('/home/claude/nawac/counties.geojson')); out = []
for ft in gj['features']:
    g = make_valid(transform(tr, shape(ft['geometry']))); a = g.area; inter = 0.0
    for i in tree.query(g): inter += g.intersection(parts[i][0]).area
    out.append((ft['id'], a / 2.59e6, min(1.0, inter / a) if a > 0 else np.nan))
r = pd.DataFrame(out, columns=['fips', 'area_sqmi', 'bear_range_share']); r.to_csv(C + 'bear_range_by_county.csv', index=False)
print('counties', len(r), '| share of counties with any range %.3f | with over half in range %.3f | wholly in range %.3f | %.0f s' % ((r.bear_range_share > 0.001).mean(), (r.bear_range_share > 0.5).mean(), (r.bear_range_share > 0.99).mean(), time.time() - t0))
r['st'] = r.fips.str[:2]; print('states with no county touching the range (FIPS):', sorted(r.groupby('st').bear_range_share.max().loc[lambda s: s < 0.001].index))
with rasterio.open(C + 'nlcd/Annual_NLCD_LndCov_2021_CU_C1V1.tif') as ds: print('land cover raster:', ds.width, 'x', ds.height, '| crs', ds.crs.to_string()[:60], '| pixel', ds.res, '| blocks', ds.block_shapes[0], '| compression', ds.compression, '| dtype', ds.dtypes[0], '| nodata', ds.nodata)
