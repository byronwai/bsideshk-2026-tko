"""
Extract the .st file from OpenPLC by probing reload-program, 
the interactive server, and scraping the full programs list page.
"""
import requests
import re
import os
import socket

IP = "192.168.202.179"
PORT = 8080
BASE = f"http://{IP}:{PORT}"

s = requests.Session()
s.post(f"{BASE}/login", data={"username": "openplc", "password": "openplc"}, allow_redirects=True)

# 1. Try reload-program endpoint (this is what the table row onclick uses)
print("[1] Checking reload-program endpoint...")
r = s.get(f"{BASE}/reload-program?table_id=16", timeout=10)
print(f"    Status: {r.status_code}, URL: {r.url}")
print(f"    Content-Type: {r.headers.get('Content-Type')}")
print(f"    Length: {len(r.content)}")
# Check if this returns the .st content or redirects
if r.status_code == 200 and 'text/html' not in r.headers.get('Content-Type', ''):
    print(f"    [FOUND!] Non-HTML content!")
    print(f"    Preview: {r.content[:500]}")
else:
    print(f"    HTML response (redirect or page)")
    # Check if it contains any ST code
    if 'PROGRAM' in r.text or 'VAR' in r.text or 'FUNCTION' in r.text:
        print(f"    [ST CODE FOUND IN HTML!]")
        print(r.text[:1000])

# 2. Check the full programs?list_all=1 page for all programs and download options
print("\n[2] Analyzing programs?list_all=1 page...")
r = s.get(f"{BASE}/programs?list_all=1", timeout=10)
# Find ALL table rows with onclick handlers
rows = re.findall(r'<tr[^>]*onclick="([^"]*)"[^>]*>(.*?)</tr>', r.text, re.DOTALL)
print(f"    Found {len(rows)} program rows:")
for onclick, content in rows:
    # Extract program name, file, date
    cells = re.findall(r'<td>(.*?)</td>', content)
    print(f"      onclick: {onclick}")
    print(f"      cells: {cells}")

# 3. Try to get the .st file content from the database via various OpenPLC endpoints
print("\n[3] Trying more OpenPLC endpoints...")

more_endpoints = [
    # Try to get ST source through save/download endpoints
    f"{BASE}/save_st",
    f"{BASE}/get_st",
    f"{BASE}/st_source",
    f"{BASE}/program_source",
    f"{BASE}/programs/st/16",
    f"{BASE}/programs/st/38774",
    # OpenPLC v3 internal routes
    f"{BASE}/reload-program?table_id=16&download=1",
    f"{BASE}/reload-program?table_id=16&get_file=1",
    # Try to access the file through the scripts directory
    f"{BASE}/scripts/get_st_file",
    f"{BASE}/scripts/get_program?table_id=16",
    # OpenPLC stores the running ST file, try to get it
    f"{BASE}/running_st",
    f"{BASE}/current_st",
    # Try direct path patterns used by OpenPLC
    f"{BASE}/program/16",
    f"{BASE}/program/16/st",
    f"{BASE}/program/16/download",
    f"{BASE}/program/16/file",
    f"{BASE}/program/16/source",
    # Try table_id based patterns
    f"{BASE}/programs/16",
    f"{BASE}/programs/16/download",
    f"{BASE}/programs/16/st",
    f"{BASE}/programs/16/file",
    f"{BASE}/programs/16/source",
]

for url in more_endpoints:
    try:
        r = s.get(url, allow_redirects=True, timeout=5)
        ct = r.headers.get('Content-Type', '')
        # Check for ST file content (structured text)
        has_st = any(kw in r.text for kw in ['PROGRAM', 'VAR', 'FUNCTION_BLOCK', 'END_PROGRAM', '(*'])
        if r.status_code == 200 and not has_st:
            if 'text/html' not in ct and len(r.content) > 0:
                print(f"  [FOUND!] {url}")
                print(f"    Type: {ct}, Size: {len(r.content)}")
                print(f"    Preview: {r.content[:200]}")
            elif 'text/html' not in ct:
                print(f"  [{r.status_code}] {url} ({ct}, {len(r.content)}b)")
        elif has_st:
            print(f"  [ST CODE FOUND!] {url}")
            print(f"    Saving ST content...")
            filepath = os.path.join("downloads", "38774.st")
            os.makedirs("downloads", exist_ok=True)
            with open(filepath, 'w') as f:
                f.write(r.text)
            print(f"    Saved to: {filepath}")
            break
        elif r.status_code not in [404, 405]:
            print(f"  [{r.status_code}] {url} ({ct})")
    except:
        pass

# 4. Try the interactive server on port 43628
print("\n[4] Probing interactive server on port 43628...")
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    sock.connect((IP, 43628))
    # Try sending a command to get the ST file
    # OpenPLC interactive server may support commands
    sock.sendall(b"get_program\n")
    response = sock.recv(4096).decode('utf-8', errors='replace')
    print(f"    Response: {response[:500]}")
    sock.close()
except Exception as e:
    print(f"    Error: {e}")

# Also try just connecting and reading the banner
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    sock.connect((IP, 43628))
    response = sock.recv(4096).decode('utf-8', errors='replace')
    print(f"    Banner: {response[:500]}")
    sock.close()
except Exception as e:
    print(f"    Banner error: {e}")

# 5. Try to get the ST file through the OpenPLC REST API (if it exists)
print("\n[5] Trying REST API patterns...")
api_endpoints = [
    f"{BASE}/api/v1/programs",
    f"{BASE}/api/v1/programs/16",
    f"{BASE}/api/v1/programs/16/st",
    f"{BASE}/api/program/16",
    f"{BASE}/api/program/16/st",
    f"{BASE}/api/program/16/download",
    f"{BASE}/api/st/16",
    f"{BASE}/rest/programs",
    f"{BASE}/rest/programs/16",
    f"{BASE}/rest/programs/16/st",
]

for url in api_endpoints:
    try:
        r = s.get(url, timeout=5)
        if r.status_code == 200:
            print(f"  [{r.status_code}] {url}")
            print(f"    Content: {r.text[:300]}")
    except:
        pass

# 6. Brute-force check the programs page for any hidden download functionality
print("\n[6] Checking programs page JavaScript for download functionality...")
r = s.get(f"{BASE}/programs", timeout=10)
# Find all JavaScript in the page
scripts = re.findall(r'<script[^>]*>(.*?)</script>', r.text, re.DOTALL)
for i, script in enumerate(scripts):
    if script.strip():
        print(f"  Script {i}: {script.strip()[:300]}")

# Find all function calls that might relate to downloading
download_patterns = re.findall(r'(?:download|get_file|get_program|fetch|ajax|XMLHttp)[^;]*', r.text, re.IGNORECASE)
print(f"  Download-related patterns: {download_patterns[:10]}")

print("\nDone!")
