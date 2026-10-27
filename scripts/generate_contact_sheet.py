import os

DIR = r"C:\Users\SOHAM\Desktop\EDI\docs\ui-screenshots"
PAGES = ["overview", "aquaculture", "poultry", "mushroom"]
WIDTHS = [1440, 1024, 768, 390]
THEMES = ["light", "dark"]

html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Agrisense AI — Monochrome Instrument v2 Screenshot Contact Sheet</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0b0b0c; color: #ececee; margin: 0; padding: 24px; }
    h1 { font-size: 20px; font-weight: 600; margin-bottom: 8px; color: #34d399; }
    p { font-size: 13px; color: #a1a1aa; margin-bottom: 24px; }
    .page-section { margin-bottom: 40px; border-bottom: 1px solid #232326; padding-bottom: 32px; }
    .page-title { font-size: 16px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 16px; color: #ffffff; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .card { background: #111113; border: 1px solid #232326; border-radius: 8px; overflow: hidden; padding: 12px; }
    .card-meta { font-size: 12px; color: #8b8b94; margin-bottom: 8px; display: flex; justify-content: space-between; font-weight: 500; }
    img { width: 100%; height: auto; display: block; border-radius: 4px; border: 1px solid #232326; background: #fff; }
  </style>
</head>
<body>
  <h1>Agrisense AI — Monochrome Instrument v2 Screenshot Contact Sheet</h1>
  <p>32 Verification Screenshots: 4 Routes &times; 4 Responsive Viewports (1440px, 1024px, 768px, 390px) &times; 2 Themes (Light, Dark)</p>
"""

for page in PAGES:
    html += f'<div class="page-section">\n'
    html += f'  <div class="page-title">{page} Page</div>\n'
    html += f'  <div class="grid">\n'
    for width in WIDTHS:
        for theme in THEMES:
            fname = f"{page}_{width}_{theme}.png"
            html += f"""    <div class="card">
      <div class="card-meta">
        <span><b>{page.upper()}</b> &bull; {width}px</span>
        <span>{theme.upper()}</span>
      </div>
      <a href="{fname}" target="_blank"><img src="{fname}" alt="{page} {width}px {theme}" loading="lazy"></a>
    </div>\n"""
    html += f'  </div>\n</div>\n'

html += """
</body>
</html>
"""

out_path = os.path.join(DIR, "contact_sheet.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Generated contact sheet at {out_path}")
