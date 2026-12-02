import os
import sys
import csv
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
from seed_data import EMPLOYEE_NAMES
from pipeline.enrichment import CITY_STATE_MAP, CITY_HOTEL_MAP, COUNTRY_CURRENCY_MAP, FX_TO_INR_MAP

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATASETS_DIR = os.path.join(ROOT_DIR, "datasets")
BASE_RAW_CSV = os.path.join(ROOT_DIR, "backend", "data", "travel_raw_tickets.csv")

EXTRA_NAMES = [
    ("Aarav Kulkarni", "Global Technology", "Platform Engineering", "Staff Engineer", "Bengaluru", 210000.0),
    ("Bhavika Deshpande", "Finance & Actuarial", "Treasury", "Senior Analyst", "Mumbai", 185000.0),
    ("Chirag Malhotra", "Operations & Risk", "Vendor Risk", "Operations Lead", "Gurugram", 175000.0),
    ("Devika Menon", "Sales & Marketing", "Enterprise Growth", "Account Executive", "Delhi", 195000.0),
    ("Eshan Chatterjee", "Legal & Compliance", "Global Privacy", "Counsel", "Pune", 180000.0),
    ("Farhan Qureshi", "Human Resources", "Talent Mobility", "HR Specialist", "Hyderabad", 145000.0),
    ("Gauri Gokhale", "Global Technology", "Data Science", "Principal Scientist", "Bengaluru", 240000.0),
    ("Harshvardhan Joshi", "Finance & Actuarial", "FP&A", "Finance Manager", "Mumbai", 205000.0),
    ("Ishaan Subramanian", "Operations & Risk", "Business Resilience", "Risk Director", "Chennai", 220000.0),
    ("Jhanvi Kapoor", "Executive Leadership", "Corporate Strategy", "Director", "Bengaluru", 280000.0),
]

CORRIDORS = [
    ("Bengaluru", "India", "Mumbai", "India", "INR", 12500.0, "Train", "Corporate Cab", 2),
    ("Mumbai", "India", "Pune", "India", "INR", 4200.0, "Bus", "Corporate Cab", 2),
    ("Delhi", "India", "Bengaluru", "India", "INR", 14800.0, "Flight", "Metro / Rail", 3),
    ("Hyderabad", "India", "Chennai", "India", "INR", 6800.0, "Train", "Corporate Cab", 2),
    ("Bengaluru", "India", "Boston", "United States", "USD", 1450.0, "Flight", "Corporate Cab", 5),
    ("Mumbai", "India", "London", "United Kingdom", "GBP", 1100.0, "Flight", "Metro / Rail", 4),
    ("Delhi", "India", "Frankfurt", "Germany", "EUR", 950.0, "Flight", "Rental Car", 4),
    ("Bengaluru", "India", "Singapore", "Singapore", "SGD", 780.0, "Flight", "Corporate Cab", 3),
    ("Hyderabad", "India", "Dubai", "United Arab Emirates", "AED", 1650.0, "Flight", "Corporate Cab", 3),
    ("Mumbai", "India", "Tokyo", "Japan", "JPY", 115000.0, "Flight", "Metro / Rail", 5),
]

def build_employees(total_count: int, null_count: int):
    rows = []
    # Base pool of 100 employees from seed_data + deterministic extensions up to 150
    pool = []
    for i, item in enumerate(EMPLOYEE_NAMES):
        if len(pool) >= total_count:
            break
        pool.append((f"EMP-{1001+i}", item[0], item[1], item[2], item[3], item[4], item[5]))

    idx_offset = len(pool)
    while len(pool) < total_count:
        ex = EXTRA_NAMES[(idx_offset - len(EMPLOYEE_NAMES)) % len(EXTRA_NAMES)]
        num = 1001 + idx_offset
        pool.append((f"EMP-{num}", f"{ex[0]} {num}", ex[1], ex[2], ex[3], ex[4], ex[5]))
        idx_offset += 1

    # Assign exact `null_count` nulls at the tail of the list (preserving EMP-1001..EMP-1010 non-null)
    for i, (emp_id, name, bu, dept, desig, loc, allow) in enumerate(pool):
        if i >= total_count - null_count:
            allow_val = ""
        else:
            allow_val = float(allow if allow is not None else 180000.0)
        email = f"{name.lower().replace(' ', '.')}@travelintelligence.com"
        rows.append({
            "employee_id": emp_id,
            "employee_name": name,
            "email": email,
            "business_unit": bu,
            "business_group": bu,
            "department": dept,
            "designation": desig,
            "location": loc,
            "quarterly_allowance_inr": allow_val,
        })
    return rows

