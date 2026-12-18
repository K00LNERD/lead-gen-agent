import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

tavily_key = os.getenv("TAVILY_API_KEY")

query = '"Chokhi Dhani" (website OR CFO OR linkedin OR job OR career OR hiring OR ERP OR SAP OR Tally OR NetSuite OR "IDS Next" OR Busy OR Opera OR PMS)'

import os
from duckduckgo_search import DDGS

query = '"Clarks Inn Group of Hotels" (website OR CFO OR linkedin OR job OR career OR hiring OR ERP OR SAP OR Tally OR NetSuite OR "IDS Next" OR Busy OR Opera OR PMS)'

print(f"Searching: {query}")
try:
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=10))
        print("Results Count:", len(results))
        for idx, r in enumerate(results):
            print(f"\n--- Result #{idx+1} ---")
            print("URL:", r.get("href"))
            print("Title:", r.get("title"))
            print("Snippet:", r.get("body")[:200])
except Exception as e:
    print("Exception:", e)

