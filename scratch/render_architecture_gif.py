import os
import time
from PIL import Image
from playwright.sync_api import sync_playwright

# File paths
HTML_PATH = r"d:\EMSI\S8\PFA\PFA\docs\assets\interactive_architecture.html"
OUTPUT_DIR = r"d:\EMSI\S8\PFA\PFA\docs\assets"
os.makedirs(OUTPUT_DIR, exist_ok=True)
GIF_OUTPUT_PATH = os.path.join(OUTPUT_DIR, "architecture_flow.gif")

def render_gif():
    # Convert file path to browser URL
    url = "file:///" + HTML_PATH.replace("\\", "/")
    print(f"Loading URL: {url}")

    frames = []
    
    with sync_playwright() as p:
        # Launch Chromium headless browser
        print("Launching browser...")
        browser = p.chromium.launch(headless=True)
        # Use a high-resolution viewport to capture all nodes and text clearly
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        
        page.goto(url)
        print("Page loaded. Waiting for SVG connectors to render...")
        time.sleep(2)  # Give time for dynamic SVG line drawing scripts to compute
        
        # We will cycle through the 10 walkthrough steps defined in the HTML
        num_steps = 10
        
        for step in range(num_steps):
            print(f"Rendering step {step + 1}/{num_steps}...")
            # Trigger the JavaScript showStep function on the page
            page.evaluate(f"showStep({step})")
            
            # Wait for CSS transitions to settle
            time.sleep(1.0)
            
            # Capture the screenshot of the page as raw bytes
            screenshot_bytes = page.screenshot(full_page=False)
            
            # Load into Pillow Image
            from io import BytesIO
            img = Image.open(BytesIO(screenshot_bytes))
            frames.append(img.convert("RGB"))
            
        print("Closing browser...")
        browser.close()

    if not frames:
        print("Error: No frames were rendered.")
        return

    # Save the frames as an animated slideshow GIF
    # 3000ms (3 seconds) per frame so viewers can easily read the descriptions
    print(f"Saving animated GIF to: {GIF_OUTPUT_PATH}")
    frames[0].save(
        GIF_OUTPUT_PATH,
        save_all=True,
        append_images=frames[1:],
        duration=3000,
        loop=0
    )
    print("Animated architecture GIF generated successfully!")

if __name__ == "__main__":
    render_gif()
