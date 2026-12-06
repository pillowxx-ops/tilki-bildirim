"""Tilki bildirimi: Claude Code işini bitirince (Stop hook) telefona haber verir.

- Bilgisayar birkaç dakikadır kullanılmıyorsa gönderir (ayarlar.json -> bosta_dakika).
- Mesaj: son cevabın kısa özeti, tilkinin ağzından.
- Kanal: ntfy (şimdilik) ya da whatsapp (CallMeBot). ayarlar.json'dan değiştirilir.
- Hiçbir durumda Claude Code'u bekletmez/bozmaz: hata olursa log'a yazar, sessizce çıkar.

Elle test:  python tilki_bildirim.py --test
"""
import ctypes
import datetime as dt
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "ayarlar.json"
LOG = HERE / "tilki_bildirim.log"
TIMEOUT = 10


def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}\n")
    except Exception:
        pass


def idle_seconds():
    """Son klavye/fare hareketinden bu yana geçen süre (Windows)."""
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return (ctypes.windll.kernel32.GetTickCount() - info.dwTime) / 1000


def last_assistant_text(data):
    if data.get("last_assistant_message"):
        return str(data["last_assistant_message"])
    path = data.get("transcript_path")
    if not path or not Path(path).exists():
        return ""
    last = ""
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") != "assistant":
                continue
            content = (e.get("message") or {}).get("content")
            if isinstance(content, str):
                texts = [content]
            else:
                texts = [c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text"]
            text = "\n".join(t for t in texts if t.strip())
            if text.strip():
                last = text
    return last


def summarize(text, limit=280):
    """Markdown'ı sadeleştirip ilk birkaç cümleyi alır."""
    t = re.sub(r"```.*?```", " ", text, flags=re.S)          # kod blokları
    lines = []
    for ln in t.splitlines():
        s = ln.strip()
        if not s or s.startswith("|") or set(s) <= set("-|: "):  # tablolar, ayraçlar
            continue
        s = re.sub(r"^#+\s*", "", s)                          # başlıklar
        s = re.sub(r"^[-*]\s+|^\d+\.\s+", "• ", s)            # maddeler
        lines.append(s)
    t = " ".join(lines)
    t = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), t)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= limit:
        return t
    cut = t[:limit]
    end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return (cut[:end + 1] if end > limit * 0.5 else cut.rstrip() + "…")


def send_ntfy(cfg, title, body):
    payload = {"topic": cfg["ntfy_kanal"], "title": title, "message": body,
               "tags": ["fox_face"], "priority": int(cfg.get("oncelik", 4))}
    req = urllib.request.Request(cfg.get("ntfy_sunucu", "https://ntfy.sh").rstrip("/") + "/",
                                 data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status


def send_whatsapp(cfg, title, body):
    w = cfg["whatsapp"]
    q = urllib.parse.urlencode({"phone": w["telefon"], "text": f"*{title}*\n{body}", "apikey": w["apikey"]})
    with urllib.request.urlopen(f"https://api.callmebot.com/whatsapp.php?{q}", timeout=TIMEOUT) as r:
        return r.status


def main():
    test = "--test" in sys.argv
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception as e:
        log(f"ayarlar okunamadı: {e}")
        return
    if not cfg.get("acik", True) and not test:
        return

    data = {}
    if not test:
        try:
            raw = sys.stdin.buffer.read().decode("utf-8", errors="ignore")
            data = json.loads(raw) if raw.strip() else {}
        except Exception:
            data = {}
        idle = idle_seconds()
        need = float(cfg.get("bosta_dakika", 3)) * 60
        if "--dry" in sys.argv:
            print(f"boşta: {idle:.0f} sn (gerekli {need:.0f} sn) -> {'GÖNDERİRDİ' if idle >= need else 'göndermezdi'}")
        elif idle < need:
            return  # kullanıcı bilgisayar başında, telefonu titretmeye gerek yok

    project = Path(data.get("cwd") or ".").name or "Claude Code"
    summary = summarize(last_assistant_text(data)) if data else "Test mesajı: tilki telefonuna ulaşabiliyor! 🦊"
    title = "🦊 Tilki: İşim bitti!"
    body = f"📁 {project}\n{summary}" if summary else f"📁 {project}\nSeni bekliyorum!"

    if "--dry" in sys.argv:
        print(f"BAŞLIK: {title}\nMESAJ:\n{body}")
        return
    try:
        kanal = cfg.get("kanal", "ntfy")
        status = send_whatsapp(cfg, title, body) if kanal == "whatsapp" else send_ntfy(cfg, title, body)
        log(f"gönderildi ({kanal}, HTTP {status}): {summary[:60]}")
        if test:
            print(f"Gönderildi ({kanal}, HTTP {status})")
    except Exception as e:
        log(f"gönderilemedi: {e}")
        if test:
            print(f"HATA: {e}")


if __name__ == "__main__":
    main()
    sys.exit(0)
