"""Export the MRI warehouse as a star schema of CSVs for Power BI.

Run after the pipeline has built warehouse.duckdb:

    python powerbi/export_model.py

Writes seven files into powerbi/exports/:
three dimensions, three fact tables and a date table.
"""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
WAREHOUSE = ROOT / "warehouse.duckdb"
EXPORTS = ROOT / "powerbi" / "exports"

QUERIES = {
    "dim_date": """
        SELECT
          CAST(generate_series AS DATE) AS date,
          EXTRACT(year FROM generate_series) AS year,
          EXTRACT(month FROM generate_series) AS month_number,
          strftime(generate_series, '%b') AS month_name,
          date_trunc('month', generate_series) AS month_start,
          dayname(generate_series) AS weekday,
          EXTRACT(isodow FROM generate_series) >= 6 AS is_weekend
        FROM generate_series(DATE '2025-01-01', DATE '2025-12-31', INTERVAL 1 DAY)
        ORDER BY date
    """,
    "dim_scanner": """
        SELECT
          scanner_id,
          site,
          manufacturer,
          model,
          field_strength_t,
          install_date
        FROM stg_scanners
        ORDER BY scanner_id
    """,
    "dim_protocol": """
        SELECT
          protocol_id,
          protocol_name,
          body_region,
          sequence_family,
          typical_minutes,
          contrast_required
        FROM stg_protocols
        ORDER BY protocol_id
    """,
    "dim_radiologist": """
        SELECT
          radiologist_id,
          subspecialty,
          CAST(start_date AS DATE) AS start_date
        FROM raw_radiologists
        ORDER BY radiologist_id
    """,
    "fact_scans": """
        SELECT
          s.scan_id,
          s.scanner_id,
          s.protocol_id,
          s.patient_id,
          CAST(s.started_at AS DATE) AS scan_date,
          s.scheduled_at,
          s.started_at,
          s.ended_at,
          s.status,
          s.body_region,
          s.contrast_used,
          CASE
            WHEN s.ended_at > s.started_at
            THEN ROUND(date_diff('minute', s.started_at, s.ended_at), 1)
          END AS duration_minutes,
          CASE WHEN r.scan_id IS NOT NULL THEN TRUE ELSE FALSE END AS has_report
        FROM stg_scans s
        LEFT JOIN stg_reports r USING (scan_id)
        ORDER BY s.scan_id
    """,
    "fact_reports": """
        SELECT
          r.report_id,
          r.scan_id,
          s.scanner_id,
          s.protocol_id,
          r.radiologist_id,
          CAST(s.started_at AS DATE) AS scan_date,
          CAST(r.reported_at AS DATE) AS report_date,
          r.reported_at,
          r.finding_category,
          r.report_minutes,
          ROUND(date_diff('minute', s.ended_at, r.reported_at), 1) AS turnaround_minutes
        FROM stg_reports r
        JOIN stg_scans s USING (scan_id)
        WHERE s.ended_at > s.started_at
        ORDER BY r.report_id
    """,
    "fact_equipment_events": """
        SELECT
          event_id,
          scanner_id,
          CAST(started_at AS DATE) AS event_date,
          started_at,
          ended_at,
          event_type,
          downtime_minutes,
          notes
        FROM stg_equipment_events
        ORDER BY event_id
    """,
}


def main() -> None:
    EXPORTS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE))

    for name, query in QUERIES.items():
        rows = con.execute(f"SELECT COUNT(*) FROM ({query})").fetchone()[0]
        path = (EXPORTS / f"{name}.csv").as_posix()
        con.execute(f"COPY ({query}) TO '{path}' (HEADER, DELIMITER ',')")
        print(f"{name}.csv: {rows} rows")


if __name__ == "__main__":
    main()
