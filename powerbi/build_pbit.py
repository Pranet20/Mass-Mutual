import zipfile
import os
import json
import shutil
import zlib
import base64
import sqlite3
import csv

def build_powerbi_pbit():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    src_pbix = os.path.join(base_dir, "Corporate_Travel_Analytics.pbix")
    out_pbit = os.path.join(base_dir, "Corporate_Travel_Analytics.pbit")
    csv_path = os.path.join(base_dir, "embedded_vw_travel.csv")
    live_csv_path = os.path.join(base_dir, "vw_travel.csv")

    # Always pull latest data from database to ensure fresh dynamic data
    db_candidates = [
        os.path.abspath(os.path.join(base_dir, "..", "backend", "database", "travel_analytics.db")),
        os.path.abspath(os.path.join(base_dir, "database", "travel_analytics.db")),
        "/app/database/travel_analytics.db"
    ]
    db_path = None
    for cand in db_candidates:
        if os.path.exists(cand):
            db_path = cand
            break

    if db_path:
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute("SELECT * FROM vw_travel ORDER BY travel_date DESC, ticket_id DESC")
            rows = cur.fetchall()
            col_names = [d[0] for d in cur.description]
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(col_names)
                w.writerows(rows)
            with open(live_csv_path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(col_names)
                w.writerows(rows)
            conn.close()
        except Exception as e:
            print(f"Database query notice: {e}")

    with open(csv_path, "rb") as f:
        csv_bytes = f.read()

    # Raw deflate (RFC 1951) for Power Query Compression.Deflate
    compressor = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=-15)
    deflated = compressor.compress(csv_bytes) + compressor.flush()
    b64_deflate = base64.b64encode(deflated).decode("ascii")

    with zipfile.ZipFile(src_pbix, "r") as z:
        layout_data = z.read("Report/Layout")
        settings_data = z.read("Settings")
        metadata_data = z.read("Metadata")
        version_data = z.read("Version")
        diagram_layout = z.read("DiagramLayout")
        static_theme = z.read("Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json")

    m_query_lines = [
        "let",
        f"    EmbeddedData = Binary.Decompress(Binary.FromText(\"{b64_deflate}\", BinaryEncoding.Base64), Compression.Deflate),",
        "    Source = Csv.Document(EmbeddedData, [Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Rtf]),",
        "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{",
        "        {\"ticket_id\", type text},",
        "        {\"trip_id\", type text},",
        "        {\"employee_id\", type text},",
        "        {\"employee_name\", type text},",
        "        {\"business_unit\", type text},",
        "        {\"business_group\", type text},",
        "        {\"department\", type text},",
        "        {\"issue_date\", type text},",
        "        {\"travel_date\", type text},",
        "        {\"return_date\", type text},",
        "        {\"origin_city\", type text},",
        "        {\"dest_city\", type text},",
        "        {\"ticket_status\", type text},",
        "        {\"amount_original\", type number},",
        "        {\"currency\", type text},",
        "        {\"fx_rate\", type number},",
        "        {\"amount_inr\", type number},",
        "        {\"booking_channel\", type text},",
        "        {\"cabin_class\", type text},",
        "        {\"travelled_flag\", type text},",
        "        {\"trip_classification\", type text},",
        "        {\"travel_summary\", type text},",
        "        {\"policy_compliance_status\", type text},",
        "        {\"quarterly_allowance_inr\", type number}",
        "    })",
        "in",
        "    #\"Changed Type\""
    ]

    model_schema = {
        "name": "Corporate_Travel_Analytics",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "en-US",
            "dataSources": [],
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
                                "expression": m_query_lines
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

    print(f"Successfully generated clean self-contained PBIT: {out_pbit}, size: {os.path.getsize(out_pbit)} bytes")
    return out_pbit

if __name__ == "__main__":
    build_powerbi_pbit()
