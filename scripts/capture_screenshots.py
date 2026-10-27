import sys
import os
import subprocess
import time

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\SOHAM\Desktop\EDI\docs\ui-screenshots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

WIDTHS = [1440, 1024, 768, 390]
THEMES = ["light", "dark"]

PAGE_MAP = {
    "overview": "http://127.0.0.1:8000/",
    "aquaculture": "http://127.0.0.1:8000/aquaculture.html",
    "poultry": "http://127.0.0.1:8000/poultry.html",
    "mushroom": "http://127.0.0.1:8000/mushroom.html",
}

def capture_page(page_name):
    base_url = PAGE_MAP[page_name]
    for width in WIDTHS:
        height = 900 if width >= 1024 else (1024 if width == 768 else 844)
        for theme in THEMES:
            sep = "&" if "?" in base_url else "?"
            target_url = f"{base_url}{sep}theme={theme}"
            out_filename = f"{page_name}_{width}_{theme}.png"
            out_path = os.path.join(OUTPUT_DIR, out_filename)
            
            cmd = [
                CHROME_PATH,
                "--headless=new",
                "--disable-gpu",
                "--incognito",
                "--disk-cache-size=1",
                f"--window-size={width},{height}",
                f"--screenshot={out_path}",
                target_url
            ]
            print(f"Capturing {page_name} [{width}px, {theme}] -> {out_filename} ...")
            subprocess.run(cmd, capture_output=True, timeout=20)
            time.sleep(0.5)

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "all"
    if target == "all":
        for p in PAGE_MAP.keys():
            capture_page(p)
        print("Done capturing all pages.")
    else:
        capture_page(target)
        print(f"Done capturing {target}.")
