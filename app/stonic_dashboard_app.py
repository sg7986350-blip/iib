import json
import os
import socket
import urllib.request
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory, Response

BASE_DIR = Path(r"E:\Personal-AI-Agent")
FRONTEND_DIR = BASE_DIR / "app" / "frontend"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")


def check_internet(timeout: float = 2.5) -> dict:
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=min(timeout, 1.5)) as resp:
            if resp.status == 200:
                return {"connected": True, "local_ollama": True, "target": "http://127.0.0.1:11434"}
    except Exception:
        pass
    try:
        with socket.create_connection(("1.1.1.1", 53), timeout=timeout):
            return {"connected": True, "local_ollama": False, "target": "1.1.1.1:53"}
    except OSError:
        try:
            urllib.request.urlopen("https://www.google.com", timeout=timeout)
            return {"connected": True, "local_ollama": False, "target": "https://www.google.com"}
        except Exception as exc:
            return {"connected": False, "local_ollama": False, "error": str(exc)}


def ask_ollama(prompt: str) -> str:
    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("response", "").strip() or "No response text returned."


DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Stonic AI — Personal Dashboard</title>
  <style>
    :root {
      --bg: #050d1a;
      --panel: #0b192f;
      --accent: #38bdf8;
      --accent2: #22d3ee;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --ok: #22c55e;
      --warn: #f59e0b;
    }
    * { box-sizing: border-box; font-family: "Segoe UI", system-ui, sans-serif; }
    body {
      margin: 0; background: radial-gradient(circle at top, #0d2240, var(--bg) 70%);
      color: var(--text); min-height: 100vh; display: flex; flex-direction: column;
    }
    header {
      display: flex; align-items: center; justify-content: space-between;
      padding: 14px 22px; background: rgba(11, 25, 47, 0.9);
      border-bottom: 1px solid rgba(56, 189, 248, 0.25);
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand img { width: 36px; height: 36px; object-fit: contain; border-radius: 8px; }
    .brand h1 { margin: 0; font-size: 1.1rem; letter-spacing: 0.5px; color: var(--accent); }
    .controls { display: flex; gap: 10px; align-items: center; }
    .pill {
      padding: 6px 12px; border-radius: 999px; font-size: 0.85rem;
      background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12);
    }
    button {
      background: linear-gradient(135deg, var(--accent), var(--accent2));
      color: #04101f; border: none; border-radius: 8px; padding: 8px 14px;
      font-weight: 600; cursor: pointer;
    }
    button:hover { filter: brightness(1.08); }
    main {
      flex: 1; display: grid; grid-template-columns: 1.25fr 1fr; gap: 16px;
      padding: 16px 22px; max-width: 1400px; width: 100%; margin: 0 auto;
    }
    .card {
      background: var(--panel); border: 1px solid rgba(56, 189, 248, 0.2);
      border-radius: 12px; display: flex; flex-direction: column; overflow: hidden;
    }
    .card-head {
      padding: 12px 16px; border-bottom: 1px solid rgba(255,255,255,0.08);
      display: flex; justify-content: space-between; align-items: center; font-weight: 600;
    }
    iframe { flex: 1; width: 100%; min-height: 520px; border: 0; background: #050d1a; }
    .chat-log {
      flex: 1; padding: 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
      max-height: 440px;
    }
    .msg { padding: 10px 12px; border-radius: 10px; max-width: 88%; line-height: 1.45; white-space: pre-wrap; }
    .user { align-self: flex-end; background: rgba(56, 189, 248, 0.2); border: 1px solid rgba(56, 189, 248, 0.4); }
    .bot { align-self: flex-start; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1); }
    .chat-form { display: flex; gap: 8px; padding: 12px; border-top: 1px solid rgba(255,255,255,0.08); }
    input[type="text"] {
      flex: 1; padding: 10px 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.16);
      background: #061122; color: var(--text); outline: none;
    }
    @media (max-width: 900px) { main { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <img src="/logo_withoutbackground.png" onerror="this.src='/logo.png'" alt="Stonic" />
      <h1>STONIC AI — PERSONAL DASHBOARD</h1>
    </div>
    <div class="controls">
      <span id="netStatus" class="pill">Internet: Checking...</span>
      <button onclick="refreshInternet()">Check Internet</button>
    </div>
  </header>
  <main>
    <section class="card">
      <div class="card-head">
        <span>Stonic Frontend View</span>
        <a href="/stonic-fullscreen" onclick="event.preventDefault(); if (window.pywebview && window.pywebview.api && window.pywebview.api.open_url) { window.pywebview.api.open_url(window.location.origin + '/stonic-fullscreen'); } else { window.location.href = '/stonic-fullscreen'; } return false;" style="color:var(--accent);font-size:0.85rem;text-decoration:none;font-weight:600;">Open Full Screen</a>
      </div>
      <iframe id="stonicFrame" src="/"></iframe>
    </section>
    <section class="card">
      <div class="card-head">
        <span>AI Companion Chat</span>
        <span style="color:var(--muted);font-size:0.8rem;">Ollama / Local</span>
      </div>
      <div id="chatLog" class="chat-log">
        <div class="msg bot">नमस्ते! मैं तैयार हूँ। इंटरनेट स्टेटस चेक करें या यहाँ कुछ भी पूछें।</div>
      </div>
      <form id="chatForm" class="chat-form">
        <input id="promptInput" type="text" placeholder="यहाँ अपना संदेश लिखें..." autocomplete="off" required />
        <button type="submit">Send</button>
      </form>
    </section>
  </main>
  <script>
    async function refreshInternet() {
      const el = document.getElementById("netStatus");
      el.textContent = "Internet: Checking...";
      try {
        const res = await fetch("/api/internet");
        const data = await res.json();
        el.textContent = data.connected ? "Internet: Connected ✅" : "Internet: Offline ⚠️";
      } catch {
        el.textContent = "Internet: Error ⚠️";
      }
    }
    document.getElementById("chatForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = document.getElementById("promptInput");
      const text = input.value.trim();
      if (!text) return;
      const log = document.getElementById("chatLog");
      log.innerHTML += `<div class="msg user">${text.replace(/</g, "&lt;")}</div>`;
      input.value = "";
      log.scrollTop = log.scrollHeight;
      const botDiv = document.createElement("div");
      botDiv.className = "msg bot";
      botDiv.textContent = "Thinking...";
      log.appendChild(botDiv);
      log.scrollTop = log.scrollHeight;
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({ prompt: text })
        });
        const data = await res.json();
        botDiv.textContent = data.reply || "No reply";
      } catch (err) {
        botDiv.textContent = "Error: " + err;
      }
      log.scrollTop = log.scrollHeight;
    });
    refreshInternet();
  </script>
