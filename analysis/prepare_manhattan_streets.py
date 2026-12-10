"""Download complete NYC DCP LION centerlines for the SoHo–Chelsea extent."""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
SERVICE='https://services5.arcgis.com/GfwWNkhOj9bNBqoJ/ArcGIS/rest/services/LION/FeatureServer/0/query'
def main():
    features=[]; offset=0
    while True:
        target=ROOT/f'data/raw/lion_page_{offset}.geojson'
        if not target.exists():
            params=dict(where='1=1',geometry='-74.02,40.71,-73.985,40.755',geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',outFields='Street,FeatureTyp',outSR=4326,f='geojson',resultRecordCount=2000,resultOffset=offset)
            with urlopen(SERVICE+'?'+urlencode(params),timeout=60) as response: data=json.load(response)
            if 'error' in data:raise ValueError(data['error'])
            target.write_text(json.dumps(data))
        data=json.loads(target.read_text());features.extend(data['features'])
        if not data.get('properties',{}).get('exceededTransferLimit'):break
        if not data['features']:raise ValueError('Pagination did not advance')
        offset+=len(data['features'])
    streets=[f for f in features if f['properties']['FeatureTyp']=='0']
    output=dict(type='FeatureCollection',features=streets)
    (ROOT/'data/processed/map/manhattan_streets.geojson').write_text(json.dumps(output))
    (ROOT/'data/processed/map/street_sources.json').write_text(json.dumps(dict(source=SERVICE,provider='NYC DCP LION',crs='EPSG:4326',extent=[-74.02,40.71,-73.985,40.755],records_downloaded=len(features),street_segments=len(streets),pagination_complete=True,historical=False),indent=2))
    print(f'{len(features)} complete records; {len(streets)} street segments')
if __name__=='__main__':main()
