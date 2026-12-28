import requests
import pandas as pd
from pathlib import Path

API = "https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol=IBM&apikey=demo"


def extract_data():
    print("Loading Data...")
    response = requests.get(API, timeout=30)

    if response.status_code == 200:
        raw_data = response.json()
        print("Success")
        return raw_data

    print(f"Fail Loading {response.status_code}")
    return None


def transform_data(raw_data):
    if not raw_data or "Time Series (Daily)" not in raw_data:
        raise ValueError("Invalid API response format")

    time_series = raw_data["Time Series (Daily)"]
    df = pd.DataFrame.from_dict(time_series, orient="index").reset_index()
    df.columns = ["date", "open", "high", "low", "close", "volume"]

    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    print(df.head())
    return df


def load_data(df):
    output_path = Path("ibm_daily.csv")
    df.to_csv(output_path, index=False)
    print(f"Saved data to {output_path}")
    return str(output_path)


def main():
    raw_data = extract_data()
    if raw_data is None:
        return

    transformed_data = transform_data(raw_data)
    load_data(transformed_data)


if __name__ == "__main__":
    main()
