import asyncio
import base64
from collections import deque
import ctypes
from ctypes import wintypes
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlparse
import urllib.request
import zipfile
import comtypes
from comtypes import CLSCTX_ALL
import media_helper
import obsws_python as obs
from PIL import ImageGrab
import psutil
import pyautogui
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import screen_brightness_control as sbc
import websockets

if getattr(sys, "frozen", False):
  BASE_DIR = os.path.dirname(sys.executable)
  BUNDLE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
else:
  BASE_DIR = os.path.dirname(os.path.abspath(__file__))
  BUNDLE_DIR = BASE_DIR

if sys.stdout is None:
  sys.stdout = open(
      os.path.join(BASE_DIR, "deck.log"), "w", encoding="utf-8", buffering=1
  )
if sys.stderr is None:
  sys.stderr = sys.stdout

pyautogui.FAILSAFE = True

# --- VERSION & AUTO-UPDATE CONFIGURATION ---
GITHUB_REPO = "Tugruleyolll/tugrul-deck"
VERSION_FILE = (
    os.path.join(BUNDLE_DIR, "version.json")
    if os.path.exists(os.path.join(BUNDLE_DIR, "version.json"))
    else os.path.join(BASE_DIR, "version.json")
)


def get_local_version():
  try:
    if os.path.exists(VERSION_FILE):
      with open(VERSION_FILE, "r", encoding="utf-8") as f:
        return json.load(f).get("version", "2.1.0").lstrip("v")
  except Exception:
    pass
  return "2.1.0"


CURRENT_VERSION = get_local_version()
UPDATE_CACHE = {
    "checked_at": 0,
    "update_available": False,
    "latest_version": CURRENT_VERSION,
    "release_notes": "",
    "release_url": f"https://github.com/{GITHUB_REPO}/releases",
    "exe_download_url": "",
}


def parse_semver(v_str):
  parts = []
  for p in str(v_str).lstrip("v").split("."):
    digits = "".join(ch for ch in p if ch.isdigit())
    parts.append(int(digits) if digits else 0)
  while len(parts) < 3:
    parts.append(0)
  return tuple(parts[:3])


def check_github_update(force=False):
  now = time.time()
  if not force and (now - UPDATE_CACHE["checked_at"]) < 600:
    return UPDATE_CACHE

  try:
    url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "TugrulDeck-Updater",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
      data = json.loads(resp.read().decode("utf-8"))
      latest_tag = str(data.get("tag_name", CURRENT_VERSION)).lstrip("v")
      notes = str(data.get("body", "")).strip()[:240]
      html_url = data.get("html_url", UPDATE_CACHE["release_url"])

      exe_url = ""
      for asset in data.get("assets", []):
        if str(asset.get("name", "")).lower().endswith(".exe"):
          exe_url = asset.get("browser_download_url", "")
          break

      UPDATE_CACHE["checked_at"] = now
      UPDATE_CACHE["latest_version"] = latest_tag
      UPDATE_CACHE["release_notes"] = notes
      UPDATE_CACHE["release_url"] = html_url
      UPDATE_CACHE["exe_download_url"] = exe_url
      UPDATE_CACHE["update_available"] = parse_semver(
          latest_tag
      ) > parse_semver(CURRENT_VERSION)
  except Exception:
    UPDATE_CACHE["checked_at"] = now

  return UPDATE_CACHE


