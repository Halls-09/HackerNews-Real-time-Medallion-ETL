import requests
import os
import json
from datetime import datetime
import pandas as pd
import sqlite3

pd.set_option('display.max_columns', None)

API_URL = "https://hacker-news.firebaseio.com/v0/topstories.json" 


# Get ID data from API_URL
def extract_data(): 
    print("Loading Raw Data...")
    response = requests.get(API_URL,timeout=30)
    if response.status_code == 200:
        print("Load Raw Data Successed")
        raw_data = response.json()
        return raw_data

    else:
        print(f"Failed Loading {response.status_code}")
        return None

data = extract_data()


# Get data{ID} data from API_URL
store = []
for i in range(5):
    url = f"https://hacker-news.firebaseio.com/v0/item/{data[i]}.json"
    # print(f"Loading data {i}")
    res = requests.get(url , timeout=30)
    raw = res.json()
    store.append(raw)


# Write Raw data to file
# timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
# file_path = f"cs/data/lake/raw_{timestamp}.json"

# with open(file_path, "w" , encoding="utf-8") as file:
#     json.dump(store, file)

# print(f"Stored raw data to : {file_path}")
    

def transform_data(raw_store):
    df = pd.DataFrame(raw_store)
    keeps_columns = ['id','title','by','score','time','url']

    existing_columns = [col for col in keeps_columns if col in df.columns]
    df = df[existing_columns]

    if 'time' in df.columns:
        df['time'] = pd.to_datetime(df['time'],unit='s')

    # print(df.head())
    return df

clean_data = transform_data(store)
    
def load_data(df):
    conn = sqlite3.connect("cs/data/warehouse/warehouse.db")
    
    df.to_sql('top_stories',conn , if_exists='replace',index=False)

    print("Loaded CleanData to Database")
    conn.close()

load_data(clean_data)

