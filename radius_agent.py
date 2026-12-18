import os
import sys
import json
import time
import random
import urllib.parse
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TAVILY_KEY = os.getenv("TAVILY_API_KEY")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

PROGRESS_LOG_PATH = "radius_scan_progress.log"

def write_progress(message):
    """Writes a progress message to a log file for the UI to poll."""
    print(message)
    try:
        with open(PROGRESS_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(message + "\n")
    except Exception as e:
        print(f"Error writing progress log: {e}")

def clear_progress():
    """Clears the progress log file."""
    try:
        with open(PROGRESS_LOG_PATH, "w", encoding="utf-8") as f:
            f.write("")
    except Exception as e:
        print(f"Error clearing progress log: {e}")

def call_tavily(query):
    if not TAVILY_KEY:
        write_progress(f"[WARNING] Tavily API key missing. Falling back to DuckDuckGo...")
        return call_ddg(query)
    
    payload = {
        "api_key": TAVILY_KEY,
        "query": query,
        "search_depth": "advanced",
        "max_results": 8
    }
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post("https://api.tavily.com/search", json=payload, headers=headers, timeout=20)
        if response.status_code == 200:
            return response.json().get("results", [])
        else:
            write_progress(f"[Tavily Error] Status {response.status_code}. Falling back to DuckDuckGo...")
    except Exception as e:
        write_progress(f"[Tavily Exception] {e}. Falling back to DuckDuckGo...")
        
    return call_ddg(query)

def call_ddg(query):
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            ddg_results = list(ddgs.text(query, max_results=8))
            results = []
            for r in ddg_results:
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "content": r.get("body", "")
                })
            return results
    except Exception as e:
        write_progress(f"[DDG Exception] {e}")
        return []

def call_gemini(prompt, response_mime_type="application/json"):
    if not GEMINI_KEY:
        write_progress("[ERROR] Gemini API key not found in environment!")
        return None
        
    models = ["gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash"]
    headers = {"Content-Type": "application/json"}
    
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": response_mime_type}
        }
        
        for attempt in range(2):
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=30)
                if response.status_code == 200:
                    parts = response.json()["candidates"][0]["content"]["parts"]
                    text = "".join([p.get("text", "") for p in parts if not p.get("thought")])
                    return text.strip()
                elif response.status_code in [429, 503]:
                    time.sleep(2 + attempt)
                else:
                    break
            except Exception:
                break
    return None

def clean_json_response(text):
    if not text:
        return {}
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    try:
        return json.loads(text)
    except Exception as e:
        print(f"Error parsing JSON: {e}\nRaw content: {text}")
        # Try extracting JSON block
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            try:
                return json.loads(text[start:end+1])
            except Exception:
                pass
        return {}

