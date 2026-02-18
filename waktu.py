import tkinter as tk
from tkinter import colorchooser, ttk
from datetime import datetime, timedelta
import math
import json
import os
import sys
import threading

# --- PENGATURAN LOKASI (PASURUAN) ---
LATITUDE = -7.6475
LONGITUDE = 112.9094
TIMEZONE = 7  # WIB (UTC+7)

# --- LOGICA PATH UNTUK EXE DAN SCRIPT ---
if getattr(sys, 'frozen', False):
    # Jika berjalan sebagai compiled EXE
    APPLICATION_PATH = os.path.dirname(sys.executable)
else:
    # Jika berjalan sebagai script Python
    APPLICATION_PATH = os.path.dirname(os.path.abspath(__file__))

SETTINGS_FILE = os.path.join(APPLICATION_PATH, "settings.json")

# --- FUNGSI KALKULASI WAKTU SHOLAT ---
def calculate_prayer_times(date_obj):
    year = date_obj.year
    month = date_obj.month
    day = date_obj.day
    
    if month <= 2:
        year -= 1
        month += 12
    
    A = int(year / 100)
    B = 2 - A + int(A / 4)
    jd = int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + B - 1524.5
    
    T = (jd - 2451545) / 36525
    L0 = 280.46645 + 36000.76983 * T
    M = 357.52910 + 35999.05030 * T
    
    M_rad = math.radians(M)
    
    C = (1.914600 - 0.004817 * T) * math.sin(M_rad) + (0.019993 - 0.000101 * T) * math.sin(2 * M_rad)
    SunLon = L0 + C
    
    SunLon_rad = math.radians(SunLon)
    Decl = math.degrees(math.asin(math.sin(SunLon_rad) * math.sin(math.radians(23.439))))
    
    y = math.tan(math.radians(Decl / 2)) ** 2
    EqT = 4 * math.degrees(math.atan2(y, 1))
    
    Dzuhur = 12 + TIMEZONE - (LONGITUDE / 15) - (EqT / 60)
    
    def get_time(angle, is_fajr=False):
        lat_rad = math.radians(LATITUDE)
        dec_rad = math.radians(Decl)
        
        cos_H = (math.sin(math.radians(angle)) - math.sin(lat_rad) * math.sin(dec_rad)) / \
                (math.cos(lat_rad) * math.cos(dec_rad))
        
        if cos_H < -1 or cos_H > 1:
            return None
        
        H = math.degrees(math.acos(cos_H))
        
        if is_fajr:
            return Dzuhur - H/15
        else:
            return Dzuhur + H/15

    fajr_time = get_time(-20, is_fajr=True)
    maghrib_time = get_time(0.833)
    imsak_time = fajr_time - (10/60)
    
    return imsak_time, maghrib_time

def format_time(decimal_hours):
    if decimal_hours is None: return "00:00"
    hours = int(decimal_hours)
    minutes = int((decimal_hours - hours) * 60)
    return f"{hours:02d}:{minutes:02d}"

class CountdownApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Hitung Mundur Imsak & Maghrib - Pasuruan")
        
        # Konfigurasi Layar Penuh
        self.root.attributes('-fullscreen', True)
        self.root.configure(bg='black')
        
        # Bind tombol
        self.root.bind('<Escape>', lambda e: self.root.destroy())
        self.root.bind('<s>', lambda e: self.open_settings())
        
        # Variabel Tanggal & Jadwal
        self.today = datetime.now().date()
        self.imsak_time_decimal, self.maghrib_time_decimal = calculate_prayer_times(self.today)
        
        # --- KONFIGURASI DEFAULT ---
        self.default_settings = {
            "color_title": "#555555", "color_name": "#00d2d3", "color_countdown": "#ffffff",
            "color_target": "#aaaaaa", "color_date": "#555555", "color_maghrib_info": "#ff9f43",
            "size_title": 20, "size_name": 50, "size_countdown": 180, "size_target": 24, "size_footer": 16,
            "pos_title": {"x": 100, "y": 50}, "pos_name": {"x": 960, "y": 350},
            "pos_countdown": {"x": 960, "y": 500}, "pos_target": {"x": 960, "y": 650},
            "pos_date": {"x": 50, "y": 1000}, "pos_maghrib_info": {"x": 1870, "y": 1000}
        }
        
        # Load pengaturan dari file
        self.settings = self.load_settings()
        
        # Sistem Auto Save
        self.save_timer = None
        
        # Inisialisasi Widget
        self.create_widgets()
        
        # Memulai Loop
        self.update_cycle()

    def load_settings(self):
        # Menggunakan path yang sudah ditentukan di atas (GLOBAL)
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r") as f:
                    loaded = json.load(f)
                    merged = self.default_settings.copy()
                    merged.update(loaded)
                    return merged
            except:
                return self.default_settings.copy()
        return self.default_settings.copy()

    def save_settings(self):
        def run_save():
            try:
                # Menyimpan ke path yang sama
                with open(SETTINGS_FILE, "w") as f:
                    json.dump(self.settings, f)
            except Exception as e:
                print(f"Error saving: {e}")
        
        threading.Thread(target=run_save, daemon=True).start()

    def trigger_auto_save(self):
        if self.save_timer:
            self.root.after_cancel(self.save_timer)
        self.save_timer = self.root.after(1000, self.save_settings)

    def create_widgets(self):
        self.label_title = tk.Label(self.root, text="JADWAL PASURUAN", font=("Helvetica", self.settings["size_title"], "bold"), fg=self.settings["color_title"], bg="black")
        self.label_title.place(x=self.settings["pos_title"]["x"], y=self.settings["pos_title"]["y"], anchor="nw")

        self.label_name = tk.Label(self.root, text="IMSAK", font=("Helvetica", self.settings["size_name"], "bold"), fg=self.settings["color_name"], bg="black")
        self.label_name.place(x=self.settings["pos_name"]["x"], y=self.settings["pos_name"]["y"], anchor="center")

        self.label_countdown = tk.Label(self.root, text="00:00:00", font=("Helvetica", self.settings["size_countdown"], "bold"), fg=self.settings["color_countdown"], bg="black")
        self.label_countdown.place(x=self.settings["pos_countdown"]["x"], y=self.settings["pos_countdown"]["y"], anchor="center")

        self.label_target = tk.Label(self.root, text="Target: --:--", font=("Helvetica", self.settings["size_target"]), fg=self.settings["color_target"], bg="black")
        self.label_target.place(x=self.settings["pos_target"]["x"], y=self.settings["pos_target"]["y"], anchor="center")

        self.label_date = tk.Label(self.root, text="", font=("Helvetica", self.settings["size_footer"]), fg=self.settings["color_date"], bg="black")
        self.label_date.place(x=self.settings["pos_date"]["x"], y=self.settings["pos_date"]["y"], anchor="sw")

        self.label_maghrib_info = tk.Label(self.root, text="Maghrib: --:--", font=("Helvetica", self.settings["size_footer"], "bold"), fg=self.settings["color_maghrib_info"], bg="black")
        self.label_maghrib_info.place(x=self.settings["pos_maghrib_info"]["x"], y=self.settings["pos_maghrib_info"]["y"], anchor="se")
        
        self.label_hint = tk.Label(self.root, text="Tekan 'S' untuk Pengaturan | 'ESC' Keluar", font=("Helvetica", 12), fg="#333333", bg="black")
        self.label_hint.place(x=960, y=1050, anchor="center")

    def apply_styles(self):
        self.label_title.config(fg=self.settings["color_title"], font=("Helvetica", self.settings["size_title"], "bold"))
        self.label_title.place(x=self.settings["pos_title"]["x"], y=self.settings["pos_title"]["y"], anchor="nw")
        
        self.label_name.config(fg=self.settings["color_name"], font=("Helvetica", self.settings["size_name"], "bold"))
        self.label_name.place(x=self.settings["pos_name"]["x"], y=self.settings["pos_name"]["y"], anchor="center")
        
        self.label_countdown.config(fg=self.settings["color_countdown"], font=("Helvetica", self.settings["size_countdown"], "bold"))
        self.label_countdown.place(x=self.settings["pos_countdown"]["x"], y=self.settings["pos_countdown"]["y"], anchor="center")
        
        self.label_target.config(fg=self.settings["color_target"], font=("Helvetica", self.settings["size_target"]))
        self.label_target.place(x=self.settings["pos_target"]["x"], y=self.settings["pos_target"]["y"], anchor="center")
        
        self.label_date.config(fg=self.settings["color_date"], font=("Helvetica", self.settings["size_footer"]))
        self.label_date.place(x=self.settings["pos_date"]["x"], y=self.settings["pos_date"]["y"], anchor="sw")
        
        self.label_maghrib_info.config(fg=self.settings["color_maghrib_info"], font=("Helvetica", self.settings["size_footer"], "bold"))
        self.label_maghrib_info.place(x=self.settings["pos_maghrib_info"]["x"], y=self.settings["pos_maghrib_info"]["y"], anchor="se")
        
        self.trigger_auto_save()

    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Pengaturan Tampilan")
        win.geometry("500x700")
        win.configure(bg="#2c3e50")
        
        canvas = tk.Canvas(win, bg="#2c3e50", highlightthickness=0)
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#2c3e50")

        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def create_color_picker(parent, label_text, setting_key):
            frame = tk.Frame(parent, bg="#2c3e50")
            frame.pack(fill="x", pady=5, padx=10)
            lbl = tk.Label(frame, text=label_text, width=15, anchor="w", bg="#2c3e50", fg="white")
            lbl.pack(side="left")
            
            current_color = self.settings[setting_key]
            btn_text = tk.StringVar(value=current_color)
            btn = tk.Button(frame, textvariable=btn_text, bg=current_color, width=10,
                            command=lambda sk=setting_key, bt=btn_text: choose_color(sk, bt))
            btn.pack(side="left", padx=5)
            
            def choose_color(key, btn_txt_var):
                color = colorchooser.askcolor(title=f"Pilih Warna", initialcolor=self.settings[key])[1]
                if color:
                    self.settings[key] = color
                    btn_txt_var.set(color)
                    btn.config(bg=color)
                    self.apply_styles()
                    
        def create_slider(parent, label_text, setting_key, from_=10, to=250):
            frame = tk.Frame(parent, bg="#2c3e50")
            frame.pack(fill="x", pady=5, padx=10)
            lbl = tk.Label(frame, text=label_text, width=15, anchor="w", bg="#2c3e50", fg="white")
            lbl.pack(side="left")
            val_label = tk.Label(frame, text=str(self.settings[setting_key]), bg="#2c3e50", fg="white", width=4)
            val_label.pack(side="right")
            
            def update_val(v, key=setting_key, lbl=val_label):
                self.settings[key] = int(float(v))
                lbl.config(text=str(int(float(v))))
                self.apply_styles()
                
            slider = tk.Scale(frame, from_=from_, to=to, orient="horizontal", bg="#34495e", fg="white", 
                              highlightthickness=0, command=update_val, length=200)
            slider.set(self.settings[setting_key])
            slider.pack(side="right", fill="x", expand=True)

        def create_pos_slider(parent, label_text, setting_key_pos, axis):
            frame = tk.Frame(parent, bg="#2c3e50")
            frame.pack(fill="x", pady=5, padx=10)
            lbl = tk.Label(frame, text=label_text, width=15, anchor="w", bg="#2c3e50", fg="white")
            lbl.pack(side="left")
            
            def update_val(v, key=setting_key_pos, ax=axis):
                self.settings[key][ax] = int(float(v))
                self.apply_styles()
                
            max_val = 2000 if axis == "x" else 1100
            slider = tk.Scale(frame, from_=0, to=max_val, orient="horizontal", bg="#34495e", fg="white", 
                              highlightthickness=0, command=update_val, length=200)
            slider.set(self.settings[setting_key_pos][axis])
            slider.pack(side="right", fill="x", expand=True)

        # UI Components
        tk.Label(scrollable_frame, text="PENGATURAN WARNA", font=("Helvetica", 12, "bold"), bg="#2c3e50", fg="#1abc9c").pack(pady=(20,5), anchor="w", padx=10)
        create_color_picker(scrollable_frame, "Judul (Kecil)", "color_title")
        create_color_picker(scrollable_frame, "Nama Waktu", "color_name")
        create_color_picker(scrollable_frame, "Countdown", "color_countdown")
        create_color_picker(scrollable_frame, "Target Waktu", "color_target")
        create_color_picker(scrollable_frame, "Tanggal", "color_date")
        create_color_picker(scrollable_frame, "Info Maghrib", "color_maghrib_info")
        
        tk.Label(scrollable_frame, text="PENGATURAN UKURAN FONT", font=("Helvetica", 12, "bold"), bg="#2c3e50", fg="#1abc9c").pack(pady=(20,5), anchor="w", padx=10)
        create_slider(scrollable_frame, "Ukuran Judul", "size_title", 10, 80)
        create_slider(scrollable_frame, "Ukuran Nama", "size_name", 20, 120)
        create_slider(scrollable_frame, "Ukuran Countdown", "size_countdown", 50, 300)
        create_slider(scrollable_frame, "Ukuran Target", "size_target", 10, 60)
        create_slider(scrollable_frame, "Ukuran Footer", "size_footer", 10, 40)
        
        tk.Label(scrollable_frame, text="PENGATURAN POSISI", font=("Helvetica", 12, "bold"), bg="#2c3e50", fg="#1abc9c").pack(pady=(20,5), anchor="w", padx=10)
        
        tk.Label(scrollable_frame, text="-- Judul --", bg="#2c3e50", fg="white").pack(anchor="w", padx=20)
        create_pos_slider(scrollable_frame, "Pos X", "pos_title", "x")
        create_pos_slider(scrollable_frame, "Pos Y", "pos_title", "y")
        
        tk.Label(scrollable_frame, text="-- Nama Waktu --", bg="#2c3e50", fg="white").pack(anchor="w", padx=20)
        create_pos_slider(scrollable_frame, "Pos X", "pos_name", "x")
        create_pos_slider(scrollable_frame, "Pos Y", "pos_name", "y")
        
        tk.Label(scrollable_frame, text="-- Countdown --", bg="#2c3e50", fg="white").pack(anchor="w", padx=20)
        create_pos_slider(scrollable_frame, "Pos X", "pos_countdown", "x")
        create_pos_slider(scrollable_frame, "Pos Y", "pos_countdown", "y")
        
        tk.Label(scrollable_frame, text="-- Target --", bg="#2c3e50", fg="white").pack(anchor="w", padx=20)
        create_pos_slider(scrollable_frame, "Pos X", "pos_target", "x")
        create_pos_slider(scrollable_frame, "Pos Y", "pos_target", "y")
        
        tk.Label(scrollable_frame, text="-- Tanggal --", bg="#2c3e50", fg="white").pack(anchor="w", padx=20)
        create_pos_slider(scrollable_frame, "Pos X", "pos_date", "x")
        create_pos_slider(scrollable_frame, "Pos Y", "pos_date", "y")
        
        tk.Label(scrollable_frame, text="-- Info Maghrib --", bg="#2c3e50", fg="white").pack(anchor="w", padx=20)
        create_pos_slider(scrollable_frame, "Pos X", "pos_maghrib_info", "x")
        create_pos_slider(scrollable_frame, "Pos Y", "pos_maghrib_info", "y")

    def get_next_event(self, now):
        current_date = now.date()
        if current_date != self.today:
            self.today = current_date
            self.imsak_time_decimal, self.maghrib_time_decimal = calculate_prayer_times(self.today)
        
        ih, im, is_ = int(self.imsak_time_decimal), int((self.imsak_time_decimal % 1) * 60), 0
        imsak_dt = datetime(current_date.year, current_date.month, current_date.day, ih, im, is_)
        
        mh, mm, ms = int(self.maghrib_time_decimal), int((self.maghrib_time_decimal % 1) * 60), 0
        maghrib_dt = datetime(current_date.year, current_date.month, current_date.day, mh, mm, ms)
        
        if now < imsak_dt:
            return "IMSAK", imsak_dt, maghrib_dt
        elif now < maghrib_dt:
            return "MAGHRIB", maghrib_dt, imsak_dt + timedelta(days=1)
        else:
            next_day = current_date + timedelta(days=1)
            next_imsak_dec, _ = calculate_prayer_times(next_day)
            n_ih, n_im = int(next_imsak_dec), int((next_imsak_dec % 1) * 60)
            next_imsak_dt = datetime(next_day.year, next_day.month, next_day.day, n_ih, n_im, 0)
            return "IMSAK", next_imsak_dt, next_imsak_dt

    def update_cycle(self):
        now = datetime.now()
        event_name, target_time, other_time = self.get_next_event(now)
        
        diff = target_time - now
        total_seconds = int(diff.total_seconds())
        
        if total_seconds > 0:
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = (total_seconds % 60)
            time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            
            target_str = format_time(self.imsak_time_decimal if event_name == "IMSAK" else self.maghrib_time_decimal)
            self.label_name.config(text=event_name)
            self.label_countdown.config(text=time_str)
            self.label_target.config(text=f"Waktu {event_name}: {target_str} WIB")
        else:
            self.label_countdown.config(text="00:00:00")
        
        tanggal_str = now.strftime("%A, %d %B %Y")
        self.label_date.config(text=tanggal_str)
        
        maghrib_str = format_time(self.maghrib_time_decimal)
        self.label_maghrib_info.config(text=f"Maghrib: {maghrib_str} WIB")
        
        self.root.after(1000, self.update_cycle)

if __name__ == "__main__":
    root = tk.Tk()
    app = CountdownApp(root)
    root.mainloop()