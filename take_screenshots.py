from playwright.sync_api import sync_playwright
import os

screenshot_dir = "screenshots"
os.makedirs(screenshot_dir, exist_ok=True)

targets = [
    ("http://192.168.202.179:8080/", "192.168.202.179_login.png"),
    ("http://192.168.202.247:8080/", "192.168.202.247_login.png"),
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    
    for url, filename in targets:
        filepath = os.path.join(screenshot_dir, filename)
        print(f"Navigating to {url}...")
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(2000)
            print(f"Taking screenshot -> {filepath}")
            page.screenshot(path=filepath, full_page=False)
            print(f"  Saved: {filepath}")
        except Exception as e:
            print(f"  Error: {e}")
            # Try just viewport screenshot
            try:
                page.screenshot(path=filepath, full_page=False, timeout=10000)
                print(f"  Saved (retry): {filepath}")
            except Exception as e2:
                print(f"  Retry error: {e2}")
    
    browser.close()
    print("\nDone!")
