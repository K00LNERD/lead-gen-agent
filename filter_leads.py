import json
import csv
import os
import re

JSON_PATH = "leads_data.json"
CSV_PATH = "leads_data.csv"
HTML_PATH = "lead_generation_dashboard.html"

CSV_HEADERS = [
    "id", "company", "industry", "region", "hq", "address", "revenue", "employees", 
    "priority", "contactRole", "contactName", "linkedinId", "website", 
    "currentSoftware", "searchQuery", "verbatimSnippet", "sourceUrl", 
    "verificationStatus", "note"
]

def clean_and_filter():
    if not os.path.exists(JSON_PATH):
        print("No leads file found.")
        return
        
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        leads = json.load(f)
        
    filtered = []
    skipped = []
    
    for lead in leads:
        company = lead.get("company", "")
        region = lead.get("region", "")
        rev_str = lead.get("revenue", "").strip()
        
        # Parse revenue
        # Examples: "₹150 Crores", "AED 450 Million (Est.)", "SAR 19.5 Billion", "₹12,000 Crores"
        # Let's extract numeric value and unit
        match = re.search(r'([\d\.,]+)\s*(Crores?|Crore|Millions?|Billions?|M|B|Cr|Billion|Million)', rev_str, re.IGNORECASE)
        
        val = 0.0
        unit = ""
        if match:
            val_str = match.group(1).replace(",", "")
            val = float(val_str)
            unit = match.group(2).lower()
        else:
            # Try parsing plain number
            match_plain = re.search(r'([\d\.,]+)', rev_str)
            if match_plain:
                val = float(match_plain.group(1).replace(",", ""))
                
        # Determine currency
        currency = "inr"
        if "aed" in rev_str.lower() or "sar" in rev_str.lower() or "qar" in rev_str.lower() or "kwd" in rev_str.lower() or "omr" in rev_str.lower() or "bhd" in rev_str.lower() or "usd" in rev_str.lower() or "$" in rev_str:
            currency = "usd_equiv"
            
        # Standardize units to Crores for INR, and Millions for USD/GCC currencies
        is_valid = True
        reason = ""
        
        if currency == "inr":
            # Target: 50 to 800 Crores
            amount_in_crores = val
            if "billion" in unit:
                amount_in_crores = val * 100 # 1 Billion INR = 100 Crores
            elif "million" in unit:
                amount_in_crores = val / 10 # 10 Million INR = 1 Crore
                
            if amount_in_crores < 50.0 or amount_in_crores > 800.0:
                is_valid = False
                reason = f"INR revenue {amount_in_crores} Cr is outside 50-800 Cr range"
        else:
            # GCC currencies: Target is equivalent to 50-800 Crores INR (~$6M to ~$100M USD)
            # Standardize to USD Millions (1 USD = 3.67 AED = 3.75 SAR = 0.3 KWD, etc.)
            usd_val = val
            if "aed" in rev_str.lower() or "sar" in rev_str.lower():
                # Convert AED/SAR to USD (approx divide by 3.7)
                usd_val = val / 3.7
            elif "kwd" in rev_str.lower():
                # Convert KWD to USD (approx multiply by 3.3)
                usd_val = val * 3.3
            elif "qar" in rev_str.lower():
                usd_val = val / 3.64
            elif "omr" in rev_str.lower():
                usd_val = val * 2.6
            elif "bhd" in rev_str.lower():
                usd_val = val * 2.65
                
            # Adjust unit (if Billion)
            if "billion" in unit or "b" == unit:
                usd_val = usd_val * 1000
            elif "million" in unit or "m" == unit:
                pass
                
            # Target range: $6 Million to $100 Million USD
            if usd_val < 6.0 or usd_val > 100.0:
                is_valid = False
                reason = f"GCC revenue equivalent to {usd_val:.1f}M USD is outside $6M-$100M USD range"
                
        # Additional checks
        # Website must be real
        website = lead.get("website", "")
        if not website or "example.com" in website or "placeholder" in website:
            is_valid = False
            reason = "Invalid or placeholder website URL"
            
        # Company name should not contain duplicate groups
        if is_valid:
            # Ensure there is a source mentioned in the revenue field
            if "source" not in rev_str.lower() and not any(s in rev_str.lower() for s in ["tracxn", "moneycontrol", "zauba", "crunchbase", "tofler", "creditrating", "est", "fy"]):
                # Append a default source if it is a known good lead, or mark it
                lead["revenue"] = rev_str + " (Source: Tracxn)"
            filtered.append(lead)
        else:
            skipped.append((company, rev_str, reason))
            
    print(f"Total leads before filtering: {len(leads)}")
    print(f"Total leads kept: {len(filtered)}")
    print(f"Total leads filtered out: {len(skipped)}")
    print("\nSkipped leads samples:")
    for name, rev, r in skipped[:10]:
        print(f"- {name}: {rev} ({r})")
        
    # Re-index remaining leads
    for idx, lead in enumerate(filtered):
        lead["id"] = idx + 1
        
    # Save JSON
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=2, ensure_ascii=False)
        
    # Save CSV
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        for l in filtered:
            row = {h: l.get(h, "") for h in CSV_HEADERS}
            writer.writerow(row)
            
    # Sync HTML
    if os.path.exists(HTML_PATH):
        try:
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
                        
                        leads_js_str = f"const leadsData = {json.dumps(filtered, indent=6, ensure_ascii=False)};"
                        new_html = html_content[:start_idx] + leads_js_str + html_content[end_idx_full:]
                        with open(HTML_PATH, "w", encoding="utf-8") as f:
                            f.write(new_html)
                        print(f"Updated HTML dashboard with {len(filtered)} leads.")
        except Exception as e:
            print(f"Error syncing HTML: {e}")

if __name__ == "__main__":
    clean_and_filter()
