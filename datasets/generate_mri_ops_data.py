#!/usr/bin/env python3
"""Generate the synthetic MRI operations dataset used by the MRI Ops Lab projects.

Every row is invented by this script. There are no real patients, scanners or
radiologists in it. The data is deliberately a little messy: duplicate rows,
mixed date formats, blank fields and a few impossible scan durations are baked
in so the cleaning and quality projects have something real to fix.

Run from the repository root:

    python datasets/generate_mri_ops_data.py

Writes six CSV files into ./data and prints a short summary.
"""

from __future__ import annotations

import csv
import datetime as dt
import random
from pathlib import Path
from statistics import median

SEED = 20251204
HERE = Path(__file__).resolve().parent
# Works whether the script sits in datasets/ or in the project root.
ROOT = HERE.parent if HERE.name == "datasets" else HERE
DATA = ROOT / "data"
START = dt.date(2025, 1, 1)
END = dt.date(2025, 12, 31)

SCANNERS = [
    ("SCN-01", "Northgate", "GE", "SIGNA Artist", "1.5", "2021-04-12"),
    ("SCN-02", "Northgate", "Siemens", "MAGNETOM Vida", "3.0", "2022-09-02"),
    ("SCN-03", "Northgate", "Philips", "Ingenia Elition", "3.0", "2023-01-20"),
    ("SCN-04", "Riverside", "Siemens", "MAGNETOM Altea", "1.5", "2020-11-05"),
    ("SCN-05", "Riverside", "GE", "SIGNA Premier", "3.0", "2024-02-14"),
    ("SCN-06", "Eastbrook", "Canon", "Vantage Galan", "3.0", "2022-06-30"),
    ("SCN-07", "Eastbrook", "Siemens", "MAGNETOM Sola", "1.5", "2019-03-18"),
    ("SCN-08", "Northgate", "Philips", "Ingenia", "1.5", "2018-08-27"),
]

# id, name, body region, sequence family, typical minutes, contrast, weight
PROTOCOLS = [
    ("PRT-01", "MRI Brain (standard)", "Neuro", "T1 / T2 / FLAIR", "35", "n", 20),
    ("PRT-02", "MRI Brain with contrast", "Neuro", "T1 + Gd", "45", "y", 12),
    ("PRT-03", "MRI Brain (epilepsy protocol)", "Neuro", "3D T1 / FLAIR", "55", "n", 5),
    ("PRT-04", "MRI Cervical Spine", "Spine", "T2 sagittal / axial", "30", "n", 10),
    ("PRT-05", "MRI Lumbar Spine", "Spine", "T2 sagittal / axial", "30", "n", 16),
    ("PRT-06", "MRI Whole Spine", "Spine", "T1 / T2 / STIR", "60", "n", 3),
    ("PRT-07", "MRI Knee", "MSK", "PD / T2 fat-sat", "30", "n", 9),
    ("PRT-08", "MRI Shoulder (arthrogram)", "MSK", "PD arthrogram", "35", "y", 5),
    ("PRT-09", "MRI Liver (dynamic contrast)", "Body", "T1 + Gd dynamic", "50", "y", 6),
    ("PRT-10", "MRCP", "Body", "T2 heavy 3D", "45", "n", 3),
    ("PRT-11", "MRI Pelvis", "Body", "T2 / T1", "40", "n", 4),
    ("PRT-12", "MRI Prostate", "Body", "T2 / DWI", "45", "n", 3),
    ("PRT-13", "MRA Head", "Vascular", "TOF", "40", "n", 4),
    ("PRT-14", "MRI Cardiac (cine)", "Cardiac", "SSFP cine", "60", "n", 2),
    ("PRT-15", "MRI TMJ", "MSK", "PD", "25", "n", 2),
]

