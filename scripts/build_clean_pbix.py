import json
import zipfile
import os
import shutil

def create_card(name, measure_name, x, y, width, height, z=100):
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
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_column_chart(name, cat_col, measure_name, x, y, width, height, z=200):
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
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_pie_chart(name, cat_col, measure_name, x, y, width, height, z=200):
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
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_slicer(name, col_name, x, y, width, height, z=300):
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
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def create_table(name, col_list, x, y, width, height, z=400):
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
            }
        }
    }
    return {
        "x": x, "y": y, "z": z, "width": width, "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def build_all_pages():
    # PAGE 1: Executive Spend Overview
    p1 = [
        create_card("kpiTotalSpend", "Total Completed Spend INR", 20, 15, 295, 90, 101),
        create_card("kpiTotalTrips", "Total Tickets", 335, 15, 295, 90, 102),
        create_card("kpiCompletedTrips", "Completed Travel Tickets", 650, 15, 295, 90, 103),
        create_card("kpiAvgSpend", "Average Ticket Cost INR", 965, 15, 295, 90, 104),
        create_column_chart("chartTripsByMonth", "travel_date", "Total Tickets", 20, 120, 580, 275, 201),
        create_pie_chart("donutTripClassification", "trip_classification", "Total Completed Spend INR", 615, 120, 425, 275, 202),
        create_slicer("slicerBusinessUnit", "business_unit", 1055, 120, 205, 85, 301),
        create_slicer("slicerClassification", "trip_classification", 1055, 215, 205, 85, 302),
        create_slicer("slicerCabin", "cabin_class", 1055, 310, 205, 85, 303),
        create_table("tableMasterLedger", [
            "ticket_id", "employee_name", "business_unit", "travel_date",
            "origin_city", "dest_city", "cabin_class", "amount_inr", "policy_compliance_status"
        ], 20, 410, 1240, 295, 401)
    ]

    # PAGE 2: Travel & Route Analytics
    p2 = [
        create_card("kpiSpendP2", "Total Spend INR", 20, 15, 295, 90, 101),
        create_card("kpiTicketsP2", "Total Tickets", 335, 15, 295, 90, 102),
        create_card("kpiCompletedP2", "Completed Travel Tickets", 650, 15, 295, 90, 103),
        create_card("kpiAvgP2", "Average Ticket Cost INR", 965, 15, 295, 90, 104),
        create_column_chart("chartTripsByTravelSummary", "travel_summary", "Total Tickets", 20, 120, 580, 275, 201),
        create_pie_chart("chartBookingChannelMix", "booking_channel", "Total Tickets", 615, 120, 425, 275, 202),
        create_slicer("slicerCabinP2", "cabin_class", 1055, 120, 205, 130, 301),
        create_slicer("slicerTravelSummary", "travel_summary", 1055, 265, 205, 130, 302),
        create_table("tableRouteLedger", [
            "travel_summary", "origin_city", "dest_city", "cabin_class", "booking_channel", "amount_inr"
        ], 20, 410, 1240, 295, 401)
    ]

    # PAGE 3: Business Group Analytics
    p3 = [
        create_card("kpiActiveEmps", "Total Tickets", 20, 15, 295, 90, 101),
        create_card("kpiAvgSpendPerEmp", "Average Ticket Cost INR", 335, 15, 295, 90, 102),
        create_card("kpiTotalSpendBG", "Total Completed Spend INR", 650, 15, 295, 90, 103),
        create_card("kpiTotalTicketsBG", "Completed Travel Tickets", 965, 15, 295, 90, 104),
        create_column_chart("chartSpendByBusinessGroup", "business_unit", "Total Completed Spend INR", 20, 120, 580, 275, 201),
        create_column_chart("chartTripsByBusinessGroup", "business_unit", "Total Tickets", 615, 120, 425, 275, 202),
        create_slicer("slicerBusinessGroup", "business_unit", 1055, 120, 205, 130, 301),
        create_slicer("slicerBU3", "department", 1055, 265, 205, 130, 302),
        create_table("tableEmployeeSpendLedger", [
            "employee_id", "employee_name", "business_unit", "department",
            "travel_date", "dest_city", "amount_inr"
        ], 20, 410, 1240, 295, 401)
    ]

    # PAGE 4: Policy Compliance & Governance
    p4 = [
        create_card("kpiCompliance", "Policy Violation Rate %", 20, 15, 295, 90, 101),
        create_card("kpiExceptions", "Flagged Tickets Count", 335, 15, 295, 90, 102),
        create_card("kpiCompletedGov", "Completed Travel Tickets", 650, 15, 295, 90, 103),
        create_card("kpiManualGov", "Manual Overrides Count", 965, 15, 295, 90, 104),
        create_column_chart("chartPolicyStatusBreakdown", "policy_compliance_status", "Total Tickets", 20, 120, 580, 275, 201),
        create_pie_chart("donutApprovalStatus", "approval_status", "Total Tickets", 615, 120, 425, 275, 202),
        create_slicer("slicerPolicy", "policy_compliance_status", 1055, 120, 205, 130, 301),
        create_slicer("slicerApproval", "approval_status", 1055, 265, 205, 130, 302),
        create_table("tableGovernanceAudit", [
            "ticket_id", "employee_name", "policy_compliance_status", "approval_status", "amount_inr"
        ], 20, 410, 1240, 295, 401)
    ]

    # PAGE 5: FX & Financial Audit
    p5 = [
        create_card("kpiTotalINR", "Total Spend INR", 20, 15, 295, 90, 101),
        create_card("kpiCurrencies", "Total Tickets", 335, 15, 295, 90, 102),
        create_card("kpiTripsFX", "Completed Travel Tickets", 650, 15, 295, 90, 103),
        create_card("kpiAvgFX", "Cross-Border Spend %", 965, 15, 295, 90, 104),
        create_pie_chart("chartSpendByCurrency", "currency", "Total Spend INR", 20, 120, 580, 275, 201),
        create_column_chart("chartFXRates", "currency", "Total Tickets", 615, 120, 425, 275, 202),
        create_slicer("slicerCurrency", "currency", 1055, 120, 205, 130, 301),
        create_slicer("slicerFXSource", "fx_source", 1055, 265, 205, 130, 302),
        create_table("tableFXReconciliation", [
            "ticket_id", "currency", "amount_original", "fx_rate", "amount_inr", "fx_source", "ticket_status"
        ], 20, 410, 1240, 295, 401)
    ]

    sections = [
        {"id": 0, "name": "6c3859e92bb7e22182f0", "displayName": "Executive Spend Overview", "filters": "[]", "ordinal": 0,
         "visualContainers": p1, "config": json.dumps({"name": "6c3859e92bb7e22182f0", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')), "width": 1280, "height": 720, "displayOption": 1},
        {"id": 1, "name": "page_travel_analytics", "displayName": "Travel & Route Analytics", "filters": "[]", "ordinal": 1,
         "visualContainers": p2, "config": json.dumps({"name": "page_travel_analytics", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')), "width": 1280, "height": 720, "displayOption": 1},
        {"id": 2, "name": "page_business_groups", "displayName": "Business Group Analytics", "filters": "[]", "ordinal": 2,
         "visualContainers": p3, "config": json.dumps({"name": "page_business_groups", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')), "width": 1280, "height": 720, "displayOption": 1},
        {"id": 3, "name": "page_data_governance", "displayName": "Policy Compliance & Governance", "filters": "[]", "ordinal": 3,
         "visualContainers": p4, "config": json.dumps({"name": "page_data_governance", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')), "width": 1280, "height": 720, "displayOption": 1},
        {"id": 4, "name": "page_fx_financial_audit", "displayName": "FX & Financial Audit", "filters": "[]", "ordinal": 4,
         "visualContainers": p5, "config": json.dumps({"name": "page_fx_financial_audit", "layouts": [{"id": 0, "position": {"width": 1280, "height": 720}}]}, separators=(',', ':')), "width": 1280, "height": 720, "displayOption": 1}
    ]

    return {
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
        "config": json.dumps({
            "version": "5.55",
            "themeCollection": {
                "baseTheme": {
                    "name": "Fluent2-CY26SU08",
                    "reportVersionAtImport": {
                        "visual": "2.12.0",
                        "report": "3.4.0",
                        "page": "2.3.1"
                    },
                    "type": "SharedResources"
                }
            }
        }, separators=(',', ':'))
    }

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    src_pbix = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.pbix")
    temp_pbix = src_pbix + ".populated"

    full_layout = build_all_pages()
    layout_bytes = json.dumps(full_layout, separators=(',', ':')).encode("utf-16-le")

    # Read base theme and inject executive dataColors
    theme_path = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.Report", "StaticResources", "SharedResources", "BaseThemes", "Fluent2-CY26SU08.json")
    with open(theme_path, "r", encoding="utf-8") as f:
        theme_json = json.load(f)
    
    exec_colors = ["#059669", "#2563EB", "#D97706", "#7C3AED", "#0D9488", "#4F46E5", "#0284C7", "#E11D48", "#1E3A8A", "#10B981"]
    theme_json["dataColors"] = exec_colors + [c for c in theme_json.get("dataColors", []) if c not in exec_colors]
    theme_bytes = json.dumps(theme_json, separators=(',', ':')).encode("utf-8")

    with zipfile.ZipFile(src_pbix, "r") as zin:
        with zipfile.ZipFile(temp_pbix, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "Report/Layout":
                    zout.writestr(item.filename, layout_bytes)
                elif item.filename == "Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json":
                    zout.writestr(item.filename, theme_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    shutil.move(temp_pbix, src_pbix)
    root_pbix = os.path.join(root_dir, "Corporate_Travel_Analytics.pbix")
    shutil.copy2(src_pbix, root_pbix)

    # Also update PBIT template with the exact same Layout & theme
    src_pbit = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.pbit")
    temp_pbit = src_pbit + ".clean"
    if os.path.exists(src_pbit):
        with zipfile.ZipFile(src_pbit, "r") as zin:
            with zipfile.ZipFile(temp_pbit, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if item.filename == "Report/Layout":
                        zout.writestr(item.filename, layout_bytes)
                    elif item.filename == "Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json":
                        zout.writestr(item.filename, theme_bytes)
                    else:
                        zout.writestr(item, zin.read(item.filename))
        shutil.move(temp_pbit, src_pbit)
        root_pbit = os.path.join(root_dir, "Corporate_Travel_Analytics.pbit")
        shutil.copy2(src_pbit, root_pbit)

    # Sync to Downloads folder
    for fn in ["Corporate_Travel_Analytics.pbix", "Corporate_Travel_Analytics (1).pbix", "Corporate_Travel_Analytics (2).pbix"]:
        dest = os.path.expanduser(f"~\\Downloads\\{fn}")
        try:
            shutil.copy2(src_pbix, dest)
            print(f"Copied to {dest}")
        except Exception as e:
            print(f"Notice: {e}")

    print(f"SUCCESS: Generated fully populated PBIX: {src_pbix} ({os.path.getsize(src_pbix)} bytes)")

if __name__ == "__main__":
    main()
