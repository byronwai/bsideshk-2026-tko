"""
Dump all OpenPLC webserver pages for both PLC systems.
Logs in with default credentials, navigates to each page, and captures screenshots.
"""
from playwright.sync_api import sync_playwright
import os
import time

screenshot_dir = "screenshots"
os.makedirs(screenshot_dir, exist_ok=True)

# OpenPLC pages based on sidebar navigation
pages = [
    ("dashboard",    "Dashboard"),
    ("programs",     "Programs"),
    ("slave_devices","Slave Devices"),
    ("modbus",       "Modbus"),
    ("monitoring",   "Monitoring"),
    ("hardware",     "Hardware"),
    ("users",        "Users"),
    ("settings",     "Settings"),
]

targets = [
    ("192.168.202.179", "8080"),
    ("192.168.202.247", "8080"),
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    
    for ip, port in targets:
        print(f"\n{'='*60}")
        print(f"  Dumping OpenPLC webserver: {ip}:{port}")
        print(f"{'='*60}")
        
        base_url = f"http://{ip}:{port}"
        
        # Step 1: Navigate to login page
        print(f"  [1] Navigating to login page...")
        try:
            page.goto(f"{base_url}/login", wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(1000)
        except Exception as e:
            print(f"    ERROR: {e}")
            continue
        
        # Step 2: Login with default credentials
        print(f"  [2] Logging in with openplc/openplc...")
        try:
            page.fill('input[name="username"]', 'openplc')
            page.fill('input[name="password"]', 'openplc')
            page.click('button')
            page.wait_for_timeout(3000)
            current = page.url
            print(f"    Logged in. Current URL: {current}")
        except Exception as e:
            print(f"    LOGIN ERROR: {e}")
            continue
        
        # Step 3: Navigate to each page and screenshot
        for page_slug, page_name in pages:
            filename = f"{ip}_{page_slug}.png"
            filepath = os.path.join(screenshot_dir, filename)
            
            # Try different URL patterns OpenPLC might use
            urls_to_try = [
                f"{base_url}/{page_slug}",
                f"{base_url}/{page_name.lower().replace(' ', '_')}",
            ]
            
            # Add common OpenPLC URL patterns
            if page_slug == "slave_devices":
                urls_to_try.append(f"{base_url}/slave_devices")
                urls_to_try.append(f"{base_url}/slavedevices")
            if page_slug == "modbus":
                urls_to_try.append(f"{base_url}/modbus")
                urls_to_try.append(f"{base_url}/slave_devices")
            
            captured = False
            for url in urls_to_try:
                try:
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=10000)
                    page.wait_for_timeout(1500)
                    
                    # Check if we got redirected back to login (session expired)
                    if "login" in page.url:
                        print(f"    Session expired, re-logging in...")
                        page.fill('input[name="username"]', 'openplc')
                        page.fill('input[name="password"]', 'openplc')
                        page.click('button')
                        page.wait_for_timeout(2000)
                        page.goto(url, wait_until="domcontentloaded", timeout=10000)
                        page.wait_for_timeout(1500)
                    
                    # Check if page loaded (not 404)
                    content = page.content()
                    if "404" in content and "Not Found" in content:
                        continue
                    
                    page.screenshot(path=filepath, full_page=False)
                    print(f"  [{page_name:15s}] -> {filename}  (URL: {page.url})")
                    captured = True
                    break
                except Exception as e:
                    continue
            
            if not captured:
                print(f"  [{page_name:15s}] -> FAILED (tried {len(urls_to_try)} URLs)")
        
        # Step 4: Also try clicking sidebar links directly
        print(f"\n  [Sidebar navigation dump]...")
        try:
            # Go back to dashboard first
            page.goto(f"{base_url}/dashboard", wait_until="domcontentloaded", timeout=10000)
            page.wait_for_timeout(1000)
            
            # Find all sidebar links
            sidebar_links = page.query_selector_all('.w3-bar-item, .sidebar a, nav a, [href]')
            seen_hrefs = set()
            
            for link in sidebar_links:
                try:
                    href = link.get_attribute('href')
                    text = link.inner_text().strip()
                    if href and href not in seen_hrefs and not href.startswith('#') and href != '/logout':
                        seen_hrefs.add(href)
                        if text:
                            slug = text.lower().strip().replace(' ', '_')
                        else:
                            slug = href.strip('/').replace('/', '_')
                        
                        filename = f"{ip}_sidebar_{slug}.png"
                        filepath = os.path.join(screenshot_dir, filename)
                        
                        full_url = f"{base_url}{href}" if href.startswith('/') else f"{base_url}/{href}"
                        page.goto(full_url, wait_until="domcontentloaded", timeout=10000)
                        page.wait_for_timeout(1500)
                        
                        if "login" in page.url:
                            # Re-login
                            page.fill('input[name="username"]', 'openplc')
                            page.fill('input[name="password"]', 'openplc')
                            page.click('button')
                            page.wait_for_timeout(2000)
                            continue
                        
                        page.screenshot(path=filepath, full_page=False)
                        print(f"  [{text:15s}] -> {filename}  (href: {href})")
                except:
                    continue
        except Exception as e:
            print(f"    Sidebar dump error: {e}")
    
    browser.close()
    print(f"\nDone! All screenshots saved to {screenshot_dir}/")
