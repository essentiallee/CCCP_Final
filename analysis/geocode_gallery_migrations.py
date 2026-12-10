"""Geocode verified historical addresses against current Census address ranges.

Coordinates are street-address interpolations, not surveyed historical entrances.
Cached responses permit reproducible processing without repeating network requests.
"""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ('paula-cooper', 'Paula Cooper', 1996, '155 Wooster Street', '534 West 21st Street',
     'https://www.paulacoopergallery.com/exhibitions/past/all/1996-1993'),
    ('sonnabend', 'Sonnabend', 2000, '420 West Broadway', '536 West 22nd Street',
     'https://www.sonnabendcollectionfoundation.org/about-who-we-are'),
]


def main():
    cache = ROOT / 'data/raw/gallery_geocodes'
    cache.mkdir(parents=True, exist_ok=True)
    cases = []
    for key, name, year, origin, destination, source in CASES:
        case = dict(id=key, name=name, year=year, source=source)
        for role, address in [('origin', origin), ('destination', destination)]:
            file = cache / f'{key}-{role}.json'
            if not file.exists():
                query = urlencode(dict(address=f'{address}, New York, NY',
                                       benchmark='Public_AR_Current', format='json'))
                with urlopen('https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?' + query, timeout=60) as response:
                    raw = json.load(response)
                file.write_text(json.dumps(raw, indent=2) + '\n')
            raw = json.loads(file.read_text())
            matches = raw['result']['addressMatches']
            if len(matches) != 1:
                raise ValueError(f'{address}: expected one match, got {len(matches)}')
            match = matches[0]
            x, y = match['coordinates']['x'], match['coordinates']['y']
            if not (-74.03 < x < -73.97 and 40.70 < y < 40.77):
                raise ValueError(f'{address}: outside study region')
            case[role] = dict(address=address, matched_address=match['matchedAddress'],
                              coordinates=[x, y], tiger_line=match['tigerLine'])
        cases.append(case)
    output = dict(provider='US Census Geocoder', crs='EPSG:4326',
                  benchmark='Public_AR_Current',
                  accuracy='Address-range interpolation on current TIGER streets; not a rooftop or surveyed historical entrance',
                  interpretation='Documented relocations; animation paths are illustrative, not travel routes', cases=cases)
    target = ROOT / 'data/processed/map/gallery_migrations.json'
    target.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
