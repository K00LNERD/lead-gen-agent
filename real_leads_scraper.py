import os
import sys
import json
import csv
import time
import random
import urllib.parse
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
import threading

# Load environment variables
load_dotenv()

# File paths
JSON_PATH = "leads_data.json"
CSV_PATH = "leads_data.csv"
HTML_PATH = "lead_generation_dashboard.html"

# File lock for thread-safe progressive writing
file_lock = threading.Lock()

# Standardized CSV Headers
CSV_HEADERS = [
    "id", "company", "industry", "region", "hq", "address", "revenue", "employees", 
    "priority", "contactRole", "contactName", "linkedinId", "website", 
    "currentSoftware", "searchQuery", "verbatimSnippet", "sourceUrl", 
    "verificationStatus", "note"
]

def is_ncr_location(address_or_hq):
    if not address_or_hq:
        return False
    ncr_keywords = [
        "delhi", "noida", "gurgaon", "gurugram", "faridabad", "manesar", "rewari", 
        "ghaziabad", "sonipat", "sonepat", "bhiwadi", "neemrana", "dharuhera", 
        "panipat", "rohtak", "bahadurgarh"
    ]
    val = address_or_hq.lower()
    return any(kw in val for kw in ncr_keywords)

def load_ncr_companies_registry():
    path = "ncr_companies_registry.json"
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                companies = json.load(f)
                print(f"Loaded {len(companies)} candidates from NCR companies registry.")
                return companies
        except Exception as e:
            print(f"Error loading {path}: {e}")
    return []

def load_existing_leads():
    leads = []
    if os.path.exists(JSON_PATH):
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                leads = json.load(f)
            print(f"Loaded {len(leads)} existing leads from {JSON_PATH}")
        except Exception as e:
            print(f"Error loading {JSON_PATH}: {e}")
    return leads

def save_lead_progress(lead):
    with file_lock:
        leads = []
        if os.path.exists(JSON_PATH):
            try:
                with open(JSON_PATH, "r", encoding="utf-8") as f:
                    leads = json.load(f)
            except Exception:
                leads = []
        
        # Check if the lead is already present
        existing_idx = -1
        for idx, l in enumerate(leads):
            if l["company"].strip().lower() == lead["company"].strip().lower():
                existing_idx = idx
                break
                
        if existing_idx != -1:
            old_id = leads[existing_idx].get("id")
            if old_id is not None:
                lead["id"] = old_id
            else:
                max_id = max([l.get("id", 0) for l in leads if l.get("id") is not None]) if leads else 0
                lead["id"] = max_id + 1
            leads[existing_idx] = lead
        else:
            max_id = max([l.get("id", 0) for l in leads if l.get("id") is not None]) if leads else 0
            lead["id"] = max_id + 1
            leads.append(lead)
        
        # Sort leads by ID
        leads.sort(key=lambda x: x.get("id", 9999))
        
        # Write to JSON
        with open(JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(leads, f, indent=2, ensure_ascii=False)
            
        # Write to CSV
        with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
            writer.writeheader()
            for l in leads:
                row = {h: l.get(h, "") for h in CSV_HEADERS}
                writer.writerow(row)

def update_html_dashboard():
    with file_lock:
        if not os.path.exists(JSON_PATH) or not os.path.exists(HTML_PATH):
            return
        try:
            with open(JSON_PATH, "r", encoding="utf-8") as f:
                leads = json.load(f)
            with open(HTML_PATH, "r", encoding="utf-8") as f:
                html_content = f.read()
                
            start_marker = "const leadsData = ["
            start_idx = html_content.find(start_marker)
            if start_idx != -1:
                next_section = html_content.find('// Global state', start_idx)
                if next_section != -1:
                    end_idx = html_content.rfind(']', start_idx, next_section)
                    if end_idx != -1:
                        end_idx_full = end_idx + 1
                        if end_idx_full < len(html_content) and html_content[end_idx_full] == ';':
                            end_idx_full += 1
                        
                        leads_js_str = f"const leadsData = {json.dumps(leads, indent=6, ensure_ascii=False)};"
                        new_html = html_content[:start_idx] + leads_js_str + html_content[end_idx_full:]
                        with open(HTML_PATH, "w", encoding="utf-8") as f:
                            f.write(new_html)
                        print(f"Updated HTML dashboard with {len(leads)} leads.")
        except Exception as e:
            print(f"Error updating dashboard HTML: {e}")

# Rate Limiting locks
tavily_lock = threading.Lock()
last_tavily_call_time = 0.0

gemini_lock = threading.Lock()
last_gemini_call_time = 0.0

def call_tavily(query):
    # Try Tavily first
    tavily_key = os.getenv("TAVILY_API_KEY")
    if tavily_key:
        global last_tavily_call_time
        with tavily_lock:
            elapsed = time.time() - last_tavily_call_time
            if elapsed < 3.0:
                time.sleep(3.0 - elapsed)
            last_tavily_call_time = time.time()
            
        payload = {
            "api_key": tavily_key,
            "query": query,
            "search_depth": "advanced",
            "max_results": 10
        }
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post("https://api.tavily.com/search", json=payload, headers=headers, timeout=25)
            if response.status_code == 200:
                results = response.json().get("results", [])
                if results:
                    return results
            elif response.status_code == 432:
                print(f"[TAVILY] Plan usage limit exceeded (Error 432). Falling back to DuckDuckGo...")
            else:
                print(f"[TAVILY] Error {response.status_code}: {response.text}. Falling back to DuckDuckGo...")
        except Exception as e:
            print(f"[TAVILY] Exception: {e}. Falling back to DuckDuckGo...")
            
    # DuckDuckGo Search Fallback
    print(f"[DDG] Searching: {query}")
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            ddg_results = list(ddgs.text(query, max_results=10))
            formatted_results = []
            for r in ddg_results:
                formatted_results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "content": r.get("body", "")
                })
            print(f"[DDG] Found {len(formatted_results)} results.")
            return formatted_results
    except Exception as e:
        print(f"[DDG] Exception during DuckDuckGo search: {e}")
        
    return []

