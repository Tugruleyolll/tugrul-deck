import asyncio
import base64
import ctypes
import json
import multiprocessing
import os
import secrets
import socket
import sys
import threading
import winreg
import customtkinter as ctk
import deck_server
from PIL import Image
import pystray
import qrcode

if getattr(sys, "frozen", False):
  BASE_DIR = os.path.dirname(sys.executable)
  BUNDLE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
else:
  BASE_DIR = os.path.dirname(os.path.abspath(__file__))
  BUNDLE_DIR = BASE_DIR

CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
ICON_PNG = (
    os.path.join(BASE_DIR, "icon.png")
    if os.path.exists(os.path.join(BASE_DIR, "icon.png"))
    else os.path.join(BUNDLE_DIR, "icon.png")
)
ICON_ICO = (
    os.path.join(BASE_DIR, "icon.ico")
    if os.path.exists(os.path.join(BASE_DIR, "icon.ico"))
    else os.path.join(BUNDLE_DIR, "icon.ico")
)

RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "TugrulDeck"

TRANSLATIONS = {
    "tr": {
        "window_title": (
            f"Tuğrul Deck v{deck_server.CURRENT_VERSION} — Yerel Kontrol Merkezi"
        ),
        "tab_dashboard": "🎛️ Kontrol Paneli",
        "tab_settings": "⚙️ Ayarlar",
        "status_online": "● Yerel Ağ Aktif",
        "qr_title": "📱 Telefonu Eşleştir (Wi-Fi / USB)",
        "qr_desc": (
            "Telefon ve PC aynı Wi-Fi ağındayken QR okutun veya\nEşleştirme"
            " Kodunu telefondaki kutuya yapıştırın:"
        ),
        "copy_pair": "📋 Eşleştirme Kodunu Kopyala",
        "regen_token": "🔄 Yeni Kod Üret",
        "lan_ready": "📶 Yerel IP: {ip}:8765",
        "stream_cfg_title": "🎥 Yayın & Entegrasyon Ayarları",
        "kick_label": "🟢 Kick Kanal Kullanıcı Adı",
        "kick_placeholder": "Örn: tugruleyolll",
        "obs_label": "🎥 OBS WebSocket Şifresi (Varsa)",
        "obs_placeholder": "OBS şifresiz ise boş bırakın",
        "save_btn": "💾 Ayarları Kaydet ve Uygula",
        "clients_count": "📲 Bağlı Telefon: {count}",
        "obs_connected": "🎥 OBS Studio: Bağlı ve Hazır",
        "obs_waiting": "🎥 OBS Studio: Kapalı (Bekleniyor)",
        "ready_msg": "Hazır. Pencere kapatılırsa sistem tepsisinde çalışır.",
        "pair_copied": "✅ Eşleştirme kodu kopyalandı! Telefona yapıştırın.",
        "token_regen": "🔄 Yeni güvenlik anahtarı oluşturuldu!",
        "settings_saved": "✅ Ayarlar kaydedildi ve uygulandı!",
        "sys_section_title": "🖥️ Sistem & Başlangıç Ayarları",
        "autostart_label": "Windows açılışında otomatik başlat",
        "tray_minimize_label": "Kapat (✕) tuşuna basınca sistem tepsisine küçült",
        "sys_saved": "✅ Sistem ayarı güncellendi!",
        "lang_section_title": "🌐 Dil Seçimi / Language",
        "lang_desc": "Masaüstü kontrol merkezi arayüz dilini seçin:",
        "lang_saved": "✅ Dil Türkçe olarak güncellendi!",
        "update_section_title": "🚀 Sürüm & Güncelleme",
        "current_ver": f"Mevcut Sürüm: v{deck_server.CURRENT_VERSION}",
        "check_update_btn": "🔄 Güncellemeleri Kontrol Et",
        "update_checking": "GitHub kontrol ediliyor...",
        "update_latest": "✅ En güncel sürümü kullanıyorsunuz.",
        "update_found": "🚀 Yeni sürüm mevcut: v{ver}",
        "net_section_title": "📶 Yerel Ağ & Bağlantı Detayları",
        "net_info": (
            "Yerel IP Adresi: {ip}   |   WebSocket Portu: 8765   |   USB Modu:"
            " 127.0.0.1:8765"
        ),
        "tray_show": "🎛️ Kontrol Panelini Aç",
        "tray_copy": "📋 Eşleştirme Kodunu Kopyala",
        "tray_quit": "❌ Tamamen Çıkış Yap",
    },
    "en": {
        "window_title": (
            f"Tugrul Deck v{deck_server.CURRENT_VERSION} — Local Control Center"
        ),
        "tab_dashboard": "🎛️ Dashboard",
        "tab_settings": "⚙️ Settings",
        "status_online": "● Local Network Active",
        "qr_title": "📱 Pair Your Phone (Wi-Fi / USB)",
        "qr_desc": (
            "On the same Wi-Fi network, scan the QR code or\npaste the Pairing"
            " Code into the mobile app:"
        ),
        "copy_pair": "📋 Copy Pairing Code",
        "regen_token": "🔄 New Code",
        "lan_ready": "📶 Local IP: {ip}:8765",
        "stream_cfg_title": "🎥 Stream & Integration Settings",
        "kick_label": "🟢 Kick Channel Username",
        "kick_placeholder": "e.g. tugruleyolll",
        "obs_label": "🎥 OBS WebSocket Password (Optional)",
        "obs_placeholder": "Leave blank if OBS has no password",
        "save_btn": "💾 Save & Apply Settings",
        "clients_count": "📲 Connected Phones: {count}",
        "obs_connected": "🎥 OBS Studio: Connected & Ready",
        "obs_waiting": "🎥 OBS Studio: Offline (Waiting)",
        "ready_msg": "Ready. Closing the window minimizes to system tray.",
        "pair_copied": "✅ Pairing code copied! Paste it into the mobile app.",
        "token_regen": "🔄 New security token generated!",
        "settings_saved": "✅ Settings saved and applied!",
        "sys_section_title": "🖥️ System & Startup Settings",
        "autostart_label": "Start automatically with Windows",
        "tray_minimize_label": "Minimize to system tray when clicking Close (✕)",
        "sys_saved": "✅ System setting updated!",
        "lang_section_title": "🌐 Language / Dil Seçimi",
        "lang_desc": "Select desktop control center interface language:",
        "lang_saved": "✅ Language updated to English!",
        "update_section_title": "🚀 Version & Updates",
        "current_ver": f"Current Version: v{deck_server.CURRENT_VERSION}",
        "check_update_btn": "🔄 Check for Updates",
        "update_checking": "Checking GitHub releases...",
        "update_latest": "✅ You are running the latest version.",
        "update_found": "🚀 New version available: v{ver}",
        "net_section_title": "📶 Local Network & Connection Details",
        "net_info": (
            "Local IP Address: {ip}   |   WebSocket Port: 8765   |   USB Mode:"
            " 127.0.0.1:8765"
        ),
        "tray_show": "🎛️ Open Control Panel",
        "tray_copy": "📋 Copy Pairing Code",
        "tray_quit": "❌ Quit Completely",
    },
}


