import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
import urllib.request
import customtkinter as ctk
import deck_server
from PIL import Image
import qrcode

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
CLOUDFLARED_EXE = os.path.join(BASE_DIR, "cloudflared.exe")

TRANSLATIONS = {
    "tr": {
        "window_title": (
            f"Tuğrul Deck v{deck_server.CURRENT_VERSION} — Uzaktan Kontrol Merkezi"
        ),
        "tab_dashboard": "🎛️ Kontrol Paneli",
        "tab_settings": "⚙️ Ayarlar",
        "status_starting": "● Tünel Kuruluyor...",
        "status_online": "● Bulut Tüneli Aktif",
        "status_downloading": "● cloudflared İndiriliyor...",
        "qr_title": "📱 Telefonu Eşleştir (Tek Seferlik)",
        "qr_desc": (
            "PC kapansa bile telefon yeni tüneli otomatik bulur.\nQR okutun veya"
            " Eşleştirme Kodunu telefondaki kutuya girin:"
        ),
        "copy_pair": "📋 Eşleştirme Kodunu Kopyala",
        "regen_token": "🔄 Yeni Oda & Kod",
        "tunnel_ready": "🌍 Uzak Tünel: Bağlı ve Şifreli",
        "tunnel_wait": "⏳ Cloudflare Tüneli Başlatılıyor...",
        "stream_cfg_title": "🎥 Yayın & Entegrasyon Ayarları",
        "kick_label": "🟢 Kick Kanal Kullanıcı Adı",
        "kick_placeholder": "Örn: tugruleyolll",
        "obs_label": "🎥 OBS WebSocket Şifresi (Varsa)",
        "obs_placeholder": "OBS şifresiz ise boş bırakın",
        "save_btn": "💾 Ayarları Kaydet ve Uygula",
        "clients_count": "📲 Bağlı Telefon: {count}",
        "obs_connected": "🎥 OBS Studio: Bağlı ve Hazır",
        "obs_waiting": "🎥 OBS Studio: Kapalı (Bekleniyor)",
        "ready_msg": "Hazır. Telefon uygulamasından tek seferlik kodu girin.",
        "pair_copied": "✅ Eşleştirme kodu kopyalandı! Telefona yapıştırın.",
        "token_regen": "🔄 Yeni oda kimliği ve token oluşturuldu!",
        "settings_saved": "✅ Ayarlar kaydedildi ve uygulandı!",
        "lang_section_title": "🌐 Dil Seçimi / Language",
        "lang_desc": "Masaüstü kontrol merkezi arayüz dilini seçin:",
        "lang_saved": "✅ Dil Türkçe olarak güncellendi!",
        "update_section_title": "🚀 Sürüm & Güncelleme",
        "current_ver": f"Mevcut Sürüm: v{deck_server.CURRENT_VERSION}",
        "check_update_btn": "🔄 Güncellemeleri Kontrol Et",
        "update_checking": "GitHub kontrol ediliyor...",
        "update_latest": "✅ En güncel sürümü kullanıyorsunuz.",
        "update_found": "🚀 Yeni sürüm mevcut: v{ver}",
        "net_section_title": "🌍 Bulut Tünel & Oda Detayları",
        "net_info": "Oda ID: {room}   |   Aktif Tünel: {url}",
    },
    "en": {
        "window_title": (
            f"Tugrul Deck v{deck_server.CURRENT_VERSION} — Cloud Control Center"
        ),
        "tab_dashboard": "🎛️ Dashboard",
        "tab_settings": "⚙️ Settings",
        "status_starting": "● Starting Tunnel...",
        "status_online": "● Cloud Tunnel Active",
        "status_downloading": "● Downloading cloudflared...",
        "qr_title": "📱 Pair Your Phone (One-Time)",
        "qr_desc": (
            "Phone auto-discovers new tunnel URLs after PC reboot.\nScan QR or"
            " paste the Pairing Code into the mobile app:"
        ),
        "copy_pair": "📋 Copy Pairing Code",
        "regen_token": "🔄 New Room & Code",
        "tunnel_ready": "🌍 Cloud Tunnel: Online & Encrypted",
        "tunnel_wait": "⏳ Starting Cloudflare Tunnel...",
        "stream_cfg_title": "🎥 Stream & Integration Settings",
        "kick_label": "🟢 Kick Channel Username",
        "kick_placeholder": "e.g. tugruleyolll",
        "obs_label": "🎥 OBS WebSocket Password (Optional)",
        "obs_placeholder": "Leave blank if OBS has no password",
        "save_btn": "💾 Save & Apply Settings",
        "clients_count": "📲 Connected Phones: {count}",
        "obs_connected": "🎥 OBS Studio: Connected & Ready",
        "obs_waiting": "🎥 OBS Studio: Offline (Waiting)",
        "ready_msg": "Ready. Paste the one-time pairing code on your phone.",
        "pair_copied": "✅ Pairing code copied! Paste it into the mobile app.",
        "token_regen": "🔄 New room ID and token generated!",
        "settings_saved": "✅ Settings saved and applied!",
        "lang_section_title": "🌐 Language / Dil Seçimi",
        "lang_desc": "Select desktop control center interface language:",
        "lang_saved": "✅ Language updated to English!",
        "update_section_title": "🚀 Version & Updates",
        "current_ver": f"Current Version: v{deck_server.CURRENT_VERSION}",
        "check_update_btn": "🔄 Check for Updates",
        "update_checking": "Checking GitHub releases...",
        "update_latest": "✅ You are running the latest version.",
        "update_found": "🚀 New version available: v{ver}",
        "net_section_title": "🌍 Cloud Tunnel & Room Details",
        "net_info": "Room ID: {room}   |   Active Tunnel: {url}",
    },
}