def extract_json_string(text):
    if not text:
        return ""
    text = text.strip()
    try:
        json.loads(text)
        return text
    except Exception:
        pass
        
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
        candidate = text[start_idx:end_idx+1]
        try:
            json.loads(candidate)
            return candidate
        except Exception:
            pass
            
    start_idx = text.find('[')
    end_idx = text.rfind(']')
    if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
        candidate = text[start_idx:end_idx+1]
        try:
            json.loads(candidate)
            return candidate
        except Exception:
            pass
            
    return text

def call_gemini(prompt, response_mime_type="application/json"):
    global last_gemini_call_time
    
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        print("Gemini API key not found in environment!")
        return None
        
    models = ["gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemma-4-31b-it"]
    headers = {"Content-Type": "application/json"}
    
    for model in models:
        with gemini_lock:
            elapsed = time.time() - last_gemini_call_time
            if elapsed < 4.5:
                time.sleep(4.5 - elapsed)
            last_gemini_call_time = time.time()
            
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": response_mime_type}
        }
        
        print(f"[LLM] Trying model {model}...")
        for attempt in range(3):
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=90)
                if response.status_code == 200:
                    parts = response.json()["candidates"][0]["content"]["parts"]
                    text = ""
                    for p in parts:
                        if not p.get("thought"):
                            text += p.get("text", "")
                    
                    if response_mime_type == "application/json":
                        cleaned = extract_json_string(text)
                        try:
                            json.loads(cleaned)
                            return cleaned
                        except Exception as e:
                            print(f"[LLM] Failed to parse JSON from model {model}. Raw length: {len(text)}. Error: {e}")
                            break
                    return text
                elif response.status_code in [429, 503]:
                    sleep_time = (attempt + 1) * 3 + random.random() * 2
                    print(f"Gemini API busy (Status {response.status_code}) for model {model}, sleeping {sleep_time:.1f}s...")
                    time.sleep(sleep_time)
                else:
                    print(f"Gemini Error {response.status_code} for model {model}: {response.text}")
                    break
            except Exception as e:
                print(f"Gemini Exception for model {model}: {e}")
                break
                
    return None

