import asyncio
import json
import os
import sys
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)

APP_NAMES = {
    "spotify": "Spotify",
    "opera": "Opera",
    "chrome": "Google Chrome",
    "msedge": "Microsoft Edge",
    "brave": "Brave",
    "firefox": "Firefox",
    "vlc": "VLC Media Player",
    "youtube": "YouTube Music",
    "applemusic": "Apple Music",
    "foobar2000": "foobar2000",
    "aimp": "AIMP",
}


def get_friendly_app_name(raw_id: str) -> str:
  if not raw_id:
    return "Windows Medya"
  low = raw_id.lower()
  for key, label in APP_NAMES.items():
    if key in low:
      return label
  clean = os.path.basename(raw_id).replace(".exe", "").replace(".EXE", "")
  if "!" in clean:
    clean = clean.split("!")[-1]
  return clean.capitalize() if clean else "Windows Medya"


async def run(cmd=None):
  manager = await MediaManager.request_async()
  sessions = list(manager.get_sessions())
  if not sessions:
    return None

  # 1. Öncelik: Şu an aktif olarak ses/medya oynatan (PLAYING) herhangi bir oturum
  target = None
  for s in sessions:
    pb = s.get_playback_info()
    if pb and pb.playback_status == PlaybackStatus.PLAYING:
      target = s
      break

  # 2. Hiçbiri aktif çalmıyorsa Windows'un son seçili/varsayılan medya oturumu
  if not target:
    target = manager.get_current_session() or sessions[0]

  if not target:
    return None

  if cmd == "playpause":
    await target.try_toggle_play_pause_async()
    await asyncio.sleep(0.15)
  elif cmd == "nexttrack":
    await target.try_skip_next_async()
    await asyncio.sleep(0.25)
  elif cmd == "prevtrack":
    await target.try_skip_previous_async()
    await asyncio.sleep(0.25)

  info = await target.try_get_media_properties_async()
  pb = target.get_playback_info()
  is_playing = bool(pb and pb.playback_status == PlaybackStatus.PLAYING)
  app_label = get_friendly_app_name(target.source_app_user_model_id)

  if info and info.title:
    artist_text = (
        f"{info.artist} • {app_label}"
        if info.artist
        else f"{app_label} • Medya Oturumu"
    )
    return {
        "type": "media_update",
        "title": info.title,
        "artist": artist_text,
        "playing": is_playing,
    }
  return None


if __name__ == "__main__":
  if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
  command = sys.argv[1] if len(sys.argv) > 1 else None
  try:
    res = asyncio.run(asyncio.wait_for(run(command), timeout=2.0))
    print(json.dumps(res if res else {}, ensure_ascii=False))
  except Exception:
    print("{}")