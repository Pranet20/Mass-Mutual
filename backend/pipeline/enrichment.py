import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database.models import SessionLocal, CleansedTicket, EmployeeMaster, CountryReference

COUNTRY_ISO_MAP = {
    "India": "IN",
    "United States": "US",
    "United Kingdom": "GB",
    "Singapore": "SG",
    "Germany": "DE",
    "United Arab Emirates": "AE",
    "Japan": "JP",
    "Australia": "AU",
    "Canada": "CA",
    "Switzerland": "CH"
}

COUNTRY_CURRENCY_MAP = {
    "India": "INR",
    "United States": "USD",
    "United Kingdom": "GBP",
    "Singapore": "SGD",
    "Germany": "EUR",
    "United Arab Emirates": "AED",
    "Japan": "JPY",
    "Australia": "AUD",
    "Canada": "CAD",
    "Switzerland": "CHF"
}

CITY_STATE_MAP = {
    "Bengaluru": "Karnataka",
    "Mumbai": "Maharashtra",
    "Delhi": "Delhi NCR",
    "Hyderabad": "Telangana",
    "Pune": "Maharashtra",
    "Chennai": "Tamil Nadu",
    "Boston": "Massachusetts",
    "New York": "New York",
    "San Francisco": "California",
    "Chicago": "Illinois",
    "London": "England",
    "Frankfurt": "Hesse",
    "Munich": "Bavaria",
    "Singapore": "Central Singapore",
    "Dubai": "Dubai",
    "Tokyo": "Tokyo",
    "Sydney": "New South Wales",
    "Toronto": "Ontario",
    "Zurich": "Zurich"
}

CITY_HOTEL_MAP = {
    "Bengaluru": "ITC Gardenia Bengaluru",
    "Mumbai": "Taj Lands End Mumbai",
    "Delhi": "The Oberoi New Delhi",
    "Hyderabad": "Park Hyatt Hyderabad",
    "Pune": "JW Marriott Pune",
    "Chennai": "ITC Grand Chola Chennai",
    "Boston": "Marriott Copley Place Boston",
    "New York": "Hilton Midtown New York",
    "San Francisco": "Fairmont San Francisco",
    "London": "Hilton London Paddington",
    "Frankfurt": "Steigenberger Frankfurter Hof",
    "Singapore": "Marina Bay Sands Singapore",
    "Dubai": "JW Marriott Marquis Dubai",
    "Tokyo": "Park Hyatt Tokyo",
    "Sydney": "Four Seasons Sydney",
    "Toronto": "Fairmont Royal York Toronto",
    "Zurich": "Baur au Lac Zurich"
}

FX_TO_INR_MAP = {
    "INR": 1.0, "USD": 85.0, "GBP": 108.0, "EUR": 92.0,
    "CHF": 95.0, "CAD": 62.0, "SGD": 63.0, "AED": 23.0,
    "JPY": 0.57, "AUD": 55.0
}

def _derive_visitation_details(t):
    dest_country = (t.dest_country or "India").strip()
    dest_city = (t.dest_city or "").strip()
    local_curr = (getattr(t, "local_currency", None) or "").strip().upper()
    if not local_curr or local_curr not in FX_TO_INR_MAP:
        local_curr = COUNTRY_CURRENCY_MAP.get(dest_country, "INR")

    dest_state = (getattr(t, "dest_state", None) or "").strip() or CITY_STATE_MAP.get(dest_city, dest_country)
    hotel_name = (getattr(t, "hotel_name", None) or "").strip() or CITY_HOTEL_MAP.get(dest_city, f"Executive Suites {dest_city or dest_country}")

    travel_mode = (getattr(t, "travel_mode", None) or "").strip()
    if not travel_mode:
        travel_mode = "Flight"

    local_transit = (getattr(t, "local_transit_mode", None) or "").strip() or "Corporate Cab"

    nights = int(getattr(t, "stay_nights", 0) or 0)
    if nights <= 0:
        nights = 3 if local_curr == "INR" else 5

    rate = FX_TO_INR_MAP.get(local_curr, 1.0)
    cab_local = float(getattr(t, "cab_allowance_local", 0.0) or 0.0)
    cab_inr = float(getattr(t, "cab_allowance_inr", 0.0) or 0.0)
    if cab_local == 0.0 and cab_inr == 0.0:
        cab_local = 2500.0 if local_curr == "INR" else (12000.0 if local_curr == "JPY" else 120.0)
        cab_inr = round(cab_local * rate, 2)
    elif cab_inr == 0.0:
        cab_inr = round(cab_local * rate, 2)
    elif cab_local == 0.0:
        cab_local = round(cab_inr / rate, 2)

    stay_local = float(getattr(t, "stay_allowance_local", 0.0) or 0.0)
    stay_inr = float(getattr(t, "stay_allowance_inr", 0.0) or 0.0)
    if stay_local == 0.0 and stay_inr == 0.0:
        per_night_local = 6500.0 if local_curr == "INR" else (28000.0 if local_curr == "JPY" else 240.0)
        stay_local = round(per_night_local * nights, 2)
        stay_inr = round(stay_local * rate, 2)
    elif stay_inr == 0.0:
        stay_inr = round(stay_local * rate, 2)
    elif stay_local == 0.0:
        stay_local = round(stay_inr / rate, 2)

    return {
        "travel_mode": travel_mode,
        "dest_state": dest_state,
        "local_transit_mode": local_transit,
        "cab_allowance_inr": cab_inr,
        "cab_allowance_local": cab_local,
        "hotel_name": hotel_name,
        "stay_nights": nights,
        "stay_allowance_inr": stay_inr,
        "stay_allowance_local": stay_local,
        "local_currency": local_curr,
    }

