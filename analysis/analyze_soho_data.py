"""Reproduce descriptive calculations in docs/data_analysis.md.

Run with Python 3, without extra packages or network access:
    python3 analysis/analyze_soho_data.py

Inputs are attributed secondary-source extractions, not a census. Raw files
are never modified. Percent changes are signed; a negative value is a decline.
No causal effects, individual migration paths, or missing coordinates are inferred.
"""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/raw/SoHo_Evidence_Register.csv"
DEFAULT_OUTPUT = ROOT / "data/processed/analysis"


def read_evidence(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"source", "source_pdf_page", "metric", "period",
                    "geography", "value_as_published", "unit", "qualification"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Evidence register is missing required columns")
        return [dict(row, csv_line=line) for line, row in enumerate(reader, 2)]


def number(row):
    """Parse exact numeric observations; never convert missing/range text to zero."""
    value = float(row["value_as_published"])
    if not math.isfinite(value):
        raise ValueError(f"Non-finite value at CSV line {row['csv_line']}")
    return value


def analyze(rows):
    results = []
    warnings = []

    def select(source, metric, period=None, geography=None, page=None):
        matches = [r for r in rows if r["source"] == source
                   and r["metric"] == metric
                   and (period is None or r["period"] == period)
                   and (geography is None or r["geography"] == geography)
                   and (page is None or r["source_pdf_page"] == page)]
        if len(matches) != 1:
            raise ValueError(f"Expected one observation for {source}/{metric}/"
                             f"{period}/{geography}/{page}; found {len(matches)}")
        if not matches[0]["source_pdf_page"]:
            raise ValueError("Selected observation lacks a PDF page locator")
        return matches[0]

    def calculate(label, a, b, operation, note):
        x, y = number(a), number(b)
        if operation == "change":
            if x <= 0:
                raise ValueError("Percent change requires a positive starting value")
            value, formula, unit = (y / x - 1) * 100, "(end / start - 1) * 100", "%"
        else:
            if y <= 0:
                raise ValueError("Ratio requires a positive denominator")
            value = x / y * (100 if operation == "share" else 1)
            formula = "numerator / denominator" + (" * 100" if operation == "share" else "")
            unit = "%" if operation == "share" else "multiple"
        results.append({"metric": label, "value": value, "unit": unit,
                        "formula": formula, "inputs": [a, b], "note": note})

    # Source P: administrative denominators and individual rent examples.
    p = lambda metric: select("P", metric)
    calculate("1971 example loft rent change", p("2500_sqft_loft_monthly_rent_start"),
              p("2500_sqft_loft_monthly_rent_end"), "change",
              "One nominal example within 1971; not a representative rental index.")
    for label, numerator, denominator in [
        ("1971 certified artists", "certified_artists", "artists_certification_denominator"),
        ("1972 certified residents", "certified_residents", "certification_resident_denominator"),
        ("1977 residential conversion share", "residentially_converted", "industrial_buildings"),
        ("1977 legal share of conversions", "legal_conversions", "residentially_converted"),
        ("1977 J-51 share of conversions", "J51_beneficiaries", "residentially_converted"),
    ]:
        calculate(label, p(numerator), p(denominator), "share",
                  "Keep the stated population and date; certification denominators differ.")
    artists = select("S", "estimated_loft_units_Artists")
    total = select("S", "estimated_loft_units_Total")
    calculate("1983 estimated artist loft-unit share", artists, total, "share",
              "Estimated loft units, not residents or a longitudinal retention rate.")

    # Source M: restrict selections to tables, excluding conflicting prose values.
    def m(metric, year, area, page):
        return select("M", metric, str(year), area, page)

    for area in ["SoHo", "Chelsea", "Combined"]:
        calculate(f"{area} gallery count change 1995–2007",
                  m("gallery_count", 1995, area, "8 table 1"),
                  m("gallery_count", 2007, area, "8 table 1"), "change",
                  "Net change in listed galleries; does not identify movers or residential displacement.")
    for metric, page in [("ground_rent", "10 table 2"), ("upper_rent", "11 table 3")]:
        calculate(f"2007 SoHo/Chelsea {metric} ratio",
                  m(metric, 2007, "SoHo", page), m(metric, 2007, "Chelsea", page),
                  "ratio", "Nominal commercial rents; SoHo upper floor uses an office-market proxy.")
    calculate("Mean auction sale change 1990–1995",
              m("mean_art_sale", 1990, "Auction proxy", "10 table 2"),
              m("mean_art_sale", 1995, "Auction proxy", "10 table 2"), "change",
              "Auction proxy for recent works; not artist income or gallery revenue.")
    calculate("SoHo ground rent change 1990–1995",
              m("ground_rent", 1990, "SoHo", "10 table 2"),
              m("ground_rent", 1995, "SoHo", "10 table 2"), "change",
              "Nominal dollars per square foot per year.")

    affordability = []
    for year in [1995, 2000, 2005, 2007]:
        for area in ["SoHo", "Chelsea"]:
            for floor, page in [("ground", "10 table 2"), ("upper", "11 table 3")]:
                rent = m(f"{floor}_rent", year, area, page)
                for basis in ["mean", "median"]:
                    sale = m(f"{basis}_art_sale", year, "Auction proxy", "10 table 2")
                    published = m(f"{floor}_{basis}_affordability", year, area, page)
                    # Scale matches approximately the published ratio convention.
                    # It is a comparative index, not a dimensionless profit margin.
                    recalculated = number(sale) / (100 * number(rent))
                    affordability.append({"year": year, "geography": area,
                        "floor": floor, "basis": basis, "published": number(published),
                        "recalculated": recalculated,
                        "difference": recalculated - number(published),
                        "formula": "auction sale price / (100 * annual rent per sq ft)",
                        "inputs": [sale, rent, published]})
    for basis in ["mean", "median"]:
        subset = [r for r in affordability if r["geography"] == "SoHo"
                  and r["floor"] == "ground" and r["basis"] == basis]
        start = next(r for r in subset if r["year"] == 1995)
        end = next(r for r in subset if r["year"] == 2007)
        results.append({"metric": f"SoHo ground {basis} affordability change 1995–2007",
            "value": (end["recalculated"] / start["recalculated"] - 1) * 100,
            "unit": "%", "formula": "(recalculated end / recalculated start - 1) * 100",
            "inputs": start["inputs"] + end["inputs"],
            "note": "Analyst calculation from rounded table inputs; not the published ratio change or a profit estimate."})

    # Check the reproduced S table without silently correcting its errors.
    for group in ["Artists", "Others", "Total"]:
        cohort = [r for r in rows if r["source"] == "S"
                  and r["metric"].startswith("arrival_cohort_")
                  and r["metric"].endswith("_" + group)]
        missing = [r for r in cohort if r["value_as_published"] in {"", "—", "-"}]
        subtotal = sum(number(r) for r in cohort if r not in missing)
        warnings.append(f"S residence table {group}: numeric subtotal {subtotal:g}%; "
                        f"{len(missing)} missing cells retained. Expected complete total: 100%.")
    warnings += ["S 1969–73 combined cohort is printed as 28%, above both subgroup shares (20% and 14%).",
                 "M table/prose/appendix rent discrepancies are retained; calculations select table rows explicitly.",
                 "Different survey, ZIP-code, zoning, and historic-district boundaries are not interchangeable.",
                 "All monetary comparisons are nominal; no inflation adjustment or causal estimate is applied."]
    return results, affordability, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    rows = read_evidence(args.input)
    metrics, affordability, warnings = analyze(rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    payload = {"input": args.input.name, "metrics": metrics,
               "affordability": affordability, "quality_notes": warnings}
    (args.output_dir / "analysis_results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    with (args.output_dir / "summary_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["metric", "value", "unit", "formula", "note"])
        writer.writeheader()
        writer.writerows({k: r[k] for k in writer.fieldnames} for r in metrics)
    report = ["# Reproducible SoHo descriptive analysis", "",
              "Generated by `analysis/analyze_soho_data.py` from the attributed evidence register.",
              "", "| Metric | Result | Interpretation |", "|---|---:|---|"]
    report += [f"| {r['metric']} | {r['value']:.2f} {r['unit']} | {r['note']} |" for r in metrics]
    report += ["", "## Data-quality notes", ""] + [f"- {w}" for w in warnings]
    report += ["", "Exact inputs, CSV line numbers, source PDF pages, and published versus recalculated ratios are in `analysis_results.json`."]
    (args.output_dir / "analysis_summary.md").write_text("\n".join(report) + "\n")
    print(f"Analyzed {len(rows)} observations: {len(metrics)} metrics, "
          f"{len(affordability)} affordability comparisons. Outputs: {args.output_dir}")


if __name__ == "__main__":
    main()