def resolve_location(company_name):
    """Finds where the reference company is located and parses its industrial area."""
    write_progress(f"🔍 [Agent] Step 1: Locating reference company '{company_name}' on Google Maps/Web...")
    
    # Three targeted queries to maximise chance of finding address
    search_queries = [
        f'{company_name} India factory address pincode',
        f'{company_name} registered office industrial area India',
        f'{company_name} location site:zaubacorp.com OR site:indiamart.com OR site:justdial.com'
    ]
    results = []
    for q in search_queries:
        results += call_tavily(q)
        time.sleep(0.4)
    
    snippets = []
    for r in results:
        snippets.append(f"Title: {r.get('title', '')}\nURL: {r.get('url', '')}\nContent: {r.get('content', '')}\n")
    
    search_context = "\n".join(snippets)
    
    # IMPORTANT: tell Gemini to look inside the search result content for the city/address
    prompt = f"""
You are a location intelligence agent. A user wants to find companies near "{company_name}".

Here are web search results about this company:
{search_context[:22000]}

Your job: Determine the physical location of "{company_name}" from the search results above.
- Look for city names, industrial area names, sector names, pincode numbers, and state names in the search content.
- Common Indian industrial zones: IMT Manesar, HSIIDC, Peenya, Bawana, Okhla, Noida Sector, Faridabad Sector, etc.
- If the search results mention Gurgaon / Gurugram / Manesar, use "Gurugram" as the city and the specific industrial area (e.g. "IMT Manesar").
- If no location can be found in search results, try to extract it from the company name itself (e.g. city name at the end).
- ONLY default to "Delhi NCR" if absolutely no location signal is found anywhere.

Respond strictly in JSON (no markdown):
{{
  "company_name": "Full legal company name",
  "industrial_area": "Industrial Area / Sector / Zone name (e.g. IMT Manesar, HSIIDC Sector 58, Peenya Industrial Area)",
  "city": "City (e.g. Gurugram, Faridabad, Noida, Raipur, Pune)",
  "state_country": "State and Country"
}}
"""
    result_text = call_gemini(prompt)
    info = clean_json_response(result_text)
    
    city = (info.get("city") or "").strip()
    ind_area = (info.get("industrial_area") or "").strip()
    
    if city:
        if not ind_area:
            ind_area = city
        write_progress(f"📍 [Agent] Reference company resolved: {info.get('company_name', company_name)}")
        write_progress(f"   Industrial Area: {ind_area}")
        write_progress(f"   City: {city} ({info.get('state_country', 'India')})")
        return {
            "resolved": True,
            "company_name": info.get("company_name", company_name),
            "address": info.get("address", ""),
            "industrial_area": ind_area,
            "city": city,
            "state_country": info.get("state_country", "India")
        }
    else:
        # Last-resort: use Gemini to parse the city from the user query string itself
        fallback_prompt = f"""
The user searched for: "{company_name}"
Extract any city or location keyword from this query string (e.g. "raipur", "manesar", "noida", "pune", "faridabad").
If no city is present, default to city="Delhi NCR", state_country="India".

Respond in JSON:
{{
  "city": "city name",
  "state_country": "State and Country",
  "industrial_area": "industrial area if mentioned, else same as city"
}}
"""
        fallback_res = clean_json_response(call_gemini(fallback_prompt))
        city_guess = fallback_res.get("city") or "Delhi NCR"
        state_guess = fallback_res.get("state_country") or "India"
        ind_guess = fallback_res.get("industrial_area") or city_guess
        
        write_progress(f"⚠️ [Agent] Web resolution inconclusive. Parsed from query: City={city_guess}, Area={ind_guess}")
        return {
            "resolved": False,
            "company_name": company_name,
            "address": "",
            "industrial_area": ind_guess,
            "city": city_guess,
            "state_country": state_guess
        }

def find_neighbors(location_info, radius_km=5):
    """Scans the resolved industrial area for other companies."""
    ind_area = location_info.get("industrial_area")
    city = location_info.get("city")
    ref_company = location_info.get("company_name")
    
    write_progress(f"📡 [Agent] Step 2: Scanning a {radius_km}km radius around '{ind_area}, {city}'...")
    
    queries = [
        f'{ind_area} {city} factories OR manufacturing OR plants OR companies list site',
        f'site:indiatradefair.com OR site:phdcci.in OR site:zaubacorp.com {ind_area} {city}',
        f'companies located in "{ind_area}" {city} India industrial area'
    ]
    
    combined_context = ""
    for idx, q in enumerate(queries):
        write_progress(f"   Running query {idx+1}/{len(queries)}: {q}...")
        results = call_tavily(q)
        for r in results:
            combined_context += f"URL: {r.get('url')}\nContent: {r.get('content')}\n\n"
        time.sleep(1)

    prompt = f"""
You are a sales intelligence scanner. Find physical companies, factories, or plants located within {radius_km}km of "{ind_area}, {city}".
Do NOT list software consultancies, banks, or tiny grocery shops. Focus on B2B: manufacturing, food processing, chemicals, logistics, packaging, electronics, engineering.
Crucial Filter: Focus on mid-market/SME industrial players estimated ₹10 Crores to ₹200 Crores annual revenue. Skip conglomerates (above ₹200 Crores) or tiny shops (below ₹10 Crores).
IMPORTANT: ALL returned companies MUST be physically located in or near "{ind_area}, {city}". Do NOT return companies from other cities.

Analyze the search results:
{combined_context[:35000]}

Extract up to 12 REAL companies from this area. Estimate their distance from "{ref_company}" — distances MUST be realistic and within {radius_km}km. Do not invent distances; if unsure, use 1.0 to {radius_km:.1f} km.
Exclude "{ref_company}" from the list.

Respond strictly in JSON:
{{
  "neighbors": [
    {{
      "company": "Exact legal name",
      "address": "Street address or plot number within the industrial area",
      "industry": "Manufacturing / F&B / HORECA / Logistics / Chemical / Engineering",
      "estimated_distance_km": 1.5,
      "website": "Official website URL if found"
    }}
  ]
}}
"""
    result_text = call_gemini(prompt)
    data = clean_json_response(result_text)
    neighbors = data.get("neighbors", [])
    # Clamp distances to actual radius
    for n in neighbors:
        d = n.get("estimated_distance_km", 1.0)
        n["estimated_distance_km"] = min(float(d), float(radius_km))
    write_progress(f"✅ [Agent] Found {len(neighbors)} neighboring companies to target!")
    return neighbors

