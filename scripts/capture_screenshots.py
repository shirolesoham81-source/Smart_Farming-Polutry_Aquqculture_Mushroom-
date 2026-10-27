import os
import struct
import time
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\SOHAM\Desktop\EDI\docs\ui-screenshots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VIEWPORTS = [
    {"width": 1440, "height": 900, "is_mobile": False},
    {"width": 1024, "height": 900, "is_mobile": False},
    {"width": 768, "height": 1024, "is_mobile": True},
    {"width": 390, "height": 844, "is_mobile": True},
]

THEMES = ["light", "dark"]

PAGE_MAP = {
    "overview": "http://127.0.0.1:8000/",
    "aquaculture": "http://127.0.0.1:8000/aquaculture.html?species=rohu",
    "poultry": "http://127.0.0.1:8000/poultry.html?species=broiler",
    "mushroom": "http://127.0.0.1:8000/mushroom.html?species=oyster",
}

def get_png_dimensions(file_path):
    with open(file_path, "rb") as f:
        data = f.read(24)
        if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
            width, height = struct.unpack(">II", data[16:24])
            return width, height
    return None, None

def capture_all():
    print("=" * 60)
    print("Starting Playwright True Viewport Emulation Screenshot Capture")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disk-cache-size=1"]
        )
        
        for page_name, base_url in PAGE_MAP.items():
            print(f"\n--- Page: {page_name.upper()} ---")
            for vp in VIEWPORTS:
                w, h = vp["width"], vp["height"]
                is_mob = vp["is_mobile"]
                
                for theme in THEMES:
                    context = browser.new_context(
                        viewport={"width": w, "height": h},
                        is_mobile=is_mob,
                        has_touch=is_mob,
                        device_scale_factor=1,
                    )
                    
                    page = context.new_page()
                    sep = "&" if "?" in base_url else "?"
                    target_url = f"{base_url}{sep}theme={theme}"
                    
                    page.add_init_script(f"""
                        try {{
                            localStorage.setItem('agrisense_theme', '{theme}');
                            document.documentElement.setAttribute('data-theme', '{theme}');
                        }} catch (e) {{}}
                    """)
                    
                    page.goto(target_url, wait_until="networkidle", timeout=30000)
                    
                    page.evaluate(f"""
                        document.documentElement.setAttribute('data-theme', '{theme}');
                        localStorage.setItem('agrisense_theme', '{theme}');
                    """)
                    
                    time.sleep(0.8)
                    
                    out_filename = f"{page_name}_{w}_{theme}.png"
                    out_path = os.path.join(OUTPUT_DIR, out_filename)
                    
                    page.screenshot(path=out_path, full_page=False)
                    context.close()
                    
                    actual_w, actual_h = get_png_dimensions(out_path)
                    match_str = "MATCH" if actual_w == w and actual_h == h else "MISMATCH!"
                    status_line = f"  [{match_str}] {out_filename}: Expected {w}x{h} -> Actual {actual_w}x{actual_h} px (Width = {actual_w}px)"
                    print(status_line)
                    results.append((out_filename, w, h, actual_w, actual_h, actual_w == w and actual_h == h))
                    
        browser.close()
        
    print("\n" + "=" * 60)
    print(f"Captured and Verified {len(results)} Screenshots:")
    all_matched = all(r[5] for r in results)
    print(f"All 32 True Viewport Pixel Dimensions Matched: {all_matched}")
    print("=" * 60)
    
    import subprocess
    subprocess.run(["py", "-3.14", "scripts/generate_contact_sheet.py"], check=True)

if __name__ == "__main__":
    capture_all()
