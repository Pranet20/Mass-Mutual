import sqlite3

conn = sqlite3.connect("backend/database/travel_analytics.db")
cur = conn.cursor()
cur.execute("SELECT COUNT(*), SUM(amount_inr) FROM vw_travel")
print("Total:", cur.fetchone())
cur.execute("SELECT COUNT(*), SUM(amount_inr) FROM vw_travel WHERE travelled_flag = 'Y'")
print("Flown:", cur.fetchone())
conn.close()
