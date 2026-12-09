"""Validate SoHo research CSVs and build data/processed JSON files.

Save in CCCP_Final/analysis/, then run:
    python3 analysis/process_soho_data.py
Or specify a project directory:
    python3 process_soho_data.py --project-root /path/to/CCCP_Final

Python standard library only. Raw observations and source qualifications are
preserved. Missing coordinates become null, never zero. No historical addresses,
migration paths, or causal relationships are inferred.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

SCHEMAS = {
    'evidence': ('SoHo_Evidence_Register.csv', {
        'source', 'source_pdf_page', 'period', 'geography', 'metric',
        'value_as_published', 'unit', 'spatial_status', 'qualification'}),
    'early_venues': ('SoHo_Early_Venues_Geocoding_Register.csv', {
        'latitude', 'longitude', 'coordinate_status'}),
    'policy_events': ('policy_events.csv', {
        'event_id', 'source', 'source_pdf_page'}),
}
MISSING = {'', '—', '–', '-', 'N/A', 'NA', 'null', 'None'}


def read_csv(path, required):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)):
            raise ValueError(f'{path.name}: duplicate column names')
        if not required.issubset(fields):
            raise ValueError(f'{path.name}: missing columns {sorted(required - set(fields))}')
        rows = []
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'{path.name}:{line}: wrong number of CSV cells')
            # Retain published strings, including ranges and missing observations.
            rows.append(row)
    return rows


def coordinate(value, low, high, label):
    if value.strip() in MISSING:
        return None
    try:
        result = float(value)
    except ValueError as error:
        raise ValueError(f'{label}: invalid coordinate {value!r}') from error
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f'{label}: coordinate outside [{low}, {high}]')
    return result


def validate(datasets):
    for line, row in enumerate(datasets['evidence'], 2):
        if any(not row[key].strip() for key in ('source', 'source_pdf_page', 'metric')):
            raise ValueError(f'Evidence line {line}: source, PDF page, and metric required')
    ids = set()
    for line, row in enumerate(datasets['policy_events'], 2):
        event_id = row['event_id'].strip()
        if not event_id or event_id in ids:
            raise ValueError(f'Policy line {line}: blank or duplicate event ID {event_id!r}')
        ids.add(event_id)
        if not row['source'].strip() or not row['source_pdf_page'].strip():
            raise ValueError(f'Policy line {line}: source and PDF page required')
    for line, row in enumerate(datasets['early_venues'], 2):
        lat = coordinate(row['latitude'], -90, 90, f'Venue line {line} latitude')
        lon = coordinate(row['longitude'], -180, 180, f'Venue line {line} longitude')
        if (lat is None) != (lon is None):
            raise ValueError(f'Venue line {line}: coordinates must be a pair')
        if lat is not None and row['coordinate_status'].strip() != 'verified':
            raise ValueError(f'Venue line {line}: coordinates require verified status')
        row['latitude'], row['longitude'] = lat, lon


def atomic_json(path, value):
    """Replace one output atomically, so readers never see a partial JSON file."""
    text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                         dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def process(project_root, output_dir=None):
    raw = project_root / 'data/raw'
    output = output_dir or project_root / 'data/processed'
    datasets, inputs = {}, {}
    # Read and validate every input before writing any output.
    for name, (filename, required) in SCHEMAS.items():
        path = raw / filename
        datasets[name] = read_csv(path, required)
        inputs[name] = {
            'filename': filename,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'rows': len(datasets[name]),
        }
    validate(datasets)
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in datasets.items():
        atomic_json(output / f'{name}.json', rows)
    manifest = {
        'schema_version': 1,
        'inputs': inputs,
        'outputs': [f'{name}.json' for name in datasets],
        'notes': [
            'Published evidence values remain strings; ranges are not reduced to point estimates.',
            'Missing coordinates are JSON null; coordinates require verified status.',
            'Aggregate gallery counts do not identify individual relocation or residential displacement.',
            'This processing step does not calculate the separate descriptive analysis metrics.',
        ],
    }
    atomic_json(output / 'processing_manifest.json', manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    manifest = process(args.project_root.resolve(), args.output_dir)
    for name, source in manifest['inputs'].items():
        print(f"{name}: {source['rows']} records")
    print(f"Saved processed JSON to {args.output_dir or args.project_root / 'data/processed'}")


if __name__ == '__main__':
    main()