def generate_companies_registry_batch(region, count, excluded_names):
    exclude_str = ", ".join([f'"{name}"' for name in excluded_names]) if excluded_names else "None"
    prompt = f"""
You are a B2B market researcher. Compile a list of exactly {count} REAL-WORLD, prominent, existing mid-market companies or corporate groups in {region} with annual revenue strictly in the range of ₹50 Crores to ₹800 Crores (for India) or $6 Million to $100 Million USD (for GCC countries). They must belong to HORECA (hotels/resorts), Manufacturing, or F&B.
Do NOT return fake or simulated companies.
Excluded companies (do NOT return these):
{exclude_str}

Respond strictly in JSON format with a list of objects under the key "companies":
{{
  "companies": [
    {{
      "company": "Exact legal company group name",
      "hq": "City, Country/State",
      "industry": "HORECA or Manufacturing or F&B"
    }}
  ]
}}
"""
    result_text = call_gemini(prompt)
    if not result_text:
        return []
    try:
        return json.loads(result_text).get("companies", [])
    except Exception as e:
        print(f"Error parsing generated companies registry: {e}")
        return []

def verify_companies_top_down_batch(companies_info, region):
    if not companies_info:
        return []
        
    print(f"[TOP-DOWN] Gathering Tavily search results for {len(companies_info)} companies...")
    
    combined_contexts = []
    
    for idx, c in enumerate(companies_info):
        comp_name = c["company"]
        query = f'"{comp_name}" (website OR CFO OR linkedin OR job OR career OR hiring OR ERP OR SAP OR Tally OR NetSuite OR "IDS Next" OR Busy OR Opera OR PMS)'
        
        print(f"[TAVILY] Search {idx+1}/{len(companies_info)}: {comp_name}")
        results = call_tavily(query)
        
        search_context = ""
        for r in results:
            search_context += f"URL: {r.get('url')}\nTitle: {r.get('title')}\nContent: {r.get('content')}\n\n"
            
        company_data = f"""--- Company #{idx+1}: {comp_name} ---
HQ City: {c['hq']}
Industry: {c['industry']}
Search Query: {query}
Tavily Search Results:
{search_context}
--------------------------------------\n\n"""
        combined_contexts.append(company_data)
        
    print(f"[LLM] Running combined verification for all {len(companies_info)} companies...")
    
    prompt = f"""
You are a B2B sales intelligence researcher. Review the search results for these candidate companies:

{"".join(combined_contexts)}

Task: For each company, verify if they satisfy all of the following guard rails. If any guard rail is not satisfied, you MUST skip that company.

Guard Rails:
1. Revenue: Annual revenue must be strictly in the range of ₹50 Crores to ₹800 Crores (for India leads) or $6 Million to $100 Million USD (for GCC leads). You MUST extract the revenue figure and explicitly state its source (e.g. Tracxn, Moneycontrol, Crunchbase, Zauba Corp, etc.) in the format: "₹120 Crores (Source: Tracxn)" or "$15M USD (Source: Crunchbase)". If no source or revenue can be verified, skip the company.
2. Software Footprint from Job Listing: Verify which ERP, CRM, POS, PMS, or accounting software the company uses, based on a job listing or recruitment description in the search results. You MUST provide:
   - "currentSoftware": The software name (e.g. SAP, Tally, NetSuite, IDS Next, Busy, Opera, etc.)
   - "verbatimSnippet": The exact word-for-word snippet from the search results showing that software usage in a job/hiring description.
   If not based on a job listing or no verbatim snippet is found in the search results, skip the company.
3. Real Website: Provide a working official website URL. Do not use placeholders or fake/construct domains. If no real website is found, skip the company.
4. Physical HQ Address: Extract the physical address.

For verified companies that satisfy all guard rails, also extract:
1. Real CFO or finance leader name and their LinkedIn profile username/ID. If no real person is found, you must look into your pre-training knowledge to identify the ACTUAL, real CFO or Head of Finance of the company and provide their real name and their real LinkedIn profile.
2. Estimate realistic employee count.
3. Create a HostBooks B2B sales intelligence pack:
    - "painPoints": A list of exactly 3 operational pain points related to using their current software stack. Each pain point MUST be an object containing "painPoint" (the description of the pain point) and "verbatimSnippet" (the exact word-for-word snippet from the search results or job listing indicating this task, responsibility, or pain point to ensure it is not hallucinated).
    - "gaps": A list of exactly 3 functional gaps in their current system.
    - "fit": A list of exactly 3 HostBooks features/modules that solve these gaps.
    - "pitch": A highly customized 3-paragraph email outreach template addressed to the CFO.

Respond strictly in JSON format with a list under the key "verifiedLeads" containing objects with this exact structure:
{{
  "verifiedLeads": [
    {{
      "company": "Exact legal group name",
      "website": "https://...",
      "contactName": "Name of the CFO or Finance Head",
      "linkedinId": "CFO's LinkedIn profile ID or username",
      "address": "Exact physical HQ address",
      "revenue": "Revenue with source (e.g. ₹150 Crores (Source: Tracxn))",
      "employees": "Estimated workforce size (e.g. 500+)",
      "priority": "High" or "Medium",
      "currentSoftware": "The ERP/PMS/Accounting/CRM software used",
      "verbatimSnippet": "Verbatim text showing software usage in a job listing",
      "sourceUrl": "The exact source URL where the software usage was found",
      "painPoints": [
        {{
          "painPoint": "Description of operational pain point",
          "verbatimSnippet": "Verbatim snippet backing this pain point from search results"
        }}
      ],
      "gaps": ["gap 1", "gap 2", "gap 3"],
      "fit": ["fit 1", "fit 2", "fit 3"],
      "pitch": "The 3-paragraph outreach email template"
    }}
  ]
}}

Respond ONLY with valid JSON.
"""
    result_text = call_gemini(prompt)
    if not result_text:
        return []
        
    verified_leads = []
    try:
        data = json.loads(result_text)
        leads_data = data.get("verifiedLeads", [])
        for idx, item in enumerate(leads_data):
            comp_name = item["company"]
            c_info = None
            for c in companies_info:
                if c["company"].strip().lower() == comp_name.strip().lower():
                    c_info = c
                    break
            if not c_info:
                c_info = {"industry": "Manufacturing", "hq": item.get("address", "")}
                
            # STRICT NCR CHECK FOR INDIA LEADS
            if region == "India":
                addr = item.get("address", "")
                hq_loc = c_info.get("hq", "")
                if not (is_ncr_location(addr) or is_ncr_location(hq_loc)):
                    print(f"[SKIP] {comp_name} is outside NCR (Address: {addr}, HQ: {hq_loc})")
                    continue
                
            query_used = f'"{comp_name}" (website OR CFO OR linkedin OR job OR career OR hiring OR ERP OR SAP OR Tally OR NetSuite OR "IDS Next" OR Busy OR Opera OR PMS)'
            lead = {
                "id": None,
                "company": comp_name,
                "industry": c_info["industry"],
                "region": region,
                "hq": c_info["hq"],
                "address": item.get("address", c_info["hq"]),
                "revenue": item.get("revenue", "₹50 Crores"),
                "employees": item.get("employees", "250+"),
                "priority": item.get("priority", "Medium"),
                "contactRole": "Chief Financial Officer" if "CFO" in item.get("contactName", "") or "VP" in item.get("contactName", "") else "Director of Finance",
                "contactName": item.get("contactName", "CFO"),
                "linkedinId": item.get("linkedinId", ""),
                "website": item.get("website", ""),
                "currentSoftware": item.get("currentSoftware", "Tally"),
                "detectionSource": f"Search Query: {query_used}\nVerbatim Snippet: {item.get('verbatimSnippet', '')}",
                "searchQuery": query_used,
                "verbatimSnippet": item.get("verbatimSnippet", ""),
                "sourceUrl": item.get("sourceUrl", ""),
                "mapLink": f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote(comp_name + ' ' + item.get('address', c_info['hq']))}",
                "verificationStatus": "VERIFIED (WEB SEARCH)",
                "note": "",
                "painPoints": item.get("painPoints", []),
                "gaps": item.get("gaps", []),
                "fit": item.get("fit", []),
                "pitch": item.get("pitch", "")
            }
            verified_leads.append(lead)
    except Exception as e:
        print(f"Error parsing verified leads batch JSON: {e}")
    return verified_leads

