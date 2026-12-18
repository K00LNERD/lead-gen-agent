import json
import os

JSON_PATH = "leads_data.json"

def reset_db():
    if os.path.exists(JSON_PATH):
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            leads = json.load(f)
        print(f"Original leads count: {len(leads)}")
        
        # Keep only the first 60 leads (which are the real-world base leads)
        base_leads = leads[:60]
        print(f"Resetting database to keep only the first {len(base_leads)} base leads.")
        
        with open(JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(base_leads, f, indent=2, ensure_ascii=False)
            
        # Also remove the CSV so it gets recreated cleanly
        CSV_PATH = "leads_data.csv"
        if os.path.exists(CSV_PATH):
            os.remove(CSV_PATH)
            print("Removed old CSV file.")
    else:
        print("leads_data.json not found.")

if __name__ == "__main__":
    reset_db()