</body>
</html>
"""


@app.route("/")
def dashboard():
    return DASHBOARD_HTML



@app.route("/api/internet")
def api_internet():
    return jsonify(check_internet())


@app.route("/api/chat", methods=["POST"])
def api_chat():
    body = request.get_json(silent=True) or {}
    prompt = (body.get("prompt") or "").strip()
    if not prompt:
        return jsonify({"reply": "कृपया कोई संदेश लिखें।"}), 400
    try:
        reply = ask_ollama(prompt)
        return jsonify({"reply": reply, "source": "ollama"})
    except Exception:
        net = check_internet()
        status_txt = "ऑनलाइन (Connected)" if net.get("connected") else "ऑफ़लाइन (Offline)"
        return jsonify({
            "reply": f"मैंने आपका संदेश सुना: '{prompt}'\n(अभी Ollama से सीधा जवाब नहीं मिला, इंटरनेट स्थिति: {status_txt}।)",
            "source": "fallback"
        })



@app.route("/api/v1", methods=["GET"])
def api_v1_info():
    return jsonify({"status": "ok", "model": OLLAMA_MODEL, "provider": "local-stonic"})


@app.route("/api/offer", methods=["GET", "POST"])
def api_offer():
    return jsonify({"status": "ok", "available": True})


@app.route("/api/broadcast", methods=["GET", "POST"])
def api_broadcast():
    return jsonify({"status": "ok", "messages": []})



@app.route("/stonic-fullscreen")
def stonic_fullscreen():
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Stonic AI - Agent &amp; Full Screen</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; height: 100vh; display: flex; flex-direction: column; background: radial-gradient(circle at 20% 20%, #162447 0%, #090d16 65%, #05070c 100%); color: #f1f5f9; font-family: Segoe UI, Arial, sans-serif; }
    header { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 12px 20px; background: rgba(15, 23, 42, 0.92); border-bottom: 1px solid rgba(148, 163, 184, 0.2); }
    .actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .btn { padding: 7px 14px; border-radius: 8px; border: 1px solid rgba(56, 189, 184, 0.4); background: #0284c7; color: #fff; text-decoration: none; font-size: 13px; font-weight: 600; cursor: pointer; }
    .btn.sec { background: rgba(30, 41, 59, 0.95); border-color: rgba(148, 163, 184, 0.35); color: #e2e8f0; }
    .main { flex: 1; display: grid; grid-template-columns: 1fr 1.2fr; gap: 16px; padding: 16px; min-height: 0; }
    .panel { border-radius: 16px; border: 1px solid rgba(56, 189, 184, 0.25); background: rgba(15, 23, 42, 0.9); display: flex; flex-direction: column; min-height: 0; overflow: hidden; }
    .agent-box { padding: 24px; display: flex; flex-direction: column; justify-content: center; gap: 14px; }
    .badge { display: inline-block; width: fit-content; padding: 4px 10px; border-radius: 999px; background: rgba(56, 189, 184, 0.15); color: #38bdf8; font-size: 12px; }
    .field { display: flex; flex-direction: column; gap: 6px; }
    .field input { padding: 10px 12px; border-radius: 10px; border: 1px solid rgba(148, 163, 184, 0.3); background: #0b1120; color: #fff; }
    .chat-log { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
    .msg { max-width: 85%; padding: 10px 14px; border-radius: 12px; font-size: 14px; white-space: pre-wrap; }
    .bot { background: rgba(30, 41, 59, 0.95); align-self: flex-start; }
    .user { background: #0284c7; color: #fff; align-self: flex-end; }
    .chat-form { display: flex; gap: 8px; padding: 12px; border-top: 1px solid rgba(148, 163, 184, 0.18); }
    .chat-form input { flex: 1; padding: 10px 14px; border-radius: 10px; border: 1px solid rgba(148, 163, 184, 0.3); background: #0b1120; color: #fff; }
  </style>
</head>
<body>
  <header>
    <div>
      <strong>STONIC AI - AGENT &amp; FULL SCREEN</strong>
      <span id="agentTag" class="badge" style="margin-left:8px;">Guest Mode</span>
    </div>
    <div class="actions">
      <a class="btn" href="/open-chrome?url=http://127.0.0.1:8088/stonic-fullscreen" target="_blank">Open in Chrome</a>
      <a class="btn sec" href="/">Dashboard</a>
    </div>
  </header>
  <div class="main">
    <div class="panel agent-box">
      <h2 style="margin:0;">Agent Profile &amp; Login</h2>
      <p style="margin:0;color:#94a3b8;font-size:13px;">Enter your name to personalize your Stonic AI session.</p>
      <div class="field">
        <label for="userNameInput" style="font-size:13px;">Your Name</label>
        <input id="userNameInput" type="text" placeholder="Type your name..." />
      </div>
      <div class="actions">
        <button id="saveNameBtn" type="button" class="btn">Save &amp; Continue</button>
        <a class="btn sec" href="/open-chrome?url=http://127.0.0.1:8088/">Open Dashboard in Chrome</a>
      </div>
      <div id="saveStatus" style="font-size:12px;color:#38bdf8;"></div>
    </div>
    <div class="panel">
      <div id="log" class="chat-log"><div class="msg bot">Stonic AI is ready. Enter your name on the left or type a message below.</div></div>
      <form id="cform" class="chat-form">
        <input id="cinput" type="text" placeholder="Talk to Stonic AI..." autocomplete="off" required />
        <button type="submit" class="btn">Send</button>
      </form>
    </div>
  </div>
  <script>
    (function() {
      var nameInp = document.getElementById("userNameInput");
      var saveBtn = document.getElementById("saveNameBtn");
      var tag = document.getElementById("agentTag");
      var saveStatus = document.getElementById("saveStatus");
      var form = document.getElementById("cform"), input = document.getElementById("cinput"), log = document.getElementById("log");

      function applyName(n) {
        var clean = (n || "").trim();
        if (clean) {
          localStorage.setItem("stonic_user_name", clean);
          tag.textContent = "Agent: " + clean;
          nameInp.value = clean;
          saveStatus.textContent = "Saved name: " + clean;
        }
      }
      applyName(localStorage.getItem("stonic_user_name") || "");
      saveBtn.addEventListener("click", function() { applyName(nameInp.value); });

      function addBubble(text, isUser) {
        var div = document.createElement("div");
        div.className = "msg " + (isUser ? "user" : "bot");
        div.textContent = text;
        log.appendChild(div);
        log.scrollTop = log.scrollHeight;
      }

      form.addEventListener("submit", function(e) {
        e.preventDefault();
        var q = (input.value || "").trim();
        if (!q) return;
        var activeName = localStorage.getItem("stonic_user_name") || "";
        var finalPrompt = activeName ? ("[User: " + activeName + "] " + q) : q;
        addBubble(q, true);
        input.value = "";
        fetch("/api/v1/chat/completions", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ model: "local", user_name: activeName, messages: [{ role: "user", content: finalPrompt }], prompt: finalPrompt })
        })
        .then(function(r) { return r.json(); })
        .then(function(d) {
          var ans = (d && d.choices && d.choices[0] && d.choices[0].message && d.choices[0].message.content) || d.reply || d.response || "Reply received.";
          addBubble(ans, false);
        })
        .catch(function(err) { addBubble("Error: " + err, false); });
      });
    })();
  </script>
</body>
</html>"""
@app.route("/frontend-asset/<path:filename>")
def frontend_asset(filename):
    from flask import send_from_directory, abort
    base = Path(__file__).resolve().parent / "frontend"
    target = (base / filename).resolve()
    if not str(target).startswith(str(base.resolve())) or not target.is_file():
        abort(404)
    return send_from_directory(str(base), filename)





