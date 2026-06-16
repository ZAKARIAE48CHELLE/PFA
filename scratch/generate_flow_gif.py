import os
import math
from PIL import Image, ImageDraw, ImageFont

# Define directory and file paths
OUTPUT_DIR = r"d:\EMSI\S8\PFA\PFA\docs\assets"
os.makedirs(OUTPUT_DIR, exist_ok=True)
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "data_flow.gif")

# Animation Settings
WIDTH, HEIGHT = 960, 540
NUM_FRAMES = 90
FPS = 20

# Colors (Hex to RGB)
BG_COLOR = (11, 15, 25)          # Deep Slate Blue
TEXT_MAIN = (241, 245, 249)      # Slate 50
TEXT_MUTED = (148, 163, 184)    # Slate 400
TEXT_DARK = (15, 23, 42)         # Slate 900
ARROW_COLOR = (71, 85, 105)      # Slate 600

# Component Specific Theme Colors
COLOR_SCRAPE = (99, 102, 241)     # Indigo
COLOR_STAGE = (14, 165, 233)     # Cyan / Sky
COLOR_ETL = (20, 184, 166)       # Teal
COLOR_AI = (168, 85, 247)        # Purple
COLOR_APP = (16, 185, 129)       # Emerald / Green

# Fonts Configuration
def get_fonts():
    font_paths = [
        "C:\\Windows\\Fonts\\segoeui.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
    ]
    font_title = None
    font_body = None
    font_small = None
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                font_title = ImageFont.truetype(path, 22)
                font_body = ImageFont.truetype(path, 14)
                font_small = ImageFont.truetype(path, 11)
                break
            except Exception:
                pass
                
    if font_title is None:
        # Fallback to default
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()
        font_small = ImageFont.load_default()
        
    return font_title, font_body, font_small

FONT_TITLE, FONT_BODY, FONT_SMALL = get_fonts()

# Nodes positioning
nodes = [
    {
        "id": "scrape",
        "name": "1. SCRAPERS",
        "color": COLOR_SCRAPE,
        "x": 100, "y": 240, "w": 140, "h": 180,
        "details": ["Steam Deals", "Jumia Maroc", "Electroplanet", "Avito & Amazon"]
    },
    {
        "id": "staging",
        "name": "2. STAGING",
        "color": COLOR_STAGE,
        "x": 280, "y": 240, "w": 140, "h": 180,
        "details": ["MinIO Bucket", "auramarket-raw", "Airbyte Sync", "Staging DB Stream"]
    },
    {
        "id": "etl",
        "name": "3. AIRFLOW ETL",
        "color": COLOR_ETL,
        "x": 460, "y": 240, "w": 140, "h": 180,
        "details": ["Currency Conv.", "UUID Generation", "Idempotent Load", "Target Warehouse"]
    },
    {
        "id": "ai",
        "name": "4. AI ENGINE",
        "color": COLOR_AI,
        "x": 640, "y": 240, "w": 140, "h": 180,
        "details": ["Advanced Regression", "Discount Formulas", "Qwen Model", "Negotiation Agent"]
    },
    {
        "id": "app",
        "name": "5. AURAMARKET",
        "color": COLOR_APP,
        "x": 820, "y": 240, "w": 140, "h": 180,
        "details": ["Angular UI (4200)", "Microservices", "Live Dashboards", "Dynamic Offers"]
    }
]

def draw_glow_rect(draw, x0, y0, x1, y1, radius, color, width=1, glow_intensity=3):
    # Draw outer glow
    for i in range(glow_intensity, 0, -1):
        alpha_color = color + (int(40 / i),)
        draw.rounded_rectangle([x0 - i, y0 - i, x1 + i, y1 + i], radius=radius, outline=alpha_color, width=width)
    # Draw primary border
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, outline=color + (255,), width=width)

def draw_arrow(draw, start, end, progress=None, color=ARROW_COLOR):
    # Draw connection line
    x_start, y_start = start
    x_end, y_end = end
    draw.line([x_start, y_start, x_end, y_end], fill=color, width=2)
    
    # Arrow head
    draw.polygon([
        x_end, y_end,
        x_end - 8, y_end - 5,
        x_end - 8, y_end + 5
    ], fill=color)

    # Active moving data packet
    if progress is not None:
        px = x_start + (x_end - x_start) * progress
        py = y_start + (y_end - y_start) * progress
        # Draw packet glow
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(255, 255, 255, 30))
        draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 255, 255, 220))