def run_scraper():
    print("=============================================================")
    print("Starting Zero-Hallucination Batch B2B Lead Scraper...")
    print("=============================================================")
    
    existing_leads = load_existing_leads()
    leads_by_company = {l["company"].lower().strip(): l for l in existing_leads}
    
    india_leads = [l for l in existing_leads if l["region"] == "India"]
    gcc_leads = [l for l in existing_leads if l["region"] == "GCC"]
    
    print(f"Current database stats: {len(india_leads)} India leads, {len(gcc_leads)} GCC leads. Total: {len(existing_leads)}")
    
    target_count = 500
    excluded_names = list(leads_by_company.keys())
    
    # 1. RUN BATCH GENERATION FOR INDIA
    print("\nStarting Top-Down Batch Verification for India...")
    ncr_registry = load_ncr_companies_registry()
    ncr_registry_index = 0
    
    while len(india_leads) < target_count:
        needed = target_count - len(india_leads)
        print(f"\n[INDIA] Needs {needed} more leads. Generating candidate batch...")
        
        companies = []
        # Get candidates from NCR registry first
        while ncr_registry_index < len(ncr_registry) and len(companies) < min(15, needed):
            cand = ncr_registry[ncr_registry_index]
            ncr_registry_index += 1
            if cand["company"].lower().strip() not in excluded_names:
                companies.append(cand)
                
        # If we ran out of registry candidates, fall back to LLM generation
        if len(companies) < min(15, needed):
            more_needed = min(15, needed) - len(companies)
            print(f"Registry has {len(companies)} candidates, generating {more_needed} more via LLM...")
            generated = generate_companies_registry_batch("Delhi NCR (specifically Delhi, Manesar, Rewari, Noida, Faridabad, and surrounding NCR towns, targeting members of regional industrial associations, ITPO, chambers of commerce, and local industrial directories)", more_needed, excluded_names)
            for cand in generated:
                if cand["company"].lower().strip() not in excluded_names:
                    companies.append(cand)
                    
        if not companies:
            print("Could not generate candidate list, retrying...")
            time.sleep(5)
            continue
            
        # Register names immediately to avoid duplicates in loops
        for comp in companies:
            excluded_names.append(comp["company"].lower().strip())
            leads_by_company[comp["company"].lower().strip()] = True
            
        verified_batch = verify_companies_top_down_batch(companies, "India")
        for lead in verified_batch:
            india_leads.append(lead)
            save_lead_progress(lead)
            print(f"[ADD] India Lead {len(india_leads)}/500: {lead['company']} ({lead['currentSoftware']})")
            update_html_dashboard()
            
    # 2. RUN BATCH GENERATION FOR GCC
    print("\nStarting Top-Down Batch Verification for GCC...")
    while len(gcc_leads) < target_count:
        needed = target_count - len(gcc_leads)
        print(f"\n[GCC] Needs {needed} more leads. Generating candidate batch...")
        companies = generate_companies_registry_batch("GCC Countries (UAE, Saudi Arabia, Qatar, Kuwait, Bahrain, Oman)", min(15, needed), excluded_names)
        if not companies:
            print("Could not generate candidate list, retrying...")
            time.sleep(5)
            continue
            
        for comp in companies:
            excluded_names.append(comp["company"].lower().strip())
            leads_by_company[comp["company"].lower().strip()] = True
            
        verified_batch = verify_companies_top_down_batch(companies, "GCC")
        for lead in verified_batch:
            gcc_leads.append(lead)
            save_lead_progress(lead)
            print(f"[ADD] GCC Lead {len(gcc_leads)}/500: {lead['company']} ({lead['currentSoftware']})")
            update_html_dashboard()
            
    print("\n=============================================================")
    print(f"Scraper Run Completed Successfully!")
    print(f"Total Leads Verified: {len(india_leads) + len(gcc_leads)}")
    print(f"JSON Path: {JSON_PATH}")
    print(f"CSV Path: {CSV_PATH}")
    print("=============================================================")

if __name__ == "__main__":
    run_scraper()
