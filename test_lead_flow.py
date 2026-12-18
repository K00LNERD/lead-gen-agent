import os
import requests
import json
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

def test_lead_flow(company_name, hq):
    tavily_key = os.getenv("TAVILY_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    
    # 1. Search Tavily for software footprint
    query = f'"{company_name}" (ERP OR Tally OR SAP OR NetSuite OR "IDS Next" OR Busy OR QuickBooks) jobs OR news'
    print(f"Searching Tavily for: {query}")
    
    payload = {
        "api_key": tavily_key,
        "query": query,
        "search_depth": "advanced",
        "max_results": 5
    }
    
    headers = {"Content-Type": "application/json"}
    response = requests.post("https://api.tavily.com/search", json=payload, headers=headers)
    if response.status_code != 200:
        print("Tavily failed:", response.status_code, response.text)
        return
        
    search_results = response.json().get("results", [])
    print("Search results count:", len(search_results))
    for idx, r in enumerate(search_results, 1):
        print(f"Result {idx}: Title={r.get('title')}, URL={r.get('url')}, Snippet={r.get('content')[:150]}")
    if not search_results:
        print("No search results found.")
        return
        
    snippets = []
    for r in search_results:
        snippets.append(f"URL: {r['url']}\nTitle: {r['title']}\nContent: {r['content']}")
    search_context = "\n\n".join(snippets)
    
    # 2. Ask Gemini to extract details
    prompt = f"""
Analyze the following web search results for the company "{company_name}" based in "{hq}":

{search_context}

You must extract B2B lead generation details for this company. Respond in JSON format with the following keys:
- "company": The legal company name
- "hq": The headquarters city and state/country
- "website": The official website URL (must be a real domain from the search results)
- "current_software": The ERP, PMS, accounting or POS software used by the company as verified in the text
- "search_query": The exact query to find this information (use: '{query}')
- "verbatim_snippet": A verbatim sentence or block of text from the search results showing that software usage
- "source_url": The source URL of the snippet
- "stakeholder_name": Name of a real finance/accounting stakeholder (CFO, VP Finance, etc.) associated with the company (if not found in search, find one or leave empty)
- "linkedin_id": Stakeholder's LinkedIn profile ID or username (e.g. 'srijan-varma-123' or empty)

Respond ONLY with valid JSON.
"""

    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
    gemini_payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    
    gemini_response = requests.post(gemini_url, json=gemini_payload, headers=headers)
    if gemini_response.status_code != 200:
        print("Gemini failed:", gemini_response.status_code, gemini_response.text)
        return
        
    result_text = gemini_response.json()["candidates"][0]["content"]["parts"][0]["text"]
    print("\nExtraction Result:")
    print(result_text)

if __name__ == "__main__":
    test_lead_flow("Lemon Tree Hotels", "New Delhi, Delhi")