def enrich_ticket_data(batch_id: str = None, *, session=None) -> list:
    """
    SCD Type-2 Temporal Enrichment:
    Enriches travel tickets with EmployeeMaster attributes based on travel_date fitting
    within effective_start_date and effective_end_date boundaries.
    """
    if session is None:
        with SessionLocal.begin() as owned:
            return enrich_ticket_data(batch_id, session=owned)
    query = session.query(CleansedTicket)
    if batch_id:
        query = query.filter_by(batch_id=batch_id)
        
    cleansed_tickets = query.all()
    all_employees = session.query(EmployeeMaster).all()
    country_db_map = {c.country_name.lower(): c.country_code for c in session.query(CountryReference).all()}
    
    enriched_records = []
    
    for t in cleansed_tickets:
        emp_id = t.employee_id
        t_date = t.travel_date or "2026-01-01"
        
        # Strict SCD Type-2 Temporal Lookup: Find active employee version during travel date
        matching_emp = None
        for e in all_employees:
            if e.employee_id == emp_id:
                start_dt = e.effective_start_date or "1900-01-01"
                end_dt = e.effective_end_date or "9999-12-31"
                if start_dt <= t_date <= end_dt:
                    matching_emp = e
                    break
        
        # Enterprise SCD-2 Rule: Never silently fall back to current employee
        # record if the ticket falls outside the governed temporal window.
        if matching_emp:
            emp_name = matching_emp.employee_name
            bu = matching_emp.business_unit
            bg = getattr(matching_emp, "business_group", None) or matching_emp.business_unit
            dept = matching_emp.department
        else:
            emp_name = f"Unresolved ({emp_id})"
            bu = "Unresolved Temporal BU"
            bg = "Unresolved Temporal BU"
            dept = "Unresolved Temporal Dept"
        
        orig_country_clean = t.origin_country.lower().strip() if t.origin_country else ""
        dest_country_clean = t.dest_country.lower().strip() if t.dest_country else ""
        
        orig_iso = country_db_map.get(orig_country_clean, COUNTRY_ISO_MAP.get(t.origin_country, "XX"))
        dest_iso = country_db_map.get(dest_country_clean, COUNTRY_ISO_MAP.get(t.dest_country, "XX"))
        vis = _derive_visitation_details(t)
        
        enriched_records.append({
            "ticket_id": t.ticket_id,
            "trip_id": t.trip_id,
            "batch_id": t.batch_id,
            "employee_id": t.employee_id,
            "employee_name": emp_name,
            "business_unit": bu,
            "business_group": bg,
            "department": dept,
            "issue_date": t.issue_date,
            "travel_date": t.travel_date,
            "return_date": t.return_date,
            "origin_city": t.origin_city,
            "origin_country": t.origin_country,
            "dest_city": t.dest_city,
            "dest_country": t.dest_country,
            "origin_iso": orig_iso,
            "dest_iso": dest_iso,
            "ticket_status": t.ticket_status,
            "amount_original": getattr(t, "amount_original", t.amount_inr),
            "currency": getattr(t, "currency", "INR"),
            "fx_rate": getattr(t, "fx_rate", 1.0),
            "amount_inr": t.amount_inr,
            "fx_rate_date": getattr(t, "fx_rate_date", "2026-01-01"),
            "fx_source": getattr(t, "fx_source", "Approved Corporate Finance FX Source"),
            "booking_channel": t.booking_channel,
            "cabin_class": t.cabin_class,
            **vis,
            "is_duplicate": t.is_duplicate,
            "record_hash": t.record_hash,
            "source_file": t.source_file
        })
        
    return enriched_records

if __name__ == "__main__":
    records = enrich_ticket_data()
    print(f"Enriched {len(records)} records using SCD Type-2 Temporal Matching.")
