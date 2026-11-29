import json, zipfile, os, shutil

def create_card_vc(name, title_text, measure_name, x, y, width, height, z=100, accent_color="#0F172A"):
    q_ref = f"vw_travel.{measure_name}"
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {"x": x, "y": y, "z": z, "width": width, "height": height}
        }],
        "singleVisual": {
            "visualType": "card",
            "projections": {
                "Values": [{"queryRef": q_ref}]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "v", "Entity": "vw_travel", "Type": 0}],
                "Select": [{
                    "Measure": {
                        "Expression": {"SourceRef": {"Source": "v"}},
                        "Property": measure_name
                    },
                    "Name": q_ref
                }]
            },
            "objects": {
                "title": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#475569'"}}}}},
                        "fontSize": {"expr": {"Literal": {"Value": "10D"}}},
                        "bold": {"expr": {"Literal": {"Value": "true"}}}
                    }
                }],
                "labels": [{
                    "properties": {
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": f"'{accent_color}'"}}}}},
                        "fontSize": {"expr": {"Literal": {"Value": "20D"}}},
                        "bold": {"expr": {"Literal": {"Value": "true"}}}
                    }
                }],
                "background": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#F8FAFC'"}}}}},
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }],
                "border": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#CBD5E1'"}}}}},
                        "radius": {"expr": {"Literal": {"Value": "8D"}}}
                    }
                }]
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_column_chart_vc(name, title_text, cat_col, measure_name, x, y, width, height, z=200, fill_color="#2563EB"):
    cat_ref = f"vw_travel.{cat_col}"
    meas_ref = f"vw_travel.{measure_name}"
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {"x": x, "y": y, "z": z, "width": width, "height": height}
        }],
        "singleVisual": {
            "visualType": "clusteredColumnChart",
            "projections": {
                "Category": [{"queryRef": cat_ref}],
                "Y": [{"queryRef": meas_ref}]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "v", "Entity": "vw_travel", "Type": 0}],
                "Select": [
                    {
                        "Column": {
                            "Expression": {"SourceRef": {"Source": "v"}},
                            "Property": cat_col
                        },
                        "Name": cat_ref
                    },
                    {
                        "Measure": {
                            "Expression": {"SourceRef": {"Source": "v"}},
                            "Property": measure_name
                        },
                        "Name": meas_ref
                    }
                ]
            },
            "objects": {
                "title": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}},
                        "fontSize": {"expr": {"Literal": {"Value": "12D"}}},
                        "bold": {"expr": {"Literal": {"Value": "true"}}}
                    }
                }],
                "dataPoint": [{
                    "properties": {
                        "fill": {"solid": {"color": {"expr": {"Literal": {"Value": f"'{fill_color}'"}}}}}
                    }
                }],
                "background": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}},
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }],
                "border": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#CBD5E1'"}}}}},
                        "radius": {"expr": {"Literal": {"Value": "8D"}}}
                    }
                }]
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_pie_chart_vc(name, title_text, cat_col, measure_name, x, y, width, height, z=200):
    cat_ref = f"vw_travel.{cat_col}"
    meas_ref = f"vw_travel.{measure_name}"
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {"x": x, "y": y, "z": z, "width": width, "height": height}
        }],
        "singleVisual": {
            "visualType": "pieChart",
            "projections": {
                "Category": [{"queryRef": cat_ref}],
                "Y": [{"queryRef": meas_ref}]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "v", "Entity": "vw_travel", "Type": 0}],
                "Select": [
                    {
                        "Column": {
                            "Expression": {"SourceRef": {"Source": "v"}},
                            "Property": cat_col
                        },
                        "Name": cat_ref
                    },
                    {
                        "Measure": {
                            "Expression": {"SourceRef": {"Source": "v"}},
                            "Property": measure_name
                        },
                        "Name": meas_ref
                    }
                ]
            },
            "objects": {
                "title": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}},
                        "fontSize": {"expr": {"Literal": {"Value": "12D"}}},
                        "bold": {"expr": {"Literal": {"Value": "true"}}}
                    }
                }],
                "legend": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "position": {"expr": {"Literal": {"Value": "'Right'"}}}
                    }
                }],
                "background": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}},
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }],
                "border": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#CBD5E1'"}}}}},
                        "radius": {"expr": {"Literal": {"Value": "8D"}}}
                    }
                }]
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_slicer_vc(name, title_text, col_name, x, y, width, height, z=300):
    col_ref = f"vw_travel.{col_name}"
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {"x": x, "y": y, "z": z, "width": width, "height": height}
        }],
        "singleVisual": {
            "visualType": "slicer",
            "projections": {
                "Values": [{"queryRef": col_ref}]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "v", "Entity": "vw_travel", "Type": 0}],
                "Select": [{
                    "Column": {
                        "Expression": {"SourceRef": {"Source": "v"}},
                        "Property": col_name
                    },
                    "Name": col_ref
                }]
            },
            "objects": {
                "header": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}},
                        "textSize": {"expr": {"Literal": {"Value": "10D"}}},
                        "bold": {"expr": {"Literal": {"Value": "true"}}}
                    }
                }],
                "background": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#F8FAFC'"}}}}},
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }],
                "border": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#CBD5E1'"}}}}},
                        "radius": {"expr": {"Literal": {"Value": "8D"}}}
                    }
                }]
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_table_vc(name, title_text, col_list, x, y, width, height, z=400):
    projections = [{"queryRef": f"vw_travel.{c}"} for c in col_list]
    selects = [{
        "Column": {
            "Expression": {"SourceRef": {"Source": "v"}},
            "Property": c
        },
        "Name": f"vw_travel.{c}"
    } for c in col_list]
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {"x": x, "y": y, "z": z, "width": width, "height": height}
        }],
        "singleVisual": {
            "visualType": "tableEx",
            "projections": {
                "Values": projections
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "v", "Entity": "vw_travel", "Type": 0}],
                "Select": selects
            },
            "objects": {
                "title": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}},
                        "fontSize": {"expr": {"Literal": {"Value": "11D"}}},
                        "bold": {"expr": {"Literal": {"Value": "true"}}}
                    }
                }],
                "columnHeaders": [{
                    "properties": {
                        "bold": {"expr": {"Literal": {"Value": "true"}}},
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}},
                        "backColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#1E3A8A'"}}}}}
                    }
                }],
                "values": [{
                    "properties": {
                        "backColorSecondary": {"solid": {"color": {"expr": {"Literal": {"Value": "'#F1F5F9'"}}}}}
                    }
                }],
                "border": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#CBD5E1'"}}}}},
                        "radius": {"expr": {"Literal": {"Value": "8D"}}}
                    }
                }]
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    src_pbix = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.pbix")
    temp_pbix = src_pbix + ".new"

    # PAGE 1: Executive Spend Overview
    p1_vcs = [
        create_card_vc("kpiTotalSpend", "TOTAL FLOWN SPEND (INR)", "Total Completed Spend INR", 20, 15, 295, 90, 101, "#059669"),
        create_card_vc("kpiTotalTrips", "DISTINCT JOURNEYS MONITORED", "Total Trips", 335, 15, 295, 90, 102, "#2563EB"),
        create_card_vc("kpiCompletedTrips", "COMPLETED FLIGHT BOOKINGS", "Completed Travel Tickets", 650, 15, 295, 90, 103, "#D97706"),
        create_card_vc("kpiAvgSpend", "AVERAGE SPEND PER JOURNEY", "Avg Spend per Trip", 965, 15, 295, 90, 104, "#7C3AED"),
        create_column_chart_vc("chartTripsByMonth", "Monthly Travel Volume & Spend Timeline", "travel_date", "Trips by Month", 20, 120, 580, 275, 201, "#2563EB"),
        create_pie_chart_vc("donutTripClassification", "Spend by Travel Corridor Classification", "trip_classification", "Total Spend", 615, 120, 425, 275, 202),
        create_slicer_vc("slicerBusinessGroup", "Business Group", "business_group", 1055, 120, 205, 85, 301),
        create_slicer_vc("slicerClassification", "Travel Corridor", "trip_classification", 1055, 215, 205, 85, 302),
        create_slicer_vc("slicerBusinessUnit", "Business Unit", "business_unit", 1055, 310, 205, 85, 303),
        create_table_vc("tableMasterLedger", "Corporate Travel Authoritative Master Ledger", 
                        ["ticket_id", "employee_name", "business_group", "travel_date", "origin_city", "dest_city", "cabin_class", "amount_inr", "policy_compliance_status"], 
                        20, 410, 1240, 295, 401)
    ]

    # PAGE 2: Travel & Route Analytics
    p2_vcs = [
        create_card_vc("kpiSpendP2", "TOTAL ROUTE EXPENDITURE", "Total Spend", 20, 15, 295, 90, 101, "#059669"),
        create_card_vc("kpiTripsP2", "TOTAL CORRIDORS FLOWN", "Total Trips", 335, 15, 295, 90, 102, "#2563EB"),
        create_card_vc("kpiTicketsP2", "ACTIVE FLIGHT TICKETS", "Total Tickets", 650, 15, 295, 90, 103, "#D97706"),
        create_card_vc("kpiAvgP2", "AVERAGE CORRIDOR COST", "Avg Spend per Trip", 965, 15, 295, 90, 104, "#7C3AED"),
        create_column_chart_vc("chartTripsByTravelSummary", "Flight Volume by Route Corridor", "travel_summary", "Trips by Travel Summary", 20, 120, 580, 275, 201, "#0D9488"),
        create_pie_chart_vc("chartBookingChannelMix", "Bookings by Channel Mix", "booking_channel", "Total Tickets", 615, 120, 425, 275, 202),
        create_slicer_vc("slicerCabin", "Cabin Class", "cabin_class", 1055, 120, 205, 130, 301),
        create_slicer_vc("slicerTravelSummary", "Route Corridor", "travel_summary", 1055, 265, 205, 130, 302),
        create_table_vc("tableRouteLedger", "Corridor & Route Performance Ledger", 
                        ["travel_summary", "origin_city", "origin_country", "dest_city", "dest_country", "cabin_class", "booking_channel", "amount_inr"],
                        20, 410, 1240, 295, 401)
    ]

    # PAGE 3: Business Group Analytics
    p3_vcs = [
        create_card_vc("kpiActiveEmps", "DISTINCT JOURNEYS", "Total Trips", 20, 15, 295, 90, 101, "#2563EB"),
        create_card_vc("kpiAvgSpendPerEmp", "AVG SPEND PER TRIP", "Avg Spend per Trip", 335, 15, 295, 90, 102, "#059669"),
        create_card_vc("kpiTotalSpendBG", "TOTAL GROUP SPEND", "Spend by Business Group", 650, 15, 295, 90, 103, "#D97706"),
        create_card_vc("kpiTotalTicketsBG", "TOTAL GROUP TICKETS", "Total Tickets", 965, 15, 295, 90, 104, "#7C3AED"),
        create_column_chart_vc("chartSpendByBusinessGroup", "Total Travel Spend by Business Division", "business_group", "Spend by Business Group", 20, 120, 580, 275, 201, "#4F46E5"),
        create_column_chart_vc("chartTripsByBusinessGroup", "Travel Trip Volume by Division", "business_group", "Trips by Business Group", 615, 120, 425, 275, 202, "#0284C7"),
        create_slicer_vc("slicerBusinessGroup", "Corporate Division", "business_group", 1055, 120, 205, 130, 301),
        create_slicer_vc("slicerBU3", "Business Unit", "business_unit", 1055, 265, 205, 130, 302),
        create_table_vc("tableEmployeeSpendLedger", "Divisional & Employee Expenditure Ledger", 
                        ["employee_id", "employee_name", "business_group", "business_unit", "department", "travel_date", "dest_city", "amount_inr"],
                        20, 410, 1240, 295, 401)
    ]

    # PAGE 4: Policy Compliance & Governance
    p4_vcs = [
        create_card_vc("kpiCompliance", "POLICY COMPLIANCE RATE", "Policy Compliance Rate", 20, 15, 295, 90, 101, "#059669"),
        create_card_vc("kpiExceptions", "AUDITED POLICY EXCEPTIONS", "Policy Exceptions Count", 335, 15, 295, 90, 102, "#DC2626"),
        create_card_vc("kpiCompletedGov", "FULLY COMPLIANT TICKETS", "Completed Travel Tickets", 650, 15, 295, 90, 103, "#2563EB"),
        create_card_vc("kpiCancelledGov", "CANCELLED / VOIDED", "Cancelled or Refunded Tickets", 965, 15, 295, 90, 104, "#F59E0B"),
        create_column_chart_vc("chartPolicyStatusBreakdown", "Policy Compliance Classification", "policy_compliance_status", "Total Tickets", 20, 120, 580, 275, 201, "#E11D48"),
        create_pie_chart_vc("donutApprovalStatus", "Manager Approval Distribution", "approval_status", "Total Tickets", 615, 120, 425, 275, 202),
        create_slicer_vc("slicerPolicy", "Compliance Status", "policy_compliance_status", 1055, 120, 205, 130, 301),
        create_slicer_vc("slicerApproval", "Approval State", "approval_status", 1055, 265, 205, 130, 302),
        create_table_vc("tableGovernanceAudit", "Enterprise Governance & Policy Exception Audit", 
                        ["ticket_id", "employee_name", "policy_compliance_status", "policy_violation_reason", "approval_status", "rejection_reason", "amount_inr"],
                        20, 410, 1240, 295, 401)
    ]

    # PAGE 5: FX & Financial Audit
    p5_vcs = [
        create_card_vc("kpiTotalINR", "AUTHORITATIVE SPEND (INR)", "Total Spend INR", 20, 15, 295, 90, 101, "#059669"),
        create_card_vc("kpiCurrencies", "AUDITED TRANSACTIONS", "Total Tickets", 335, 15, 295, 90, 102, "#2563EB"),
        create_card_vc("kpiTripsFX", "RECONCILED JOURNEYS", "Total Trips", 650, 15, 295, 90, 103, "#F59E0B"),
        create_card_vc("kpiAvgFX", "BLENDED AVG / JOURNEY", "Avg Spend per Trip", 965, 15, 295, 90, 104, "#7C3AED"),
        create_pie_chart_vc("chartSpendByCurrency", "Net Expenditure by Transaction Currency", "currency", "Total Spend", 20, 120, 580, 275, 201),
        create_column_chart_vc("chartFXRates", "Booking Volume by Currency", "currency", "Total Tickets", 615, 120, 425, 275, 202, "#0D9488"),
        create_slicer_vc("slicerCurrency", "Currency Code", "currency", 1055, 120, 205, 130, 301),
        create_slicer_vc("slicerFXSource", "FX Rate Lineage", "fx_source", 1055, 265, 205, 130, 302),
        create_table_vc("tableFXReconciliation", "Treasury Multi-Currency Conversion & Lineage Ledger", 
                        ["ticket_id", "currency", "amount_original", "fx_rate", "amount_inr", "fx_rate_date", "fx_source", "ticket_status"],
                        20, 410, 1240, 295, 401)
    ]

    sections = [
        {
            "id": 0, "name": "6c3859e92bb7e22182f0", "displayName": "Executive Spend Overview", "filters": "[]", "ordinal": 0,
            "visualContainers": p1_vcs,
            "config": json.dumps({"name": "6c3859e92bb7e22182f0", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')),
            "width": 1280, "height": 720, "displayOption": 1
        },
        {
            "id": 1, "name": "page_travel_analytics", "displayName": "Travel & Route Analytics", "filters": "[]", "ordinal": 1,
            "visualContainers": p2_vcs,
            "config": json.dumps({"name": "page_travel_analytics", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')),
            "width": 1280, "height": 720, "displayOption": 1
        },
        {
            "id": 2, "name": "page_business_groups", "displayName": "Business Group Analytics", "filters": "[]", "ordinal": 2,
            "visualContainers": p3_vcs,
            "config": json.dumps({"name": "page_business_groups", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')),
            "width": 1280, "height": 720, "displayOption": 1
        },
        {
            "id": 3, "name": "page_data_governance", "displayName": "Policy Compliance & Governance", "filters": "[]", "ordinal": 3,
            "visualContainers": p4_vcs,
            "config": json.dumps({"name": "page_data_governance", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')),
            "width": 1280, "height": 720, "displayOption": 1
        },
        {
            "id": 4, "name": "page_fx_financial_audit", "displayName": "FX & Financial Audit", "filters": "[]", "ordinal": 4,
            "visualContainers": p5_vcs,
            "config": json.dumps({"name": "page_fx_financial_audit", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')),
            "width": 1280, "height": 720, "displayOption": 1
        }
    ]

    full_layout = {
        "id": 0,
        "resourcePackages": [{
            "resourcePackage": {
                "name": "SharedResources",
                "type": 1,
                "items": [{
                    "name": "Fluent2-CY26SU08",
                    "path": "BaseThemes/Fluent2-CY26SU08.json",
                    "type": 201
                }]
            }
        }],
        "sections": sections,
        "config": json.dumps({"version": "5.55", "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU08", "reportVersionAtImport": "5.55"}}}, separators=(',', ':')),
        "layoutOptimization": 0
    }

    layout_bytes = json.dumps(full_layout, separators=(',', ':')).encode("utf-16-le")

    with zipfile.ZipFile(src_pbix, "r") as zin:
        with zipfile.ZipFile(temp_pbix, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "Report/Layout":
                    zout.writestr(item.filename, layout_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    shutil.move(temp_pbix, src_pbix)
    root_pbix = os.path.join(root_dir, "Corporate_Travel_Analytics.pbix")
    shutil.copy2(src_pbix, root_pbix)
    downloads_target = os.path.expanduser(r"~\Downloads\Corporate_Travel_Analytics.pbix")
    try:
        shutil.copy2(src_pbix, downloads_target)
        print(f"Copied to {downloads_target}")
    except Exception as e:
        print(f"Notice copying to downloads: {e}")

    print(f"SUCCESS: Rich colored, pixel-aligned Report/Layout written to {src_pbix} (Size: {os.path.getsize(src_pbix)} bytes)")

if __name__ == "__main__":
    main()