def perform_self_update():
  """Updates either the frozen Windows .exe from GitHub Releases or source files from main.zip."""
  try:
    if getattr(sys, "frozen", False):
      upd = check_github_update(force=True)
      exe_url = upd.get("exe_download_url")
      if not exe_url:
        return (
            False,
            "GitHub Release içinde güncel TugrulDeck.exe bulunamadı.",
        )

      current_exe = sys.executable
      new_exe = current_exe + ".new"
      old_exe = current_exe + ".old"

      if os.path.exists(old_exe):
        try:
          os.remove(old_exe)
        except Exception:
          pass

      req = urllib.request.Request(
          exe_url, headers={"User-Agent": "TugrulDeck-Updater"}
      )
      with urllib.request.urlopen(req, timeout=45) as resp, open(
          new_exe, "wb"
      ) as out_f:
        shutil.copyfileobj(resp, out_f)

      os.rename(current_exe, old_exe)
      os.rename(new_exe, current_exe)
      return True, "Yeni sürüm indirildi, uygulama yeniden başlatılıyor..."

    zip_url = f"https://github.com/{GITHUB_REPO}/archive/refs/heads/main.zip"
    tmp_zip = os.path.join(BASE_DIR, "_update_pkg.zip")
    tmp_dir = os.path.join(BASE_DIR, "_update_extract")

    req = urllib.request.Request(
        zip_url, headers={"User-Agent": "TugrulDeck-Updater"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp, open(
        tmp_zip, "wb"
    ) as out_f:
      shutil.copyfileobj(resp, out_f)

    if os.path.exists(tmp_dir):
      shutil.rmtree(tmp_dir, ignore_errors=True)

    with zipfile.ZipFile(tmp_zip, "r") as zf:
      zf.extractall(tmp_dir)

    extracted_items = os.listdir(tmp_dir)
    if not extracted_items:
      return False, "Arşiv boş çıktı."

    src_root = os.path.join(tmp_dir, extracted_items[0])
    protected_files = {"deck_token.txt", "config.json", ".env", "deck.log"}

    for item in os.listdir(src_root):
      if item in protected_files or item.startswith("."):
        continue
      s = os.path.join(src_root, item)
      d = os.path.join(BASE_DIR, item)
      if os.path.isdir(s):
        if os.path.exists(d):
          shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(s, d)
      else:
        shutil.copy2(s, d)

    os.remove(tmp_zip)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return True, "Güncelleme tamamlandı, sunucu yeniden başlatılıyor..."
  except Exception as e:
    return False, f"Güncelleme hatası: {e}"


# --- SECURITY CONFIGURATION & ALLOWLISTS ---
TOKEN_FILE = os.path.join(BASE_DIR, "deck_token.txt")


def load_or_create_token():
  env_token = os.environ.get("TUGRUL_DECK_TOKEN", "").strip()
  if env_token:
    return env_token
  if os.path.exists(TOKEN_FILE):
    with open(TOKEN_FILE, "r", encoding="utf-8") as f:
      saved = f.read().strip()
      if len(saved) >= 16:
        return saved
  new_token = secrets.token_urlsafe(24)
  with open(TOKEN_FILE, "w", encoding="utf-8") as f:
    f.write(new_token)
  return new_token


ACCESS_TOKEN = load_or_create_token()
OBS_PASSWORD = os.environ.get("OBS_WS_PASSWORD", "")
KICK_CHANNEL = os.environ.get("KICK_CHANNEL", "tugruleyolll")

MAX_CONNECTIONS = 5
MAX_MSG_BYTES = 8192
RATE_LIMIT_MAX_EVENTS = 35
RATE_LIMIT_WINDOW_SEC = 1.0

ALLOWED_HTTP_FILES = {"/index.html", "/manifest.json", "/sw.js"}

ALLOWED_APPS = {
    "discord": "discord://",
    "vscode": "code",
    "snip": "ms-screenclip:",
    "genshin": (
        "com.epicgames.launcher://apps/879b0d8776ab46a59a129983ba78f0ce%3A7d690c122fde4c60bed85405f343ad10%3A41869934302e4b8cafac2d3c0e7c293d?action=launch&silent=true"
    ),
    "kick_channel": f"https://kick.com/{KICK_CHANNEL}",
    "kick_dashboard": "https://dashboard.kick.com",
    "kick_popout": f"https://kick.com/popout/{KICK_CHANNEL}/chat",
    "yt_channel": "https://youtube.com/@Tugruleyolll",
    "yt_studio": "https://studio.youtube.com",
    "yt_music": "https://music.youtube.com",
    "github": f"https://github.com/{GITHUB_REPO}",
}

ALLOWED_HOTKEYS = {
    "desktop": ("win", "d"),
    "taskmgr": ("ctrl", "shift", "esc"),
    "explorer": ("win", "e"),
    "lock": ("win", "l"),
}

ALLOWED_PRESS_KEYS = {"f14", "playpause", "nexttrack", "prevtrack"}

AUTHENTICATED_CLIENTS = set()
CHAT_HISTORY = []
SEEN_MSG_IDS = deque(maxlen=300)
SHUTDOWN_TARGET_TIME = 0
NO_WINDOW_FLAG = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def get_local_ips():
  ips = {"127.0.0.1", "localhost", "::1"}
  try:
    hostname = socket.gethostname()
    for info in socket.getaddrinfo(hostname, None):
      ips.add(info[4][0])
  except Exception:
    pass
  try:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
      s.connect(("8.8.8.8", 80))
      ips.add(s.getsockname()[0])
  except Exception:
    pass
  return ips


ALLOWED_HOSTS = get_local_ips()


# --- 1. AUDIO, BRIGHTNESS & SYSTEM MONITOR ---
def get_volume_interface():
  comtypes.CoInitialize()
  devices = AudioUtilities.GetSpeakers()
  if hasattr(devices, "EndpointVolume"):
    return devices.EndpointVolume
  interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
  return ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))


