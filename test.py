import requests
import json

# 1. กำหนด URL ของ API ต้นทาง
API_URL = "https://jsonplaceholder.typicode.com/users"

def extract_data():
    print("Loading Data...")
    
    # 2. ยิง GET Request ไปที่ API
    response = requests.get(API_URL)
    
    # 3. เช็คว่าการดึงข้อมูลสำเร็จหรือไม่ (Status Code 200)
    if response.status_code == 200:
        # แปลงข้อมูลที่ได้มาให้อยู่ในรูปของ JSON (List of Dictionaries ใน Python)
        raw_data = response.json()
        print(f"Success Load data {len(raw_data)} List\n")
        
        # ลองพริ้นต์ดูหน้าตาข้อมูลตัวแรก
        print("First Data of List:")
        print(json.dumps(raw_data[0], indent=2))
        
        return raw_data
    else:
        print(f"Fail: {response.status_code}")
        return None

# เรียกใช้งานฟังก์ชัน
rdata = extract_data()