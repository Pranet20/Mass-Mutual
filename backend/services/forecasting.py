import datetime
from typing import Optional
from database.models import SessionLocal, FactTravelTicket


def _parse_ymd(val):
    if not val:
        return None
    s = str(val).strip()[:10]
    try:
        return datetime.date.fromisoformat(s)
    except Exception:
        return None


def _linear_slope_growth(monthly_totals: dict) -> float:
    """Computes a bounded QoQ growth rate from historical monthly flown spend."""
    if len(monthly_totals) < 2:
        return 0.12
    months_sorted = sorted(monthly_totals.keys())
    vals = [monthly_totals[m] for m in months_sorted]
    n = len(vals)
    x_mean = (n - 1) / 2.0
    y_mean = sum(vals) / n if n > 0 else 0.0
    if y_mean <= 0:
        return 0.12
    num = sum((i - x_mean) * (vals[i] - y_mean) for i in range(n))
    den = sum((i - x_mean) ** 2 for i in range(n))
    slope = (num / den) if den > 0 else 0.0
    # Quarterly growth implied by 3 months of linear slope, bounded sensibly [4%, 22%]
    qoq_rate = (slope * 3.0) / y_mean
    return max(0.04, min(0.22, round(qoq_rate, 4)))


def get_spend_forecasting(
    target_year: Optional[int] = None,
    target_quarter: str = "ALL",
    policy_shift_pct: float = 18.0,
):
    """
    Future-only Multi-Year / Multi-Quarter Trend-Based Spend Projections,
    Cancelled Ticket Refund Recovery, and Advance Booking Leakage Savings.
    """
    today = datetime.date.today()
    current_year = today.year
    current_quarter = (today.month - 1) // 3 + 1

    if target_year is None:
        target_year = current_year + 1

    if target_year < current_year:
        raise ValueError(f"Past year {target_year} cannot be forecasted. Select {current_year} or later.")

    tq = (target_quarter or "ALL").upper()
    if target_year == current_year and tq in ("Q1", "Q2", "Q3", "Q4"):
        q_num = int(tq[1])
        if q_num < current_quarter:
            raise ValueError(f"{tq} {target_year} is in the past. Only current/future quarters can be predicted.")

    session = SessionLocal()
    try:
        results = session.query(
            FactTravelTicket.ticket_id,
            FactTravelTicket.employee_id,
            FactTravelTicket.employee_name,
            FactTravelTicket.business_unit,
            FactTravelTicket.amount_inr,
            FactTravelTicket.travelled_flag,
            FactTravelTicket.issue_date,
            FactTravelTicket.travel_date,
            FactTravelTicket.origin_city,
            FactTravelTicket.dest_city,
            FactTravelTicket.dest_country,
            FactTravelTicket.booking_channel,
            FactTravelTicket.cabin_class,
        ).all()
    finally:
        session.close()

    bu_totals = {}
    monthly_totals = {}
    quarter_totals = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
    total_spend = 0.0

    cancelled_legs = 0
    recoverable_credit_inr = 0.0
    cancelled_by_bu = {}
    cancelled_tickets_list = []

    last_minute_count = 0
    last_minute_spend_inr = 0.0
    standard_count = 0
    standard_spend_inr = 0.0
    early_saver_count = 0
    early_saver_spend_inr = 0.0
    lead_days_sum = 0
    lead_days_n = 0
    last_minute_tickets_list = []

    for (
        t_id, e_id, e_name, bu, amt, flag, issue_dt, travel_dt,
        orig_c, dest_c, dest_country, channel, cabin
    ) in results:
        amt_flt = float(amt or 0.0)
        bu_name = bu or "General"
        route_str = f"{orig_c or ''} -> {dest_c or ''}, {dest_country or ''}".strip(", ")

        if flag == "Y":
            bu_totals[bu_name] = bu_totals.get(bu_name, 0.0) + amt_flt
            total_spend += amt_flt

            d_travel = _parse_ymd(travel_dt)
            if d_travel:
                m_key = f"{d_travel.year:04d}-{d_travel.month:02d}"
                monthly_totals[m_key] = monthly_totals.get(m_key, 0.0) + amt_flt
                q_idx = (d_travel.month - 1) // 3 + 1
                quarter_totals[q_idx] += amt_flt

            d_issue = _parse_ymd(issue_dt)
            if d_issue and d_travel:
                lead = max(0, (d_travel - d_issue).days)
                lead_days_sum += lead
                lead_days_n += 1
                if lead < 7:
                    last_minute_count += 1
                    last_minute_spend_inr += amt_flt
                    last_minute_tickets_list.append({
                        "ticket_id": t_id,
                        "employee_id": e_id,
                        "employee_name": e_name,
                        "business_unit": bu_name,
                        "route": route_str,
                        "lead_days": lead,
                        "cabin_class": cabin or "Economy",
                        "amount_inr": round(amt_flt, 2),
                    })
                elif lead < 21:
                    standard_count += 1
                    standard_spend_inr += amt_flt
                else:
                    early_saver_count += 1
                    early_saver_spend_inr += amt_flt
        elif flag == "N":
            cancelled_legs += 1
            recoverable_credit_inr += amt_flt
            cancelled_by_bu[bu_name] = cancelled_by_bu.get(bu_name, 0.0) + amt_flt
            cancelled_tickets_list.append({
                "ticket_id": t_id,
                "employee_id": e_id,
                "employee_name": e_name,
                "business_unit": bu_name,
                "route": route_str,
                "booking_channel": channel or "Corporate Portal",
                "travel_date": str(travel_dt or ""),
                "amount_inr": round(amt_flt, 2),
            })

    learned_qoq_rate = _linear_slope_growth(monthly_totals)
    # Learned quarterly seasonality shares from active dataset (fallback balanced 25% each)
    q_sum = sum(quarter_totals.values())
    if q_sum > 0:
        q_weights = {q: max(0.15, min(0.40, quarter_totals[q] / q_sum)) for q in (1, 2, 3, 4)}
        norm = sum(q_weights.values())
        q_weights = {q: q_weights[q] / norm for q in (1, 2, 3, 4)}
    else:
        q_weights = {1: 0.23, 2: 0.25, 3: 0.27, 4: 0.25}

    years_ahead = max(0, target_year - current_year)
    annual_growth_multiplier = (1.0 + learned_qoq_rate) ** max(1, years_ahead * 2)
    shift_ratio = max(0.0, min(0.50, float(policy_shift_pct or 0.0) / 100.0))
    estimated_savings_inr = round(last_minute_spend_inr * shift_ratio, 2)
    savings_discount = (estimated_savings_inr / total_spend) if total_spend > 0 else 0.0
    net_multiplier = annual_growth_multiplier * max(0.5, 1.0 - savings_discount)

    forecast_data = []
    q_totals_projected = {"Q1": 0.0, "Q2": 0.0, "Q3": 0.0, "Q4": 0.0}
    q_totals_net = {"Q1": 0.0, "Q2": 0.0, "Q3": 0.0, "Q4": 0.0}

    for bu, current_spend in sorted(bu_totals.items(), key=lambda x: x[1], reverse=True):
        annual_gross = current_spend * annual_growth_multiplier
        annual_net = current_spend * net_multiplier
        q1_p = round(annual_gross * q_weights[1], 2)
        q2_p = round(annual_gross * q_weights[2], 2)
        q3_p = round(annual_gross * q_weights[3], 2)
        q4_p = round(annual_gross * q_weights[4], 2)
        q_totals_projected["Q1"] += q1_p
        q_totals_projected["Q2"] += q2_p
        q_totals_projected["Q3"] += q3_p
        q_totals_projected["Q4"] += q4_p

        q_totals_net["Q1"] += round(annual_net * q_weights[1], 2)
        q_totals_net["Q2"] += round(annual_net * q_weights[2], 2)
        q_totals_net["Q3"] += round(annual_net * q_weights[3], 2)
        q_totals_net["Q4"] += round(annual_net * q_weights[4], 2)

        forecast_data.append({
            "business_unit": bu,
            "baseline_actual_inr": round(current_spend, 2),
            "h1_2026_actual_inr": round(current_spend, 2),
            "q1_projected_inr": q1_p,
            "q2_projected_inr": q2_p,
            "q3_projected_inr": q3_p,
            "q4_projected_inr": q4_p,
            "q3_2026_projected_inr": q3_p,
            "q4_2026_projected_inr": q4_p,
            "annual_projected_inr": round(annual_gross, 2),
            "annual_net_after_savings_inr": round(annual_net, 2),
            "projection_method": "Data-Driven Linear Trend + Seasonal Weights",
        })

    total_flown_checked = last_minute_count + standard_count + early_saver_count
    avg_lead_days = round(lead_days_sum / lead_days_n, 1) if lead_days_n > 0 else 0.0
    last_minute_pct = round((last_minute_count / total_flown_checked) * 100, 1) if total_flown_checked > 0 else 0.0

    cancelled_tickets_list.sort(key=lambda x: x["amount_inr"], reverse=True)
    last_minute_tickets_list.sort(key=lambda x: x["amount_inr"], reverse=True)

    return {
        "target_year": target_year,
        "target_quarter": tq,
        "current_year": current_year,
        "current_quarter": current_quarter,
        "learned_qoq_growth_pct": round(learned_qoq_rate * 100, 1),
        "seasonal_weights_pct": {f"Q{q}": round(q_weights[q] * 100, 1) for q in (1, 2, 3, 4)},
        "historical_total_inr": round(total_spend, 2),
        "projected_annual_gross_inr": round(sum(q_totals_projected.values()), 2),
        "projected_annual_net_inr": round(sum(q_totals_net.values()), 2),
        "projected_quarters_inr": {k: round(v, 2) for k, v in q_totals_projected.items()},
        "q3_forecast_total_inr": round(q_totals_projected["Q3"], 2),
        "q4_forecast_total_inr": round(q_totals_projected["Q4"], 2),
        "projection_model": "Future-Only Time-Series Regression + Seasonal Weights",
        "by_business_unit": forecast_data,
        "cancelled_recovery": {
            "cancelled_legs": cancelled_legs,
            "recoverable_credit_inr": round(recoverable_credit_inr, 2),
            "estimated_reclaimable_inr": round(recoverable_credit_inr * 0.85, 2),
            "by_business_unit": [
                {"business_unit": k, "recoverable_credit_inr": round(v, 2)}
                for k, v in sorted(cancelled_by_bu.items(), key=lambda x: x[1], reverse=True)[:5]
            ],
            "top_tickets": cancelled_tickets_list[:10],
        },
        "advance_booking": {
            "last_minute_count": last_minute_count,
            "last_minute_spend_inr": round(last_minute_spend_inr, 2),
            "standard_count": standard_count,
            "standard_spend_inr": round(standard_spend_inr, 2),
            "early_saver_count": early_saver_count,
            "early_saver_spend_inr": round(early_saver_spend_inr, 2),
            "avg_lead_days": avg_lead_days,
            "last_minute_pct": last_minute_pct,
            "policy_shift_pct": round(shift_ratio * 100, 1),
            "estimated_savings_inr": estimated_savings_inr,
            "top_last_minute": last_minute_tickets_list[:10],
        },
    }