def get_audio_state():
  try:
    vol = get_volume_interface()
    level = round(vol.GetMasterVolumeLevelScalar() * 100)
    muted = bool(vol.GetMute())
    return {"type": "volume_update", "level": level, "muted": muted}
  except Exception:
    return {"type": "volume_update", "level": 50, "muted": False}


def set_system_volume(level):
  try:
    vol = get_volume_interface()
    vol.SetMasterVolumeLevelScalar(max(0.0, min(1.0, level / 100.0)), None)
    if level > 0:
      vol.SetMute(0, None)
  except Exception as e:
    print(f"[AUDIO ERROR]: {e}")


def toggle_system_mute():
  try:
    vol = get_volume_interface()
    current_mute = vol.GetMute()
    vol.SetMute(0 if current_mute else 1, None)
  except Exception as e:
    print(f"[MUTE ERROR]: {e}")


def get_brightness_state():
  try:
    b = sbc.get_brightness()
    val = b[0] if isinstance(b, list) and b else int(b)
    return {"type": "brightness_update", "level": val, "supported": True}
  except Exception:
    return {"type": "brightness_update", "level": 80, "supported": False}


def set_system_brightness(level):
  try:
    sbc.set_brightness(max(0, min(100, int(level))))
  except Exception as e:
    print(f"[BRIGHTNESS ERROR]: {e}")


def get_system_stats():
  try:
    cpu = round(psutil.cpu_percent(interval=None))
    vm = psutil.virtual_memory()
    ram_pct = round(vm.percent)
    ram_used = round(vm.used / (1024**3), 1)
    ram_total = round(vm.total / (1024**3), 1)
    return {
        "type": "stats_update",
        "cpu": cpu,
        "ram_pct": ram_pct,
        "ram_used": ram_used,
        "ram_total": ram_total,
    }
  except Exception:
    return {
        "type": "stats_update",
        "cpu": 0,
        "ram_pct": 0,
        "ram_used": 0,
        "ram_total": 0,
    }


# --- 2. IN-PROCESS MEDIA READER & HARDWARE KEYS ---
def get_window_title_fallback():
  titles = []

  def enum_windows_proc(hwnd, lParam):
    if ctypes.windll.user32.IsWindowVisible(hwnd):
      length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
      if length > 0:
        buff = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
        titles.append(buff.value)
    return True

  WNDENUMPROC = ctypes.WINFUNCTYPE(
      wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
  )
  ctypes.windll.user32.EnumWindows(WNDENUMPROC(enum_windows_proc), 0)

  for t in titles:
    if "YouTube Music" in t:
      for sep in [" | YouTube Music", " - YouTube Music"]:
        if sep in t:
          song = t.split(sep)[0].strip()
          if song and song != "YouTube Music":
            return {
                "type": "media_update",
                "title": song,
                "artist": "YouTube Music • Browser",
                "playing": True,
            }
  return None


