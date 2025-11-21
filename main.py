#!/usr/bin/env python3
"""
Passive AirDNA Logger (Minimalist Edition)
-----------------------------------------
A clean, simple tool that sits in the background while you browse AirDNA.
It captures every listing you see and saves it to an Excel file.

No automation. No bots. No bans. Just you browsing.
"""

import asyncio
import json
import logging
import sys
import threading
from datetime import datetime
from pathlib import Path
from tkinter import Tk, ttk, scrolledtext, StringVar, filedialog, messagebox

import pandas as pd
from playwright.async_api import async_playwright

# ─── CONFIG ─────────────────────────────────────────────────────────
USER_DATA_DIR = Path.home() / ".airdna_browser_profile"
LOG_FILE = "passive_logger.log"

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()]
)

# ─── GUI ────────────────────────────────────────────────────────────
class PassiveLoggerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Passive AirDNA Logger")
        self.root.geometry("600x500")
        self.root.configure(bg="#F4F5F7")
        
        self.stop_event = threading.Event()
        self.capture_thread = None
        self.session_listings = []  # Store listings in memory for this session
        
        self._build_ui()
        
    def _build_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background="#F4F5F7")
        style.configure("TLabel", background="#F4F5F7", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), background="#0052CC", foreground="white")
        style.map("TButton", background=[("active", "#0065FF")])

        # Header
        header = ttk.Frame(self.root, padding="20 20 20 10")
        header.pack(fill="x")
        ttk.Label(header, text="Passive Logger", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(header, text="Browse normally. Listings are captured automatically.", foreground="#5E6C84").pack(anchor="w")

        # Controls
        controls = ttk.Frame(self.root, padding="20 0 20 10")
        controls.pack(fill="x")
        
        self.btn_start = ttk.Button(controls, text="Open Browser & Start", command=self.start_capture)
        self.btn_start.pack(side="left", padx=(0, 10))
        
        self.btn_save = ttk.Button(controls, text="Save Captured Data", command=self.save_data, state="disabled")
        self.btn_save.pack(side="left")

        self.lbl_count = ttk.Label(controls, text="Listings Captured: 0", font=("Segoe UI", 10, "bold"), foreground="#0052CC")
        self.lbl_count.pack(side="right", pady=5)

        # Logs
        log_frame = ttk.Frame(self.root, padding="20")
        log_frame.pack(fill="both", expand=True)
        
        ttk.Label(log_frame, text="Live Activity Log:").pack(anchor="w", pady=(0,5))
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame, height=10, bg="white", fg="#172B4D", 
            font=("Consolas", 9), relief="flat", padx=10, pady=10
        )
        self.log_text.pack(fill="both", expand=True)
        self.log("Ready to start. Click 'Open Browser' to begin.")

    def log(self, msg):
        self.root.after(0, lambda: self._log_safe(msg))

    def _log_safe(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{ts}] {msg}\n")
        self.log_text.see("end")

    def update_count(self, count):
        self.root.after(0, lambda: self.lbl_count.config(text=f"Listings Captured: {count}"))
        self.root.after(0, lambda: self.btn_save.state(["!disabled"]) if count > 0 else None)

    def start_capture(self):
        if self.capture_thread and self.capture_thread.is_alive():
            return
            
        self.stop_event.clear()
        self.btn_start.state(["disabled"])
        self.log("Launching browser...")
        
        self.capture_thread = threading.Thread(target=self._run_playwright_loop, daemon=True)
        self.capture_thread.start()

    def save_data(self):
        if not self.session_listings:
            messagebox.showinfo("Empty", "No listings captured yet.")
            return
            
        default_name = f"AirDNA_Passive_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile=default_name)
        
        if path:
            try:
                df = pd.DataFrame(self.session_listings)
                
                # Basic cleanup
                if "id" in df.columns:
                    df = df.drop_duplicates(subset=["id"])
                elif "listing_id" in df.columns:
                    df = df.drop_duplicates(subset=["listing_id"])
                
                df.to_excel(path, index=False)
                self.log(f"✅ Saved {len(df)} unique listings to {Path(path).name}")
                messagebox.showinfo("Success", f"Saved {len(df)} listings!")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _run_playwright_loop(self):
        asyncio.run(self._async_capture())

    async def _async_capture(self):
        try:
            async with async_playwright() as p:
                # Clean locks
                for lock in USER_DATA_DIR.glob("Singleton*"):
                    try: lock.unlink() 
                    except: pass

                context = await p.chromium.launch_persistent_context(
                    user_data_dir=USER_DATA_DIR,
                    headless=False,  # MUST be visible for passive mode
                    args=["--disable-blink-features=AutomationControlled"],
                    viewport={"width": 1280, "height": 900}
                )
                
                page = context.pages[0] if context.pages else await context.new_page()
                self.log("Browser opened. Navigate to AirDNA and start browsing.")
                
                # Navigate to home if blank
                if page.url == "about:blank":
                    await page.goto("https://app.airdna.co", timeout=60000)

                # ─── CAPTURE LOGIC ───
                async def handle_response(response):
                    # Filter for data endpoints
                    if "listings" in response.url or "properties" in response.url:
                        try:
                            # Only care about JSON
                            if "application/json" in response.headers.get("content-type", ""):
                                data = await response.json()
                                
                                # Try to find listings array in common locations
                                items = []
                                if isinstance(data, list):
                                    items = data
                                elif isinstance(data, dict):
                                    items = data.get("payload", {}).get("listings") or \
                                            data.get("listings") or \
                                            data.get("properties") or \
                                            data.get("items")
                                
                                if items and isinstance(items, list) and len(items) > 0:
                                    # Validate it looks like a listing (has id or revenue)
                                    sample = items[0]
                                    if "id" in sample or "listing_id" in sample or "revenue" in sample or "revenue_ltm" in sample:
                                        new_count = len(items)
                                        self.session_listings.extend(items)
                                        self.log(f"Captured batch of {new_count} listings from network.")
                                        self.update_count(len(self.session_listings))
                                        
                        except Exception:
                            pass # Silent fail on non-json or bad parse

                page.on("response", handle_response)

                # Keep alive until user closes browser
                self.log("Listening for data... (Close browser to stop)")
                
                while True:
                    if not context.pages: # All pages closed
                        break
                    if self.stop_event.is_set():
                        break
                    await asyncio.sleep(1.0)
                
                self.log("Browser closed. Session ended.")
                self.root.after(0, lambda: self.btn_start.state(["!disabled"]))

        except Exception as e:
            self.log(f"Error: {e}")
            self.root.after(0, lambda: self.btn_start.state(["!disabled"]))

if __name__ == "__main__":
    root = Tk()
    app = PassiveLoggerGUI(root)
    root.mainloop()


