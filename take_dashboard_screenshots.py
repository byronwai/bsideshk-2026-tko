from playwright.sync_api import sync_playwright
import os

screenshot_dir = "screenshots"
os.makedirs(screenshot_dir, exist_ok=True)

targets = [
    ("http://192.168.202.179:8080/", "192.168.202.179_dashboard.png"),
    ("http://192.168.202.247:8080/", "192.168.202.247_dashboard.png"),
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    
    for url, filename in targets:
        filepath = os.path.join(screenshot_dir, filename)
        print(f"Navigating to {url}...")
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(1000)
            
            # Login with default credentials
            print(f"  Logging in with openplc/openplc...")
            page.fill('input[name="username"]', 'openplc')
            page.fill('input[name="password"]', 'openplc')
            page.click('button')
            page.wait_for_timeout(3000)
            
            # Take screenshot of dashboard
            print(f"  Taking screenshot of dashboard -> {filepath}")
            page.screenshot(path=filepath, full_page=False)
            print(f"  Saved: {filepath}")
            
            # Also try to get the page title/URL
            print(f"  Current URL: {page.url}")
            print(f"  Page title: {page.title()}")
            
        except Exception as e:
            print(f"  Error: {e}")
    
    browser.close()
    print("\nDone!")
