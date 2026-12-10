"""Convert a NYC polygon shapefile to WGS84 GeoJSON and an interactive map.

Dependencies: python3 -m pip install geopandas pyogrio pyproj shapely

Complete shapefile (prefer a ZIP containing .shp/.shx/.dbf/.prj):
    python3 analysis/process_nyc_shapefile.py --input /path/to/boundaries.zip

Geometry-only .shp without .prj (CRS must be verified, not guessed):
    python3 analysis/process_nyc_shapefile.py --source-crs EPSG:VERIFIED_CODE \
        --allow-geometry-only

Outputs: data/processed/nyc_blocks.geojson, nyc_blocks_metadata.json,
         and nyc_blocks_map.html. Serve the project over HTTP to view the map.
The source files are never modified. A missing index is rebuilt in a temporary
copy. Missing attributes are not inferred. Modern boundaries do not establish
1960s land use, historic zoning, occupancy, or a LOMEX demolition footprint.
"""
import argparse
import hashlib
import json
import math
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / 'data/raw/nyc_blocks/nycb2010_um.shp'


def stage_shapefile(source, temporary):
    """Stage one shapefile and sidecars; reject ambiguous or unsafe ZIP archives."""
    if source.suffix.lower() == '.zip':
        with zipfile.ZipFile(source) as archive:
            members = [m for m in archive.infolist()
                       if m.filename.lower().endswith('.shp')
                       and not m.filename.startswith('__MACOSX/')]
            if len(members) != 1:
                raise ValueError('ZIP must contain exactly one .shp; select a layer separately.')
            shp_name = Path(members[0].filename)
            for member in archive.infolist():
                path = Path(member.filename)
                if (path.parent == shp_name.parent and path.stem == shp_name.stem
                        and path.suffix.lower() in {'.shp', '.shx', '.dbf', '.prj', '.cpg'}):
                    if member.file_size > 2_000_000_000:
                        raise ValueError('A ZIP member exceeds the 2 GB staging limit.')
                    target = temporary / (shp_name.stem + path.suffix.lower())
                    with archive.open(member) as src, target.open('wb') as dst:
                        shutil.copyfileobj(src, dst)
        return temporary / (shp_name.stem + '.shp')
    if source.suffix.lower() != '.shp':
        raise ValueError('Input must be .shp or .zip')
    for path in source.parent.iterdir():
        if path.stem == source.stem and path.suffix.lower() in {'.shp', '.shx', '.dbf', '.prj', '.cpg'}:
            shutil.copy2(path, temporary / (source.stem + path.suffix.lower()))
    return temporary / source.name


def write_preview(output, geojson_name):
    """Leaflet preview fetches the adjacent GeoJSON; no API key required."""
    html = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NYC polygon map</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>body{margin:0;font:14px Arial}#map{height:100dvh}aside{position:absolute;top:18px;left:60px;z-index:900;background:white;padding:16px;max-width:340px;box-shadow:0 2px 15px #0002}h1{font-size:20px;margin:0 0 10px}.leaflet-popup-content{max-height:300px;overflow:auto}dt{font-weight:bold}dd{margin:0 0 9px}button{padding:8px;border:1px solid #aaa;background:white;cursor:pointer}</style>
