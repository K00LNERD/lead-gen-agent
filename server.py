import http.server
import socketserver
import json
import os
import importlib
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

PORT = 3005

class LeadDashboardHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        # Automatically redirect root path to our dashboard
        if self.path == '/' or self.path == '/index.html':
            self.path = '/lead_generation_dashboard.html'
        elif self.path == '/api/scan-status':
            log_path = 'radius_scan_progress.log'
            logs = ""
            if os.path.exists(log_path):
                try:
                    with open(log_path, 'r', encoding='utf-8') as f:
                        logs = f.read()
                except Exception as e:
                    logs = f"Error reading progress: {str(e)}"
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            response = {"status": "success", "logs": logs}
            self.wfile.write(json.dumps(response).encode('utf-8'))
            return
            
        return super().do_GET()

    def do_POST(self):
        if self.path == '/api/save-mom':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                lead_id = data.get('id')
                note = data.get('note', '')
                
                if lead_id is None:
                    self.send_error_response(400, "Missing lead ID")
                    return
                
                # Update the data in the files
                self.update_lead_note(lead_id, note)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {"status": "success", "message": "Note saved and persisted successfully"}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            except Exception as e:
                self.send_error_response(500, f"Error saving note: {str(e)}")
                
        elif self.path == '/api/scan-radius':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                company = data.get('company')
                radius = int(data.get('radius', 5))
                
                if not company:
                    self.send_error_response(400, "Missing reference company name")
                    return
                
                # Always reload radius_agent so we pick up the latest code without restarting
                import radius_agent
                importlib.reload(radius_agent)
                results = radius_agent.run_radius_scan(company, radius)
                
                response_body = json.dumps(results, ensure_ascii=False).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(response_body)))
                self.end_headers()
                self.wfile.write(response_body)
            except BrokenPipeError:
                pass  # Client disconnected mid-flight — safe to ignore
            except Exception as e:
                import traceback
                print(f"[scan-radius ERROR] {e}\n{traceback.format_exc()}")
                try:
                    self.send_error_response(500, f"Error during area scan: {str(e)}")
                except Exception:
                    pass
                
        elif self.path == '/api/import-lead':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                company_name = data.get('company')
                if not company_name:
                    self.send_error_response(400, "Missing company name")
                    return
                
                # Read existing leads to append
                json_path = 'leads_data.json'
                leads = []
                if os.path.exists(json_path):
                    with open(json_path, 'r', encoding='utf-8') as f:
                        leads = json.load(f)
                
                # Check for duplicate
                for lead in leads:
                    if lead.get('company', '').lower().strip() == company_name.lower().strip():
                        self.send_error_response(400, f"Lead '{company_name}' already exists in database.")
                        return
                
                max_id = max([l.get('id', 0) for l in leads if l.get('id') is not None]) if leads else 0
                new_id = max_id + 1
                
                addr = data.get('address', '')
                region = "India"
                if any(kw in addr.lower() for kw in ["uae", "dubai", "saudi", "gcc", "qatar", "oman", "kuwait", "bahrain"]):
                    region = "GCC"
                
                # Format to match main Lead Dashboard schema
                new_lead = {
                    "id": new_id,
                    "company": company_name,
                    "industry": data.get('industry', 'Manufacturing'),
                    "region": region,
                    "hq": data.get('address', ''),
                    "address": data.get('address', ''),
                    "revenue": "₹50 - ₹100 Crores" if region == "India" else "$10M - $25M USD",
                    "employees": "150+",
                    "priority": "High",
                    "contactRole": "Chief Financial Officer" if data.get('cfo', {}).get('name') != "Not Found" else "Owner/MD",
                    "contactName": data.get('cfo', {}).get('name') if data.get('cfo', {}).get('name') != "Not Found" else data.get('owner_md', {}).get('name', 'CFO'),
                    "linkedinId": data.get('cfo', {}).get('contact') or data.get('owner_md', {}).get('contact') or "",
                    "website": data.get('website', ''),
                    "currentSoftware": data.get('current_software', 'Tally'),
                    "sourceUrl": data.get('website', ''),
                    "verificationStatus": "VERIFIED (RADIUS SCAN)",
                    "note": f"Imported via 5km Radius Scan. Owner/MD: {data.get('owner_md', {}).get('name')}, CFO: {data.get('cfo', {}).get('name')}, IT Head: {data.get('it_head', {}).get('name')}, Procurement: {data.get('procurement_head', {}).get('name')}. Boardline: {data.get('office_phone')}",
                    "painPoints": [
                        {"painPoint": "Manual data entry overhead in legacy accounting", "verbatimSnippet": ""},
                        {"painPoint": "Delayed GST reconciliation with vendors", "verbatimSnippet": ""},
                        {"painPoint": "Lack of real-time inventory tracking", "verbatimSnippet": ""}
                    ],
                    "gaps": [
                        "No direct GST portal integration",
                        "Lack of automated inventory cost evaluation",
                        "Fragmented reporting across departments"
                    ],
                    "fit": [
                        "HostBooks Automated GST Compliance Engine",
                        "HostBooks Integrated Inventory & Warehouse Management",
                        "HostBooks Unified Multi-branch Analytics Dashboard"
                    ],
                    "pitch": f"Dear {data.get('cfo', {}).get('name') if data.get('cfo', {}).get('name') != 'Not Found' else 'Finance Leader'},\n\nI hope this email finds you well.\n\nWe recently mapped the industrial ecosystem in your area and noticed that {company_name} is running on legacy financial systems. As CFO, managing multiple spreadsheets for vendor payouts and manual GST/GSTR-2B reconciliation is likely consuming a significant amount of your team's weekly bandwidth.\n\nHostBooks ERP is designed specifically to solve these bottlenecks. By automating tax reconciliation and integrating inventory ledger with direct portal filing, we help mid-market companies reduce overhead costs by up to 35% and speed up monthly books closure.\n\nI would love to schedule a brief 10-minute introduction call next week to show you how we can streamline financial operations at {company_name}. Do you have availability on Tuesday or Wednesday?\n\nBest regards,\nHostBooks Sales Team"
                }
                
                leads.append(new_lead)
                
                # Save to leads_data.json
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(leads, f, indent=2, ensure_ascii=False)
                
                # Update HTML file
                self.update_html_with_leads('lead_generation_dashboard.html', leads)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                response = {"status": "success", "message": "Lead imported successfully", "lead": new_lead}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            except Exception as e:
                self.send_error_response(500, f"Error importing lead: {str(e)}")
        else:
            self.send_error_response(404, "Endpoint not found")

    def send_error_response(self, code, message):
        try:
            body = json.dumps({"status": "error", "message": message}, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception:
            pass  # Swallow BrokenPipeError etc.

    def update_lead_note(self, lead_id, note):
        # 1. Update leads_data.json
        json_path = 'leads_data.json'
        leads = []
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                leads = json.load(f)
            
            found = False
            for lead in leads:
                if str(lead.get('id')) == str(lead_id):
                    lead['note'] = note
                    found = True
                    break
            
            if found:
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(leads, f, indent=2, ensure_ascii=False)
                # 2. Update lead_generation_dashboard.html
                self.update_html_with_leads('lead_generation_dashboard.html', leads)

    def update_html_with_leads(self, html_path, leads):
        if os.path.exists(html_path) and leads:
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
                
            formatted_leads = json.dumps(leads, indent=6, ensure_ascii=False)
            
            start_marker = 'const leadsData = '
            start_idx = html_content.find(start_marker)
            if start_idx != -1:
                next_section = html_content.find('// Global state', start_idx)
                if next_section != -1:
                    end_idx = html_content.rfind(']', start_idx, next_section)
                    if end_idx != -1:
                        end_idx_full = end_idx + 1
                        if end_idx_full < len(html_content) and html_content[end_idx_full] == ';':
                            end_idx_full += 1
                        
                        new_html = html_content[:start_idx + len(start_marker)] + formatted_leads + ';' + html_content[end_idx_full:]
                        with open(html_path, 'w', encoding='utf-8') as f:
                            f.write(new_html)

if __name__ == '__main__':
    # Change directory to the script's directory to ensure static files are served correctly
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Allow port reuse
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    
    with socketserver.ThreadingTCPServer(("", PORT), LeadDashboardHandler) as httpd:
        print(f"Serving B2B Lead Dashboard on http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