def call_media_helper(cmd=None):
  try:
    data = asyncio.run(asyncio.wait_for(media_helper.run(cmd), timeout=2.0))
    if data and data.get("title"):
      return data
  except Exception:
    pass

  win_data = get_window_title_fallback()
  if win_data:
    return win_data

  return {
      "type": "media_update",
      "title": "Şu an bir şey çalmıyor",
      "artist": "Sistem Medya Oturumu",
      "playing": False,
  }


def send_hardware_media_key(cmd):
  vk_map = {"nexttrack": 0xB0, "prevtrack": 0xB1, "playpause": 0xB3}
  vk = vk_map.get(cmd)
  if not vk:
    return

  class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]

  class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("ki", KEYBDINPUT)]

  inp_down = INPUT(1, KEYBDINPUT(vk, 0, 0x0001, 0, None))
  ctypes.windll.user32.SendInput(1, ctypes.byref(inp_down), ctypes.sizeof(INPUT))
  time.sleep(0.05)
  inp_up = INPUT(1, KEYBDINPUT(vk, 0, 0x0003, 0, None))
  ctypes.windll.user32.SendInput(1, ctypes.byref(inp_up), ctypes.sizeof(INPUT))


def press_f14():
  ctypes.windll.user32.keybd_event(0x7D, 0x65, 0, 0)
  time.sleep(0.05)
  ctypes.windll.user32.keybd_event(0x7D, 0x65, 2, 0)


# --- 3. OBS STUDIO WEBSOCKET CONTROL ---
def is_obs_port_open():
  with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.settimeout(0.05)
    return s.connect_ex(("127.0.0.1", 4455)) == 0


def get_obs_state():
  if not is_obs_port_open():
    return {
        "type": "obs_update",
        "connected": False,
        "scene": "",
        "streaming": False,
        "recording": False,
    }
  try:
    cl = obs.ReqClient(
        host="127.0.0.1", port=4455, password=OBS_PASSWORD, timeout=1
    )
    scene_resp = cl.get_current_program_scene()
    stream_resp = cl.get_stream_status()
    record_resp = cl.get_record_status()

    return {
        "type": "obs_update",
        "connected": True,
        "scene": getattr(scene_resp, "current_program_scene_name", ""),
        "streaming": bool(getattr(stream_resp, "output_active", False)),
        "recording": bool(getattr(record_resp, "output_active", False)),
    }
  except Exception:
    return {
        "type": "obs_update",
        "connected": False,
        "scene": "",
        "streaming": False,
        "recording": False,
    }


def is_valid_scene_name(name):
  return (
      isinstance(name, str)
      and 1 <= len(name.strip()) <= 64
      and all(ch.isprintable() for ch in name)
  )


def handle_obs(command_type, value):
  if not is_obs_port_open():
    return
  try:
    cl = obs.ReqClient(
        host="127.0.0.1", port=4455, password=OBS_PASSWORD, timeout=2
    )
    if command_type == "scene" and is_valid_scene_name(value):
      cl.set_current_program_scene(value.strip())
    elif command_type == "stream":
      cl.toggle_stream()
    elif command_type == "record":
      cl.toggle_record()
  except Exception as e:
    print(f"[OBS ERROR]: {e}")


# --- 4. LIVE PEEK (SCREEN CAPTURE) ---
def capture_screen_base64():
  try:
    img = ImageGrab.grab()
    w, h = img.size
    new_w = 960
    new_h = int(h * (new_w / w))
    img = img.resize((new_w, new_h))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=60)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {"type": "screen_frame", "image": f"data:image/jpeg;base64,{b64}"}
  except Exception as e:
    print(f"[SCREEN ERROR]: {e}")
    return None