def get_stage_info(frame_idx):
    if frame_idx < 18:
        return 0, "Stage 1: Web scrapers collect catalog products from Steam, Jumia, Electroplanet, etc."
    elif frame_idx < 36:
        return 1, "Stage 2: Raw data is stored in MinIO and ingested into PostgreSQL staging via Airbyte."
    elif frame_idx < 54:
        return 2, "Stage 3: Airflow runs SQL transformations, handles currency conversion and loads target warehouse."
    elif frame_idx < 72:
        return 3, "Stage 4: AI Engine predicts prices and Qwen LLM runs negotiation agents to update offers."
    else:
        return 4, "Stage 5: AuraMarket UI renders live catalog, agent interactions, and dynamic seller-buyer offers."

frames = []

for frame_idx in range(NUM_FRAMES):
    # Base RGBA image for transparency handling
    img = Image.new("RGBA", (WIDTH, HEIGHT), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img, "RGBA")

    # Title & Background accents
    draw.text((WIDTH // 2, 30), "AuraMarket End-to-End Data Pipeline Flow", fill=TEXT_MAIN, font=FONT_TITLE, anchor="mm")
    draw.line([50, 55, WIDTH - 50, 55], fill=(51, 65, 85, 255), width=1)
    
    # Identify current active stage
    active_stage_idx, stage_desc = get_stage_info(frame_idx)
    
    # Draw connections
    for i in range(len(nodes) - 1):
        n_curr = nodes[i]
        n_next = nodes[i + 1]
        
        # Calculate start & end coordinates for connection lines
        start_x = n_curr["x"] + n_curr["w"] // 2
        start_y = n_curr["y"]
        end_x = n_next["x"] - n_next["w"] // 2
        end_y = n_next["y"]
        
        # Compute packet progress if this connection is active
        progress = None
        if active_stage_idx == i:
            # Normalize progress between 0.0 and 1.0 within the stage frame window
            stage_start_frame = i * 18
            progress = (frame_idx - stage_start_frame) / 18.0
            # Clamp progress
            progress = max(0.0, min(1.0, progress))
            
        draw_arrow(draw, (start_x, start_y), (end_x, end_y), progress=progress, 
                   color=n_curr["color"] if active_stage_idx == i else ARROW_COLOR)
        
    # Draw Nodes
    for idx, node in enumerate(nodes):
        x, y, w, h = node["x"], node["y"], node["w"], node["h"]
        x0, y0 = x - w // 2, y - h // 2
        x1, y1 = x + w // 2, y + h // 2
        
        # Glow active node
        is_active = (idx == active_stage_idx)
        card_bg = (30, 41, 59, 230) if is_active else (30, 41, 59, 130)
        border_color = node["color"] if is_active else (71, 85, 105)
        
        # Fill Node Card
        draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=card_bg)
        
        # Border + Glow
        draw_glow_rect(draw, x0, y0, x1, y1, radius=12, color=border_color, width=2 if is_active else 1, glow_intensity=6 if is_active else 1)
        
        # Header Badge
        header_bg = border_color + (255,)
        draw.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y0 + 32], radius=6, fill=header_bg)
        draw.text((x, y0 + 20), node["name"], fill=TEXT_DARK if is_active else TEXT_MAIN, font=FONT_BODY, anchor="mm")
        
        # Draw details bullet points
        dy = y0 + 48
        for detail in node["details"]:
            draw.ellipse([x0 + 15, dy + 6, x0 + 19, dy + 10], fill=border_color)
            draw.text((x0 + 26, dy), detail, fill=TEXT_MAIN if is_active else TEXT_MUTED, font=FONT_SMALL)
            dy += 26

    # Bottom Status/Log Panel
    status_x0, status_y0 = 80, HEIGHT - 80
    status_x1, status_y1 = WIDTH - 80, HEIGHT - 30
    draw.rounded_rectangle([status_x0, status_y0, status_x1, status_y1], radius=8, fill=(15, 23, 42, 230), outline=(51, 65, 85), width=1)
    
    # Active indicator light
    indicator_color = nodes[active_stage_idx]["color"]
    # Blinking effect based on frame index
    if (frame_idx // 3) % 2 == 0:
        draw.ellipse([status_x0 + 20, status_y0 + 20, status_x0 + 30, status_y0 + 30], fill=indicator_color)
    else:
        draw.ellipse([status_x0 + 20, status_y0 + 20, status_x0 + 30, status_y0 + 30], fill=indicator_color + (100,))
        
    draw.text((status_x0 + 45, status_y0 + 25), stage_desc, fill=TEXT_MAIN, font=FONT_BODY, anchor="lm")

    # Add to frame list (convert to RGB for saving as GIF)
    frames.append(img.convert("RGB"))

# Save animated GIF
frames[0].save(
    OUTPUT_PATH,
    save_all=True,
    append_images=frames[1:],
    duration=int(1000 / FPS),
    loop=0
)

print(f"Animated GIF successfully saved to {OUTPUT_PATH}")