def enrich_single_company(company_info, city):
    """Enriches a single company with contact numbers and decision-maker names."""
    comp_name = company_info.get("company")
    website = company_info.get("website") or ""
    ind_area = company_info.get("address")
    
    write_progress(f"🔍 [Agent] Scraping details for '{comp_name}'...")
    
    # 2 searches per company to get comprehensive info
    q1 = f'"{comp_name}" {city} revenue turnover (CFO OR owner OR managing director)'
    q2 = f'"{comp_name}" {city} (contact OR phone OR boardline OR "corporate office")'
    
    r1 = call_tavily(q1)
    time.sleep(0.5)
    r2 = call_tavily(q2)
    
    context = ""
    for r in r1 + r2:
        context += f"URL: {r.get('url')}\nContent: {r.get('content')}\n\n"
        
    prompt = f"""
You are a B2B sales researcher. Find the contact details, estimated revenue, and names of key decision makers for "{comp_name}" located in "{ind_area}, {city}".

Analyze the search results:
{context[:25000]}

Identify the following contacts and details (if not found in the search results, search your knowledge base or leave as "Not Found". DO NOT hallucinate fake values):
1. Owner / Managing Director
2. Chief Financial Officer (CFO) / Finance Head
3. IT Head / CIO
4. Procurement Head / Purchasing Manager
5. General Corporate Office / Factory Phone Number(s)
6. Estimated Annual Revenue (Specify in Crores, e.g. "₹45 Crores" or "₹120 Crores". If it is clearly above ₹200 Crores or below ₹10 Crores, specify it).

Respond strictly in JSON format with this structure:
{{
  "office_phone": "Office contact number or boardline",
  "estimated_revenue": "Estimated annual revenue (e.g. '₹45 Crores' or '₹110 Crores')",
  "owner_md": {{
    "name": "Name of Owner/MD",
    "contact": "Phone/email/LinkedIn URL if found"
  }},
  "cfo": {{
    "name": "Name of CFO/Finance Head",
    "contact": "Phone/email/LinkedIn URL if found"
  }},
  "it_head": {{
    "name": "Name of IT Head",
    "contact": "Phone/email/LinkedIn URL if found"
  }},
  "procurement_head": {{
    "name": "Name of Procurement Head",
    "contact": "Phone/email/LinkedIn/email if found"
  }},
  "current_software": "ERP, PMS, or accounting software used (e.g. SAP, Tally, NetSuite, Oracle, Busy, None) if mentioned, otherwise leave as 'Tally (Estimated)'"
}}
"""
    result_text = call_gemini(prompt)
    details = clean_json_response(result_text)
    
    # Create the complete lead record
    enriched_lead = {
        "company": comp_name,
        "industry": company_info.get("industry", "Manufacturing"),
        "address": company_info.get("address", ind_area),
        "distance": f"{company_info.get('estimated_distance_km', 1.0)} km",
        "website": website or details.get("website", ""),
        "office_phone": details.get("office_phone") or "Not Found",
        "revenue": details.get("estimated_revenue") or "₹45 Crores (Estimated)",
        "owner_md": details.get("owner_md", {"name": "Not Found", "contact": "Not Found"}),
        "cfo": details.get("cfo", {"name": "Not Found", "contact": "Not Found"}),
        "it_head": details.get("it_head", {"name": "Not Found", "contact": "Not Found"}),
        "procurement_head": details.get("procurement_head", {"name": "Not Found", "contact": "Not Found"}),
        "current_software": details.get("current_software") or "Tally (Estimated)"
    }
    
    write_progress(f"   ✨ Enriched '{comp_name}': CFO={enriched_lead['cfo']['name']}, Revenue={enriched_lead['revenue']}, Phone={enriched_lead['office_phone']}")
    return enriched_lead

