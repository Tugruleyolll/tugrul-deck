import asyncio
import json
import os
import secrets
import socket
import threading
import customtkinter as ctk
import deck_server
from PIL import Image
import qrcode

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

TRANSLATIONS = {
    "tr": {
        "window_title": (
            f"Tuğrul Deck v{deck_server.CURRENT_VERSION} — Kontrol Merkezi"
        ),
        "tab_dashboard": "🎛️ Kontrol Paneli",
        "tab_settings": "⚙️ Ayarlar",
        "status_starting": "● Sunucu Başlatılıyor...",
        "status_online": "● Çevrimiçi ({ip})",
        "qr_title": "📱 Telefondan Hızlı Bağlan",
        "qr_desc": (
            "Telefon kamerasıyla QR kodu okutun\nveya aşağıdaki adresi"
            " tarayıcıya girin:"
        ),
        "copy_token": "🔑 Token Kopyala",
        "regen_token": "🔄 Yenile",
        "stream_cfg_title": "🎥 Yayın & Entegrasyon Ayarları",
        "kick_label": "🟢 Kick Kanal Kullanıcı Adı",
        "kick_placeholder": "Örn: tugruleyolll",
        "obs_label": "🎥 OBS WebSocket Şifresi (Varsa)",
        "obs_placeholder": "OBS şifresiz ise boş bırakın",
        "save_btn": "💾 Ayarları Kaydet ve Uygula",
        "clients_count": "📲 Bağlı Cihaz Sayısı: {count}",
        "obs_connected": "🎥 OBS Studio: Bağlı ve Hazır",
        "obs_waiting": "🎥 OBS Studio: Kapalı (Bekleniyor)",
        "ready_msg": "Hazır. Telefonunuzdan QR kodu okutabilirsiniz.",
        "token_copied": "✅ Erişim anahtarı (Token) panoya kopyalandı!",
        "token_regen": "🔄 Yeni token oluşturuldu ve QR kod güncellendi!",
        "settings_saved": "✅ Ayarlar kaydedildi ve sunucuya uygulandı!",
        "lang_section_title": "🌐 Dil Seçimi / Language",
        "lang_desc": "Masaüstü kontrol merkezi arayüz dilini seçin:",
        "lang_saved": "✅ Dil Türkçe olarak güncellendi!",
        "update_section_title": "🚀 Sürüm & Güncelleme",
        "current_ver": f"Mevcut Sürüm: v{deck_server.CURRENT_VERSION}",
        "check_update_btn": "🔄 Güncellemeleri Kontrol Et",
        "update_checking": "GitHub kontrol ediliyor...",
        "update_latest": "✅ En güncel sürümü kullanıyorsunuz.",
        "update_found": "🚀 Yeni sürüm mevcut: v{ver} (GitHub'dan güncelleyin)",
        "net_section_title": "🔌 Ağ ve Sunucu Bilgileri",
        "net_info": (
            "Yerel IP: {ip}   |   HTTP Port: 8000   |   WebSocket Port: 8765"
        ),
    },
    "en": {
        "window_title": (
            f"Tugrul Deck v{deck_server.CURRENT_VERSION} — Control Center"
        ),
        "tab_dashboard": "🎛️ Dashboard",
        "tab_settings": "⚙️ Settings",
        "status_starting": "● Starting Server...",
        "status_online": "● Online ({ip})",
        "qr_title": "📱 Quick Mobile Pair",
        "qr_desc": (
            "Scan the QR code with your phone camera\nor open the address below"
            " in your browser:"
        ),
        "copy_token": "🔑 Copy Token",
        "regen_token": "🔄 Regenerate",
        "stream_cfg_title": "🎥 Stream & Integration Settings",
        "kick_label": "🟢 Kick Channel Username",
        "kick_placeholder": "e.g. tugruleyolll",
        "obs_label": "🎥 OBS WebSocket Password (Optional)",
        "obs_placeholder": "Leave blank if OBS has no password",
        "save_btn": "💾 Save & Apply Settings",
        "clients_count": "📲 Connected Devices: {count}",
        "obs_connected": "🎥 OBS Studio: Connected & Ready",
        "obs_waiting": "🎥 OBS Studio: Offline (Waiting)",
        "ready_msg": "Ready. Scan the QR code from your phone to connect.",
        "token_copied": "✅ Access token copied to clipboard!",
        "token_regen": "🔄 New token generated and QR code updated!",
        "settings_saved": "✅ Settings saved and applied to server!",
        "lang_section_title": "🌐 Language / Dil Seçimi",
        "lang_desc": "Select desktop control center interface language:",
        "lang_saved": "✅ Language updated to English!",
        "update_section_title": "🚀 Version & Updates",
        "current_ver": f"Current Version: v{deck_server.CURRENT_VERSION}",
        "check_update_btn": "🔄 Check for Updates",
        "update_checking": "Checking GitHub releases...",
        "update_latest": "✅ You are running the latest version.",
        "update_found": "🚀 New version available: v{ver}",
        "net_section_title": "🔌 Network & Server Info",
        "net_info": (
            "Local IP: {ip}   |   HTTP Port: 8000   |   WebSocket Port: 8765"
        ),
    },
}