RADIOLOGISTS = [
    ("RAD-01", "Neuroradiology", "2017-03-01"),
    ("RAD-02", "Neuroradiology", "2019-07-15"),
    ("RAD-03", "Neuroradiology", "2021-01-11"),
    ("RAD-04", "Musculoskeletal", "2018-05-22"),
    ("RAD-05", "Musculoskeletal", "2022-02-07"),
    ("RAD-06", "Abdominal", "2016-10-03"),
    ("RAD-07", "Abdominal", "2020-06-29"),
    ("RAD-08", "Cardiac", "2021-09-13"),
    ("RAD-09", "General", "2015-04-20"),
]

REGION_SUBSPECIALTY = {
    "Neuro": "Neuroradiology",
    "Spine": "Neuroradiology",
    "MSK": "Musculoskeletal",
    "Body": "Abdominal",
    "Vascular": "Neuroradiology",
    "Cardiac": "Cardiac",
}

REGION_VARIANTS = {
    "Neuro": ["Neuro", "neuro ", " NEURO"],
    "Spine": ["Spine", "spine "],
    "MSK": ["MSK", " msk", "Msk "],
    "Body": ["Body", "body", "BODY "],
    "Vascular": ["Vascular", "vascular "],
    "Cardiac": ["Cardiac", "cardiac"],
}

DOWNTIME_NOTES = [
    "helium compressor trip",
    "gradient coil fault",
    "patient table interlock",
    "rf amplifier over-temperature",
    "quench pipe pressure alarm",
    "head coil connector replaced",
    "chiller low flow alarm",
]


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def iso(value: dt.datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M") if value else ""


def uk(value: dt.datetime | None) -> str:
    return value.strftime("%d/%m/%Y %H:%M") if value else ""


def slots_for(day: dt.date) -> int:
    if day.weekday() <= 4:
        return random.choice([5, 5, 6, 6, 7, 7, 8])
    if day.weekday() == 5:
        return random.choice([1, 2, 2, 3])
    return random.choice([0, 0, 0, 1])


def write_csv(name: str, header: list[str], rows: list[list[str]]) -> None:
    path = DATA / name
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"  {name:<22} {len(rows):>5} rows")


