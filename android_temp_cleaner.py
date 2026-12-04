#!/usr/bin/env python3
"""
Android Temp File Cleaner
A GUI application to clean temporary files from Android devices via ADB
"""

import subprocess
import sys
import threading
from datetime import datetime

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
except ImportError:  # Allows importing the pure helpers (and running tests) without Tk.
    tk = ttk = scrolledtext = messagebox = None

TEMP_DIR = "/data/local/tmp"
ADB_TIMEOUT_SECONDS = 30
# Hide the console window that would otherwise flash for every adb call on Windows.
_CREATION_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0


# Language translations
LANGUAGES = {
    "TR": {
        "title": "Android Temp Dosya Temizleyici",
        "device_selection": "Cihaz Seçimi",
        "refresh_devices": "🔄 Cihazları Yenile",
        "clean_temp": "🗑️ Temp Dosyaları Temizle",
        "check_size": "📊 Dosya Boyutunu Kontrol Et",
        "log": "İşlem Günlüğü",
        "ready": "Hazır",
        "checking_adb": "ADB varlığı kontrol ediliyor...",
        "adb_found": "ADB bulundu",
        "adb_not_found": "HATA: ADB bulunamadı! ADB'nin kurulu ve PATH'de olduğundan emin olun.",
        "adb_error_title": "ADB Bulunamadı",
        "adb_error_msg": "ADB (Android Debug Bridge) sisteminizde bulunamadı.\n\nLütfen Android SDK Platform Tools'u indirip PATH'e ekleyin.",
        "scanning_devices": "Bağlı cihazlar taranıyor...",
        "scanning": "Cihazlar aranıyor...",
        "device_list_error": "Cihaz listesi alınamadı",
        "device_error": "Hata: Cihazlar listelenemedi",
        "devices_found": "cihaz bulundu",
        "devices_ready": "cihaz hazır",
        "no_devices": "Hiç cihaz bulunamadı. USB debugging aktif mi?",
        "no_device_found": "Cihaz bulunamadı",
        "select_device": "Uyarı",
        "select_device_msg": "Lütfen bir cihaz seçin",
        "checking_size": "Temp klasör boyutu kontrol ediliyor",
        "calculating": "Dosya boyutu hesaplanıyor...",
        "size_title": "Klasör Boyutu",
        "size_msg": "Temp klasör boyutu",
        "location": "Konum",
        "size_error": "Hata",
        "size_error_msg": "Dosya boyutu kontrol edilemedi",
        "error_occurred": "Hata oluştu",
        "confirm_clean": "Onay",
        "confirm_clean_msg": "Seçili cihazın temp dosyalarını temizlemek istediğinizden emin misiniz?",
        "confirm_device": "Cihaz",
        "confirm_location": "Konum",
        "confirm_warning": "Bu işlem geri alınamaz!",
        "cleaning_started": "Temizlik başlatılıyor",
        "cleaning": "Temp dosyaları temizleniyor...",
        "cleaning_success": "✓ Temp dosyaları başarıyla temizlendi!",
        "success_title": "Başarılı",
        "success_msg": "Temp dosyaları başarıyla temizlendi!\n\nKonum",
        "cleaning_error": "Temizlik hatası",
        "cleaning_failed": "Temizlik sırasında hata oluştu",
        "process_error": "İşlem hatası",
        "unexpected_error": "Beklenmeyen hata",
        "cleaning_complete": "Temizlik tamamlandı",
        "unauthorized_devices": "Yetki bekleyen cihaz var. Telefondaki \"USB hata ayıklamaya izin ver\" sorusunu onaylayın",
    },
    "EN": {
        "title": "Android Temp File Cleaner",
        "device_selection": "Device Selection",
        "refresh_devices": "🔄 Refresh Devices",
        "clean_temp": "🗑️ Clean Temp Files",
        "check_size": "📊 Check Folder Size",
        "log": "Operation Log",
        "ready": "Ready",
        "checking_adb": "Checking ADB availability...",
        "adb_found": "ADB found",
        "adb_not_found": "ERROR: ADB not found! Make sure ADB is installed and in PATH.",
        "adb_error_title": "ADB Not Found",
        "adb_error_msg": "ADB (Android Debug Bridge) is not installed on your system.\n\nPlease download Android SDK Platform Tools and add it to PATH.",
        "scanning_devices": "Scanning connected devices...",
        "scanning": "Searching devices...",
        "device_list_error": "Device list could not be retrieved",
        "device_error": "Error: Could not list devices",
        "devices_found": "devices found",
        "devices_ready": "devices ready",
        "no_devices": "No devices found. Is USB debugging enabled?",
        "no_device_found": "No devices found",
        "select_device": "Warning",
        "select_device_msg": "Please select a device",
        "checking_size": "Checking temp folder size",
        "calculating": "Calculating file size...",
        "size_title": "Folder Size",
        "size_msg": "Temp folder size",
        "location": "Location",
        "size_error": "Error",
        "size_error_msg": "Could not check file size",
        "error_occurred": "Error occurred",
        "confirm_clean": "Confirm",
        "confirm_clean_msg": "Are you sure you want to clean temp files from selected device?",
        "confirm_device": "Device",
        "confirm_location": "Location",
        "confirm_warning": "This operation cannot be undone!",
        "cleaning_started": "Starting cleanup",
        "cleaning": "Cleaning temp files...",
        "cleaning_success": "✓ Temp files cleaned successfully!",
        "success_title": "Success",
        "success_msg": "Temp files cleaned successfully!\n\nLocation",
        "cleaning_error": "Cleaning error",
        "cleaning_failed": "Error occurred during cleaning",
        "process_error": "Process error",
        "unexpected_error": "Unexpected error",
        "cleaning_complete": "Cleanup completed",
        "unauthorized_devices": "A device is waiting for approval. Accept the \"Allow USB debugging\" prompt on the phone",
    }
}