def get_local_ip():
  try:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
      s.connect(("8.8.8.8", 80))
      return s.getsockname()[0]
  except Exception:
    try:
      return socket.gethostbyname(socket.gethostname())
    except Exception:
      return "127.0.0.1"


def get_startup_command():
  if getattr(sys, "frozen", False):
    return f'"{sys.executable}" --minimized'
  pythonw = sys.executable.replace("python.exe", "pythonw.exe")
  if not os.path.exists(pythonw):
    pythonw = sys.executable
  script_path = os.path.abspath(__file__)
  return f'"{pythonw}" "{script_path}" --minimized'


def is_autostart_enabled():
  try:
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ
    ) as key:
      val, _ = winreg.QueryValueEx(key, APP_REG_NAME)
      return bool(val)
  except Exception:
    return False


def set_autostart_enabled(enable: bool):
  try:
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
    ) as key:
      if enable:
        winreg.SetValueEx(
            key, APP_REG_NAME, 0, winreg.REG_SZ, get_startup_command()
        )
      else:
        try:
          winreg.DeleteValue(key, APP_REG_NAME)
        except FileNotFoundError:
          pass
    return True
  except Exception as e:
    print("Autostart registry error:", e)
    return False


def load_config():
  default_cfg = {
      "kick_channel": "tugruleyolll",
      "obs_password": "",
      "language": "tr",
      "minimize_to_tray": True,
      "port_http": 8000,
      "port_ws": 8765,
  }
  if os.path.exists(CONFIG_FILE):
    try:
      with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        default_cfg.update(json.load(f))
    except Exception:
      pass
  else:
    save_config(default_cfg)
  return default_cfg