@app.route("/api/v1/chat/completions", methods=["POST", "OPTIONS"])
def stonic_api_chat_completions():
    from flask import request, jsonify, Response
    import urllib.request as _ur, json as _json

    if request.method == "OPTIONS":
        return Response(status=204)

    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    msgs = data.get("messages") or []
    if not prompt and isinstance(msgs, list):
        for m in reversed(msgs):
            if isinstance(m, dict) and m.get("content"):
                prompt = str(m["content"]).strip()
                break
    if not prompt:
        prompt = "Hello"

    reply = None
    try:
        payload = _json.dumps({
            "model": data.get("model") if data.get("model") not in (None, "", "local") else "qwen2.5:3b",
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }).encode("utf-8")
        req = _ur.Request(
            "http://127.0.0.1:11434/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _ur.urlopen(req, timeout=8) as resp:
            raw = _json.loads(resp.read().decode("utf-8", errors="replace"))
            reply = ((raw.get("message") or {}).get("content") or "").strip() or None
    except Exception:
        reply = None

    if not reply:
        reply = f"Stonic AI connected: {prompt}"

    return jsonify({
        "id": "chatcmpl-stonic-local",
        "object": "chat.completion",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": reply},
                "finish_reason": "stop",
            }
        ],
        "reply": reply,
    }), 200



@app.route("/open-chrome", methods=["GET", "POST"])
def open_chrome_app_route():
    import subprocess, threading, webbrowser, shutil
    from pathlib import Path
    from flask import jsonify, redirect

    url = "http://127.0.0.1:8088/stonic-fullscreen"
    chrome_paths = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ]
    chrome_bin = next((str(p) for p in chrome_paths if p.exists()), None) or shutil.which("chrome")

    def _launch():
        if chrome_bin:
            subprocess.Popen([chrome_bin, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            webbrowser.open(url, new=2)

    threading.Thread(target=_launch, daemon=True).start()
    if request.method == "POST":
        return jsonify({"ok": True, "url": url, "browser": "chrome"}), 200
    return redirect(url)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8088, debug=False)