def enrich_ticket_row(r: dict, idx: int) -> dict:
    dest_country = (r.get("dest_country") or "India").strip()
    dest_city = (r.get("dest_city") or "Mumbai").strip()
    orig_country = (r.get("origin_country") or "India").strip()

    # Deterministic multi-modal assignment: Domestic short routes include Flight, Train, Bus; International = Flight
    if orig_country == "India" and dest_country == "India":
        modes = ["Flight", "Train", "Bus", "Flight", "Train"]
        t_mode = modes[idx % len(modes)]
    else:
        t_mode = "Flight"

    local_curr = COUNTRY_CURRENCY_MAP.get(dest_country, "INR")
    rate = FX_TO_INR_MAP.get(local_curr, 1.0)
    dest_state = CITY_STATE_MAP.get(dest_city, dest_country)
    hotel_name = CITY_HOTEL_MAP.get(dest_city, f"Executive Suites {dest_city}")
    transit_modes = ["Corporate Cab", "Metro / Rail", "Corporate Cab", "Airport Shuttle"]
    local_transit = transit_modes[idx % len(transit_modes)]
    nights = 2 + (idx % 4) if local_curr == "INR" else 3 + (idx % 4)

    cab_local = 2200.0 + (idx % 5) * 400.0 if local_curr == "INR" else (11000.0 if local_curr == "JPY" else 95.0 + (idx % 4) * 20.0)
    cab_inr = round(cab_local * rate, 2)
    per_night = 6000.0 + (idx % 4) * 1200.0 if local_curr == "INR" else (26000.0 if local_curr == "JPY" else 210.0 + (idx % 4) * 35.0)
    stay_local = round(per_night * nights, 2)
    stay_inr = round(stay_local * rate, 2)

    out = dict(r)
    out.update({
        "travel_mode": t_mode,
        "dest_state": dest_state,
        "local_transit_mode": local_transit,
        "cab_allowance_local": cab_local,
        "cab_allowance_inr": cab_inr,
        "hotel_name": hotel_name,
        "stay_nights": nights,
        "stay_allowance_local": stay_local,
        "stay_allowance_inr": stay_inr,
        "local_currency": local_curr,
    })
    return out

def main():
    base_df = pd.read_csv(BASE_RAW_CSV)
    base_records = base_df.to_dict(orient="records")

    specs = [
        ("dataset_1", 150, 5, 540),
        ("dataset_2", 100, 3, 490),
        ("dataset_3", 50, 2, 210),
    ]

    for ds_name, emp_cnt, null_cnt, ticket_cnt in specs:
        ds_dir = os.path.join(DATASETS_DIR, ds_name)
        os.makedirs(ds_dir, exist_ok=True)

        emps = build_employees(emp_cnt, null_cnt)
        emp_ids = [e["employee_id"] for e in emps]

        emp_path = os.path.join(ds_dir, "employees.csv")
        pd.DataFrame(emps).to_csv(emp_path, index=False)

        t_rows = []
        if ticket_cnt <= len(base_records):
            for i in range(ticket_cnt):
                r = dict(base_records[i])
                if r["employee_id"] not in emp_ids:
                    r["employee_id"] = emp_ids[i % len(emp_ids)]
                t_rows.append(enrich_ticket_row(r, i))
        else:
            for i, r in enumerate(base_records):
                t_rows.append(enrich_ticket_row(dict(r), i))
            extra_needed = ticket_cnt - len(base_records)
            for j in range(extra_needed):
                idx = len(base_records) + j
                c = CORRIDORS[j % len(CORRIDORS)]
                emp_id = emp_ids[(100 + j) % len(emp_ids)]
                month = 1 + (j % 12)
                day = 10 + (j % 15)
                t_date = f"2026-{month:02d}-{day:02d}"
                r_date = f"2026-{month:02d}-{day+c[8]:02d}"
                status = "ISSUED" if j % 4 != 0 else "CANCELLED"
                r = {
                    "ticket_id": f"TCK-{9001 + j}",
                    "trip_id": f"TRP-{901 + j}",
                    "employee_id": emp_id,
                    "issue_date": f"2026-{month:02d}-02",
                    "travel_date": t_date,
                    "return_date": r_date,
                    "origin_city": c[0],
                    "origin_country": c[1],
                    "dest_city": c[2],
                    "dest_country": c[3],
                    "ticket_status": status,
                    "amount": c[5],
                    "currency": c[4],
                    "booking_channel": ["Amadeus GDS", "Corporate Portal", "Uber for Business"][j % 3],
                    "cabin_class": "Economy" if c[6] != "Flight" or c[4] == "INR" else "Business",
                }
                enriched = enrich_ticket_row(r, idx)
                enriched["travel_mode"] = c[6]
                enriched["local_transit_mode"] = c[7]
                t_rows.append(enriched)

        tck_path = os.path.join(ds_dir, "tickets.csv")
        pd.DataFrame(t_rows).to_csv(tck_path, index=False)

        # Also update backend/data/travel_raw_tickets.csv from dataset_2 (490 rows) with new columns
        if ds_name == "dataset_2":
            pd.DataFrame(t_rows).to_csv(BASE_RAW_CSV, index=False)

        actual_nulls = sum(1 for e in emps if e["quarterly_allowance_inr"] == "")
        print(f"Generated {ds_name}: {len(emps)} employees ({actual_nulls} null allowances), {len(t_rows)} multi-modal tickets")

if __name__ == "__main__":
    main()
