import json
import zipfile
import os
import shutil

def create_vc(name, vtype, projections_dict, x, y, width, height, z=100):
    config = {
        "name": name,
        "layouts": [{
            "id": 0,
            "position": {"x": x, "y": y, "z": z, "width": width, "height": height}
        }],
        "singleVisual": {
            "visualType": vtype,
            "projections": projections_dict
        }
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": width,
        "height": height,
        "config": json.dumps(config, separators=(',', ':')),
        "filters": "[]"
    }

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    src_pbix = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.pbix")
    temp_pbix = src_pbix + ".clean"

    # PAGE 1: Executive Spend Overview
    p1_vcs = [
        create_vc("kpiTotalSpend", "card", {"Values": [{"queryRef": "vw_travel.Total Completed Spend INR"}]}, 20, 15, 295, 90, 101),
        create_vc("kpiTotalTrips", "card", {"Values": [{"queryRef": "vw_travel.Total Trips"}]}, 335, 15, 295, 90, 102),
        create_vc("kpiCompletedTrips", "card", {"Values": [{"queryRef": "vw_travel.Completed Travel Tickets"}]}, 650, 15, 295, 90, 103),
        create_vc("kpiAvgSpend", "card", {"Values": [{"queryRef": "vw_travel.Avg Spend per Trip"}]}, 965, 15, 295, 90, 104),
        create_vc("chartTripsByMonth", "clusteredColumnChart", {
            "Category": [{"queryRef": "vw_travel.travel_date"}],
            "Y": [{"queryRef": "vw_travel.Trips by Month"}]
        }, 20, 120, 580, 275, 201),
        create_vc("donutTripClassification", "pieChart", {
            "Category": [{"queryRef": "vw_travel.trip_classification"}],
            "Y": [{"queryRef": "vw_travel.Total Spend"}]
        }, 615, 120, 425, 275, 202),
        create_vc("slicerBusinessGroup", "slicer", {"Values": [{"queryRef": "vw_travel.business_group"}]}, 1055, 120, 205, 85, 301),
        create_vc("slicerClassification", "slicer", {"Values": [{"queryRef": "vw_travel.trip_classification"}]}, 1055, 215, 205, 85, 302),
        create_vc("slicerBusinessUnit", "slicer", {"Values": [{"queryRef": "vw_travel.business_unit"}]}, 1055, 310, 205, 85, 303),
        create_vc("tableMasterLedger", "tableEx", {"Values": [
            {"queryRef": "vw_travel.ticket_id"},
            {"queryRef": "vw_travel.employee_name"},
            {"queryRef": "vw_travel.business_group"},
            {"queryRef": "vw_travel.travel_date"},
            {"queryRef": "vw_travel.origin_city"},
            {"queryRef": "vw_travel.dest_city"},
            {"queryRef": "vw_travel.cabin_class"},
            {"queryRef": "vw_travel.amount_inr"},
            {"queryRef": "vw_travel.policy_compliance_status"}
        ]}, 20, 410, 1240, 295, 401)
    ]

    # PAGE 2: Travel & Route Analytics
    p2_vcs = [
        create_vc("kpiSpendP2", "card", {"Values": [{"queryRef": "vw_travel.Total Spend"}]}, 20, 15, 295, 90, 101),
        create_vc("kpiTripsP2", "card", {"Values": [{"queryRef": "vw_travel.Total Trips"}]}, 335, 15, 295, 90, 102),
        create_vc("kpiTicketsP2", "card", {"Values": [{"queryRef": "vw_travel.Total Tickets"}]}, 650, 15, 295, 90, 103),
        create_vc("kpiAvgP2", "card", {"Values": [{"queryRef": "vw_travel.Avg Spend per Trip"}]}, 965, 15, 295, 90, 104),
        create_vc("chartTripsByTravelSummary", "clusteredColumnChart", {
            "Category": [{"queryRef": "vw_travel.travel_summary"}],
            "Y": [{"queryRef": "vw_travel.Trips by Travel Summary"}]
        }, 20, 120, 580, 275, 201),
        create_vc("chartBookingChannelMix", "pieChart", {
            "Category": [{"queryRef": "vw_travel.booking_channel"}],
            "Y": [{"queryRef": "vw_travel.Total Tickets"}]
        }, 615, 120, 425, 275, 202),
        create_vc("slicerCabin", "slicer", {"Values": [{"queryRef": "vw_travel.cabin_class"}]}, 1055, 120, 205, 130, 301),
        create_vc("slicerTravelSummary", "slicer", {"Values": [{"queryRef": "vw_travel.travel_summary"}]}, 1055, 265, 205, 130, 302),
        create_vc("tableRouteLedger", "tableEx", {"Values": [
            {"queryRef": "vw_travel.travel_summary"},
            {"queryRef": "vw_travel.origin_city"},
            {"queryRef": "vw_travel.dest_city"},
            {"queryRef": "vw_travel.cabin_class"},
            {"queryRef": "vw_travel.booking_channel"},
            {"queryRef": "vw_travel.amount_inr"}
        ]}, 20, 410, 1240, 295, 401)
    ]

    # PAGE 3: Business Group Analytics
    p3_vcs = [
        create_vc("kpiActiveEmps", "card", {"Values": [{"queryRef": "vw_travel.Total Trips"}]}, 20, 15, 295, 90, 101),
        create_vc("kpiAvgSpendPerEmp", "card", {"Values": [{"queryRef": "vw_travel.Avg Spend per Trip"}]}, 335, 15, 295, 90, 102),
        create_vc("kpiTotalSpendBG", "card", {"Values": [{"queryRef": "vw_travel.Spend by Business Group"}]}, 650, 15, 295, 90, 103),
        create_vc("kpiTotalTicketsBG", "card", {"Values": [{"queryRef": "vw_travel.Total Tickets"}]}, 965, 15, 295, 90, 104),
        create_vc("chartSpendByBusinessGroup", "clusteredColumnChart", {
            "Category": [{"queryRef": "vw_travel.business_group"}],
            "Y": [{"queryRef": "vw_travel.Spend by Business Group"}]
        }, 20, 120, 580, 275, 201),
        create_vc("chartTripsByBusinessGroup", "clusteredColumnChart", {
            "Category": [{"queryRef": "vw_travel.business_group"}],
            "Y": [{"queryRef": "vw_travel.Trips by Business Group"}]
        }, 615, 120, 425, 275, 202),
        create_vc("slicerBusinessGroup", "slicer", {"Values": [{"queryRef": "vw_travel.business_group"}]}, 1055, 120, 205, 130, 301),
        create_vc("slicerBU3", "slicer", {"Values": [{"queryRef": "vw_travel.business_unit"}]}, 1055, 265, 205, 130, 302),
        create_vc("tableEmployeeSpendLedger", "tableEx", {"Values": [
            {"queryRef": "vw_travel.employee_id"},
            {"queryRef": "vw_travel.employee_name"},
            {"queryRef": "vw_travel.business_group"},
            {"queryRef": "vw_travel.business_unit"},
            {"queryRef": "vw_travel.department"},
            {"queryRef": "vw_travel.travel_date"},
            {"queryRef": "vw_travel.dest_city"},
            {"queryRef": "vw_travel.amount_inr"}
        ]}, 20, 410, 1240, 295, 401)
    ]

    # PAGE 4: Policy Compliance & Governance
    p4_vcs = [
        create_vc("kpiCompliance", "card", {"Values": [{"queryRef": "vw_travel.Policy Compliance Rate"}]}, 20, 15, 295, 90, 101),
        create_vc("kpiExceptions", "card", {"Values": [{"queryRef": "vw_travel.Policy Exceptions Count"}]}, 335, 15, 295, 90, 102),
        create_vc("kpiCompletedGov", "card", {"Values": [{"queryRef": "vw_travel.Completed Travel Tickets"}]}, 650, 15, 295, 90, 103),
        create_vc("kpiCancelledGov", "card", {"Values": [{"queryRef": "vw_travel.Cancelled or Refunded Tickets"}]}, 965, 15, 295, 90, 104),
        create_vc("chartPolicyStatusBreakdown", "clusteredColumnChart", {
            "Category": [{"queryRef": "vw_travel.policy_compliance_status"}],
            "Y": [{"queryRef": "vw_travel.Total Tickets"}]
        }, 20, 120, 580, 275, 201),
        create_vc("donutApprovalStatus", "pieChart", {
            "Category": [{"queryRef": "vw_travel.approval_status"}],
            "Y": [{"queryRef": "vw_travel.Total Tickets"}]
        }, 615, 120, 425, 275, 202),
        create_vc("slicerPolicy", "slicer", {"Values": [{"queryRef": "vw_travel.policy_compliance_status"}]}, 1055, 120, 205, 130, 301),
        create_vc("slicerApproval", "slicer", {"Values": [{"queryRef": "vw_travel.approval_status"}]}, 1055, 265, 205, 130, 302),
        create_vc("tableGovernanceAudit", "tableEx", {"Values": [
            {"queryRef": "vw_travel.ticket_id"},
            {"queryRef": "vw_travel.employee_name"},
            {"queryRef": "vw_travel.policy_compliance_status"},
            {"queryRef": "vw_travel.approval_status"},
            {"queryRef": "vw_travel.amount_inr"}
        ]}, 20, 410, 1240, 295, 401)
    ]

    # PAGE 5: FX & Financial Audit
    p5_vcs = [
        create_vc("kpiTotalINR", "card", {"Values": [{"queryRef": "vw_travel.Total Spend INR"}]}, 20, 15, 295, 90, 101),
        create_vc("kpiCurrencies", "card", {"Values": [{"queryRef": "vw_travel.Total Tickets"}]}, 335, 15, 295, 90, 102),
        create_vc("kpiTripsFX", "card", {"Values": [{"queryRef": "vw_travel.Total Trips"}]}, 650, 15, 295, 90, 103),
        create_vc("kpiAvgFX", "card", {"Values": [{"queryRef": "vw_travel.Avg Spend per Trip"}]}, 965, 15, 295, 90, 104),
        create_vc("chartSpendByCurrency", "pieChart", {
            "Category": [{"queryRef": "vw_travel.currency"}],
            "Y": [{"queryRef": "vw_travel.Total Spend"}]
        }, 20, 120, 580, 275, 201),
        create_vc("chartFXRates", "clusteredColumnChart", {
            "Category": [{"queryRef": "vw_travel.currency"}],
            "Y": [{"queryRef": "vw_travel.Total Tickets"}]
        }, 615, 120, 425, 275, 202),
        create_vc("slicerCurrency", "slicer", {"Values": [{"queryRef": "vw_travel.currency"}]}, 1055, 120, 205, 130, 301),
        create_vc("slicerFXSource", "slicer", {"Values": [{"queryRef": "vw_travel.fx_source"}]}, 1055, 265, 205, 130, 302),
        create_vc("tableFXReconciliation", "tableEx", {"Values": [
            {"queryRef": "vw_travel.ticket_id"},
            {"queryRef": "vw_travel.currency"},
            {"queryRef": "vw_travel.amount_original"},
            {"queryRef": "vw_travel.fx_rate"},
            {"queryRef": "vw_travel.amount_inr"},
            {"queryRef": "vw_travel.fx_source"},
            {"queryRef": "vw_travel.ticket_status"}
        ]}, 20, 410, 1240, 295, 401)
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

    layout_bytes = json.dumps(full_layout, separators=(',', ':')).encode("utf-16-le")

    # Read base theme and inject executive dataColors
    theme_path = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.Report", "StaticResources", "SharedResources", "BaseThemes", "Fluent2-CY26SU08.json")
    with open(theme_path, "r", encoding="utf-8") as f:
        theme_json = json.load(f)
    
    # Executive palette: Emerald, Sapphire, Amber, Violet, Teal, Indigo, Sky, Rose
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

    # Sync to Downloads folder
    downloads_pbix = os.path.expanduser(r"~\Downloads\Corporate_Travel_Analytics.pbix")
    downloads_pbix_1 = os.path.expanduser(r"~\Downloads\Corporate_Travel_Analytics (1).pbix")
    try:
        shutil.copy2(src_pbix, downloads_pbix)
        shutil.copy2(src_pbix, downloads_pbix_1)
        print(f"Copied to {downloads_pbix} and {downloads_pbix_1}")
    except Exception as e:
        print(f"Notice copying to downloads: {e}")

    print(f"SUCCESS: Generated clean, spec-compliant PBIX: {src_pbix} ({os.path.getsize(src_pbix)} bytes)")

if __name__ == "__main__":
    main()