def load_config():
  default_cfg = {
      "kick_channel": "tugruleyolll",
      "obs_password": "",
      "language": "tr",
      "deck_id": f"td-{secrets.token_hex(16)}",
      "port_http": 8000,
      "port_ws": 8765,
  }
  updated = False
  if os.path.exists(CONFIG_FILE):
    try:
      with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        loaded = json.load(f)
        default_cfg.update(loaded)
        if not loaded.get("deck_id"):
          updated = True
    except Exception:
      updated = True
  else:
    updated = True

  if updated:
    save_config(default_cfg)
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

    self.deck_id = self.cfg["deck_id"]
    self.tunnel_url = ""
    self.tunnel_proc = None
    self.server_running = False
    self.active_tab = "dashboard"

    self.title(self.t("window_title"))
    self.geometry("780x535")
    self.resizable(False, False)

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    self.configure(fg_color="#070b14")

    self.protocol("WM_DELETE_WINDOW", self.on_closing)

    self._build_ui()
    self.start_backend_server()
    self.start_cloudflared_tunnel()
    self.after(1000, self.refresh_status_loop)

  def t(self, key, **kwargs):
    text = TRANSLATIONS.get(self.lang, TRANSLATIONS["tr"]).get(key, key)
    return text.format(**kwargs) if kwargs else text

  def get_pairing_code(self):
    raw = f"{self.deck_id}|{deck_server.ACCESS_TOKEN}".encode("utf-8")
    encoded = base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")
    return f"TD-{encoded}"

  def sign_tunnel_payload(self, url_str):
    sig = hmac.new(
        deck_server.ACCESS_TOKEN.encode("utf-8"),
        url_str.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:16]
    return json.dumps({"url": url_str, "sig": sig, "ts": int(time.time())})

  def publish_tunnel_url(self, url_str):
    if not url_str:
      return False
    payload_str = self.sign_tunnel_payload(url_str)
    worker_url = "https://tugrul-deck-discovery.tugruleyiol.workers.dev"
    target_url = f"{worker_url}/{self.deck_id}"
    try:
      res = subprocess.run(
          [
              "curl.exe",
              "-4",
              "-s",
              "-X",
              "POST",
              "-H",
              "Content-Type: application/json",
              "-d",
              payload_str,
              target_url,
          ],
          capture_output=True,
          text=True,
          timeout=10,
          creationflags=subprocess.CREATE_NO_WINDOW,
      )
      return res.returncode == 0 and '"ok":true' in res.stdout
    except Exception as e:
      print("Worker publish error:", e)
      return False

  def start_cloudflared_tunnel(self):
    def worker():
      bin_path = shutil.which("cloudflared") or CLOUDFLARED_EXE
      if not os.path.exists(bin_path):
        self.after(
            0,
            lambda: self.status_badge.configure(
                text=self.t("status_downloading"), text_color="#f59e0b"
            ),
        )
        try:
          dl_url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
          urllib.request.urlretrieve(dl_url, CLOUDFLARED_EXE)
          bin_path = CLOUDFLARED_EXE
        except Exception as e:
          self.after(
              0,
              lambda: self.tunnel_badge.configure(
                  text="❌ İndirme Hatası", text_color="#ef4444"
              ),
          )
          print("cloudflared download error:", e)
          return

      try:
        self.tunnel_proc = subprocess.Popen(
            [
                bin_path,
                "tunnel",
                "--no-autoupdate",
                "--protocol",
                "http2",
                "--url",
                "http://127.0.0.1:8765",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        pattern = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")
        for line in self.tunnel_proc.stdout:
          match = pattern.search(line)
          if match:
            found_url = match.group(0)
            self.tunnel_url = found_url
            published = self.publish_tunnel_url(found_url)
            if published:
              self.after(0, self._on_tunnel_connected)
            else:
              self.after(
                  0,
                  lambda: self.tunnel_badge.configure(
                      text="⚠️ Oda Yayını Başarısız", text_color="#ef4444"
                  ),
              )
      except Exception as e:
        self.after(
            0,
            lambda: self.tunnel_badge.configure(
                text="❌ Tünel Çalışma Hatası", text_color="#ef4444"
            ),
        )
        print("cloudflared run error:", e)

    threading.Thread(target=worker, daemon=True).start()

  def _on_tunnel_connected(self):
    self.status_badge.configure(
        text=self.t("status_online"), text_color="#22c55e"
    )
    self.tunnel_badge.configure(
        text=self.t("tunnel_ready"),
        fg_color="#14532d",
        text_color="#86efac",
    )
    self.net_info_lbl.configure(
        text=self.t("net_info", room=self.deck_id, url=self.tunnel_url)
    )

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
        text=self.t("status_starting"),
        font=ctk.CTkFont(size=12, weight="bold"),
        text_color="#f59e0b",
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
    self.qr_title_lbl.pack(pady=(12, 3))

    self.qr_desc_lbl = ctk.CTkLabel(
        left_card,
        text=self.t("qr_desc"),
        font=ctk.CTkFont(size=11),
        text_color="#94a3b8",
    )
    self.qr_desc_lbl.pack(pady=(0, 6))

    self.qr_label = ctk.CTkLabel(left_card, text="")
    self.qr_label.pack(pady=2)

    self.pair_entry = ctk.CTkEntry(
        left_card,
        width=285,
        justify="center",
        font=ctk.CTkFont(size=11, weight="bold"),
        fg_color="#070b14",
        border_color="#38bdf8",
        text_color="#38bdf8",
    )
    self.pair_entry.pack(pady=(8, 6))
    self._refresh_pairing_widgets()

    self.copy_pair_btn = ctk.CTkButton(
        left_card,
        text=self.t("copy_pair"),
        width=285,
        height=32,
        fg_color="#0284c7",
        hover_color="#0369a1",
        font=ctk.CTkFont(size=12, weight="bold"),
        command=self.copy_pairing_code,
    )
    self.copy_pair_btn.pack(pady=(2, 6))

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
        command=self.regenerate_room_and_token,
    )
    self.regen_token_btn.pack(side="left", padx=3)

    self.tunnel_badge = ctk.CTkLabel(
        bottom_pair_row,
        text=self.t("tunnel_wait"),
        width=155,
        height=28,
        corner_radius=8,
        fg_color="#1e293b",
        text_color="#f59e0b",
        font=ctk.CTkFont(size=10, weight="bold"),
    )
    self.tunnel_badge.pack(side="left", padx=3)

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
        text=self.t("net_info", room=self.deck_id, url="Başlatılıyor..."),
        font=ctk.CTkFont(size=11),
        text_color="#94a3b8",
        wraplength=680,
        justify="left",
    )
    self.net_info_lbl.pack(anchor="w", padx=18, pady=(0, 14))

    self._update_lang_buttons_visual()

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
    ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(165, 165))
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
    self.qr_title_lbl.configure(text=self.t("qr_title"))
    self.qr_desc_lbl.configure(text=self.t("qr_desc"))
    self.copy_pair_btn.configure(text=self.t("copy_pair"))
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
    self.net_info_lbl.configure(
        text=self.t(
            "net_info",
            room=self.deck_id,
            url=self.tunnel_url or "Başlatılıyor...",
        )
    )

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

  def regenerate_room_and_token(self):
    new_tok = secrets.token_urlsafe(24)
    with open(deck_server.TOKEN_FILE, "w", encoding="utf-8") as f:
      f.write(new_tok)
    deck_server.ACCESS_TOKEN = new_tok

    self.deck_id = f"td-{secrets.token_hex(16)}"
    self.cfg["deck_id"] = self.deck_id
    save_config(self.cfg)

    self._refresh_pairing_widgets()
    if self.tunnel_url:
      threading.Thread(
          target=self.publish_tunnel_url, args=(self.tunnel_url,), daemon=True
      ).start()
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

  def on_closing(self):
    if self.tunnel_proc:
      try:
        self.tunnel_proc.terminate()
      except Exception:
        pass
    self.destroy()


if __name__ == "__main__":
  app = TugrulDeckDesktopApp()
  app.mainloop()