import os
import time
import base64
import datetime
import threading
import urllib.request
from flask import Flask, Response, jsonify, request, render_template_string
import telebot
from google import genai
from google.genai import types

# ==========================================
# CONFIGURATION (Edit App Name / Env Vars)
# ==========================================
APP_NAME = os.environ.get("APP_NAME", "NOVA AI")
APP_SHORT_NAME = os.environ.get("APP_SHORT_NAME", "NOVA AI")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Render automatically sets RENDER_EXTERNAL_URL for web services.
# You can also set APP_URL manually in Render Environment Variables.
SELF_URL = os.environ.get("APP_URL") or os.environ.get("RENDER_EXTERNAL_URL")

if not GEMINI_API_KEY:
    raise ValueError("Missing GEMINI_API_KEY in environment variables.")

client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN) if TELEGRAM_TOKEN else None

notes = []
user_chats = {}

# Embedded PNG app icons (192x192 and 512x512) for PWA Install / Home Screen Shortcut
ICON_192_PNG = base64.b64decode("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")
ICON_512_PNG = base64.b64decode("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")


# ==========================================
# AI TOOLS (Actions your AI can execute)
# ==========================================
def get_current_time() -> str:
    """Returns the current date and time."""
    return datetime.datetime.now().strftime("%I:%M %p, %d %b %Y")


def save_note(note_text: str) -> str:
    """Saves a note to the user's personal notes list."""
    notes.append(note_text)
    return f"Saved note #{len(notes)}: {note_text}"


def list_notes() -> str:
    """Returns all saved notes."""
    if not notes:
        return "No notes saved yet."
    return "\n".join(f"{i+1}. {n}" for i, n in enumerate(notes))


MY_TOOLS = [get_current_time, save_note, list_notes]

SYSTEM_PROMPT = (
    f"You are {APP_NAME}, a sharp, capable personal AI assistant. "
    "Use your tools whenever the user asks to save notes, read notes, or check the time. "
    "Keep replies clear, direct, and concise."
)


def get_chat(session_id: str):
    if session_id not in user_chats:
        user_chats[session_id] = client.chats.create(
            model=GEMINI_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=MY_TOOLS,
            ),
        )
    return user_chats[session_id]


# ==========================================
# TELEGRAM BOT HANDLERS
# ==========================================
if bot:
    @bot.message_handler(commands=["start"])
    def handle_start(message):
        bot.reply_to(
            message,
            f"{APP_NAME} is online. Send me anything, or type /reset to clear memory."
        )

    @bot.message_handler(commands=["reset"])
    def handle_reset(message):
        user_chats.pop(f"tg_{message.chat.id}", None)
        bot.reply_to(message, "Memory cleared.")

    @bot.message_handler(func=lambda m: True)
    def handle_message(message):
        try:
            bot.send_chat_action(message.chat.id, "typing")
            chat = get_chat(f"tg_{message.chat.id}")
            response = chat.send_message(message.text)
            bot.reply_to(message, response.text)
        except Exception as e:
            bot.reply_to(message, f"Error: {e}")


def run_telegram_bot():
    if not bot:
        print("TELEGRAM_TOKEN not set — running web PWA only.")
        return
    print("Starting Telegram bot polling...")
    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as e:
            print(f"Telegram polling error: {e}. Retrying in 5s...")
            time.sleep(5)


