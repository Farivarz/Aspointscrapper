import tkinter as tk
from tkinter import simpledialog, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageGrab, ImageTk
import datetime
import os
import keyboard
import time
import json
import random
import string
import threading

# Try to import pynput for mouse detection
try:
    from pynput import mouse
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False
    print(">>> Warnung: pynput ist nicht installiert. Rechtsklick-Funktion ist nicht verfügbar.")
    print(">>> Installieren Sie es mit: pip install pynput")

# Available actions for points
AVAILABLE_ACTIONS = [
    "Click",
    "Drag +5 pixel to left",
    "Drag +5 pixel to right",
    "Double click",
    "Right click",
    "Click +Ctrl+A",
    "Click +Ctrl+C",
    "Click +Ctrl+V",
    "Click +Delete",
    "Click +Enter",
    "Click +Ctrl+A+Ctrl+C"
]

class SequencePicker:
    def __init__(self, image_path, start_offset, start_counter, all_steps_data, output_folder):
        self.root = tk.Tk()
        self.root.title("Koordinaten-Mapping")
        self.offset_x, self.offset_y = start_offset
        self.counter = start_counter  # Continue from previous step
        self.all_steps_data = all_steps_data  # Reference to all steps data
        self.journey_finished = False  # Flag to indicate if journey is finished
        self.output_folder = output_folder  # Folder to save files
        
        # Modern color scheme
        self.colors = {
            'bg': '#FFFFFF',
            'header_bg': '#F8F9FA',
            'primary': '#007BFF',
            'primary_hover': '#0056B3',
            'success': '#28A745',
            'danger': '#DC3545',
            'text': '#212529',
            'text_light': '#6C757D',
            'border': '#DEE2E6',
            'shadow': '#E9ECEF'
        }
        
        # Modern fonts
        self.fonts = {
            'title': ('Segoe UI', 14, 'bold'),
            'subtitle': ('Segoe UI', 11),
            'body': ('Segoe UI', 10),
            'small': ('Segoe UI', 9)
        }
        
        # Current step data - screenshot should already be in output folder
        # Just store the path (it's already saved in output folder by take_screenshot_and_process)
        self.current_step_data = {
            "step_number": len(all_steps_data) + 1,
            "screenshot_path": image_path,  # Already in output folder
            "points": []
        }

        self.original_img = Image.open(image_path).convert("RGB")
        self.draw = ImageDraw.Draw(self.original_img)
        self.width, self.height = self.original_img.size
        
        # Configure root window
        self.root.configure(bg=self.colors['bg'])
        self.root.geometry(f"{self.width}x{self.height + 80}")
        
        # Bring window to top
        self.root.lift()
        self.root.attributes('-topmost', True)
        self.root.after_idle(lambda: self.root.attributes('-topmost', False))
        self.root.focus_force()
        
        # Create modern header
        self.create_header()
        
        self.draw_initial_grid()
        self.tk_img = ImageTk.PhotoImage(self.original_img)
        self.canvas = tk.Canvas(self.root, width=self.width, height=self.height, 
                               bg=self.colors['bg'], highlightthickness=0)
        self.canvas.pack(pady=(0, 10))
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)
        
        self.canvas.bind("<Button-1>", self.add_step)
        self.root.bind("<Return>", lambda e: self.finish_journey())
        self.root.bind("<Escape>", lambda e: self.go_back())
        
        print(f"--- Aufnahmemodus aktiviert (Schritt {self.current_step_data['step_number']}) ---")
        print(f"Klicken Sie der Reihe nach auf die Punkte.")
        print(f"Esc: Zurück zum Hauptfenster | Enter: Reise beenden")
        self.root.mainloop()
    
    def create_header(self):
        """Create modern header bar"""
        header = tk.Frame(self.root, bg=self.colors['header_bg'], height=70, 
                        relief='flat', bd=0)
        header.pack(fill='x', padx=0, pady=0)
        header.pack_propagate(False)
        
        # Title section
        title_frame = tk.Frame(header, bg=self.colors['header_bg'])
        title_frame.pack(side='left', padx=20, pady=15, fill='y')
        
        title_label = tk.Label(title_frame, 
                              text="Koordinaten-Mapping",
                              font=self.fonts['title'],
                              bg=self.colors['header_bg'],
                              fg=self.colors['text'])
        title_label.pack(anchor='w')
        
        self.subtitle_label = tk.Label(title_frame,
                                      text=f"Schritt {self.current_step_data['step_number']} | Punkt #{self.counter}",
                                      font=self.fonts['small'],
                                      bg=self.colors['header_bg'],
                                      fg=self.colors['text_light'])
        self.subtitle_label.pack(anchor='w')
        
        # Info section
        info_frame = tk.Frame(header, bg=self.colors['header_bg'])
        info_frame.pack(side='right', padx=20, pady=15, fill='y')
        
        info_text = "Klicken Sie auf Punkte | Esc: Zurück | Enter: Beenden"
        info_label = tk.Label(info_frame,
                              text=info_text,
                              font=self.fonts['small'],
                              bg=self.colors['header_bg'],
                              fg=self.colors['text_light'])
        info_label.pack(anchor='e')

        # Done button to finish the journey without pressing Enter
        done_button = tk.Button(
            info_frame,
            text="Fertig",
            font=self.fonts['body'],
            bg=self.colors['success'],
            fg='white',
            activebackground=self.colors['success'],
            activeforeground='white',
            relief='flat',
            bd=0,
            cursor='hand2',
            command=self.finish_journey,
        )
        done_button.pack(anchor='e', pady=(8, 0))

    def draw_initial_grid(self, step=50):
        try: 
            font = ImageFont.truetype("arial.ttf", 10)
        except: 
            font = ImageFont.load_default()
        for x in range(0, self.width, step):
            self.draw.line([(x, 0), (x, self.height)], fill=(40, 40, 40), width=1)
            self.draw_text_tag(f"{self.offset_x + x}", x, 2, font)
        for y in range(0, self.height, step):
            self.draw.line([(0, y), (self.width, y)], fill=(40, 40, 40), width=1)
            self.draw_text_tag(f"{self.offset_y + y}", 2, y, font)

    def draw_text_tag(self, text, x, y, font, bg="black", fg="white"):
        bbox = self.draw.textbbox((x, y), text, font=font)
        self.draw.rectangle(bbox, fill=bg)
        self.draw.text((x, y), text, fill=fg, font=font)

    def show_action_dialog(self):
        """Show a modern, but simple and reliable dialog to select action for the point"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Aktion auswählen")
        dialog.configure(bg=self.colors['bg'])
        dialog.transient(self.root)
        dialog.grab_set()

        # Bring dialog to top
        dialog.lift()
        dialog.attributes('-topmost', True)
        dialog.after_idle(lambda: dialog.attributes('-topmost', False))

        # Fixed size large enough to show all actions without scrolling
        width, height = 420, 520
        dialog.geometry(f"{width}x{height}")

        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (dialog.winfo_screenheight() // 2) - (height // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")

        selected_action = [None]  # Use list to allow modification in nested function

        # Header section
        header_frame = tk.Frame(dialog, bg=self.colors['header_bg'], height=80)
        header_frame.pack(fill='x', padx=0, pady=0)
        header_frame.pack_propagate(False)

        title_label = tk.Label(
            header_frame,
            text="Aktion auswählen",
            font=self.fonts['title'],
            bg=self.colors['header_bg'],
            fg=self.colors['text'],
        )
        title_label.pack(pady=(20, 5))

        subtitle_label = tk.Label(
            header_frame,
            text="Wählen Sie die gewünschte Aktion für diesen Punkt",
            font=self.fonts['small'],
            bg=self.colors['header_bg'],
            fg=self.colors['text_light'],
        )
        subtitle_label.pack(pady=(0, 15))

        # Content frame with padding
        content_frame = tk.Frame(dialog, bg=self.colors['bg'])
        content_frame.pack(fill='both', expand=True, padx=20, pady=20)

        # Two-column layout so all actions fit without scroll
        grid_frame = tk.Frame(content_frame, bg=self.colors['bg'])
        grid_frame.pack(expand=True)

        for idx, action in enumerate(AVAILABLE_ACTIONS):
            row = idx // 2
            col = idx % 2

            btn = tk.Button(
                grid_frame,
                text=action,
                font=self.fonts['body'],
                bg=self.colors['primary'],
                fg='white',
                activebackground=self.colors['primary_hover'],
                activeforeground='white',
                relief='flat',
                bd=0,
                padx=20,
                pady=12,
                cursor='hand2',
                command=lambda a=action: self.select_action(a, dialog, selected_action),
            )
            btn.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

            # Hover effect
            def on_enter(e, button=btn):
                button.configure(bg=self.colors['primary_hover'])

            def on_leave(e, button=btn):
                button.configure(bg=self.colors['primary'])

            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)

        # Make columns expand equally
        for c in range(2):
            grid_frame.grid_columnconfigure(c, weight=1)

        dialog.wait_window()
        return selected_action[0]

    def select_action(self, action, dialog, selected_action):
        selected_action[0] = action
        dialog.destroy()

    def get_point_name(self):
        """Get point name from user with an auto‑focused input box"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Punktname")
        dialog.configure(bg=self.colors['bg'])
        dialog.transient(self.root)
        dialog.grab_set()

        # Center dialog
        dialog.update_idletasks()
        width, height = 420, 160
        x = (dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (dialog.winfo_screenheight() // 2) - (height // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")

        result = [None]

        frame = tk.Frame(dialog, bg=self.colors['bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        prompt = f"Bitte geben Sie den Namen für Punkt #{self.counter} ein:"
        label = tk.Label(
            frame,
            text=prompt,
            font=self.fonts['body'],
            bg=self.colors['bg'],
            fg=self.colors['text'],
            justify="left",
            wraplength=380,
        )
        label.pack(anchor="w", pady=(0, 8))

        entry = tk.Entry(
            frame,
            font=self.fonts['body'],
            bg="white",
            fg=self.colors['text'],
            bd=1,
            relief="solid",
        )
        entry.pack(fill="x")

        # Auto‑focus the text box and select existing text
        entry.focus_set()
        entry.select_range(0, tk.END)

        def on_ok(event=None):
            text = entry.get()
            if not text or not text.strip():
                result[0] = f"Point_{self.counter}"
            else:
                result[0] = text.strip()
            dialog.destroy()

        def on_cancel(event=None):
            # If user cancels, also return default name
            result[0] = f"Point_{self.counter}"
            dialog.destroy()

        btn_frame = tk.Frame(frame, bg=self.colors['bg'])
        btn_frame.pack(anchor="e", pady=(12, 0))

        ok_btn = tk.Button(
            btn_frame,
            text="OK",
            font=self.fonts['body'],
            width=10,
            bg=self.colors['primary'],
            fg="white",
            activebackground=self.colors['primary_hover'],
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=on_ok,
        )
        ok_btn.pack(side="left", padx=(0, 8))

        cancel_btn = tk.Button(
            btn_frame,
            text="Abbrechen",
            font=self.fonts['body'],
            width=10,
            bg=self.colors['header_bg'],
            fg=self.colors['text'],
            activebackground=self.colors['border'],
            activeforeground=self.colors['text'],
            relief="flat",
            bd=0,
            cursor="hand2",
            command=on_cancel,
        )
        cancel_btn.pack(side="left")

        # Bind Enter and Escape for fast keyboard use
        dialog.bind("<Return>", on_ok)
        dialog.bind("<Escape>", on_cancel)

        dialog.wait_window()
        return result[0]
    
    def show_modern_message(self, title, message, msg_type="info"):
        """Show modern styled message box"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        # Higher window so the action button is always visible
        dialog.geometry("450x340")
        dialog.configure(bg=self.colors['bg'])
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center the dialog with new height
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (450 // 2)
        y = (dialog.winfo_screenheight() // 2) - (340 // 2)
        dialog.geometry(f"450x340+{x}+{y}")
        
        # Choose colors based on message type
        if msg_type == "success":
            header_color = self.colors['success']
            icon_text = "✓"
        elif msg_type == "warning":
            header_color = "#FFC107"
            icon_text = "⚠"
        else:
            header_color = self.colors['primary']
            icon_text = "ℹ"
        
        # Header
        header_frame = tk.Frame(dialog, bg=header_color, height=80)
        header_frame.pack(fill='x', padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame,
                              text=title,
                              font=self.fonts['title'],
                              bg=header_color,
                              fg='white')
        title_label.pack(pady=25)
        
        # Content
        content_frame = tk.Frame(dialog, bg=self.colors['bg'])
        content_frame.pack(fill='both', expand=True, padx=30, pady=25)
        
        # Message text
        message_label = tk.Label(
            content_frame,
            text=message,
            font=self.fonts['body'],
            bg=self.colors['bg'],
            fg=self.colors['text'],
            justify='left',
            wraplength=390,
        )
        # Slightly smaller bottom padding to give space for the button
        message_label.pack(anchor='w', pady=(0, 10))
        
        # Simple, clearly visible button
        # For success: big red button to close app / finish job
        if msg_type == "success":
            btn_text = "App schließen"
            btn_bg = self.colors['danger']
        else:
            btn_text = "OK"
            btn_bg = header_color

        ok_btn = tk.Button(
            content_frame,
            text=btn_text,
            font=self.fonts['body'],
            width=18,
            bg=btn_bg,
            fg='white',
            activebackground=btn_bg,
            activeforeground='white',
            relief='raised',
            bd=1,
            cursor='hand2',
            command=dialog.destroy,
        )
        # Extra padding so the red button is clearly visible and separated
        ok_btn.pack(pady=(10, 5))

        # Focus the button so Enter works immediately
        ok_btn.focus_set()

        # Allow pressing Enter / Escape to close
        dialog.bind("<Return>", lambda e: dialog.destroy())
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        
        dialog.wait_window()

    def add_step(self, event):
        real_x, real_y = self.offset_x + event.x, self.offset_y + event.y
        
        # Get action from user
        action = self.show_action_dialog()
        if not action:
            action = "Click"  # Default action
        
        # Get point name from user
        point_name = self.get_point_name()
        
        # --- Save point data ---
        point_info = {
            "point_index": self.counter,
            "x": real_x,
            "y": real_y,
            "name": point_name,
            "action": action
        }
        self.current_step_data["points"].append(point_info)
        
        # --- Draw on image ---
        try:
            font_num = ImageFont.truetype("arial.ttf", 24)
            font_coord = ImageFont.truetype("arial.ttf", 12)
            font_name = ImageFont.truetype("arial.ttf", 10)
        except:
            font_num = font_coord = font_name = ImageFont.load_default()

        r = 6
        self.draw.ellipse([(event.x-r, event.y-r), (event.x+r, event.y+r)], 
                         fill="red", outline="white", width=2)
        self.draw.text((event.x - 20, event.y - 35), f"#{self.counter}", 
                       fill="red", font=font_num)
        
        coord_text = f"({real_x}, {real_y})"
        self.draw_text_tag(coord_text, event.x + 10, event.y + 10, 
                          font_coord, bg="yellow", fg="black")
        
        # Draw action and name
        action_text = f"{action}"
        self.draw_text_tag(action_text, event.x + 10, event.y + 30, 
                          font_name, bg="blue", fg="white")
        name_text = f"{point_name}"
        self.draw_text_tag(name_text, event.x + 10, event.y + 50, 
                          font_name, bg="green", fg="white")
        
        print(f"Point {self.counter} Saved: {point_info}")
        self.counter += 1
        
        # Update header subtitle
        if hasattr(self, 'subtitle_label'):
            self.subtitle_label.config(text=f"Schritt {self.current_step_data['step_number']} | Punkt #{self.counter}")
        
        self.tk_img = ImageTk.PhotoImage(self.original_img)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)

    def go_back(self):
        """Go back to main window (Esc pressed)"""
        global grid_window_active
        # Don't save here - let main loop handle it to avoid duplication
        # Just mark that we're going back (not finishing)
        print(f"Schritt {self.current_step_data['step_number']} - Zurück zum Hauptfenster")
        print(f"Gesamtpunkte bisher: {self.counter - 1}")
        
        # Mark grid window as closed
        grid_window_active = False
        
        self.root.quit()
        self.root.destroy()

    def finish_journey(self):
        """Finish journey and save complete JSON (Enter pressed)"""
        # Save current step if it has points
        if self.current_step_data["points"]:
            self.all_steps_data.append(self.current_step_data)
        
        if not self.all_steps_data:
            self.show_modern_message("Warnung", 
                                    "Es wurden keine Punkte registriert!", 
                                    "warning")
            return
        
        # Save complete JSON file
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Prepare final JSON structure
        final_data = {
            "journey_id": f"journey_{timestamp}",
            "created_at": datetime.datetime.now().isoformat(),
            "total_steps": len(self.all_steps_data),
            "total_points": self.counter - 1,
            "steps": []
        }
        
        # Add all steps with their points
        for step in self.all_steps_data:
            final_data["steps"].append({
                "step_number": step["step_number"],
                "screenshot_path": step["screenshot_path"],
                "points_count": len(step["points"]),
                "points": step["points"]
            })
        
        # Save JSON file in output folder
        json_name = f"journey_data_{timestamp}.json"
        json_path = os.path.join(self.output_folder, json_name)
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=4, ensure_ascii=False)
        
        # Save visual map for last step in output folder
        img_name = f"journey_map_{timestamp}.png"
        img_path = os.path.join(self.output_folder, img_name)
        self.original_img.save(img_path)
        
        print(f"\n--- Reise beendet ---")
        print(f"Anzahl der Schritte: {final_data['total_steps']}")
        print(f"Gesamtanzahl der Punkte: {final_data['total_points']}")
        print(f"JSON-Datei gespeichert: {json_path}")
        print(f"Visuelle Karte gespeichert: {img_path}")
        
        self.show_modern_message("Erfolg", 
                                f"Reise erfolgreich gespeichert!\n\n"
                                f"Schritte: {final_data['total_steps']}\n"
                                f"Punkte: {final_data['total_points']}\n"
                                f"Datei: {json_path}",
                                "success")
        
        self.journey_finished = True
        self.root.quit()
        self.root.destroy()

def create_output_folder():
    """Create output folder with date, time, and random name"""
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    random_suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    folder_name = f"Journey_{timestamp}_{random_suffix}"
    
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
    
    return folder_name

def take_screenshot_and_process(output_folder, point_counter, all_steps_data):
    """Take screenshot and process it"""
    global grid_window_active, esc_hotkey_handler
    
    # Small delay to ensure any key is released
    time.sleep(0.3)
    
    # Take screenshot
    print(">>> Screenshot wird aufgenommen...")
    screenshot = ImageGrab.grab()
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    screenshot_filename = f"screenshot_{timestamp}.png"
    screenshot_path = os.path.join(output_folder, screenshot_filename)
    screenshot.save(screenshot_path)
    
    # Disable Esc hotkey while grid window is open
    if esc_hotkey_handler:
        keyboard.remove_hotkey(esc_hotkey_handler)
        esc_hotkey_handler = None
    
    # Mark grid window as active
    grid_window_active = True
    
    # Start graphical interface
    picker = SequencePicker(screenshot_path, (0, 0), point_counter, all_steps_data, output_folder)
    
    return picker

# Global variables for right-click and Esc detection
right_click_triggered = False
right_click_lock = threading.Lock()
esc_trigger_event = threading.Event()
esc_hotkey_handler = None  # Store the hotkey handler to remove it when needed
grid_window_active = False  # Flag to track if grid window is open

def on_right_click(x, y, button, pressed):
    """Handle right mouse button click"""
    global right_click_triggered
    if not PYNPUT_AVAILABLE:
        return True
    if button == mouse.Button.right and pressed:
        with right_click_lock:
            if not right_click_triggered:
                right_click_triggered = True
                print(">>> Rechtsklick erkannt - Screenshot in 2 Sekunden...")
                threading.Timer(2.0, trigger_screenshot).start()
    return True

def trigger_screenshot():
    """Trigger screenshot after right-click delay"""
    global right_click_triggered, grid_window_active
    # Only trigger if grid window is not active
    if not grid_window_active:
        # Signal the same event used by physical Esc
        esc_trigger_event.set()
    with right_click_lock:
        right_click_triggered = False

def start_mouse_listener():
    """Start mouse listener for right-click detection"""
    if not PYNPUT_AVAILABLE:
        return None
    try:
        listener = mouse.Listener(on_click=on_right_click)
        listener.start()
        return listener
    except Exception as e:
        print(f">>> Warnung: Maus-Listener konnte nicht gestartet werden: {e}")
        print(">>> Rechtsklick-Funktion ist nicht verfügbar. Nur Esc-Taste funktioniert.")
        return None

def run_sequence_tool(output_folder=None):
    """
    Start the JSON-mapping tool.
    
    If `output_folder` is provided, it will be used (and created if necessary)
    as the destination for all screenshots, maps and JSON files.
    Otherwise a new timestamped folder is created in the current directory.
    """
    # Create or reuse output folder
    if output_folder is None:
        output_folder = create_output_folder()
    else:
        if not os.path.exists(output_folder):
            os.makedirs(output_folder, exist_ok=True)
    print(f">>> Ausgabeordner verwendet: {output_folder}")
    
    print("=" * 60)
    print("--- JSON-Mapping-Tool ---")
    print("=" * 60)
    print("Anleitung:")
    print("1. Bereiten Sie die Software vor.")
    print("2. Drücken Sie [ Esc ] oder machen Sie einen Rechtsklick, um einen Screenshot zu erstellen.")
    print("3. Klicken Sie auf die gewünschten Punkte und wählen Sie Aktion und Name.")
    print("4. Um zum Hauptfenster zurückzukehren und Änderungen vorzunehmen, drücken Sie [ Esc ].")
    print("5. Um einen neuen Screenshot zu erstellen, drücken Sie erneut [ Esc ] oder Rechtsklick.")
    print("6. Um die Reise zu beenden und zu speichern, drücken Sie [ Enter ].")
    print("=" * 60)
    
    # Start mouse listener for right-click detection
    mouse_listener = start_mouse_listener()
    
    # Global data structure to store all steps
    all_steps_data = []
    point_counter = 1  # Continuous counter across all steps
    
    def register_esc_hotkey():
        """Register Esc hotkey to signal the event"""
        global esc_hotkey_handler
        if esc_hotkey_handler is None:
            esc_hotkey_handler = keyboard.add_hotkey('esc', lambda: esc_trigger_event.set())
    
    # Register Esc hotkey initially
    register_esc_hotkey()
    
    try:
        while True:
            print(f"\n>>> Warte auf [ Esc ] oder Rechtsklick (Punkt Nummer {point_counter})...")
            # Wait until Esc key or right-click timer signals the event
            esc_trigger_event.wait()
            esc_trigger_event.clear()
            
            # Process screenshot
            picker = take_screenshot_and_process(output_folder, point_counter, all_steps_data)
            
            # Check if journey is finished
            if picker.journey_finished:
                print(">>> Reise beendet. Programm wird beendet...")
                break
            
            # Update point counter for next step
            point_counter = picker.counter
            
            # Save current step data if it has points
            if picker.current_step_data["points"]:
                all_steps_data.append(picker.current_step_data)
                print(f">>> Schritt {picker.current_step_data['step_number']} gespeichert.")
            
            # Re-enable Esc hotkey after grid window closes
            register_esc_hotkey()
            
            print(">>> Zurück zum Wartemodus...")
            print(">>> Um die Reise zu beenden, drücken Sie [ Enter ] im Mapping-Fenster.")
    finally:
        if mouse_listener:
            mouse_listener.stop()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="JSON-Mapping-Tool für Journey-Erstellung")
    parser.add_argument(
        "--output-folder",
        dest="output_folder",
        help="Zielordner für Screenshots, Karten und JSON-Dateien",
    )
    args = parser.parse_args()

    try:
        run_sequence_tool(output_folder=args.output_folder)
    except KeyboardInterrupt:
        print("\n>>> Programm gestoppt.")
    except Exception as e:
        print(f"\n>>> Fehler: {e}")
        import traceback
        traceback.print_exc()