def run_adb(args, timeout=ADB_TIMEOUT_SECONDS):
    """Run `adb <args>` without a shell and return (returncode, stdout, stderr).

    Passing a list (instead of a shell string) means a device serial can never be
    interpreted by the local shell.
    """
    try:
        result = subprocess.run(
            ["adb", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            creationflags=_CREATION_FLAGS,
        )
        return result.returncode, result.stdout, result.stderr
    except FileNotFoundError:
        return -1, "", "adb not found"
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except OSError as e:
        return -1, "", str(e)


def parse_devices(output):
    """Parse `adb devices -l` output.

    Returns (ready, unauthorized): `ready` is a list of (serial, label) tuples for
    devices in the "device" state, `unauthorized` lists serials still waiting for
    the USB debugging prompt to be accepted.
    """
    ready, unauthorized = [], []
    for line in output.strip().splitlines():
        parts = line.split()
        if len(parts) < 2 or line.startswith(("List of devices", "*")):
            continue
        serial, state = parts[0], parts[1]
        if state == "device":
            model = next((p.split(":", 1)[1] for p in parts[2:] if p.startswith("model:")), "Unknown")
            ready.append((serial, f"{serial} ({model})"))
        elif state == "unauthorized":
            unauthorized.append(serial)
    return ready, unauthorized


def parse_du_size(output):
    """Return the size column of `du -sh` output, or "Unknown"."""
    fields = output.strip().split()
    return fields[0] if fields else "Unknown"


class AndroidTempCleaner:
    def __init__(self, root):
        self.root = root
        self.root.geometry("750x600")
        self.root.resizable(False, False)
        
        # Language selection
        self.language = tk.StringVar(value="TR")
        self.show_language_selection()
        
    def show_language_selection(self):
        """Show language selection window"""
        lang_window = tk.Toplevel(self.root)
        lang_window.title("Dil Seçimi / Language Selection")
        lang_window.geometry("400x200")
        lang_window.resizable(False, False)
        
        # Center the window
        lang_window.transient(self.root)
        lang_window.grab_set()
        # Closing the picker with the window's X keeps the default language
        # instead of leaving an empty main window behind.
        lang_window.protocol("WM_DELETE_WINDOW", lambda: select("TR"))
        
        # Label
        label = tk.Label(
            lang_window,
            text="Lütfen dili seçin\nPlease select a language",
            font=("Segoe UI", 12, "bold"),
            pady=20
        )
        label.pack()
        
        # Buttons frame
        button_frame = tk.Frame(lang_window)
        button_frame.pack(pady=20)
        
        def select(code):
            self.language.set(code)
            lang_window.destroy()
            self.continue_init()
        
        tr_btn = tk.Button(
            button_frame,
            text="🇹🇷 Türkçe",
            font=("Segoe UI", 11, "bold"),
            width=15,
            height=2,
            command=lambda: select("TR"),
            bg="#FF6B35",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2"
        )
        tr_btn.pack(side=tk.LEFT, padx=10)
        
        en_btn = tk.Button(
            button_frame,
            text="🇬🇧 English",
            font=("Segoe UI", 11, "bold"),
            width=15,
            height=2,
            command=lambda: select("EN"),
            bg="#FF6B35",
            fg="white",
            relief=tk.FLAT,
            cursor="hand2"
        )
        en_btn.pack(side=tk.LEFT, padx=10)
        
        # Center on parent window
        lang_window.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - lang_window.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - lang_window.winfo_height()) // 2
        lang_window.geometry(f"+{x}+{y}")
    
    def continue_init(self):
        """Continue initialization after language selection"""
        self.root.title(self.t("title"))
        
        # Color scheme
        self.bg_color = "#f0f0f0"
        self.accent_color = "#FF6B35"
        self.success_color = "#4CAF50"
        self.warning_color = "#FFC107"
        
        self.root.configure(bg=self.bg_color)
        
        # Variables
        self.devices = []
        self.selected_device = tk.StringVar()
        
        self.setup_ui()
        self.check_adb_available()
    
    def t(self, key):
        """Get translated text"""
        lang = self.language.get()
        return LANGUAGES[lang].get(key, key)
        
    def setup_ui(self):
        """Setup the user interface"""
        # Title
        title_frame = tk.Frame(self.root, bg=self.accent_color, height=50)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(
            title_frame,
            text=f"🔧 {self.t('title')}",
            font=("Segoe UI", 16, "bold"),
            bg=self.accent_color,
            fg="white"
        )
        title_label.pack(pady=10)
        
        # Main container
        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # Device selection section
        device_frame = tk.LabelFrame(
            main_frame,
            text=self.t("device_selection"),
            font=("Segoe UI", 10, "bold"),
            bg=self.bg_color,
            padx=10,
            pady=8
        )
        device_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Device dropdown and refresh button in same row
        device_control_frame = tk.Frame(device_frame, bg=self.bg_color)
        device_control_frame.pack(fill=tk.X)
        
        self.device_combo = ttk.Combobox(
            device_control_frame,
            textvariable=self.selected_device,
            state="readonly",
            font=("Segoe UI", 10),
            width=45
        )
        self.device_combo.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        
        self.refresh_btn = tk.Button(
            device_control_frame,
            text=self.t("refresh_devices"),
            command=self.refresh_devices,
            bg=self.accent_color,
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=15,
            pady=8,
            cursor="hand2"
        )
        self.refresh_btn.pack(side=tk.LEFT)
        
        # Action buttons section
        action_frame = tk.Frame(main_frame, bg=self.bg_color)
        action_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.clean_btn = tk.Button(
            action_frame,
            text=self.t("clean_temp"),
            command=self.clean_temp_files,
            bg=self.success_color,
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=12,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.clean_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.check_btn = tk.Button(
            action_frame,
            text=self.t("check_size"),
            command=self.check_temp_size,
            bg=self.warning_color,
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=12,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.check_btn.pack(side=tk.LEFT)
        
        # Log section
        log_frame = tk.LabelFrame(
            main_frame,
            text=self.t("log"),
            font=("Segoe UI", 10, "bold"),
            bg=self.bg_color,
            padx=10,
            pady=8
        )
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=("Consolas", 9),
            bg="#2b2b2b",
            fg="#00ff00",
            insertbackground="white",
            height=14
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_bar = tk.Label(
            self.root,
            text=self.t("ready"),
            font=("Segoe UI", 9),
            bg="#e0e0e0",
            anchor=tk.W,
            padx=10,
            pady=5
        )
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        
    def log(self, message, level="INFO"):
        """Add message to log with timestamp (call from the Tk thread only)."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] [{level}] {message}\n")
        self.log_text.see(tk.END)

    def update_status(self, message):
        """Update status bar (call from the Tk thread only)."""
        self.status_bar.config(text=message)

    def set_busy(self, busy):
        """Disable every button while an adb command is running."""
        state = tk.DISABLED if busy else tk.NORMAL
        self.refresh_btn.config(state=state)
        has_device = bool(self.devices)
        device_state = tk.NORMAL if (has_device and not busy) else tk.DISABLED
        self.clean_btn.config(state=device_state)
        self.check_btn.config(state=device_state)

    def run_in_background(self, args, on_done):
        """Run adb off the Tk thread, then call on_done(returncode, stdout, stderr) on it.

        Tkinter widgets are not thread-safe, so the worker never touches them:
        the result is handed back through `root.after`.
        """
        self.set_busy(True)

        def worker():
            result = run_adb(args)
            self.root.after(0, lambda: self._finish(on_done, result))

        threading.Thread(target=worker, daemon=True).start()

    def _finish(self, on_done, result):
        try:
            on_done(*result)
        finally:
            self.set_busy(False)

    def check_adb_available(self):
        """Check if ADB is installed and accessible"""
        self.log(self.t("checking_adb"))
        self.run_in_background(["version"], self._on_adb_version)

    def _on_adb_version(self, returncode, stdout, stderr):
        if returncode == 0:
            version = stdout.splitlines()[0] if stdout else "Unknown version"
            self.log(f"{self.t('adb_found')}: {version}", "SUCCESS")
            self.root.after(0, self.refresh_devices)
        else:
            self.log(self.t("adb_not_found"), "ERROR")
            messagebox.showerror(self.t("adb_error_title"), self.t("adb_error_msg"))

    def refresh_devices(self):
        """Refresh list of connected devices"""
        self.log(self.t("scanning_devices"))
        self.update_status(self.t("scanning"))
        self.run_in_background(["devices", "-l"], self._on_devices)

    def _on_devices(self, returncode, stdout, stderr):
        if returncode != 0:
            self.log(f"{self.t('device_list_error')}: {stderr}", "ERROR")
            self.update_status(self.t("device_error"))
            return

        self.devices, unauthorized = parse_devices(stdout)
        for serial in unauthorized:
            self.log(f"{self.t('unauthorized_devices')}: {serial}", "WARNING")

        if self.devices:
            self.device_combo['values'] = [label for _, label in self.devices]
            self.device_combo.current(0)
            self.log(f"{len(self.devices)} {self.t('devices_found')}", "SUCCESS")
            self.update_status(f"{len(self.devices)} {self.t('devices_ready')}")
        else:
            self.device_combo['values'] = []
            self.selected_device.set('')
            self.log(self.t("no_devices"), "WARNING")
            self.update_status(self.t("no_device_found"))

    def get_selected_device_id(self):
        """Get the device ID of selected device"""
        selected_index = self.device_combo.current()
        if 0 <= selected_index < len(self.devices):
            return self.devices[selected_index][0]
        return None

    def check_temp_size(self):
        """Check size of temp directory"""
        device_id = self.get_selected_device_id()
        if not device_id:
            messagebox.showwarning(self.t("select_device"), self.t("select_device_msg"))
            return

        self.log(f"{self.t('checking_size')}: {device_id}")
        self.update_status(self.t("calculating"))
        # The whole remote command is one argument: adb hands it to the device shell.
        self.run_in_background(
            ["-s", device_id, "shell", f"du -sh {TEMP_DIR} 2>/dev/null || echo 0K"],
            self._on_size,
        )

    def _on_size(self, returncode, stdout, stderr):
        if returncode == 0:
            size = parse_du_size(stdout)
            self.log(f"{self.t('size_msg')}: {size}", "INFO")
            messagebox.showinfo(
                self.t("size_title"),
                f"{self.t('size_msg')}: {size}\n\n{self.t('location')}: {TEMP_DIR}"
            )
            self.update_status(f"{self.t('size_msg')}: {size}")
        else:
            self.log(f"{self.t('size_error')}: {stderr}", "ERROR")
            messagebox.showerror(self.t("size_error"), self.t("size_error_msg"))
            self.update_status(self.t("error_occurred"))

    def clean_temp_files(self):
        """Clean temp files from selected device"""
        device_id = self.get_selected_device_id()
        if not device_id:
            messagebox.showwarning(self.t("select_device"), self.t("select_device_msg"))
            return

        response = messagebox.askyesno(
            self.t("confirm_clean"),
            f"{self.t('confirm_clean_msg')}\n\n"
            f"{self.t('confirm_device')}: {self.selected_device.get()}\n"
            f"{self.t('confirm_location')}: {TEMP_DIR}/*\n\n"
            f"{self.t('confirm_warning')}"
        )
        if not response:
            return

        self.log(f"{self.t('cleaning_started')}: {device_id}", "INFO")
        self.update_status(self.t("cleaning"))
        # The glob is expanded by the device shell, never by the local one.
        self.run_in_background(["-s", device_id, "shell", f"rm -rf {TEMP_DIR}/*"], self._on_cleaned)

    def _on_cleaned(self, returncode, stdout, stderr):
        if returncode == 0:
            self.log(self.t("cleaning_success"), "SUCCESS")
            messagebox.showinfo(self.t("success_title"), f"{self.t('success_msg')}: {TEMP_DIR}/*")
            self.update_status(self.t("cleaning_complete"))
        else:
            error_msg = stderr or stdout or self.t("unexpected_error")
            self.log(f"{self.t('cleaning_error')}: {error_msg}", "ERROR")
            messagebox.showerror(self.t("size_error"), f"{self.t('cleaning_failed')}:\n{error_msg}")
            self.update_status(self.t("error_occurred"))


def main():
    """Main entry point"""
    root = tk.Tk()
    AndroidTempCleaner(root)
    root.mainloop()


if __name__ == "__main__":
    main()
