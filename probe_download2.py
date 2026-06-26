"""
Deep probe for OpenPLC program file download.
Tries OpenPLC v3 specific endpoints and the list_all page.
"""
import requests
import re
import os

IP = "192.168.202.179"
PORT = 8080
BASE = f"http://{IP}:{PORT}"

s = requests.Session()
s.post(f"{BASE}/login", data={"username": "openplc", "password": "openplc"}, allow_redirects=True)

# 1. Check the programs?list_all=1 page
print("[1] Checking programs?list_all=1 ...")
r = s.get(f"{BASE}/programs?list_all=1", timeout=10)
print(f"    Status: {r.status_code}, Length: {len(r.text)}")

# Find all links and buttons on this page
links = re.findall(r'href=["\']([^"\']*)["\']', r.text)
print(f"    Links found: {links}")

# Find all form actions
forms = re.findall(r'action=["\']([^"\']*)["\']', r.text)
print(f"    Form actions: {forms}")

# Find all JavaScript onclick handlers
onclicks = re.findall(r'onclick=["\']([^"\']*)["\']', r.text)
print(f"    Onclick handlers: {onclicks}")

# Find all URLs in JavaScript
js_urls = re.findall(r'["\'](/[a-zA-Z0-9_/.?=&\-]+)["\']', r.text)
print(f"    JS URLs: {list(set(js_urls))[:30]}")

# 2. Try OpenPLC v3 specific endpoints
print("\n[2] Trying OpenPLC v3 specific endpoints...")

v3_endpoints = [
    # OpenPLC stores the ST file in various locations
    f"{BASE}/openplc.st",
    f"{BASE}/dev/openplc.st",
    f"{BASE}/st_files/openplc.st",
    f"{BASE}/st_files/38774.st",
    # The "revert" mechanism might have a download
    f"{BASE}/programs?revert=1",
    f"{BASE}/programs?download=1",
    f"{BASE}/programs?download=38774.st",
    f"{BASE}/programs?file=38774.st",
    f"{BASE}/programs?name=OpenPLC+O",
    f"{BASE}/programs?name=OpenPLC+O&download=1",
    # OpenPLC v3 known paths
    f"{BASE}/scripts/upload_program",
    f"{BASE}/scripts/download_program",
    f"{BASE}/scripts/get_st",
    # Try getting the running program
    f"{BASE}/running_program",
    f"{BASE}/current_program",
    f"{BASE}/program_source",
    # Database or config
    f"{BASE}/db/openplc.db",
    f"{BASE}/openplc.db",
    # Static files directory
    f"{BASE}/static/programs/38774.st",
    f"{BASE}/static/uploads/38774.st",
    # OpenPLC internal paths
    f"{BASE}/get_file",
    f"{BASE}/get_program",
    f"{BASE}/export",
    f"{BASE}/programs/export",
    f"{BASE}/programs/export/38774.st",
]

found = []
for url in v3_endpoints:
    try:
        r = s.get(url, allow_redirects=True, timeout=5)
        ct = r.headers.get('Content-Type', '')
        if r.status_code == 200 and 'text/html' not in ct and len(r.content) > 0:
            print(f"  [FOUND!] {url}")
            print(f"    Type: {ct}, Size: {len(r.content)} bytes")
            print(f"    Preview: {r.content[:300]}")
            found.append((url, r.content))
        elif r.status_code == 200 and len(r.text) < 200:
            print(f"  [small response] {url}: {r.text[:100]}")
        elif r.status_code not in [404, 405]:
            print(f"  [{r.status_code}] {url} ({ct}, {len(r.content)}b)")
    except:
        pass

# 3. Look at the raw HTML of programs page more carefully
print("\n[3] Analyzing Programs page HTML structure...")
r = s.get(f"{BASE}/programs", timeout=10)

# Get the full table HTML
table_match = re.search(r'<table.*?</table>', r.text, re.DOTALL)
if table_match:
    print(f"    Table HTML:\n{table_match.group()[:1000]}")

# Get the "List all programs" section
list_all_match = re.search(r'href=["\']([^"\']*list_all[^"\']*)["\']', r.text)
if list_all_match:
    print(f"\n    List all link: {list_all_match.group(1)}")

# 4. Try POST to programs endpoint (some OpenPLC versions use POST for download)
print("\n[4] Trying POST to programs endpoint...")
post_endpoints = [
    (f"{BASE}/programs", {"download": "1"}),
    (f"{BASE}/programs", {"download": "38774.st"}),
    (f"{BASE}/programs", {"action": "download"}),
    (f"{BASE}/programs", {"action": "download", "file": "38774.st"}),
    (f"{BASE}/programs", {"revert": "1", "program": "OpenPLC O"}),
    (f"{BASE}/download", {"file": "38774.st"}),
    (f"{BASE}/programs/download", {"file": "38774.st"}),
]

for url, data in post_endpoints:
    try:
        r = s.post(url, data=data, allow_redirects=True, timeout=5)
        ct = r.headers.get('Content-Type', '')
        if r.status_code == 200 and 'text/html' not in ct and len(r.content) > 0:
            print(f"  [FOUND!] POST {url} with {data}")
            print(f"    Type: {ct}, Size: {len(r.content)} bytes")
            print(f"    Preview: {r.content[:300]}")
            found.append((f"POST:{url}", r.content))
        elif r.status_code not in [404, 405]:
            print(f"  [{r.status_code}] POST {url} ({ct}, {len(r.content)}b)")
    except:
        pass

# 5. Try to access the .st file via the compiled output
# OpenPLC compiles .st files and stores them in specific locations
print("\n[5] Trying compiled file paths...")
compiled_paths = [
    f"{BASE}/static/compiled.bin",
    f"{BASE}/static/glue.so",
    f"{BASE}/static/openplc",
    f"{BASE}/dev/glue.so",
    f"{BASE}/glue.so",
]

for url in compiled_paths:
    try:
        r = s.get(url, timeout=5)
        if r.status_code == 200 and len(r.content) > 0:
            print(f"  [FOUND!] {url} ({len(r.content)} bytes)")
            found.append((url, r.content))
    except:
        pass

# Save found files
if found:
    os.makedirs("downloads", exist_ok=True)
    print(f"\n[6] Saving {len(found)} found files...")
    for url, content in found:
        safe_name = url.replace('http://', '').replace('/', '_').replace(':', '_')[-50:]
        if 'POST:' in safe_name:
            safe_name = safe_name.replace('POST_', '') + '_post'
        filepath = os.path.join("downloads", safe_name)
        with open(filepath, 'wb') as f:
            f.write(content)
        print(f"  Saved: downloads/{safe_name} ({len(content)} bytes)")
else:
    print("\n[6] No file download endpoint found via HTTP.")
    print("  Alternative methods:")
    print("  1. SSH to the Pi and find the .st file in OpenPLC's working directory")
    print("  2. The file is typically at /usr/bin/openplc/ or similar on the Pi")
    print("  3. OpenPLC v3 stores programs in an internal database, not as files")

print("\nDone!")
