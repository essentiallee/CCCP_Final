"""Build browser data from source-attributed research registers; no network access."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
OUT = ROOT / 'data' / 'processed'


def read_rows(filename):
    with (RAW / filename).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    evidence = read_rows('SoHo_Evidence_Register.csv')
    venues = read_rows('SoHo_Early_Venues_Geocoding_Register.csv')
    events = read_rows('policy_events.csv')
    ids = [row['event_id'] for row in events]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate policy-event IDs')
    if any(not row['source_pdf_page'] or not row['source'] for row in events):
        raise ValueError('Policy events require source and page references')
    for row in venues:
        for key in ('latitude', 'longitude'):
            row[key] = float(row[key]) if row[key].strip() else None
        if (row['latitude'] is None) != (row['longitude'] is None):
            raise ValueError('Coordinates must be a verified pair or both missing')
        if row['latitude'] is not None and row['coordinate_status'] != 'verified':
            raise ValueError('Nonblank coordinates require verified status')
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in [('evidence', evidence), ('early_venues', venues), ('policy_events', events)]:
        (OUT / f'{name}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(f'Built {len(evidence)} evidence observations, {len(venues)} venues, {len(events)} policy events.')


if __name__ == '__main__':
    main()
