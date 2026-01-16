import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
import threading
import time
import logging
import datetime
from reverb_client import ReverbClient
from email_notifier import EmailNotifier
from search_config import SearchConfig
from config_manager import ConfigManager

class GUIHandler(logging.Handler):
    def __init__(self, app):
        super().__init__()
        self.app = app
        
    def emit(self, record):
        try:
            msg = self.format(record)
            self.app.log(msg)
        except:
            pass

class ReverbAlertApp:
    def __init__(self, root):
        # Configure logging to show up in terminal for proof
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        
        self.root = root
        self.root.title("Reverb Price Alert - Multi-Query")
        self.root.geometry("800x700")

        self.is_running = False
        self.seen_listings = set()
        self.search_configs = [] # List[SearchConfig]

        # --- Styles ---
        style = ttk.Style()
        style.configure("TLabel", font=("Helvetica", 10))
        style.configure("TButton", font=("Helvetica", 10, "bold"))
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"))

        # --- Configuration Frame ---
        config_frame = ttk.LabelFrame(root, text="Global Settings", padding="10")
        config_frame.pack(fill="x", padx=10, pady=5)

        # API Token
        ttk.Label(config_frame, text="Reverb API Token:").grid(row=0, column=0, sticky="w")
        self.token_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.token_var, width=40, show="*").grid(row=0, column=1, padx=5, pady=2)

        # Email Settings
        ttk.Label(config_frame, text="SMTP Server:").grid(row=1, column=0, sticky="w")
        self.smtp_server_var = tk.StringVar(value="smtp.gmail.com")
        ttk.Entry(config_frame, textvariable=self.smtp_server_var, width=20).grid(row=1, column=1, sticky="w", padx=5, pady=2)

        ttk.Label(config_frame, text="SMTP Port:").grid(row=2, column=0, sticky="w")
        self.smtp_port_var = tk.StringVar(value="587")
        ttk.Entry(config_frame, textvariable=self.smtp_port_var, width=10).grid(row=2, column=1, sticky="w", padx=5, pady=2)

        ttk.Label(config_frame, text="Sender Email:").grid(row=3, column=0, sticky="w")
        self.sender_email_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.sender_email_var, width=40).grid(row=3, column=1, padx=5, pady=2)

        ttk.Label(config_frame, text="Sender Password:").grid(row=4, column=0, sticky="w")
        self.sender_pass_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.sender_pass_var, width=40, show="*").grid(row=4, column=1, padx=5, pady=2)

        ttk.Label(config_frame, text="Recipient Email:").grid(row=5, column=0, sticky="w")
        self.recipient_email_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.recipient_email_var, width=40).grid(row=5, column=1, padx=5, pady=2)
        
        ttk.Label(config_frame, text="Poll Interval (sec):").grid(row=6, column=0, sticky="w")
        self.interval_var = tk.StringVar(value="300")
        ttk.Entry(config_frame, textvariable=self.interval_var, width=10).grid(row=6, column=1, sticky="w", padx=5, pady=2)

        # --- Search Management Frame ---
        search_frame = ttk.LabelFrame(root, text="Active Searches", padding="10")
        search_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Treeview
        columns = ("query", "price_range", "offers", "auto_offer")
        self.tree = ttk.Treeview(search_frame, columns=columns, show="headings", height=8)
        self.tree.heading("query", text="Query")
        self.tree.heading("price_range", text="Price Range")
        self.tree.heading("offers", text="Offers Only?")
        self.tree.heading("auto_offer", text="Auto-Offer")
        self.tree.column("query", width=200)
        self.tree.column("price_range", width=100)
        self.tree.column("offers", width=80)
        self.tree.column("auto_offer", width=150)
        
        scrollbar = ttk.Scrollbar(search_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Buttons
        btn_frame = ttk.Frame(search_frame)
        btn_frame.pack(fill="x", pady=5)
        
        ttk.Button(btn_frame, text="Add Search", command=self.add_search_dialog).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Remove Selected", command=self.remove_search).pack(side="left", padx=5)
        
        # Save Button - Use SIDE=RIGHT to ensure visibility
        ttk.Button(btn_frame, text="Save Settings", command=self.save_settings).pack(side="right", padx=5)

        # --- Controls ---
        control_frame = ttk.Frame(root, padding="10")
        control_frame.pack(fill="x", padx=10)

        self.start_btn = ttk.Button(control_frame, text="Start Monitoring", command=self.start_monitoring)
        self.start_btn.pack(side="left", padx=5)

        self.stop_btn = ttk.Button(control_frame, text="Stop", command=self.stop_monitoring, state="disabled")
        self.stop_btn.pack(side="left", padx=5)

        # --- Console ---
        self.console = scrolledtext.ScrolledText(root, height=10, state="disabled", font=("Courier", 11))
        self.console.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Load Config on Start
        self.load_settings()
        self.setup_logging_handler()

    def load_settings(self):
        config = ConfigManager.load_config()
        if not config: return
        
        self.token_var.set(config.get('api_token', ''))
        self.smtp_server_var.set(config.get('smtp_server', 'smtp.gmail.com'))
        self.smtp_port_var.set(config.get('smtp_port', '587'))
        self.sender_email_var.set(config.get('sender_email', ''))
        self.sender_pass_var.set(config.get('sender_password', ''))
        self.recipient_email_var.set(config.get('recipient_email', ''))
        self.interval_var.set(config.get('poll_interval', '300'))
        
        searches = config.get('searches', [])
        self.search_configs = ConfigManager.dict_to_search_configs(searches)
        self.refresh_tree()
        self.log("Settings loaded from config.json")

    def save_settings(self):
        data = {
            "api_token": self.token_var.get(),
            "smtp_server": self.smtp_server_var.get(),
            "smtp_port": self.smtp_port_var.get(),
            "sender_email": self.sender_email_var.get(),
            "sender_password": self.sender_pass_var.get(),
            "recipient_email": self.recipient_email_var.get(),
            "poll_interval": self.interval_var.get(),
            "searches": ConfigManager.search_configs_to_dict(self.search_configs)
        }
        ConfigManager.save_config(data)
        self.log("Settings saved to config.json")

    def log(self, message):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        # Ensure thread safety for GUI updates
        def _update():
            self.console.config(state="normal")
            self.console.insert("end", f"[{timestamp}] {message}\n")
            self.console.see("end")
            self.console.config(state="disabled")
            
        self.root.after(0, _update)

    def setup_logging_handler(self):
        # Redirect ReverbClient logs to our GUI
        logger = logging.getLogger('reverb_client')
        logger.setLevel(logging.INFO)
        
        # Avoid duplicate handlers
        if not logger.handlers:
            handler = GUIHandler(self)
            logger.addHandler(handler)

    def add_search_dialog(self):
        # Create a popup window
        dlg = tk.Toplevel(self.root)
        dlg.title("Add Search Query")
        dlg.geometry("400x450")
        
        ttk.Label(dlg, text="Query:").pack(pady=5)
        q_var = tk.StringVar()
        ttk.Entry(dlg, textvariable=q_var).pack()
        
        ttk.Label(dlg, text="Min Price:").pack(pady=5)
        min_var = tk.StringVar()
        ttk.Entry(dlg, textvariable=min_var).pack()
        
        ttk.Label(dlg, text="Max Price:").pack(pady=5)
        max_var = tk.StringVar()
        ttk.Entry(dlg, textvariable=max_var).pack()
        
        offers_only_var = tk.BooleanVar()
        ttk.Checkbutton(dlg, text="Only items allowing offers", variable=offers_only_var).pack(pady=10)
        
        # Auto Offer section
        ttk.Label(dlg, text="--- Auto-Offer Calculation ---").pack(pady=5)
        auto_offer_var = tk.BooleanVar()
        ttk.Checkbutton(dlg, text="Enable Auto-Offer Calculation", variable=auto_offer_var).pack()
        
        strategy_var = tk.StringVar(value="PERCENT")
        ttk.Radiobutton(dlg, text="% Below Asking", variable=strategy_var, value="PERCENT").pack()
        ttk.Radiobutton(dlg, text="Fixed Amount ($)", variable=strategy_var, value="FIXED").pack()
        
        ttk.Label(dlg, text="Value (e.g. 10 for 10%, or 150 for $150):").pack(pady=5)
        val_var = tk.StringVar(value="0")
        ttk.Entry(dlg, textvariable=val_var).pack()
        
        def save():
            try:
                p_min = float(min_var.get()) if min_var.get() else None
                p_max = float(max_var.get()) if max_var.get() else None
                o_val = float(val_var.get()) if val_var.get() else 0.0
                
                config = SearchConfig(
                    query=q_var.get(),
                    price_min=p_min,
                    price_max=p_max,
                    offers_enabled_only=offers_only_var.get(),
                    auto_offer_enabled=auto_offer_var.get(),
                    offer_strategy=strategy_var.get(),
                    offer_value=o_val
                )
                self.search_configs.append(config)
                self.refresh_tree()
                self.save_settings() # Auto-save
                dlg.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid numeric input")

        ttk.Button(dlg, text="Add", command=save).pack(pady=20)

    def refresh_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for cfg in self.search_configs:
            price_str = f"{cfg.price_min or '0'} - {cfg.price_max or 'Any'}"
            offer_logic = "No"
            if cfg.auto_offer_enabled:
                if cfg.offer_strategy == "PERCENT":
                    offer_logic = f"{cfg.offer_value}% off"
                else:
                     offer_logic = f"${cfg.offer_value} fixed"
            
            self.tree.insert("", "end", values=(
                cfg.query, 
                price_str, 
                "Yes" if cfg.offers_enabled_only else "No",
                offer_logic
            ))

    def remove_search(self):
        selected = self.tree.selection()
        if not selected: return
        # Logic here assumes index parity for simplicity (be careful in production app)
        idx = self.tree.index(selected[0])
        del self.search_configs[idx]
        self.refresh_tree()
        self.save_settings() # Auto-save

    def start_monitoring(self):
        if not self.token_var.get():
            messagebox.showerror("Error", "Reverb API Token required")
            return
        if not self.search_configs:
            messagebox.showerror("Error", "Add at least one search query")
            return
            
        self.is_running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.log(f"Starting monitoring for {len(self.search_configs)} queries...")
        
        t = threading.Thread(target=self.monitor_loop, daemon=True)
        t.start()
        
    def stop_monitoring(self):
        self.is_running = False
        self.log("Stopping...")
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

    def monitor_loop(self):
        api_token = self.token_var.get()
        client = ReverbClient(api_token)
        
        try:
             email_notifier = EmailNotifier(
                self.smtp_server_var.get(),
                self.smtp_port_var.get(),
                self.sender_email_var.get(),
                self.sender_pass_var.get()
            )
        except:
            email_notifier = None # Handle gracefully
            
        recipient = self.recipient_email_var.get()
        interval = int(self.interval_var.get())

        while self.is_running:
            all_new_findings = []
            
            for config in self.search_configs:
                if not self.is_running: break
                
                try:
                    self.log(f"Querying: {config.query}")
                    listings = client.search_listings(config.query, config.price_min, config.price_max)
                    
                    found_for_this_config = []
                    for item in listings:
                        item_id = item.get("id")
                        title = item.get("title", "Unknown")
                        item_price_obj = item.get("price", {})
                        
                        # DEBUG: Log raw item details if needed, or just specific fail reasons
                        # self.log(f"Inspecting '{title}' ({item_id})")
                        
                        # DEBUG
                        # self.log(f"Checking {item_id}. Seen count: {len(self.seen_listings)}")

                        # Check Offers Enabled
                        if config.offers_enabled_only:
                            if not item.get("offers_enabled"):
                                self.log(f"  -> Skipped '{title}': Offers not enabled")
                                continue

                        if item_id in self.seen_listings:
                            self.log(f"  -> Skipped '{title}': Already seen")
                            continue

                        # Parse calculation
                        if config.auto_offer_enabled and '_parsed_price' in item:
                            price = item['_parsed_price']
                            if config.offer_strategy == "PERCENT":
                                offer = price * (1 - (config.offer_value / 100))
                            else:
                                offer = config.offer_value
                            item['_suggested_offer'] = round(offer, 2)
                        
                        # Passed all checks
                        # self.log(f"  -> MATCHED '{title}'")
                        found_for_this_config.append(item)
                        self.seen_listings.add(item_id)
                    
                    if found_for_this_config:
                        self.log(f"Found {len(found_for_this_config)} new items for '{config.query}'")
                        all_new_findings.extend(found_for_this_config)
                    else:
                        # Log if we had raw items but filtered them all out
                        if len(listings) > 0:
                            self.log(f"Ignored {len(listings)} items for '{config.query}' (already seen or didn't match filters).")
                        else:
                            self.log(f"No results returned for '{config.query}'.")
                        
                    # Polite delay between multiple queries in same loop
                    time.sleep(1)

                except Exception as e:
                    self.log(f"Error on '{config.query}': {e}")
            
            if all_new_findings and recipient and email_notifier:
                try:
                    email_notifier.send_notification(recipient, all_new_findings)
                    self.log(f"Email sent with {len(all_new_findings)} items.")
                except Exception as e:
                    self.log(f"Email failed: {e}")

            # Wait for next interval
            for _ in range(interval):
                if not self.is_running: break
                time.sleep(1)

if __name__ == "__main__":
    root = tk.Tk()
    app = ReverbAlertApp(root)
    root.mainloop()