</head><body><div id="map" aria-label="Interactive polygon map"></div>
<aside><h1>New York / source polygons</h1><p id="status">Loading verified boundary data…</p><p>Hover to highlight. Click a polygon for its attributes.</p><button id="fit">Fit source extent</button></aside>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const status=document.getElementById('status');
if(typeof L==='undefined'){status.textContent='Leaflet could not load. Internet access is required for this preview.';}else{
const map=L.map('map').setView([40.73,-73.99],11);
const tiles=L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',{attribution:'&copy; OpenStreetMap contributors &copy; CARTO',maxZoom:20}).addTo(map);
let layer;
fetch('__GEOJSON__').then(r=>{if(!r.ok)throw Error('GeoJSON unavailable');return r.json()}).then(data=>{
const style={color:'#111',weight:1,fillColor:'#b3cc03',fillOpacity:.18};
layer=L.geoJSON(data,{style,onEachFeature:(feature,shape)=>{
shape.on({mouseover:()=>shape.setStyle({weight:2,fillOpacity:.55}),mouseout:()=>layer.resetStyle(shape)});
const dl=document.createElement('dl');
for(const [key,value] of Object.entries(feature.properties||{})){
const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=key;dd.textContent=value===null?'Not supplied':String(value);dl.append(dt,dd);}
if(!dl.children.length)dl.textContent='Geometry only: attribute table was not supplied.';
shape.bindPopup(dl);
}}).addTo(map);
map.fitBounds(layer.getBounds(),{padding:[40,40]});status.textContent=data.features.length.toLocaleString()+' source polygons. Extent comes from the supplied data; this may be a subset of NYC.';
document.getElementById('fit').onclick=()=>map.fitBounds(layer.getBounds(),{padding:[40,40]});
}).catch(error=>{status.textContent='Could not load polygons. Serve the project over HTTP and check the GeoJSON path.';console.error(error);});}
</script></body></html>'''
    output.write_text(html.replace('__GEOJSON__', geojson_name), encoding='utf-8')


def convert(args):
    import geopandas as gpd
    import pyogrio
    from pyproj import CRS
    source = args.input.resolve()
    if not source.is_file():
        raise ValueError(f'Shapefile not found: {source}')
    with tempfile.TemporaryDirectory(prefix='soho-gis-') as folder:
        staged = stage_shapefile(source, Path(folder))
        sidecars = {suffix: staged.with_suffix(suffix).exists()
                    for suffix in ['.shp', '.shx', '.dbf', '.prj', '.cpg']}
        if not sidecars['.prj'] and not args.source_crs:
            raise ValueError('Missing .prj: provide the original projection file or pass '
                             '--source-crs with a verified CRS. No projection is assumed.')
        if not sidecars['.dbf'] and not args.allow_geometry_only:
            raise ValueError('Missing .dbf attribute table. Supply the companion files or '
                             'explicitly pass --allow-geometry-only for polygon geometry only.')
        old_option = pyogrio.get_gdal_config_option('SHAPE_RESTORE_SHX')
        try:
            pyogrio.set_gdal_config_options({'SHAPE_RESTORE_SHX': 'YES'})
            frame = gpd.read_file(staged, engine='pyogrio')
        finally:
            pyogrio.set_gdal_config_options({'SHAPE_RESTORE_SHX': old_option})
        if frame.empty:
            raise ValueError('The source contains no features.')
        input_count = len(frame)
        if frame.crs is None:
            frame = frame.set_crs(CRS.from_user_input(args.source_crs))
        elif args.source_crs and not frame.crs.equals(CRS.from_user_input(args.source_crs)):
            raise ValueError('--source-crs conflicts with the supplied .prj; refusing to override.')
        source_crs = frame.crs.to_string()
        if frame.geometry.isna().any() or frame.geometry.is_empty.any():
            raise ValueError('Source has missing or empty geometries; clean them explicitly first.')
        if not frame.geom_type.isin(['Polygon', 'MultiPolygon']).all():
            raise ValueError('Expected Polygon/MultiPolygon geometry.')
        invalid = int((~frame.geometry.is_valid).sum())
        if invalid:
            if not args.repair:
                raise ValueError(f'{invalid} invalid polygons. Inspect them or rerun with --repair.')
            frame.loc[~frame.geometry.is_valid, 'geometry'] = frame.loc[~frame.geometry.is_valid].buffer(0)
        frame = frame.to_crs('EPSG:4326')
        if args.bbox:
            west,south,east,north = args.bbox
            if not (-180<=west<east<=180 and -90<=south<north<=90):
                raise ValueError('Invalid WGS84 bbox; use west south east north.')
            frame = frame.cx[west:east, south:north].copy()
        if frame.empty:
            raise ValueError('No source polygons intersect the requested extent.')
        if args.simplify_meters < 0:
            raise ValueError('Simplification tolerance must be nonnegative.')
        if args.simplify_meters:
            # NYC UTM zone 18N: simplification in meters, never degrees.
            metric = frame.to_crs('EPSG:32618')
            metric.geometry = metric.geometry.simplify(args.simplify_meters, preserve_topology=True)
            frame = metric.to_crs('EPSG:4326')
        if frame.geometry.is_empty.any() or not frame.geometry.is_valid.all():
            raise ValueError('Processing produced empty/invalid polygons; output was not written.')
        bounds = [float(v) for v in frame.total_bounds]
        if not all(math.isfinite(v) for v in bounds):
            raise ValueError('Non-finite coordinates after transformation.')
        if not (-74.5<=bounds[0]<=bounds[2]<=-73.5 and 40.3<=bounds[1]<=bounds[3]<=41.1):
            raise ValueError(f'Transformed extent {bounds} is outside the NYC validation envelope. '
                             'Check the source CRS and dataset before proceeding.')
        output = args.output.resolve()
        if output.suffix.lower() not in {'.json', '.geojson'}:
            raise ValueError('Output must end in .geojson or .json')
        output.parent.mkdir(parents=True, exist_ok=True)
        payload = json.loads(frame.to_json(drop_id=True, na='null'))
        # No fabricated block identifiers: preserve only the attributes present.
        output.write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False), encoding='utf-8')
        metadata = {
            'source_filename': source.name,
            'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'sidecars_present_in_source': sidecars,
            'geometry_only': not sidecars['.dbf'], 'source_crs': source_crs,
            'source_crs_supplied_explicitly': bool(args.source_crs),
            'output_crs': 'EPSG:4326', 'source_features': input_count,
            'output_features': len(frame), 'output_bounds_wgs84': bounds,
            'fields': [c for c in frame.columns if c != frame.geometry.name],
            'simplification_meters': args.simplify_meters,
            'invalid_geometries_repaired': invalid,
            'bbox_selects_intersecting_features_without_clipping': args.bbox,
            'notes': ['Source extent is preserved: a subset is not expanded to citywide coverage.',
                      'Date and geography in a filename are not verified historical metadata.',
                      'Current or 2010 boundaries do not establish 1960s zoning or land use.'],
        }
        output.with_name(output.stem+'_metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
        write_preview(output.with_name(output.stem+'_map.html'), output.name)
        print(f'Exported {len(frame)} polygons to {output}; bounds: {bounds}')
        return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--output', type=Path, default=ROOT/'data/processed/nyc_blocks.geojson')
    parser.add_argument('--source-crs', help='Verified CRS, e.g. an EPSG code; never inferred from filename')
    parser.add_argument('--allow-geometry-only', action='store_true')
    parser.add_argument('--simplify-meters', type=float, default=0)
    parser.add_argument('--bbox', type=float, nargs=4, metavar=('WEST','SOUTH','EAST','NORTH'))
    parser.add_argument('--repair', action='store_true')
    args=parser.parse_args()
    try:
        convert(args)
    except (ValueError, OSError) as error:
        parser.exit(2, f'Cannot convert shapefile: {error}\n')


if __name__ == '__main__':
    main()