def save_config(cfg):
  with open(CONFIG_FILE, "w", encoding="utf-8") as f:
    json.dump(cfg, f, indent=2, ensure_ascii=False)


class TugrulDeckDesktopApp(ctk.CTk):

  def __init__(self, start_minimized=False):
    super().__init__()

    self.cfg = load_config()
    self.lang = self.cfg.get("language", "tr")
    if self.lang not in TRANSLATIONS:
      self.lang = "tr"

    self.local_ip = get_local_ip()
    self.server_running = False
    self.active_tab = "dashboard"
    self.tray_icon = None

    self.title(self.t("window_title"))
    self.geometry("780x575")
    self.resizable(False, False)

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    self.configure(fg_color="#070b14")

    self._apply_window_icon()
    self.protocol("WM_DELETE_WINDOW", self.on_window_close_clicked)

    self._build_ui()
    self.start_backend_server()
    self.start_tray_icon()
    self.after(1000, self.refresh_status_loop)

    if start_minimized:
      self.after(100, self.withdraw)

  def _apply_window_icon(self):
    try:
      if os.path.exists(ICON_ICO):
        self.iconbitmap(ICON_ICO)
      elif os.path.exists(ICON_PNG):
        ico_path = os.path.join(BASE_DIR, "icon.ico")
        img = Image.open(ICON_PNG).convert("RGBA")
        img.save(
            ico_path,
            format="ICO",
            sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)],
        )
        self.iconbitmap(ico_path)
    except Exception as e:
      print("Window icon warning:", e)

  def _load_tray_pil_image(self):
    if os.path.exists(ICON_PNG):
      try:
        return Image.open(ICON_PNG).convert("RGBA").resize((64, 64))
      except Exception:
        pass
    img = Image.new("RGBA", (64, 64), (15, 23, 42, 255))
    return img

  def start_tray_icon(self):
    def build_menu():
      return pystray.Menu(
          pystray.MenuItem(
              self.t("tray_show"),
              lambda icon, item: self.after(0, self.show_from_tray),
              default=True,
          ),
          pystray.MenuItem(
              self.t("tray_copy"),
              lambda icon, item: self.after(0, self.copy_pairing_code),
          ),
          pystray.Menu.SEPARATOR,
          pystray.MenuItem(
              self.t("tray_quit"),
              lambda icon, item: self.after(0, self.quit_completely),
          ),
      )

    def run_tray():
      self.tray_icon = pystray.Icon(
          "TugrulDeck",
          self._load_tray_pil_image(),
          "Tuğrul Deck",
          menu=build_menu(),
      )
      self.tray_icon.run()

    threading.Thread(target=run_tray, daemon=True).start()

  def show_from_tray(self):
    self.deiconify()
    self.lift()
    self.focus_force()

  def on_window_close_clicked(self):
    if self.cfg.get("minimize_to_tray", True):
      self.withdraw()
    else:
      self.quit_completely()

  def quit_completely(self):
    if self.tray_icon:
      try:
        self.tray_icon.stop()
      except Exception:
        pass
    self.destroy()
    os._exit(0)

  def t(self, key, **kwargs):
    text = TRANSLATIONS.get(self.lang, TRANSLATIONS["tr"]).get(key, key)
    return text.format(**kwargs) if kwargs else text

  def get_pairing_code(self):
    raw = f"{self.local_ip}|{deck_server.ACCESS_TOKEN}".encode("utf-8")
    encoded = base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")
    return f"TD-{encoded}"

  def _build_ui(self):
    header = ctk.CTkFrame(
        self,
        fg_color="#0f172a",
        corner_radius=14,
        border_width=1,
        border_color="#1e293b",
    )
    header.pack(fill="x", padx=16, pady=(14, 10))

    title_lbl = ctk.CTkLabel(
        header,
        text="🎛️ TUĞRUL DECK",
        font=ctk.CTkFont(size=18, weight="bold"),
        text_color="#38bdf8",
    )
    title_lbl.pack(side="left", padx=16, pady=12)

    nav_frame = ctk.CTkFrame(header, fg_color="#070b14", corner_radius=10)
    nav_frame.pack(side="left", padx=8, pady=8)

    self.tab_dash_btn = ctk.CTkButton(
        nav_frame,
        text=self.t("tab_dashboard"),
        width=135,
        height=30,
        corner_radius=8,
        fg_color="#0284c7",
        hover_color="#0369a1",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=lambda: self.switch_tab("dashboard"),
    )
    self.tab_dash_btn.pack(side="left", padx=3, pady=3)

    self.tab_settings_btn = ctk.CTkButton(
        nav_frame,
        text=self.t("tab_settings"),
        width=115,
        height=30,
        corner_radius=8,
        fg_color="transparent",
        hover_color="#1e293b",
        text_color="#94a3b8",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=lambda: self.switch_tab("settings"),
    )
    self.tab_settings_btn.pack(side="left", padx=3, pady=3)

    self.status_badge = ctk.CTkLabel(
        header,
        text=self.t("status_online"),
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#22c55e",
    )
    self.status_badge.pack(side="right", padx=16, pady=12)

    self.content_container = ctk.CTkFrame(self, fg_color="transparent")
    self.content_container.pack(fill="both", expand=True, padx=16, pady=(0, 14))

    self._build_dashboard_view()
    self._build_settings_view()
    self.switch_tab("dashboard")

  def _build_dashboard_view(self):
    self.dash_frame = ctk.CTkFrame(
        self.content_container, fg_color="transparent"
    )

    left_card = ctk.CTkFrame(
        self.dash_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
        width=325,
    )
    left_card.pack(side="left", fill="y", padx=(0, 10))
    left_card.pack_propagate(False)

    self.qr_title_lbl = ctk.CTkLabel(
        left_card,
        text=self.t("qr_title"),
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color="#f8fafc",
    )
    self.qr_title_lbl.pack(pady=(14, 3))

    self.qr_desc_lbl = ctk.CTkLabel(
        left_card,
        text=self.t("qr_desc"),
        font=ctk.CTkFont(size=11),
        text_color="#94a3b8",
    )
    self.qr_desc_lbl.pack(pady=(0, 8))

    self.qr_label = ctk.CTkLabel(left_card, text="")
    self.qr_label.pack(pady=4)

    self.pair_entry = ctk.CTkEntry(
        left_card,
        width=285,
        justify="center",
        font=ctk.CTkFont(size=11, weight="bold"),
        fg_color="#070b14",
        border_color="#38bdf8",
        text_color="#38bdf8",
    )
    self.pair_entry.pack(pady=(10, 8))
    self._refresh_pairing_widgets()

    self.copy_pair_btn = ctk.CTkButton(
        left_card,
        text=self.t("copy_pair"),
        width=285,
        height=34,
        fg_color="#0284c7",
        hover_color="#0369a1",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=self.copy_pairing_code,
    )
    self.copy_pair_btn.pack(pady=(2, 8))

    bottom_pair_row = ctk.CTkFrame(left_card, fg_color="transparent")
    bottom_pair_row.pack(pady=2)

    self.regen_token_btn = ctk.CTkButton(
        bottom_pair_row,
        text=self.t("regen_token"),
        width=125,
        height=28,
        fg_color="#1e293b",
        hover_color="#334155",
        font=ctk.CTkFont(size=11, weight="bold"),
        command=self.regenerate_token,
    )
    self.regen_token_btn.pack(side="left", padx=3)

    self.lan_badge = ctk.CTkLabel(
        bottom_pair_row,
        text=self.t("lan_ready", ip=self.local_ip),
        width=155,
        height=28,
        corner_radius=8,
        fg_color="#14532d",
        text_color="#86efac",
        font=ctk.CTkFont(size=10, weight="bold"),
    )
    self.lan_badge.pack(side="left", padx=3)

    right_card = ctk.CTkFrame(
        self.dash_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    right_card.pack(side="right", fill="both", expand=True)

    self.stream_cfg_lbl = ctk.CTkLabel(
        right_card,
        text=self.t("stream_cfg_title"),
        font=ctk.CTkFont(size=15, weight="bold"),
        text_color="#f8fafc",
    )
    self.stream_cfg_lbl.pack(anchor="w", padx=18, pady=(16, 10))

    self.kick_lbl = ctk.CTkLabel(
        right_card,
        text=self.t("kick_label"),
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#cbd5e1",
    )
    self.kick_lbl.pack(anchor="w", padx=18)

    self.kick_entry = ctk.CTkEntry(
        right_card,
        placeholder_text=self.t("kick_placeholder"),
        fg_color="#070b14",
        border_color="#334155",
        height=34,
    )
    self.kick_entry.insert(0, self.cfg.get("kick_channel", ""))
    self.kick_entry.pack(fill="x", padx=18, pady=(4, 12))

    self.obs_lbl = ctk.CTkLabel(
        right_card,
        text=self.t("obs_label"),
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#cbd5e1",
    )
    self.obs_lbl.pack(anchor="w", padx=18)

    self.obs_pass_entry = ctk.CTkEntry(
        right_card,
        placeholder_text=self.t("obs_placeholder"),
        show="*",
        fg_color="#070b14",
        border_color="#334155",
        height=34,
    )
    self.obs_pass_entry.insert(0, self.cfg.get("obs_password", ""))
    self.obs_pass_entry.pack(fill="x", padx=18, pady=(4, 14))

    self.save_btn = ctk.CTkButton(
        right_card,
        text=self.t("save_btn"),
        height=36,
        fg_color="#0284c7",
        hover_color="#0369a1",
        font=ctk.CTkFont(size=13, weight="bold"),
        command=self.save_settings,
    )
    self.save_btn.pack(fill="x", padx=18, pady=(0, 16))

    info_box = ctk.CTkFrame(right_card, fg_color="#070b14", corner_radius=12)
    info_box.pack(fill="both", expand=True, padx=18, pady=(0, 16))

    self.clients_lbl = ctk.CTkLabel(
        info_box,
        text=self.t("clients_count", count=0),
        font=ctk.CTkFont(size=13, weight="bold"),
        text_color="#38bdf8",
    )
    self.clients_lbl.pack(anchor="w", padx=14, pady=(12, 4))

    self.obs_status_lbl = ctk.CTkLabel(
        info_box,
        text=self.t("obs_waiting"),
        font=ctk.CTkFont(size=12),
        text_color="#94a3b8",
    )
    self.obs_status_lbl.pack(anchor="w", padx=14, pady=4)

    self.feedback_lbl = ctk.CTkLabel(
        info_box,
        text=self.t("ready_msg"),
        font=ctk.CTkFont(size=12),
        text_color="#22c55e",
        wraplength=360,
        justify="left",
    )
    self.feedback_lbl.pack(anchor="w", padx=14, pady=(6, 10))

  def _build_settings_view(self):
    self.settings_frame = ctk.CTkFrame(
        self.content_container, fg_color="transparent"
    )

    # 1. System Tray & Windows Autostart Card
    sys_card = ctk.CTkFrame(
        self.settings_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    sys_card.pack(fill="x", pady=(0, 10))

    sys_top = ctk.CTkFrame(sys_card, fg_color="transparent")
    sys_top.pack(fill="x", padx=18, pady=(12, 6))

    self.sys_title_lbl = ctk.CTkLabel(
        sys_top,
        text=self.t("sys_section_title"),
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color="#f8fafc",
    )
    self.sys_title_lbl.pack(side="left")

    self.sys_status_lbl = ctk.CTkLabel(
        sys_top,
        text="",
        font=ctk.CTkFont(size=11, weight="bold"),
        text_color="#22c55e",
    )
    self.sys_status_lbl.pack(side="right")

    self.autostart_var = ctk.BooleanVar(value=is_autostart_enabled())
    self.autostart_switch = ctk.CTkSwitch(
        sys_card,
        text=self.t("autostart_label"),
        variable=self.autostart_var,
        font=ctk.CTkFont(size=12, weight="bold"),
        progress_color="#0284c7",
        command=self.on_toggle_autostart,
    )
    self.autostart_switch.pack(anchor="w", padx=18, pady=(2, 6))

    self.tray_min_var = ctk.BooleanVar(
        value=self.cfg.get("minimize_to_tray", True)
    )
    self.tray_min_switch = ctk.CTkSwitch(
        sys_card,
        text=self.t("tray_minimize_label"),
        variable=self.tray_min_var,
        font=ctk.CTkFont(size=12, weight="bold"),
        progress_color="#0284c7",
        command=self.on_toggle_tray_minimize,
    )
    self.tray_min_switch.pack(anchor="w", padx=18, pady=(0, 12))

    # 2. Language Card
    lang_card = ctk.CTkFrame(
        self.settings_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    lang_card.pack(fill="x", pady=(0, 10))

    self.lang_title_lbl = ctk.CTkLabel(
        lang_card,
        text=self.t("lang_section_title"),
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color="#f8fafc",
    )
    self.lang_title_lbl.pack(anchor="w", padx=18, pady=(12, 2))

    self.lang_desc_lbl = ctk.CTkLabel(
        lang_card,
        text=self.t("lang_desc"),
        font=ctk.CTkFont(size=11),
        text_color="#94a3b8",
    )
    self.lang_desc_lbl.pack(anchor="w", padx=18, pady=(0, 8))

    btn_row = ctk.CTkFrame(lang_card, fg_color="transparent")
    btn_row.pack(anchor="w", padx=18, pady=(0, 12))

    self.btn_lang_tr = ctk.CTkButton(
        btn_row,
        text="🇹🇷 Türkçe (TR)",
        width=145,
        height=32,
        corner_radius=9,
        font=ctk.CTkFont(size=12, weight="bold"),
        command=lambda: self.change_language("tr"),
    )
    self.btn_lang_tr.pack(side="left", padx=(0, 10))

    self.btn_lang_en = ctk.CTkButton(
        btn_row,
        text="🇬🇧 English (EN)",
        width=145,
        height=32,
        corner_radius=9,
        font=ctk.CTkFont(size=12, weight="bold"),
        command=lambda: self.change_language("en"),
    )
    self.btn_lang_en.pack(side="left")

    self.lang_status_lbl = ctk.CTkLabel(
        btn_row,
        text="",
        font=ctk.CTkFont(size=11, weight="bold"),
        text_color="#22c55e",
    )
    self.lang_status_lbl.pack(side="left", padx=14)

    # 3. Update Card
    upd_card = ctk.CTkFrame(
        self.settings_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    upd_card.pack(fill="x", pady=(0, 10))

    self.upd_title_lbl = ctk.CTkLabel(
        upd_card,
        text=self.t("update_section_title"),
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color="#f8fafc",
    )
    self.upd_title_lbl.pack(anchor="w", padx=18, pady=(12, 2))

    self.cur_ver_lbl = ctk.CTkLabel(
        upd_card,
        text=self.t("current_ver"),
        font=ctk.CTkFont(size=11, weight="bold"),
        text_color="#38bdf8",
    )
    self.cur_ver_lbl.pack(anchor="w", padx=18, pady=(0, 8))

    upd_row = ctk.CTkFrame(upd_card, fg_color="transparent")
    upd_row.pack(anchor="w", padx=18, pady=(0, 12))

    self.check_upd_btn = ctk.CTkButton(
        upd_row,
        text=self.t("check_update_btn"),
        width=200,
        height=32,
        fg_color="#1e293b",
        hover_color="#334155",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=self.check_updates_from_ui,
    )
    self.check_upd_btn.pack(side="left")

    self.upd_result_lbl = ctk.CTkLabel(
        upd_row,
        text="",
        font=ctk.CTkFont(size=11),
        text_color="#94a3b8",
    )
    self.upd_result_lbl.pack(side="left", padx=14)

    # 4. Local Network Card
    net_card = ctk.CTkFrame(
        self.settings_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    net_card.pack(fill="both", expand=True)

    self.net_title_lbl = ctk.CTkLabel(
        net_card,
        text=self.t("net_section_title"),
        font=ctk.CTkFont(size=14, weight="bold"),
        text_color="#f8fafc",
    )
    self.net_title_lbl.pack(anchor="w", padx=18, pady=(10, 4))

    self.net_info_lbl = ctk.CTkLabel(
        net_card,
        text=self.t("net_info", ip=self.local_ip),
        font=ctk.CTkFont(size=11),
        text_color="#94a3b8",
        wraplength=680,
        justify="left",
    )
    self.net_info_lbl.pack(anchor="w", padx=18, pady=(0, 10))

    self._update_lang_buttons_visual()

  def on_toggle_autostart(self):
    enabled = bool(self.autostart_var.get())
    ok = set_autostart_enabled(enabled)
    if ok:
      self.sys_status_lbl.configure(
          text=self.t("sys_saved"), text_color="#22c55e"
      )
    else:
      self.autostart_var.set(not enabled)
      self.sys_status_lbl.configure(
          text="⚠️ Kayıt defteri hatası", text_color="#ef4444"
      )

  def on_toggle_tray_minimize(self):
    self.cfg["minimize_to_tray"] = bool(self.tray_min_var.get())
    save_config(self.cfg)
    self.sys_status_lbl.configure(
        text=self.t("sys_saved"), text_color="#22c55e"
    )

  def _refresh_pairing_widgets(self):
    pair_code = self.get_pairing_code()
    self.pair_entry.configure(state="normal")
    self.pair_entry.delete(0, "end")
    self.pair_entry.insert(0, pair_code)
    self.pair_entry.configure(state="readonly")

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=5,
        border=2,
    )
    qr.add_data(pair_code)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#38bdf8", back_color="#070b14").convert(
        "RGB"
    )
    ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(170, 170))
    self.qr_label.configure(image=ctk_img)
    self.qr_label.image = ctk_img

  def switch_tab(self, tab_name):
    self.active_tab = tab_name
    if tab_name == "dashboard":
      self.settings_frame.pack_forget()
      self.dash_frame.pack(fill="both", expand=True)
      self.tab_dash_btn.configure(fg_color="#0284c7", text_color="#ffffff")
      self.tab_settings_btn.configure(
          fg_color="transparent", text_color="#94a3b8"
      )
    else:
      self.dash_frame.pack_forget()
      self.settings_frame.pack(fill="both", expand=True)
      self.tab_settings_btn.configure(fg_color="#0284c7", text_color="#ffffff")
      self.tab_dash_btn.configure(fg_color="transparent", text_color="#94a3b8")

  def _update_lang_buttons_visual(self):
    if self.lang == "tr":
      self.btn_lang_tr.configure(fg_color="#0284c7", text_color="#ffffff")
      self.btn_lang_en.configure(fg_color="#1e293b", text_color="#94a3b8")
    else:
      self.btn_lang_en.configure(fg_color="#0284c7", text_color="#ffffff")
      self.btn_lang_tr.configure(fg_color="#1e293b", text_color="#94a3b8")

  def change_language(self, new_lang):
    self.lang = new_lang
    self.cfg["language"] = new_lang
    save_config(self.cfg)
    self._update_lang_buttons_visual()
    self.apply_translations()
    self.lang_status_lbl.configure(text=self.t("lang_saved"))

  def apply_translations(self):
    self.title(self.t("window_title"))
    self.tab_dash_btn.configure(text=self.t("tab_dashboard"))
    self.tab_settings_btn.configure(text=self.t("tab_settings"))
    self.status_badge.configure(text=self.t("status_online"))
    self.qr_title_lbl.configure(text=self.t("qr_title"))
    self.qr_desc_lbl.configure(text=self.t("qr_desc"))
    self.copy_pair_btn.configure(text=self.t("copy_pair"))
    self.regen_token_btn.configure(text=self.t("regen_token"))
    self.lan_badge.configure(text=self.t("lan_ready", ip=self.local_ip))
    self.stream_cfg_lbl.configure(text=self.t("stream_cfg_title"))
    self.kick_lbl.configure(text=self.t("kick_label"))
    self.kick_entry.configure(placeholder_text=self.t("kick_placeholder"))
    self.obs_lbl.configure(text=self.t("obs_label"))
    self.obs_pass_entry.configure(placeholder_text=self.t("obs_placeholder"))
    self.save_btn.configure(text=self.t("save_btn"))
    self.feedback_lbl.configure(text=self.t("ready_msg"))
    self.sys_title_lbl.configure(text=self.t("sys_section_title"))
    self.autostart_switch.configure(text=self.t("autostart_label"))
    self.tray_min_switch.configure(text=self.t("tray_minimize_label"))
    self.lang_title_lbl.configure(text=self.t("lang_section_title"))
    self.lang_desc_lbl.configure(text=self.t("lang_desc"))
    self.upd_title_lbl.configure(text=self.t("update_section_title"))
    self.cur_ver_lbl.configure(text=self.t("current_ver"))
    self.check_upd_btn.configure(text=self.t("check_update_btn"))
    self.net_title_lbl.configure(text=self.t("net_section_title"))
    self.net_info_lbl.configure(text=self.t("net_info", ip=self.local_ip))

  def check_updates_from_ui(self):
    self.upd_result_lbl.configure(
        text=self.t("update_checking"), text_color="#f59e0b"
    )

    def worker():
      info = deck_server.check_github_update(force=True)
      if info.get("update_available"):
        msg = self.t("update_found", ver=info.get("latest_version"))
        color = "#53fc18"
      else:
        msg = self.t("update_latest")
        color = "#22c55e"
      self.after(
          0, lambda: self.upd_result_lbl.configure(text=msg, text_color=color)
      )

    threading.Thread(target=worker, daemon=True).start()

  def copy_pairing_code(self):
    self.clipboard_clear()
    self.clipboard_append(self.get_pairing_code())
    self.feedback_lbl.configure(
        text=self.t("pair_copied"), text_color="#22c55e"
    )

  def regenerate_token(self):
    new_tok = secrets.token_urlsafe(24)
    with open(deck_server.TOKEN_FILE, "w", encoding="utf-8") as f:
      f.write(new_tok)
    deck_server.ACCESS_TOKEN = new_tok
    self.local_ip = get_local_ip()
    self._refresh_pairing_widgets()
    self.lan_badge.configure(text=self.t("lan_ready", ip=self.local_ip))
    self.net_info_lbl.configure(text=self.t("net_info", ip=self.local_ip))
    self.feedback_lbl.configure(
        text=self.t("token_regen"), text_color="#f59e0b"
    )

  def save_settings(self):
    new_kick = self.kick_entry.get().strip() or "tugruleyolll"
    new_obs_pass = self.obs_pass_entry.get().strip()

    self.cfg["kick_channel"] = new_kick
    self.cfg["obs_password"] = new_obs_pass
    save_config(self.cfg)

    deck_server.KICK_CHANNEL = new_kick
    deck_server.OBS_PASSWORD = new_obs_pass
    deck_server.ALLOWED_APPS["kick_channel"] = f"https://kick.com/{new_kick}"
    deck_server.ALLOWED_APPS["kick_popout"] = (
        f"https://kick.com/popout/{new_kick}/chat"
    )

    self.feedback_lbl.configure(
        text=self.t("settings_saved"), text_color="#22c55e"
    )

  def start_backend_server(self):
    if self.server_running:
      return
    self.server_running = True

    deck_server.KICK_CHANNEL = self.cfg.get("kick_channel", "tugruleyolll")
    deck_server.OBS_PASSWORD = self.cfg.get("obs_password", "")

    def run_async_loop():
      loop = asyncio.new_event_loop()
      asyncio.set_event_loop(loop)
      loop.run_until_complete(deck_server.main())

    threading.Thread(target=run_async_loop, daemon=True).start()

  def refresh_status_loop(self):
    client_count = len(deck_server.AUTHENTICATED_CLIENTS)
    self.clients_lbl.configure(text=self.t("clients_count", count=client_count))

    if deck_server.is_obs_port_open():
      self.obs_status_lbl.configure(
          text=self.t("obs_connected"), text_color="#22c55e"
      )
    else:
      self.obs_status_lbl.configure(
          text=self.t("obs_waiting"), text_color="#94a3b8"
      )

    self.after(2500, self.refresh_status_loop)


if __name__ == "__main__":
  multiprocessing.freeze_support()
  mutex = ctypes.windll.kernel32.CreateMutexW(
      None, False, "TugrulDeck_SingleInstance_Mutex"
  )
  if ctypes.windll.kernel32.GetLastError() == 183:
    sys.exit(0)

  start_min = "--minimized" in sys.argv
  app = TugrulDeckDesktopApp(start_minimized=start_min)
  app.mainloop()