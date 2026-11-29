import zipfile
import os
import json
import shutil

base_dir = os.path.dirname(os.path.abspath(__file__))
src_pbix = os.path.join(base_dir, "Corporate_Travel_Analytics.pbix")
out_pbit = os.path.join(base_dir, "Corporate_Travel_Analytics.pbit")

with zipfile.ZipFile(src_pbix, "r") as z:
    layout_data = z.read("Report/Layout")
    settings_data = z.read("Settings")
    metadata_data = z.read("Metadata")
    version_data = z.read("Version")
    diagram_layout = z.read("DiagramLayout")
    static_theme = z.read("Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json")

model_schema = {
    "name": "Corporate_Travel_Analytics",
    "compatibilityLevel": 1550,
    "model": {
        "culture": "en-US",
        "dataSources": [
            {
                "type": "structured",
                "name": "PostgreSQL",
                "connectionDetails": {
                    "protocol": "postgresql",
                    "address": {
                        "server": "localhost:5433",
                        "database": "travel_analytics"
                    },
                    "authentication": None,
                    "query": None
                }
            }
        ],
        "tables": [
            {
                "name": "vw_travel",
                "columns": [
                    {"name": "ticket_id", "dataType": "string", "sourceColumn": "ticket_id"},
                    {"name": "trip_id", "dataType": "string", "sourceColumn": "trip_id"},
                    {"name": "employee_id", "dataType": "string", "sourceColumn": "employee_id"},
                    {"name": "employee_name", "dataType": "string", "sourceColumn": "employee_name"},
                    {"name": "business_unit", "dataType": "string", "sourceColumn": "business_unit"},
                    {"name": "business_group", "dataType": "string", "sourceColumn": "business_group"},
                    {"name": "department", "dataType": "string", "sourceColumn": "department"},
                    {"name": "issue_date", "dataType": "string", "sourceColumn": "issue_date"},
                    {"name": "travel_date", "dataType": "string", "sourceColumn": "travel_date"},
                    {"name": "return_date", "dataType": "string", "sourceColumn": "return_date"},
                    {"name": "origin_city", "dataType": "string", "sourceColumn": "origin_city"},
                    {"name": "dest_city", "dataType": "string", "sourceColumn": "dest_city"},
                    {"name": "ticket_status", "dataType": "string", "sourceColumn": "ticket_status"},
                    {"name": "amount_original", "dataType": "double", "sourceColumn": "amount_original"},
                    {"name": "currency", "dataType": "string", "sourceColumn": "currency"},
                    {"name": "fx_rate", "dataType": "double", "sourceColumn": "fx_rate"},
                    {"name": "amount_inr", "dataType": "double", "sourceColumn": "amount_inr"},
                    {"name": "booking_channel", "dataType": "string", "sourceColumn": "booking_channel"},
                    {"name": "cabin_class", "dataType": "string", "sourceColumn": "cabin_class"},
                    {"name": "travelled_flag", "dataType": "string", "sourceColumn": "travelled_flag"},
                    {"name": "trip_classification", "dataType": "string", "sourceColumn": "trip_classification"},
                    {"name": "travel_summary", "dataType": "string", "sourceColumn": "travel_summary"},
                    {"name": "policy_compliance_status", "dataType": "string", "sourceColumn": "policy_compliance_status"},
                    {"name": "quarterly_allowance_inr", "dataType": "double", "sourceColumn": "quarterly_allowance_inr"}
                ],
                "partitions": [
                    {
                        "name": "vw_travel",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": [
                                "let",
                                "    Source = try PostgreSQL.Database(\"localhost:5433\", \"travel_analytics\"){[Schema=\"public\",Item=\"vw_travel\"]}[Data]",
                                "             otherwise try PostgreSQL.Database(\"127.0.0.1:5433\", \"travel_analytics\"){[Schema=\"public\",Item=\"vw_travel\"]}[Data]",
                                "             otherwise Csv.Document(Web.Contents(\"http://localhost:8000/api/export/csv\"), [Delimiter=\",\", Columns=26, Encoding=65001, QuoteStyle=QuoteStyle.Rtf])",
                                "in",
                                "    Source"
                            ]
                        }
                    }
                ],
                "measures": [
                    {"name": "Total Flown Spend", "expression": "CALCULATE(SUM(vw_travel[amount_inr]), vw_travel[travelled_flag] = \"Y\")"},
                    {"name": "Total Flown Bookings", "expression": "CALCULATE(COUNTROWS(vw_travel), vw_travel[travelled_flag] = \"Y\")"},
                    {"name": "Total Trips", "expression": "DISTINCTCOUNT(vw_travel[trip_id])"},
                    {"name": "Total Allocated Budget", "expression": "SUM(vw_travel[quarterly_allowance_inr])"}
                ]
            }
        ]
    }
}

schema_bytes = json.dumps(model_schema).encode("utf-16-le")

content_types_xml = """<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="json" ContentType="" /><Override PartName="/Version" ContentType="" /><Override PartName="/DiagramLayout" ContentType="" /><Override PartName="/Settings" ContentType="application/json" /><Override PartName="/Metadata" ContentType="application/json" /><Override PartName="/DataModelSchema" ContentType="" /><Override PartName="/Report/Layout" ContentType="" /><Override PartName="/Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json" ContentType="" /></Types>""".encode("utf-8")

with zipfile.ZipFile(out_pbit, "w", compression=zipfile.ZIP_DEFLATED) as zout:
    zout.writestr("[Content_Types].xml", content_types_xml)
    zout.writestr("Version", version_data)
    zout.writestr("DiagramLayout", diagram_layout)
    zout.writestr("Settings", settings_data)
    zout.writestr("Metadata", metadata_data)
    zout.writestr("DataModelSchema", schema_bytes)
    zout.writestr("Report/Layout", layout_data)
    zout.writestr("Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json", static_theme)

# Also copy to root and Downloads
root_pbit = os.path.join(base_dir, "..", "Corporate_Travel_Analytics.pbit")
shutil.copy2(out_pbit, root_pbit)

downloads_path = os.path.expanduser(r"~\Downloads\Corporate_Travel_Analytics.pbit")
try:
    shutil.copy2(out_pbit, downloads_path)
    print(f"Copied to {downloads_path}")
except Exception as e:
    print(f"Downloads copy note: {e}")

print(f"Successfully generated clean PBIT with partition: {out_pbit}, size: {os.path.getsize(out_pbit)} bytes")