# --- 5. POWER & SHUTDOWN TIMER ---
def handle_power_command(cmd, minutes=0):
  global SHUTDOWN_TARGET_TIME
  if cmd == "schedule_shutdown":
    if minutes not in (30, 60, 120):
      return
    subprocess.run(
        ["shutdown", "/a"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW_FLAG,
    )
    seconds = int(minutes) * 60
    subprocess.run(
        ["shutdown", "/s", "/t", str(seconds)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW_FLAG,
    )
    SHUTDOWN_TARGET_TIME = time.time() + seconds
  elif cmd == "cancel_shutdown":
    subprocess.run(
        ["shutdown", "/a"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW_FLAG,
    )
    SHUTDOWN_TARGET_TIME = 0
  elif cmd == "sleep_now":
    SHUTDOWN_TARGET_TIME = 0
    ctypes.windll.powrprof.SetSuspendState(0, 1, 0)


def get_power_state():
  global SHUTDOWN_TARGET_TIME
  if SHUTDOWN_TARGET_TIME > 0:
    remaining = max(0, int(SHUTDOWN_TARGET_TIME - time.time()))
    if remaining == 0:
      SHUTDOWN_TARGET_TIME = 0
    return {"type": "power_update", "active": True, "remaining": remaining}
  return {"type": "power_update", "active": False, "remaining": 0}


# --- 6. LIVE KICK CHAT LISTENER ---
KICK_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        " (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Origin": "https://kick.com",
    "Referer": f"https://kick.com/{KICK_CHANNEL}",
}


def fetch_kick_ids(channel_slug):
  urls = [
      f"https://kick.com/api/v2/channels/{channel_slug}",
      f"https://kick.com/api/v2/channels/{channel_slug}/chatroom",
  ]
  for url in urls:
    try:
      req = urllib.request.Request(url, headers=KICK_HEADERS)
      with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if "chatroom" in data and isinstance(data["chatroom"], dict):
          return data.get("id"), data["chatroom"].get("id")
        if "id" in data:
          return None, data["id"]
    except Exception:
      continue
  return None, None


def get_centrifugo_auth():
  try:
    req = urllib.request.Request(
        "https://web.kick.com/api/v1/realtime/auth/connection",
        data=b"{}",
        headers={**KICK_HEADERS, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
      raw = json.loads(resp.read().decode("utf-8"))
      payload = raw.get("data", raw)
      token = payload.get("token")
      ws_url = (
          payload.get("url") or "wss://realtime.kick.com/connection/websocket"
      )
      return ws_url, token
  except Exception:
    return None, None


def fetch_kick_messages_rest(channel_id):
  if not channel_id:
    return []
  try:
    url = f"https://kick.com/api/v2/channels/{channel_id}/messages"
    req = urllib.request.Request(url, headers=KICK_HEADERS)
    with urllib.request.urlopen(req, timeout=6) as resp:
      raw = json.loads(resp.read().decode("utf-8"))
      return raw.get("data", {}).get("messages", [])
  except Exception:
    return []


def format_kick_message(msg_data):
  sender = msg_data.get("sender", {})
  identity = sender.get("identity", {})
  badges = [b.get("type") for b in identity.get("badges", [])]
  return {
      "type": "chat_message",
      "user": sender.get("username", "Viewer"),
      "color": identity.get("color") or "#53fc18",
      "badges": badges,
      "text": msg_data.get("content", ""),
      "time": time.strftime("%H:%M"),
  }


async def process_incoming_kick_msg(msg_data):
  global CHAT_HISTORY
  msg_id = msg_data.get("id")
  if msg_id and msg_id in SEEN_MSG_IDS:
    return
  if msg_id:
    SEEN_MSG_IDS.append(msg_id)

  chat_item = format_kick_message(msg_data)
  if not chat_item["text"]:
    return
  CHAT_HISTORY.append(chat_item)
  if len(CHAT_HISTORY) > 60:
    CHAT_HISTORY = CHAT_HISTORY[-60:]
  await broadcast(chat_item)


async def kick_chat_listener():
  while True:
    channel_id, chatroom_id = await asyncio.to_thread(
        fetch_kick_ids, KICK_CHANNEL
    )
    if not chatroom_id:
      await broadcast(
          {"type": "chat_status", "connected": False, "channel": KICK_CHANNEL}
      )
      await asyncio.sleep(10)
      continue

    ws_url, token = await asyncio.to_thread(get_centrifugo_auth)
    if ws_url and token:
      try:
        async with websockets.connect(
            ws_url, additional_headers={"Origin": "https://kick.com"}
        ) as kws:
          await kws.send(
              json.dumps(
                  {"connect": {"token": token}, "id": 1}, ensure_ascii=False
              )
          )
          conn_reply = json.loads(await asyncio.wait_for(kws.recv(), timeout=5))
          if "connect" in conn_reply:
            await kws.send(
                json.dumps(
                    {
                        "subscribe": {"channel": f"chatrooms.{chatroom_id}.v2"},
                        "id": 2,
                    },
                    ensure_ascii=False,
                )
            )
            await broadcast({
                "type": "chat_status",
                "connected": True,
                "channel": KICK_CHANNEL,
            })

            async for raw_frame in kws:
              for line in str(raw_frame).splitlines():
                if not line.strip():
                  continue
                frame = json.loads(line)
                if frame == {}:
                  await kws.send("{}")
                  continue
                pub = frame.get("push", {}).get("pub", {}).get("data", {})
                if pub and ("content" in pub or "sender" in pub):
                  await process_incoming_kick_msg(pub)
                elif isinstance(pub.get("data"), str):
                  inner = json.loads(pub["data"])
                  if "content" in inner:
                    await process_incoming_kick_msg(inner)
      except Exception:
        pass

    await broadcast(
        {"type": "chat_status", "connected": True, "channel": KICK_CHANNEL}
    )
    initial_msgs = await asyncio.to_thread(fetch_kick_messages_rest, channel_id)
    for m in reversed(initial_msgs):
      if m.get("id"):
        SEEN_MSG_IDS.append(m["id"])

    for _ in range(30):
      msgs = await asyncio.to_thread(fetch_kick_messages_rest, channel_id)
      for m in reversed(msgs):
        await process_incoming_kick_msg(m)
      await asyncio.sleep(2.5)


# --- 7. HARDENED STATIC HTTP SERVER ---
class HardenedHTTPRequestHandler(SimpleHTTPRequestHandler):

  def do_GET(self):
    clean_path = urlparse(self.path).path
    if clean_path == "/":
      self.path = "/index.html"
      clean_path = "/index.html"

    if clean_path not in ALLOWED_HTTP_FILES:
      self.send_response(403)
      self.send_header("Content-Type", "text/plain; charset=utf-8")
      self.end_headers()
      self.wfile.write(b"403 Forbidden")
      return

    super().do_GET()

  def guess_type(self, path):
    mime = super().guess_type(path)
    if mime == "text/html":
      return "text/html; charset=utf-8"
    return mime

  def list_directory(self, path):
    self.send_error(403, "Directory listing forbidden")
    return None

  def end_headers(self):
    self.send_header(
        "Cache-Control", "no-store, no-cache, must-revalidate, max-age=0"
    )
    self.send_header("Pragma", "no-cache")
    self.send_header("Expires", "0")
    self.send_header("X-Frame-Options", "DENY")
    self.send_header("X-Content-Type-Options", "nosniff")
    self.send_header("Referrer-Policy", "no-referrer")
    self.send_header(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src"
        " 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'"
        " ws: wss:; frame-ancestors 'none'; base-uri 'none'",
    )
    super().end_headers()

  def log_message(self, format, *args):
    pass


def start_http_server():
  serve_dir = (
      BUNDLE_DIR
      if os.path.exists(os.path.join(BUNDLE_DIR, "index.html"))
      else BASE_DIR
  )
  handler = partial(HardenedHTTPRequestHandler, directory=serve_dir)
  httpd = ThreadingHTTPServer(("0.0.0.0", 8000), handler)
  print("Hardened HTTP UI Server listening on port 8000...")
  httpd.serve_forever()


async def broadcast(payload):
  if not AUTHENTICATED_CLIENTS:
    return
  msg = json.dumps(payload, ensure_ascii=False)
  for client in list(AUTHENTICATED_CLIENTS):
    try:
      await client.send(msg)
    except Exception:
      pass


async def monitor_system_loop():
  psutil.cpu_percent(interval=None)
  last_audio = None
  last_brightness = None
  last_media = None
  last_obs = None
  last_power = None
  while True:
    if AUTHENTICATED_CLIENTS:
      current_audio = get_audio_state()
      if current_audio != last_audio:
        last_audio = current_audio
        await broadcast(current_audio)

      current_brightness = await asyncio.to_thread(get_brightness_state)
      if current_brightness != last_brightness:
        last_brightness = current_brightness
        await broadcast(current_brightness)

      await broadcast(get_system_stats())

      current_media = await asyncio.to_thread(call_media_helper, None)
      if current_media != last_media:
        last_media = current_media
        await broadcast(current_media)

      current_obs = await asyncio.to_thread(get_obs_state)
      if current_obs != last_obs:
        last_obs = current_obs
        await broadcast(current_obs)

      current_power = get_power_state()
      if current_power != last_power:
        last_power = current_power
        await broadcast(current_power)
    await asyncio.sleep(1.0)


def is_valid_origin_and_host(websocket):
  headers = websocket.request.headers
  host_header = headers.get("Host", "").split(":")[0].strip()
  if host_header and host_header not in ALLOWED_HOSTS:
    return False

  origin = headers.get("Origin", "").strip()
  if origin:
    parsed = urlparse(origin)
    if parsed.hostname not in ALLOWED_HOSTS:
      return False
  return True


async def handle_command(websocket):
  if len(AUTHENTICATED_CLIENTS) >= MAX_CONNECTIONS:
    await websocket.close(1013, "Max connections reached")
    return

  if not is_valid_origin_and_host(websocket):
    await websocket.close(1008, "Invalid Origin or Host")
    return

  authenticated = False
  msg_timestamps = deque()

  try:
    await websocket.send(
        json.dumps({"type": "auth_required"}, ensure_ascii=False)
    )

    async for message in websocket:
      if isinstance(message, bytes) or len(message) > MAX_MSG_BYTES:
        await websocket.close(1009, "Message too large")
        return

      now = time.monotonic()
      while (
          msg_timestamps and (now - msg_timestamps[0]) > RATE_LIMIT_WINDOW_SEC
      ):
        msg_timestamps.popleft()
      if len(msg_timestamps) >= RATE_LIMIT_MAX_EVENTS:
        continue
      msg_timestamps.append(now)

      try:
        data = json.loads(message)
      except json.JSONDecodeError:
        continue

      if not isinstance(data, dict):
        continue

      action = data.get("action")
      value = data.get("value")

      if not authenticated:
        if action == "auth" and isinstance(value, str):
          if secrets.compare_digest(value.strip(), ACCESS_TOKEN):
            authenticated = True
            AUTHENTICATED_CLIENTS.add(websocket)
            await websocket.send(
                json.dumps({"type": "auth_ok"}, ensure_ascii=False)
            )
            await websocket.send(
                json.dumps(get_audio_state(), ensure_ascii=False)
            )
            await websocket.send(
                json.dumps(
                    await asyncio.to_thread(get_brightness_state),
                    ensure_ascii=False,
                )
            )
            await websocket.send(
                json.dumps(get_system_stats(), ensure_ascii=False)
            )
            await websocket.send(
                json.dumps(
                    await asyncio.to_thread(call_media_helper, None),
                    ensure_ascii=False,
                )
            )
            await websocket.send(
                json.dumps(
                    await asyncio.to_thread(get_obs_state), ensure_ascii=False
                )
            )
            await websocket.send(
                json.dumps(get_power_state(), ensure_ascii=False)
            )
            await websocket.send(
                json.dumps(
                    {"type": "chat_history", "messages": CHAT_HISTORY},
                    ensure_ascii=False,
                )
            )

            upd = await asyncio.to_thread(check_github_update, False)
            await websocket.send(
                json.dumps(
                    {
                        "type": "version_info",
                        "current": CURRENT_VERSION,
                        "latest": upd["latest_version"],
                        "update_available": upd["update_available"],
                        "notes": upd["release_notes"],
                        "url": upd["release_url"],
                    },
                    ensure_ascii=False,
                )
            )
            continue
        await websocket.send(
            json.dumps({"type": "auth_failed"}, ensure_ascii=False)
        )
        await websocket.close(1008, "Authentication failed")
        return

      if action == "check_update":
        upd = await asyncio.to_thread(check_github_update, True)
        await websocket.send(
            json.dumps(
                {
                    "type": "version_info",
                    "current": CURRENT_VERSION,
                    "latest": upd["latest_version"],
                    "update_available": upd["update_available"],
                    "notes": upd["release_notes"],
                    "url": upd["release_url"],
                },
                ensure_ascii=False,
            )
        )

      elif action == "apply_update":
        await websocket.send(
            json.dumps(
                {
                    "type": "update_status",
                    "status": "updating",
                    "message": "GitHub üzerinden güncelleme indiriliyor...",
                },
                ensure_ascii=False,
            )
        )
        ok, msg = await asyncio.to_thread(perform_self_update)
        if ok:
          await broadcast({
              "type": "update_status",
              "status": "restarting",
              "message": msg,
          })
          await asyncio.sleep(1.0)
          subprocess.Popen(
              [sys.executable] + sys.argv[1:],
              creationflags=NO_WINDOW_FLAG,
          )
          os._exit(0)
        else:
          await websocket.send(
              json.dumps(
                  {"type": "update_status", "status": "error", "message": msg},
                  ensure_ascii=False,
              )
          )

      elif action == "set_volume" and isinstance(value, (int, float)):
        vol_val = max(0, min(100, int(value)))
        set_system_volume(vol_val)
        await broadcast(get_audio_state())

      elif action == "toggle_mute":
        toggle_system_mute()
        await broadcast(get_audio_state())

      elif action == "set_brightness" and isinstance(value, (int, float)):
        bright_val = max(0, min(100, int(value)))
        await asyncio.to_thread(set_system_brightness, bright_val)

      elif action == "obs_scene" and is_valid_scene_name(value):
        await asyncio.to_thread(handle_obs, "scene", value)
        await asyncio.sleep(0.15)
        await broadcast(await asyncio.to_thread(get_obs_state))

      elif action == "obs_toggle" and value in ("stream", "record"):
        await asyncio.to_thread(handle_obs, value, None)
        await asyncio.sleep(0.25)
        await broadcast(await asyncio.to_thread(get_obs_state))

      elif action == "get_screen":
        frame = await asyncio.to_thread(capture_screen_base64)
        if frame:
          await websocket.send(json.dumps(frame, ensure_ascii=False))

      elif action == "power" and isinstance(value, dict):
        cmd_type = value.get("cmd")
        mins = value.get("minutes", 0)
        if cmd_type in ("schedule_shutdown", "cancel_shutdown", "sleep_now"):
          await asyncio.to_thread(handle_power_command, cmd_type, mins)
          await broadcast(get_power_state())

      elif action == "clear_chat":
        CHAT_HISTORY.clear()
        await broadcast({"type": "chat_history", "messages": []})

      elif (
          action == "hotkey"
          and isinstance(value, str)
          and value in ALLOWED_HOTKEYS
      ):
        pyautogui.hotkey(*ALLOWED_HOTKEYS[value])

      elif (
          action == "press"
          and isinstance(value, str)
          and value in ALLOWED_PRESS_KEYS
      ):
        if value == "f14":
          press_f14()
        else:
          send_hardware_media_key(value)
          updated_media = await asyncio.to_thread(call_media_helper, value)
          await broadcast(updated_media)

      elif action == "app" and isinstance(value, str) and value in ALLOWED_APPS:
        os.startfile(ALLOWED_APPS[value])

  except websockets.exceptions.ConnectionClosed:
    pass
  finally:
    AUTHENTICATED_CLIENTS.discard(websocket)


async def main():
  print(f"Tuğrul Deck v{CURRENT_VERSION} | Access Token: {ACCESS_TOKEN}")
  threading.Thread(target=start_http_server, daemon=True).start()
  asyncio.create_task(monitor_system_loop())
  asyncio.create_task(kick_chat_listener())

  async with websockets.serve(
      handle_command, "0.0.0.0", 8765, max_size=MAX_MSG_BYTES
  ):
    print("Hardened WebSocket Server listening on port 8765...")
    await asyncio.Future()


if __name__ == "__main__":
  asyncio.run(main())