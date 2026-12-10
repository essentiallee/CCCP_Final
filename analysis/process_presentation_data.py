"""Build scoped presentation evidence from GIS_NEA and transcribed report figures.

Run from any directory: python3 analysis/process_presentation_data.py
Funding measures signed federal fiscal-year net obligations, not cash or survival.
Report observations retain their publication vintage; do not splice revised totals.
"""
import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/processed/presentation'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = json.loads((ROOT / 'data/raw/gis_nea_funding.json').read_text())
    rows = source['recipients']
    totals = {str(y): sum((Decimal(str(r[f'fy{y}'])) for r in rows), Decimal(0))
              for y in (2024, 2025)}
    for y in (2024, 2025):
        assert totals[str(y)] == Decimal(str(source['stats'][f'fy{y}']))
    change = totals['2025'] - totals['2024']
    output = {
        'source': 'https://github.com/essentiallee/GIS_NEA/blob/d41f9cf87d410caf4fddaec2b379948a539e2ccd/data/funding.json',
        'scope': 'GIS_NEA filtered NYC recipient scope; signed fiscal-year net obligations',
        'totals_usd': {k: str(v) for k, v in totals.items()},
        'change_usd': str(change),
        'change_percent': float(change / totals['2024'] * 100),
        'positive_recipients': {str(y): sum(Decimal(str(r[f'fy{y}'])) > 0 for r in rows) for y in (2024, 2025)},
        'declining_recipients': sum(r['fy2025'] < r['fy2024'] for r in rows),
        'limitations': ['Not the national NEA budget', 'No causal attribution to pandemic aid expiration',
                        'Not evidence of closures or adequacy of support', 'Unlocated recipients retained'],
    }
    (OUT / 'nea_summary.json').write_text(json.dumps(output, indent=2) + '\n')
    with (ROOT / 'data/raw/art_market_presentation.csv').open(newline='') as handle:
        market = list(csv.DictReader(handle))
    (OUT / 'art_market.json').write_text(json.dumps(market, indent=2) + '\n')
    annual_source = json.loads((ROOT / 'data/raw/gis_nea_annual_cents.json').read_text())
    years = []
    for year in range(2022, 2026):
        cents = sum(r['annual_cents'].get(str(year), 0) for r in annual_source['recipients'])
        years.append(dict(fiscal_year=year, net_cents=cents, net_usd=cents / 100))
    assert Decimal(str(years[2]['net_usd'])) == totals['2024']
    assert Decimal(str(years[3]['net_usd'])) == totals['2025']
    (OUT / 'nea_annual.json').write_text(json.dumps(dict(source=annual_source['source'],
        scope='Observed signed net obligations, not modeled support', years=years), indent=2) + '\n')
    print(json.dumps(output, indent=2))
    print(f'{len(market)} report observations written to {OUT}')


if __name__ == '__main__':
    main()
