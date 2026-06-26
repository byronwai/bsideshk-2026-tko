"""
Probe OpenPLC web API for program file download endpoints.
Tries multiple possible URLs to download the .st file.
"""
import requests
import os

IP = "192.168.202.179"
PORT = 8080
BASE = f"http://{IP}:{PORT}"

# Create session and login
s = requests.Session()
print("[1] Logging in...")
r = s.post(f"{BASE}/login", data={"username": "openplc", "password": "openplc"}, allow_redirects=True)
print(f"    Status: {r.status_code}, URL: {r.url}")

# Check if we're logged in by accessing dashboard
r = s.get(f"{BASE}/dashboard")
if "logout" in r.text.lower() or "Stop PLC" in r.text:
    print("    Login successful!")
else:
    print("    Login may have failed, trying anyway...")

# Try various download endpoints
print("\n[2] Probing download endpoints...")

# Possible download URL patterns
download_urls = [
    # Direct file access
    f"{BASE}/programs/38774.st",
    f"{BASE}/static/38774.st",
    f"{BASE}/uploads/38774.st",
    f"{BASE}/programs/download/38774.st",
    f"{BASE}/download/38774.st",
    f"{BASE}/file/38774.st",
    f"{BASE}/programs/file/38774.st",
    # OpenPLC specific patterns
    f"{BASE}/programs/1",
    f"{BASE}/program/1",
    f"{BASE}/program/1/file",
    f"{BASE}/program/1/download",
    f"{BASE}/programs/1/download",
    f"{BASE}/programs/1/file",
    # API patterns
    f"{BASE}/api/programs",
    f"{BASE}/api/programs/1",
    f"{BASE}/api/programs/1/file",
    f"{BASE}/api/programs/1/download",
    # List all programs page
    f"{BASE}/programs/all",
    f"{BASE}/all_programs",
    # OpenPLC source/ST file
    f"{BASE}/source",
    f"{BASE}/st_file",
    f"{BASE}/st",
    # OpenPLC v3 specific
    f"{BASE}/programs/upload",
    f"{BASE}/programs/get/38774.st",
    # Try downloading the compiled file
    f"{BASE}/programs/38774",
    f"{BASE}/compiled",
]

found = []
for url in download_urls:
    try:
        r = s.get(url, allow_redirects=True, timeout=5)
        status = r.status_code
        content_type = r.headers.get('Content-Type', 'unknown')
        length = len(r.content)
        
        # Check if we got actual file content (not HTML page)
        is_html = 'text/html' in content_type
        is_file = not is_html and status == 200 and length > 0
        
        if status == 200 and not is_html:
            print(f"  [FOUND!] {url}")
            print(f"    Status: {status}, Content-Type: {content_type}, Length: {length}")
            print(f"    Content preview: {r.content[:200]}")
            found.append((url, r.content))
        elif status == 200 and is_html and length < 5000:
            # Small HTML page might be an API response
            text = r.text.strip()
            if not any(x in text.lower() for x in ['<!doctype', '<html', '<!DOCTYPE']):
                print(f"  [POSSIBLE] {url}")
                print(f"    Status: {status}, Content-Type: {content_type}, Length: {length}")
                print(f"    Content: {text[:300]}")
                found.append((url, r.content))
        elif status != 404:
            print(f"  [{status}] {url} ({content_type}, {length}b)")
    except Exception as e:
        pass

# Also check the programs page HTML for any download links/buttons
print("\n[3] Checking Programs page for download links...")
r = s.get(f"{BASE}/programs", timeout=10)
import re
# Look for href links containing "download", "file", ".st", or program IDs
links = re.findall(r'href=["\']([^"\']*)["\']', r.text)
relevant_links = [l for l in links if any(k in l.lower() for k in ['download', 'file', '.st', 'program', 'source'])]
print(f"  Found {len(relevant_links)} relevant links:")
for link in relevant_links:
    print(f"    {link}")

# Also look for any JavaScript that references the file
js_refs = re.findall(r'["\']([^"\']*38774[^"\']*)["\']', r.text)
print(f"  Found {len(js_refs)} references to 38774:")
for ref in js_refs:
    print(f"    {ref}")

# Look for data attributes or buttons
buttons = re.findall(r'(?:download|file|source|export)[^"\']*', r.text, re.IGNORECASE)
print(f"  Found {len(buttons)} download/file/source keywords in page")

# Try any discovered links
for link in relevant_links:
    full_url = f"{BASE}{link}" if link.startswith('/') else f"{BASE}/{link}"
    try:
        r = s.get(full_url, timeout=5)
        if r.status_code == 200 and 'text/html' not in r.headers.get('Content-Type', ''):
            print(f"\n  [FOUND via link!] {full_url}")
            print(f"    Content-Type: {r.headers.get('Content-Type')}, Length: {len(r.content)}")
            print(f"    Preview: {r.content[:200]}")
            found.append((full_url, r.content))
    except:
        pass

# Save any found files
if found:
    print(f"\n[4] Saving {len(found)} found files...")
    for url, content in found:
        filename = url.split('/')[-1] if '/' in url else "downloaded_file"
        if not filename or filename == "":
            filename = "program_file"
        filepath = os.path.join("downloads", filename)
        os.makedirs("downloads", exist_ok=True)
        with open(filepath, 'wb') as f:
            f.write(content)
        print(f"  Saved: {filepath} ({len(content)} bytes)")
else:
    print("\n[4] No direct download endpoint found.")
    print("  The .st file may be accessible via:")
    print("  - The OpenPLC REST API (if enabled)")
    print("  - SSH/SCP to the Raspberry Pi")
    print("  - The 'List all programs' page")

# Try the "List all programs" link
print("\n[5] Checking 'List all programs' page...")
r = s.get(f"{BASE}/all_programs", timeout=10)
if r.status_code == 200:
    print(f"  Found /all_programs page ({len(r.text)} bytes)")
    # Extract program info
    program_links = re.findall(r'href=["\']([^"\']*)["\']', r.text)
    print(f"  Links on page: {program_links[:20]}")
else:
    # Try /programs/list
    r2 = s.get(f"{BASE}/programs/list", timeout=5)
    print(f"  /all_programs: {r.status_code}, /programs/list: {r2.status_code}")

print("\nDone!")