def get_lan_ip():
  try:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
      s.connect(("8.8.8.8", 80))
      return s.getsockname()[0]
  except Exception:
    return "127.0.0.1"


def load_config():
  default_cfg = {
      "kick_channel": "tugruleyolll",
      "obs_password": "",
      "language": "tr",
      "port_http": 8000,
      "port_ws": 8765,
  }
  if os.path.exists(CONFIG_FILE):
    try:
      with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        default_cfg.update(json.load(f))
    except Exception:
      pass
  return default_cfg


def save_config(cfg):
  with open(CONFIG_FILE, "w", encoding="utf-8") as f:
    json.dump(cfg, f, indent=2, ensure_ascii=False)


class TugrulDeckDesktopApp(ctk.CTk):

  def __init__(self):
    super().__init__()

    self.cfg = load_config()
    self.lang = self.cfg.get("language", "tr")
    if self.lang not in TRANSLATIONS:
      self.lang = "tr"

    self.lan_ip = get_lan_ip()
    self.server_running = False
    self.active_tab = "dashboard"

    self.title(self.t("window_title"))
    self.geometry("760x520")
    self.resizable(False, False)

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    self.configure(fg_color="#070b14")

    self._build_ui()
    self.start_backend_server()
    self.after(1000, self.refresh_status_loop)

  def t(self, key, **kwargs):
    text = TRANSLATIONS.get(self.lang, TRANSLATIONS["tr"]).get(key, key)
    return text.format(**kwargs) if kwargs else text

  def _build_ui(self):
    # Üst Başlık & Sekme Geçiş Barı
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

    # Sekme Butonları (Kontrol Paneli / Ayarlar)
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
        text=self.t("status_starting"),
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#f59e0b",
    )
    self.status_badge.pack(side="right", padx=16, pady=12)

    # Ana İçerik Alanı
    self.content_container = ctk.CTkFrame(self, fg_color="transparent")
    self.content_container.pack(fill="both", expand=True, padx=16, pady=(0, 14))

    self._build_dashboard_view()
    self._build_settings_view()
    self.switch_tab("dashboard")

  def _build_dashboard_view(self):
    self.dash_frame = ctk.CTkFrame(
        self.content_container, fg_color="transparent"
    )

    # SOL SÜTUN: QR Kod & Telefon Bağlantısı
    left_card = ctk.CTkFrame(
        self.dash_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
        width=310,
    )
    left_card.pack(side="left", fill="y", padx=(0, 10))
    left_card.pack_propagate(False)

    self.qr_title_lbl = ctk.CTkLabel(
        left_card,
        text=self.t("qr_title"),
        font=ctk.CTkFont(size=15, weight="bold"),
        text_color="#f8fafc",
    )
    self.qr_title_lbl.pack(pady=(16, 4))

    self.qr_desc_lbl = ctk.CTkLabel(
        left_card,
        text=self.t("qr_desc"),
        font=ctk.CTkFont(size=12),
        text_color="#94a3b8",
    )
    self.qr_desc_lbl.pack(pady=(0, 10))

    self.qr_label = ctk.CTkLabel(left_card, text="")
    self.qr_label.pack(pady=4)
    self._generate_qr()

    url_text = f"http://{self.lan_ip}:8000"
    self.url_entry = ctk.CTkEntry(
        left_card,
        width=250,
        justify="center",
        font=ctk.CTkFont(size=12, weight="bold"),
        fg_color="#070b14",
        border_color="#334155",
    )
    self.url_entry.insert(0, url_text)
    self.url_entry.configure(state="readonly")
    self.url_entry.pack(pady=(10, 6))

    token_frame = ctk.CTkFrame(left_card, fg_color="transparent")
    token_frame.pack(pady=4)

    self.copy_token_btn = ctk.CTkButton(
        token_frame,
        text=self.t("copy_token"),
        width=125,
        height=30,
        fg_color="#1e293b",
        hover_color="#334155",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=self.copy_token,
    )
    self.copy_token_btn.pack(side="left", padx=4)

    self.regen_token_btn = ctk.CTkButton(
        token_frame,
        text=self.t("regen_token"),
        width=95,
        height=30,
        fg_color="#3f1d2e",
        hover_color="#5c2640",
        text_color="#fda4af",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=self.regenerate_token,
    )
    self.regen_token_btn.pack(side="left", padx=4)

    # SAĞ SÜTUN: Yayın Entegrasyonları & Canlı Durum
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
    )
    self.feedback_lbl.pack(anchor="w", padx=14, pady=(6, 10))

  def _build_settings_view(self):
    self.settings_frame = ctk.CTkFrame(
        self.content_container, fg_color="transparent"
    )

    # 1. Dil Seçimi Kartı
    lang_card = ctk.CTkFrame(
        self.settings_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    lang_card.pack(fill="x", pady=(0, 12))

    self.lang_title_lbl = ctk.CTkLabel(
        lang_card,
        text=self.t("lang_section_title"),
        font=ctk.CTkFont(size=15, weight="bold"),
        text_color="#f8fafc",
    )
    self.lang_title_lbl.pack(anchor="w", padx=18, pady=(14, 4))

    self.lang_desc_lbl = ctk.CTkLabel(
        lang_card,
        text=self.t("lang_desc"),
        font=ctk.CTkFont(size=12),
        text_color="#94a3b8",
    )
    self.lang_desc_lbl.pack(anchor="w", padx=18, pady=(0, 12))

    btn_row = ctk.CTkFrame(lang_card, fg_color="transparent")
    btn_row.pack(anchor="w", padx=18, pady=(0, 16))

    self.btn_lang_tr = ctk.CTkButton(
        btn_row,
        text="🇹🇷 Türkçe (TR)",
        width=150,
        height=36,
        corner_radius=10,
        font=ctk.CTkFont(size=13, weight="bold"),
        command=lambda: self.change_language("tr"),
    )
    self.btn_lang_tr.pack(side="left", padx=(0, 10))

    self.btn_lang_en = ctk.CTkButton(
        btn_row,
        text="🇬🇧 English (EN)",
        width=150,
        height=36,
        corner_radius=10,
        font=ctk.CTkFont(size=13, weight="bold"),
        command=lambda: self.change_language("en"),
    )
    self.btn_lang_en.pack(side="left")

    self.lang_status_lbl = ctk.CTkLabel(
        btn_row,
        text="",
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#22c55e",
    )
    self.lang_status_lbl.pack(side="left", padx=14)

    # 2. Sürüm ve Güncelleme Kartı
    upd_card = ctk.CTkFrame(
        self.settings_frame,
        fg_color="#0f172a",
        corner_radius=16,
        border_width=1,
        border_color="#1e293b",
    )
    upd_card.pack(fill="x", pady=(0, 12))

    self.upd_title_lbl = ctk.CTkLabel(
        upd_card,
        text=self.t("update_section_title"),
        font=ctk.CTkFont(size=15, weight="bold"),
        text_color="#f8fafc",
    )
    self.upd_title_lbl.pack(anchor="w", padx=18, pady=(14, 4))

    self.cur_ver_lbl = ctk.CTkLabel(
        upd_card,
        text=self.t("current_ver"),
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#38bdf8",
    )
    self.cur_ver_lbl.pack(anchor="w", padx=18, pady=(0, 10))

    upd_row = ctk.CTkFrame(upd_card, fg_color="transparent")
    upd_row.pack(anchor="w", padx=18, pady=(0, 16))

    self.check_upd_btn = ctk.CTkButton(
        upd_row,
        text=self.t("check_update_btn"),
        width=210,
        height=34,
        fg_color="#1e293b",
        hover_color="#334155",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=self.check_updates_from_ui,
    )
    self.check_upd_btn.pack(side="left")

    self.upd_result_lbl = ctk.CTkLabel(
        upd_row,
        text="",
        font=ctk.CTkFont(size=12),
        text_color="#94a3b8",
    )
    self.upd_result_lbl.pack(side="left", padx=14)

    # 3. Ağ Bilgileri Kartı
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
        font=ctk.CTkFont(size=15, weight="bold"),
        text_color="#f8fafc",
    )
    self.net_title_lbl.pack(anchor="w", padx=18, pady=(14, 6))

    self.net_info_lbl = ctk.CTkLabel(
        net_card,
        text=self.t("net_info", ip=self.lan_ip),
        font=ctk.CTkFont(size=12),
        text_color="#94a3b8",
    )
    self.net_info_lbl.pack(anchor="w", padx=18, pady=(0, 14))

    self._update_lang_buttons_visual()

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
    self.qr_title_lbl.configure(text=self.t("qr_title"))
    self.qr_desc_lbl.configure(text=self.t("qr_desc"))
    self.copy_token_btn.configure(text=self.t("copy_token"))
    self.regen_token_btn.configure(text=self.t("regen_token"))
    self.stream_cfg_lbl.configure(text=self.t("stream_cfg_title"))
    self.kick_lbl.configure(text=self.t("kick_label"))
    self.kick_entry.configure(placeholder_text=self.t("kick_placeholder"))
    self.obs_lbl.configure(text=self.t("obs_label"))
    self.obs_pass_entry.configure(placeholder_text=self.t("obs_placeholder"))
    self.save_btn.configure(text=self.t("save_btn"))
    self.feedback_lbl.configure(text=self.t("ready_msg"))
    self.lang_title_lbl.configure(text=self.t("lang_section_title"))
    self.lang_desc_lbl.configure(text=self.t("lang_desc"))
    self.upd_title_lbl.configure(text=self.t("update_section_title"))
    self.cur_ver_lbl.configure(text=self.t("current_ver"))
    self.check_upd_btn.configure(text=self.t("check_update_btn"))
    self.net_title_lbl.configure(text=self.t("net_section_title"))
    self.net_info_lbl.configure(text=self.t("net_info", ip=self.lan_ip))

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

  def _generate_qr(self):
    pair_url = f"http://{self.lan_ip}:8000/?token={deck_server.ACCESS_TOKEN}"
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2,
    )
    qr.add_data(pair_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#38bdf8", back_color="#070b14").convert(
        "RGB"
    )
    ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(185, 185))
    self.qr_label.configure(image=ctk_img)
    self.qr_label.image = ctk_img

  def copy_token(self):
    self.clipboard_clear()
    self.clipboard_append(deck_server.ACCESS_TOKEN)
    self.feedback_lbl.configure(
        text=self.t("token_copied"), text_color="#22c55e"
    )

  def regenerate_token(self):
    new_tok = secrets.token_urlsafe(24)
    with open(deck_server.TOKEN_FILE, "w", encoding="utf-8") as f:
      f.write(new_tok)
    deck_server.ACCESS_TOKEN = new_tok
    self._generate_qr()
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

    if self.server_running:
      self.status_badge.configure(
          text=self.t("status_online", ip=self.lan_ip), text_color="#22c55e"
      )

    if deck_server.is_obs_port_open():
      self.obs_status_lbl.configure(
          text=self.t("obs_connected"), text_color="#22c55e"
      )
    else:
      self.obs_status_lbl.configure(
          text=self.t("obs_waiting"), text_color="#94a3b8"
      )

    self.after(2000, self.refresh_status_loop)


if __name__ == "__main__":
  app = TugrulDeckDesktopApp()
  app.mainloop()