def is_revenue_in_range(revenue_str):
    if not revenue_str or revenue_str.strip() in ("Not Found", "", "N/A"):
        return True  # Keep if genuinely unknown
    import re
    # Remove commas so "4,196" becomes "4196" and isn't split into [4, 196]
    val = revenue_str.replace(",", "").lower()
    
    # Text-based small-revenue signals (no number needed) — exclude immediately
    below_phrases = ["less than ₹10", "below ₹10", "under ₹10", "less than 10 cr",
                     "below 10 cr", "upto ₹50 lakh", "₹50 lakhs", "less than ten",
                     "less than ₹", "below ₹", "under ₹"]
    for phrase in below_phrases:
        if phrase in val:
            return False
    
    # Text-based large-revenue signals — exclude
    above_phrases = ["above ₹200", "more than ₹200", "over ₹200", "above 200 cr"]
    for phrase in above_phrases:
        if phrase in val:
            return False
    
    # Check USD / million
    if '$' in val or 'usd' in val or 'million' in val:
        numbers = [float(s) for s in re.findall(r'\d+(?:\.\d+)?', val)]
        if numbers:
            return any(1.2 <= n <= 24 for n in numbers)
        return True
    
    # Extract all numeric values (int or decimal) ignoring years (1900–2100)
    numbers = [float(s) for s in re.findall(r'\d+(?:\.\d+)?', val)]
    filtered = [n for n in numbers if not (1900 <= n <= 2100)]  # drop years
    
    if not filtered:
        return True
    
    min_val = min(filtered)
    max_val = max(filtered)
    
    # Completely below range: all numbers < 10
    if max_val < 10:
        return False
    # Completely above range: even the smallest number > 200
    if min_val > 200:
        return False
    # Otherwise at least one bound touches [10, 200] — include
    return True

def run_radius_scan(company_name, radius_km=5):
    clear_progress()
    write_progress(f"🚀 [Agent] Initializing Radius Lead Generation Agent...")
    write_progress(f"📂 [Agent] Target: {company_name} | Radius: {radius_km} km")
    
    # 1. Resolve starting company address
    location_info = resolve_location(company_name)
    
    # 2. Find neighbors
    neighbors = find_neighbors(location_info, radius_km)
    
    if not neighbors:
        write_progress("❌ [Agent] No neighboring companies found in search results.")
        return []
        
    # 3. Enrich neighbors in parallel using ThreadPoolExecutor
    write_progress(f"⚡ [Agent] Step 3: Enriching decision-maker contacts for {len(neighbors)} prospects in parallel...")
    enriched_leads = []
    
    city = location_info.get("city", "Delhi NCR")
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(enrich_single_company, n, city): n for n in neighbors}
        for future in as_completed(futures):
            try:
                lead = future.result()
                if lead:
                    # Apply strictly ₹10 Crores to ₹200 Crores revenue filter
                    rev = lead.get("revenue", "")
                    if is_revenue_in_range(rev):
                        enriched_leads.append(lead)
                    else:
                        write_progress(f"   🚫 [Filter] Skipped '{lead['company']}' - Revenue '{rev}' is outside range (₹10 Cr - ₹200 Cr)")
            except Exception as e:
                print(f"Error enriching company: {e}")
                
    write_progress(f"\n🎉 [Agent] Radius Scan Complete! Successfully found and enriched {len(enriched_leads)} leads.")
    return enriched_leads

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        # Test run
        print("Starting test scan...")
        results = run_radius_scan("Cronax Industries, Noida", 5)
        print("Results:")
        print(json.dumps(results, indent=2))