# ==========================================
# KEEP-ALIVE SELF-PINGER (Prevents Render Sleep)
# ==========================================
def keep_alive_loop():
    """Pings the public /ping endpoint every 10 minutes to keep Render awake."""
    if not SELF_URL:
        print("No RENDER_EXTERNAL_URL or APP_URL set; self-pinger idle.")
        return
    ping_url = SELF_URL.rstrip("/") + "/ping"
    print(f"Keep-alive pinger active -> {ping_url} (every 10 min)")
    while True:
        time.sleep(600)  # 10 minutes
        try:
            req = urllib.request.Request(ping_url, headers={"User-Agent": "KeepAlive/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                print(f"[Keep-Alive] Pinged {ping_url} -> HTTP {resp.status}")
        except Exception as e:
            print(f"[Keep-Alive] Ping failed: {e}")


# ==========================================
# FLASK WEB APP + INSTALLABLE PWA SHORTCUT
# ==========================================
app = Flask(__name__)

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>{{ app_name }}</title>
  <meta name="theme-color" content="#0a0a0e" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <meta name="apple-mobile-web-app-title" content="{{ app_short_name }}" />
  <link rel="manifest" href="/manifest.json" />
  <link rel="icon" type="image/png" href="/icon-192.png" />
  <link rel="apple-touch-icon" href="/icon-192.png" />
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body {
      background: #0a0a0e;
      color: #f5f5f7;
      height: 100dvh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 14px 18px;
      background: rgba(20, 20, 26, 0.85);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .brand img { width: 34px; height: 34px; border-radius: 9px; }
    .brand h1 { font-size: 1.05rem; font-weight: 700; letter-spacing: 0.5px; }
    .status { font-size: 0.72rem; color: #4ade80; display: flex; align-items: center; gap: 5px; }
    .dot { width: 7px; height: 7px; border-radius: 50%; background: #4ade80; display: inline-block; }
    .actions { display: flex; gap: 8px; }
    button.btn {
      background: #ef233c;
      color: #fff;
      border: none;
      padding: 8px 13px;
      border-radius: 10px;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
    }
    button.btn.secondary {
      background: rgba(255, 255, 255, 0.08);
      color: #f5f5f7;
    }
    #installBtn { display: none; }
    #chat {
      flex: 1;
      overflow-y: auto;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .msg {
      max-width: 84%;
      padding: 12px 15px;
      border-radius: 16px;
      line-height: 1.45;
      font-size: 0.94rem;
      white-space: pre-wrap;
      word-wrap: break-word;
    }
    .msg.user {
      align-self: flex-end;
      background: #ef233c;
      color: #fff;
      border-bottom-right-radius: 4px;
    }
    .msg.ai {
      align-self: flex-start;
      background: rgba(255, 255, 255, 0.07);
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-bottom-left-radius: 4px;
    }
    form {
      display: flex;
      gap: 8px;
      padding: 12px 14px;
      background: rgba(20, 20, 26, 0.95);
      border-top: 1px solid rgba(255, 255, 255, 0.08);
    }
    input {
      flex: 1;
      background: rgba(255, 255, 255, 0.07);
      border: 1px solid rgba(255, 255, 255, 0.12);
      color: #fff;
      padding: 12px 14px;
      border-radius: 12px;
      font-size: 0.95rem;
      outline: none;
    }
    input:focus { border-color: #ef233c; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <img src="/icon-192.png" alt="icon" />
      <div>
        <h1>{{ app_name }}</h1>
        <div class="status"><span class="dot"></span> Online</div>
      </div>
    </div>
    <div class="actions">
      <button id="installBtn" class="btn">Install App</button>
      <button id="resetBtn" class="btn secondary">Reset</button>
    </div>
  </header>

  <main id="chat">
    <div class="msg ai">Hey! I'm {{ app_name }}. Ask me anything, save notes, or tap "Install App" to add me to your home screen.</div>
  </main>

  <form id="chatForm">
    <input id="msgInput" type="text" placeholder="Message {{ app_name }}..." autocomplete="off" required />
    <button type="submit" class="btn">Send</button>
  </form>

  <script>
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }

    let deferredPrompt;
    const installBtn = document.getElementById("installBtn");
    window.addEventListener("beforeinstallprompt", (e) => {
      e.preventDefault();
      deferredPrompt = e;
      installBtn.style.display = "inline-block";
    });
    installBtn.addEventListener("click", async () => {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      await deferredPrompt.userChoice;
      deferredPrompt = null;
      installBtn.style.display = "none";
    });

    const chatBox = document.getElementById("chat");
    const form = document.getElementById("chatForm");
    const input = document.getElementById("msgInput");
    const resetBtn = document.getElementById("resetBtn");

    function addMessage(text, who) {
      const div = document.createElement("div");
      div.className = "msg " + who;
      div.textContent = text;
      chatBox.appendChild(div);
      chatBox.scrollTop = chatBox.scrollHeight;
      return div;
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      addMessage(text, "user");
      input.value = "";
      const thinking = addMessage("Thinking...", "ai");
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text })
        });
        const data = await res.json();
        thinking.textContent = data.reply || data.error || "No response.";
      } catch (err) {
        thinking.textContent = "Connection error.";
      }
    });

    resetBtn.addEventListener("click", async () => {
      await fetch("/api/reset", { method: "POST" });
      chatBox.innerHTML = "";
      addMessage("Memory cleared. Ready for a fresh start.", "ai");
    });
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(
        HTML_TEMPLATE,
        app_name=APP_NAME,
        app_short_name=APP_SHORT_NAME,
    )


@app.route("/ping")
def ping():
    return jsonify({"status": "awake", "app": APP_NAME, "time": get_current_time()})


@app.route("/manifest.json")
def manifest():
    return jsonify({
        "name": APP_NAME,
        "short_name": APP_SHORT_NAME,
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0a0a0e",
        "theme_color": "#0a0a0e",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        ],
    })


@app.route("/sw.js")
def service_worker():
    sw_js = """
self.addEventListener("install", (e) => self.skipWaiting());
self.addEventListener("activate", (e) => self.clients.claim());
self.addEventListener("fetch", (e) => {});
"""
    return Response(sw_js.strip(), mimetype="application/javascript")


@app.route("/icon-192.png")
def icon_192():
    return Response(ICON_192_PNG, mimetype="image/png")


@app.route("/icon-512.png")
def icon_512():
    return Response(ICON_512_PNG, mimetype="image/png")


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    user_msg = (data.get("message") or "").strip()
    if not user_msg:
        return jsonify({"error": "Empty message"}), 400
    try:
        chat = get_chat("web_default")
        response = chat.send_message(user_msg)
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/reset", methods=["POST"])
def api_reset():
    user_chats.pop("web_default", None)
    return jsonify({"status": "reset"})


if __name__ == "__main__":
    threading.Thread(target=run_telegram_bot, daemon=True).start()
    threading.Thread(target=keep_alive_loop, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting {APP_NAME} web server on port {port}...")
    app.run(host="0.0.0.0", port=port, use_reloader=False)
