import os
import json
import time
import requests
from dotenv import load_dotenv

load_dotenv()

TAVILY_KEY = os.getenv("TAVILY_API_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

# Specific directories and exhibitor directories targeting ITPO and NCR Chambers of Commerce
queries = [
    'site:indiatradefair.com "exhibitor list" OR "participant list" OR "exhibitor directory" "Delhi" OR "Noida" OR "Gurgaon" OR "Faridabad"',
    'site:phdcci.in "member list" OR "directory" OR "List of Central Members" "Delhi" OR "Noida" OR "Gurgaon"',
    'site:delhichamber.com "members" OR "directory" OR "member list"',
    '"NCR Chamber of Commerce and Industry" member directory OR list',
    'site:fiafaridabad.com member directory OR list',
    'site:nea-noida.org member directory OR list',
    'exhibitor list "AAHAR" OR "IITF" "Delhi" OR "Gurgaon" OR "Noida" OR "Faridabad" "manufacturing" OR "F&B" OR "hotel"',
    '"Gurgaon Industrial Association" member list OR directory',
    '"Manesar Industries Association" member list OR directory'
]

def call_tavily(query):
    payload = {
        "api_key": TAVILY_KEY,
        "query": query,
        "search_depth": "advanced",
        "max_results": 10
    }
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post("https://api.tavily.com/search", json=payload, headers=headers, timeout=30)
        if response.status_code == 200:
            return response.json().get("results", [])
        else:
            print(f"[TAVILY] Error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"[TAVILY] Exception: {e}")
    return []

def call_gemini(prompt):
    # Use verified gemini-3.1-flash-lite model
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={GEMINI_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        if response.status_code == 200:
            parts = response.json()["candidates"][0]["content"]["parts"]
            text = ""
            for p in parts:
                text += p.get("text", "")
            return text
        else:
            print(f"[GEMINI] Error {response.status_code}: {response.text}")
    except Exception as e:
        print(f"[GEMINI] Exception: {e}")
    return None

def harvest():
    print("=============================================================")
    print("Harvesting Real NCR Companies from ITPO & Chambers of Commerce...")
    print("=============================================================")
    
    all_results_context = ""
    for idx, q in enumerate(queries):
        print(f"Running Tavily Search {idx+1}/{len(queries)}: {q}")
        results = call_tavily(q)
        for r in results:
            all_results_context += f"Source URL: {r.get('url')}\nContent: {r.get('content')}\n\n"
        time.sleep(2)
        
    prompt = f"""
You are a B2B market researcher. Analyze these search results listing exhibitors and member companies from ITPO (Pragati Maidan), PHD Chamber of Commerce (PHDCCI), Delhi Chamber of Commerce, Faridabad Industries Association, and Noida Entrepreneurs Association:

{all_results_context[:45000]} # Truncate if too large to fit context limits

Extract a list of exactly 150 REAL-WORLD, prominent, existing mid-market companies or corporate groups that are based in Delhi NCR (Delhi, Noida, Gurgaon, Faridabad, Manesar, Ghaziabad, Rewari, Sonipat).
The companies must belong to:
- HORECA (hotels, resorts, food service)
- Manufacturing (automotive components, packaging, metals, electronics, chemicals, etc.)
- F&B (food and beverage processing, bakery, dairy, confectionery, etc.)

Estimated revenues must be in the range of ₹50 Crores to ₹800 Crores. Do NOT return giant public corporations (like Maruti Suzuki, Havells, Hero, Tata) or tiny micro-retail stores.
All companies must be headquartered/located in Delhi NCR towns.

Respond strictly in JSON format under the key "companies" with this structure:
{{
  "companies": [
    {{
      "company": "Exact legal name of the company/group",
      "hq": "City, State (e.g. Noida, Uttar Pradesh or Gurgaon, Haryana)",
      "industry": "Manufacturing or HORECA or F&B"
    }}
  ]
}}
"""
    print("Sending directory text to Gemini for candidate extraction...")
    result_text = call_gemini(prompt)
    if not result_text:
        print("Failed to get candidates from Gemini!")
        return
        
    try:
        # Clean response text if needed
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        result_text = result_text.strip()
        
        data = json.loads(result_text)
        companies = data.get("companies", [])
        print(f"Successfully extracted {len(companies)} candidate companies!")
        
        # Save to file
        output_path = "ncr_companies_registry.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(companies, f, indent=2, ensure_ascii=False)
        print(f"Saved candidate list to {output_path}")
    except Exception as e:
        print(f"Error parsing Gemini response: {e}")
        print("Raw response:", result_text)

if __name__ == "__main__":
    harvest()
