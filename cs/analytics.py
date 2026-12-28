import sqlite3
import pandas as pd
pd.set_option('display.max_columns', None)
conn = sqlite3.connect("cs/data/warehouse/warehouse.db")

query = """SELECT title, by, score, time 
            FROM top_stories 
            ORDER BY score DESC
        """

df = pd.read_sql(query,conn)

print(df)

conn.close()