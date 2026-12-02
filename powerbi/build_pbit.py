import zipfile
import os
import json
import shutil
import zlib
import base64
import sqlite3
import csv

def build_powerbi_pbit(live_feed_url=None, feed_token=None):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    src_pbix = os.path.join(base_dir, "Corporate_Travel_Analytics.pbix")
    out_pbit = os.path.join(base_dir, "Corporate_Travel_Analytics.pbit")
    csv_path = os.path.join(base_dir, "embedded_vw_travel.csv")
    live_csv_path = os.path.join(base_dir, "vw_travel.csv")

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

    wrote_csv = False
    try:
        import sys
        backend_dir = os.path.abspath(os.path.join(base_dir, "..", "backend"))
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        from database.models import SessionLocal
        from sqlalchemy import text
        session = SessionLocal()
        try:
            res = session.execute(text("SELECT * FROM vw_travel ORDER BY travel_date DESC, ticket_id DESC"))
            col_names = list(res.keys())
            rows = res.fetchall()
            for target_csv in (csv_path, live_csv_path):
                with open(target_csv, "w", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    w.writerow(col_names)
                    w.writerows(rows)
            wrote_csv = True
        finally:
            session.close()
    except Exception as e:
        print(f"SQLAlchemy query notice: {e}")

    if not wrote_csv and db_path:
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

    if live_feed_url and feed_token:
        m_query_lines = [
            "let",
            f"    EmbeddedData = Binary.Decompress(Binary.FromText(\"{b64_deflate}\", BinaryEncoding.Base64), Compression.Deflate),",
            f"    LiveResponse = try Web.Contents(\"{live_feed_url}\", [Query=[token=\"{feed_token}\"]]) otherwise null,",
            "    SourceData = if LiveResponse <> null and Binary.Length(LiveResponse) > 0 then LiveResponse else EmbeddedData,",
            "    Source = Csv.Document(SourceData, [Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
        ]
    else:
        m_query_lines = [
            "let",
            f"    EmbeddedData = Binary.Decompress(Binary.FromText(\"{b64_deflate}\", BinaryEncoding.Base64), Compression.Deflate),",
            "    Source = Csv.Document(EmbeddedData, [Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
        ]

    m_query_lines.extend([
        "    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        "    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{",
        "        {\"ticket_id\", type text}, {\"trip_id\", type text}, {\"batch_id\", type text}, {\"employee_id\", type text},",
        "        {\"employee_name\", type text}, {\"business_unit\", type text}, {\"business_group\", type text}, {\"department\", type text},",
        "        {\"issue_date\", type date}, {\"travel_date\", type date}, {\"return_date\", type date},",
        "        {\"origin_city\", type text}, {\"origin_country\", type text}, {\"dest_city\", type text}, {\"dest_country\", type text},",
        "        {\"origin_iso\", type text}, {\"dest_iso\", type text}, {\"ticket_status\", type text},",
        "        {\"amount_original\", type number}, {\"currency\", type text}, {\"fx_rate\", type number}, {\"amount_inr\", type number},",
        "        {\"fx_rate_date\", type date}, {\"fx_source\", type text}, {\"booking_channel\", type text}, {\"cabin_class\", type text},",
        "        {\"travel_mode\", type text}, {\"dest_state\", type text}, {\"local_transit_mode\", type text},",
        "        {\"cab_allowance_inr\", type number}, {\"cab_allowance_local\", type number},",
        "        {\"hotel_name\", type text}, {\"stay_nights\", Int64.Type},",
        "        {\"stay_allowance_inr\", type number}, {\"stay_allowance_local\", type number}, {\"local_currency\", type text},",
        "        {\"travelled_flag\", type text}, {\"trip_classification\", type text}, {\"travel_summary\", type text},",
        "        {\"policy_compliance_status\", type text}, {\"policy_violation_reason\", type text},",
        "        {\"approval_status\", type text}, {\"rejection_reason\", type text}, {\"override_applied\", Int64.Type},",
        "        {\"record_hash\", type text}, {\"source_file\", type text}, {\"updated_at\", type datetime}",
        "    })",
        "in",
        "    #\"Changed Type\""
    ])

    columns_def = [
        {"name": "ticket_id", "dataType": "string", "sourceColumn": "ticket_id"},
        {"name": "trip_id", "dataType": "string", "sourceColumn": "trip_id"},
        {"name": "batch_id", "dataType": "string", "sourceColumn": "batch_id"},
        {"name": "employee_id", "dataType": "string", "sourceColumn": "employee_id"},
        {"name": "employee_name", "dataType": "string", "sourceColumn": "employee_name"},
        {"name": "business_unit", "dataType": "string", "sourceColumn": "business_unit"},
        {"name": "business_group", "dataType": "string", "sourceColumn": "business_group"},
        {"name": "department", "dataType": "string", "sourceColumn": "department"},
        {"name": "issue_date", "dataType": "dateTime", "sourceColumn": "issue_date"},
        {"name": "travel_date", "dataType": "dateTime", "sourceColumn": "travel_date"},
        {"name": "return_date", "dataType": "dateTime", "sourceColumn": "return_date"},
        {"name": "origin_city", "dataType": "string", "sourceColumn": "origin_city"},
        {"name": "origin_country", "dataType": "string", "sourceColumn": "origin_country"},
        {"name": "dest_city", "dataType": "string", "sourceColumn": "dest_city"},
        {"name": "dest_country", "dataType": "string", "sourceColumn": "dest_country"},
        {"name": "origin_iso", "dataType": "string", "sourceColumn": "origin_iso"},
        {"name": "dest_iso", "dataType": "string", "sourceColumn": "dest_iso"},
        {"name": "ticket_status", "dataType": "string", "sourceColumn": "ticket_status"},
        {"name": "amount_original", "dataType": "double", "sourceColumn": "amount_original"},
        {"name": "currency", "dataType": "string", "sourceColumn": "currency"},
        {"name": "fx_rate", "dataType": "double", "sourceColumn": "fx_rate"},
        {"name": "amount_inr", "dataType": "double", "sourceColumn": "amount_inr"},
        {"name": "fx_rate_date", "dataType": "dateTime", "sourceColumn": "fx_rate_date"},
        {"name": "fx_source", "dataType": "string", "sourceColumn": "fx_source"},
        {"name": "booking_channel", "dataType": "string", "sourceColumn": "booking_channel"},
        {"name": "cabin_class", "dataType": "string", "sourceColumn": "cabin_class"},
        {"name": "travel_mode", "dataType": "string", "sourceColumn": "travel_mode"},
        {"name": "dest_state", "dataType": "string", "sourceColumn": "dest_state"},
        {"name": "local_transit_mode", "dataType": "string", "sourceColumn": "local_transit_mode"},
        {"name": "cab_allowance_inr", "dataType": "double", "sourceColumn": "cab_allowance_inr"},
        {"name": "cab_allowance_local", "dataType": "double", "sourceColumn": "cab_allowance_local"},
        {"name": "hotel_name", "dataType": "string", "sourceColumn": "hotel_name"},
        {"name": "stay_nights", "dataType": "int64", "sourceColumn": "stay_nights"},
        {"name": "stay_allowance_inr", "dataType": "double", "sourceColumn": "stay_allowance_inr"},
        {"name": "stay_allowance_local", "dataType": "double", "sourceColumn": "stay_allowance_local"},
        {"name": "local_currency", "dataType": "string", "sourceColumn": "local_currency"},
        {"name": "travelled_flag", "dataType": "string", "sourceColumn": "travelled_flag"},
        {"name": "trip_classification", "dataType": "string", "sourceColumn": "trip_classification"},
        {"name": "travel_summary", "dataType": "string", "sourceColumn": "travel_summary"},
        {"name": "policy_compliance_status", "dataType": "string", "sourceColumn": "policy_compliance_status"},
        {"name": "policy_violation_reason", "dataType": "string", "sourceColumn": "policy_violation_reason"},
        {"name": "approval_status", "dataType": "string", "sourceColumn": "approval_status"},
        {"name": "rejection_reason", "dataType": "string", "sourceColumn": "rejection_reason"},
        {"name": "override_applied", "dataType": "int64", "sourceColumn": "override_applied"},
        {"name": "record_hash", "dataType": "string", "sourceColumn": "record_hash"},
        {"name": "source_file", "dataType": "string", "sourceColumn": "source_file"},
        {"name": "updated_at", "dataType": "dateTime", "sourceColumn": "updated_at"}
    ]

    measures_def = [
        {"name": "Total Spend", "expression": "SUM(vw_travel[amount_inr])"},
        {"name": "Total Spend INR", "expression": "SUM(vw_travel[amount_inr])"},
        {"name": "Total Completed Spend INR", "expression": "CALCULATE(SUM(vw_travel[amount_inr]), vw_travel[travelled_flag] = \"Y\")"},
        {"name": "Total Cancelled Spend INR", "expression": "CALCULATE(SUM(vw_travel[amount_inr]), vw_travel[travelled_flag] = \"N\")"},
        {"name": "Total Trips", "expression": "DISTINCTCOUNT(vw_travel[trip_id])"},
        {"name": "Trips with Travelled Legs", "expression": "CALCULATE(DISTINCTCOUNT(vw_travel[trip_id]), vw_travel[travelled_flag] = \"Y\")"},
        {"name": "Trips with Cancelled Legs", "expression": "CALCULATE(DISTINCTCOUNT(vw_travel[trip_id]), vw_travel[travelled_flag] = \"N\")"},
        {"name": "Total Tickets", "expression": "COUNTROWS(vw_travel)"},
        {"name": "Completed Travel Tickets", "expression": "CALCULATE(COUNTROWS(vw_travel), vw_travel[travelled_flag] = \"Y\")"},
        {"name": "Cancelled or Refunded Tickets", "expression": "CALCULATE(COUNTROWS(vw_travel), vw_travel[travelled_flag] = \"N\")"},
        {"name": "Trips by Month", "expression": "DISTINCTCOUNT(vw_travel[trip_id])"},
        {"name": "Trips by Business Group", "expression": "DISTINCTCOUNT(vw_travel[trip_id])"},
        {"name": "Trips by Travel Summary", "expression": "DISTINCTCOUNT(vw_travel[trip_id])"},
        {"name": "Spend by Business Group", "expression": "SUM(vw_travel[amount_inr])"},
        {"name": "Avg Spend per Trip", "expression": "DIVIDE([Total Completed Spend INR], [Trips with Travelled Legs], 0)"},
        {"name": "Policy Compliance Rate", "expression": "DIVIDE(CALCULATE(COUNTROWS(vw_travel), vw_travel[policy_compliance_status] = \"COMPLIANT\"), COUNTROWS(vw_travel), 0)"},
        {"name": "Policy Exceptions Count", "expression": "CALCULATE(COUNTROWS(vw_travel), vw_travel[policy_compliance_status] <> \"COMPLIANT\")"}
    ]

    model_schema = {
        "name": "Corporate_Travel_Analytics",
        "compatibilityLevel": 1606,
        "model": {
            "culture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-IN",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True
            },
            "dataSources": [],
            "tables": [
                {
                    "name": "vw_travel",
                    "columns": columns_def,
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
                    "measures": measures_def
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

    root_pbit = os.path.join(base_dir, "..", "Corporate_Travel_Analytics.pbit")
    shutil.copy2(out_pbit, root_pbit)

    print(f"Successfully generated clean self-contained PBIT: {out_pbit}, size: {os.path.getsize(out_pbit)} bytes")
    return out_pbit

if __name__ == "__main__":
    build_powerbi_pbit()