def main() -> None:
    random.seed(SEED)
    DATA.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- bookings
    patients = [f"P{random.randint(100000, 999999)}" for _ in range(1300)]
    frequent = patients[:60]
    weights = [p[6] for p in PROTOCOLS]

    appointments: list[tuple[dt.datetime, str, tuple]] = []
    for offset in range((END - START).days + 1):
        day = START + dt.timedelta(days=offset)
        count = slots_for(day)
        pairs = [
            (scanner[0], hour, minute)
            for scanner in SCANNERS
            for hour in range(8, 18)
            for minute in (0, 15, 30, 45)
        ]
        random.shuffle(pairs)
        for scanner_id, hour, minute in pairs[:count]:
            protocol = random.choices(PROTOCOLS, weights=weights)[0]
            scheduled = dt.datetime.combine(day, dt.time(hour, minute))
            appointments.append((scheduled, scanner_id, protocol))
    appointments.sort(key=lambda row: row[0])

    # ------------------------------------------------------------------- scans
    scans: list[dict] = []
    for index, (scheduled, scanner_id, protocol) in enumerate(appointments, start=1001):
        protocol_minutes = int(protocol[4])
        status = random.choices(["completed", "cancelled", "no_show"], weights=[87, 7, 6])[0]
        started: dt.datetime | None = None
        ended: dt.datetime | None = None

        if status == "completed":
            started = scheduled + dt.timedelta(minutes=clamp(round(random.gauss(3, 9)), -6, 40))
            ended = started + dt.timedelta(minutes=max(10, protocol_minutes + round(random.gauss(2, 5))))
        elif status == "cancelled" and random.random() < 0.45:
            started = scheduled

        contrast = ""
        if random.random() >= 0.03:
            contrast = random.choice(["y", "Y", "yes"]) if protocol[5] == "y" else random.choice(["n", "N"])

        region = protocol[2]
        body_region = random.choice(REGION_VARIANTS[region]) if random.random() < 0.3 else region

        scans.append(
            {
                "scan_id": f"S{index:05d}",
                "scanner_id": scanner_id,
                "protocol_id": protocol[0],
                "patient_id": random.choice(frequent) if random.random() < 0.2 else random.choice(patients),
                "scheduled_at": scheduled,
                "started_at": started,
                "ended_at": ended,
                "status": status,
                "body_region": body_region,
                "contrast_used": contrast,
                "technologist_id": "" if random.random() < 0.04 else f"T-{random.randint(1, 24):02d}",
            }
        )

    # ------------------------------------------------- deliberate data quirks
    completed = [row for row in scans if row["status"] == "completed"]

    for row in random.sample(completed, 8):
        row["ended_at"] = row["started_at"] - dt.timedelta(minutes=random.randint(5, 18))

    for row in random.sample(scans, 10):
        row["scanner_id"] = ""

    duplicated = [dict(row) for row in random.sample(scans, 32)]
    scans.extend(duplicated)

    scan_rows = []
    for row in scans:
        scheduled = row["scheduled_at"]
        formatted = uk(scheduled) if random.random() < 0.12 else iso(scheduled)
        scan_rows.append(
            [
                row["scan_id"],
                row["scanner_id"],
                row["protocol_id"],
                row["patient_id"],
                formatted,
                iso(row["started_at"]),
                iso(row["ended_at"]),
                row["status"],
                row["body_region"],
                row["contrast_used"],
                row["technologist_id"],
            ]
        )

    # ----------------------------------------------------------------- reports
    report_rows = []
    turnaround_hours = []
    report_index = 1
    for row in completed:
        if row["ended_at"] <= row["started_at"]:
            continue  # these cannot be reported on until the duration is fixed
        if random.random() >= 0.94:
            continue  # still waiting on a report

        delay = random.lognormvariate(0.9, 0.85)
        reported_at = row["ended_at"] + dt.timedelta(hours=clamp(round(delay * 10) / 10, 0.2, 120))
        turnaround_hours.append((reported_at - row["ended_at"]).total_seconds() / 3600)

        wanted = REGION_SUBSPECIALTY.get(row["body_region"].strip().title(), "General")
        pool = [r for r in RADIOLOGISTS if r[1] == wanted] or RADIOLOGISTS
        radiologist = random.choice(pool) if random.random() < 0.8 else random.choice(RADIOLOGISTS)

        if row["protocol_id"] in ("PRT-09", "PRT-12", "PRT-14"):
            finding = random.choices(
                ["normal", "incidental", "follow_up", "urgent"], weights=[50, 25, 17, 8]
            )[0]
        else:
            finding = random.choices(
                ["normal", "incidental", "follow_up", "urgent"], weights=[62, 22, 11, 5]
            )[0]

        report_rows.append(
            [
                f"RPT-{report_index:05d}",
                row["scan_id"],
                radiologist[0],
                iso(reported_at),
                finding,
                str(random.randint(6, 50) if row["protocol_id"] in ("PRT-09", "PRT-12") else random.randint(6, 35)),
            ]
        )
        report_index += 1

    # -------------------------------------------------------- equipment events
    event_rows = []
    event_index = 1
    for scanner in SCANNERS:
        for _ in range(random.randint(4, 9)):
            kind = random.choices(
                ["planned_maintenance", "unscheduled_downtime", "calibration", "software_update"],
                weights=[45, 35, 15, 5],
            )[0]
            day = START + dt.timedelta(days=random.randint(0, (END - START).days))
            if kind == "planned_maintenance":
                started = dt.datetime.combine(day, dt.time(random.randint(18, 21), random.choice([0, 30])))
                minutes = random.randint(60, 240)
                note = "six-monthly planned service"
            elif kind == "unscheduled_downtime":
                started = dt.datetime.combine(day, dt.time(random.randint(0, 23), random.choice([0, 15, 30, 45])))
                minutes = random.randint(15, 300)
                note = random.choice(DOWNTIME_NOTES)
            elif kind == "calibration":
                started = dt.datetime.combine(day, dt.time(random.randint(7, 8), random.choice([0, 30])))
                minutes = random.randint(30, 90)
                note = "phantom scan and gradient calibration"
            else:
                started = dt.datetime.combine(day, dt.time(random.randint(19, 22), 0))
                minutes = random.randint(45, 120)
                note = "reconstruction pipeline update"

            event_rows.append(
                [
                    f"EVT-{event_index:04d}",
                    scanner[0],
                    kind,
                    iso(started),
                    iso(started + dt.timedelta(minutes=minutes)),
                    str(minutes),
                    note,
                ]
            )
            event_index += 1

    # -------------------------------------------------------------- write out
    print("Writing CSV files to", DATA)
    write_csv(
        "scanners.csv",
        ["scanner_id", "site", "manufacturer", "model", "field_strength_t", "install_date"],
        [list(row) for row in SCANNERS],
    )
    write_csv(
        "protocols.csv",
        ["protocol_id", "protocol_name", "body_region", "sequence_family", "typical_minutes", "contrast_required"],
        [list(row[:6]) for row in PROTOCOLS],
    )
    write_csv(
        "scans.csv",
        [
            "scan_id",
            "scanner_id",
            "protocol_id",
            "patient_id",
            "scheduled_at",
            "started_at",
            "ended_at",
            "status",
            "body_region",
            "contrast_used",
            "technologist_id",
        ],
        scan_rows,
    )
    write_csv(
        "reports.csv",
        ["report_id", "scan_id", "radiologist_id", "reported_at", "finding_category", "report_minutes"],
        report_rows,
    )
    write_csv(
        "radiologists.csv",
        ["radiologist_id", "subspecialty", "start_date"],
        [list(row) for row in RADIOLOGISTS],
    )
    write_csv(
        "equipment_events.csv",
        ["event_id", "scanner_id", "event_type", "started_at", "ended_at", "downtime_minutes", "notes"],
        event_rows,
    )

    # ----------------------------------------------------------------- summary
    unique = {row["scan_id"]: row for row in scans}
    status_counts = {status: 0 for status in ("completed", "cancelled", "no_show")}
    for row in unique.values():
        status_counts[row["status"]] += 1

    per_patient = {}
    for row in unique.values():
        per_patient[row["patient_id"]] = per_patient.get(row["patient_id"], 0) + 1

    monthly: dict[int, int] = {}
    for row in unique.values():
        if row["status"] == "completed":
            monthly[row["started_at"].month] = monthly.get(row["started_at"].month, 0) + 1

    protocol_counts: dict[str, int] = {}
    for row in unique.values():
        protocol_counts[row["protocol_id"]] = protocol_counts.get(row["protocol_id"], 0) + 1
    top_protocols = sorted(protocol_counts.items(), key=lambda item: -item[1])[:3]

    negative = sum(1 for row in unique.values() if row["started_at"] and row["ended_at"] and row["ended_at"] <= row["started_at"])

    print("\nSummary")
    print(f"  scan rows (with duplicates)   {len(scans)}")
    print(f"  distinct scan ids             {len(unique)}")
    print(f"  duplicate rows                {len(scans) - len(unique)}")
    print(f"  completed / cancelled / no-show  {status_counts['completed']} / {status_counts['cancelled']} / {status_counts['no_show']}")
    print(f"  blank scanner_id              {sum(1 for row in unique.values() if not row['scanner_id'])}")
    print(f"  impossible durations          {negative}")
    print(f"  distinct patients             {len(per_patient)}")
    print(f"  repeat patients (2+ scans)    {sum(1 for count in per_patient.values() if count > 1)}")
    print(f"  completed scans per month     min {min(monthly.values())} in month {min(monthly, key=monthly.get)}, max {max(monthly.values())} in month {max(monthly, key=monthly.get)}")
    print(f"  top protocols                 {', '.join(f'{pid} ({count})' for pid, count in top_protocols)}")
    print(f"  reports written               {len(report_rows)}")
    print(f"  median report turnaround      {median(turnaround_hours):.2f} hours")
    print(f"  equipment events              {len(event_rows)}")


if __name__ == "__main__":
    main()
