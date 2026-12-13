import ctypes
import mimetypes
import os
import threading
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

CASTS = {}
CASTS_LOCK = threading.Lock()

PAGE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>CastDeck</title>
    <style>
        * { box-sizing: border-box; }
        body {
            margin: 0;
            padding: 32px 16px;
            color: #172b3a;
            background: linear-gradient(145deg, #d9eaff, #f3f7ff 55%, #e8e1ff);
            font-family: Arial, Helvetica, sans-serif;
        }
        main { width: min(760px, 100%); margin: 0 auto; }
        header, section {
            margin-bottom: 18px;
            padding: 24px;
            border: 1px solid rgba(42, 74, 128, .12);
            border-radius: 16px;
            background: rgba(255, 255, 255, .94);
            box-shadow: 0 8px 26px rgba(32, 54, 100, .08);
        }
        h1 { margin: 0 0 8px; }
        h2 { margin: 0 0 12px; font-size: 20px; }
        p { color: #526579; line-height: 1.5; }
        label { display: block; margin: 14px 0 6px; font-weight: 700; }
        input, select {
            width: 100%;
            padding: 11px 12px;
            border: 1px solid #bdcadd;
            border-radius: 8px;
            font: inherit;
        }
        button {
            margin: 10px 8px 0 0;
            padding: 10px 14px;
            border: 0;
            border-radius: 8px;
            color: white;
            background: #3159a5;
            font: inherit;
            font-weight: 700;
            cursor: pointer;
        }
        button.secondary { color: #243b5a; background: #e8eef8; }
        button:disabled { opacity: .55; cursor: wait; }
        #message { min-height: 24px; margin: 14px 0 0; }
        .hint { margin-bottom: 0; font-size: 14px; }
        .tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 16px; }
        .tab { margin: 0; padding: 14px; color: #243b5a; background: #e8eef8; font-size: 16px; }
        .tab.active { color: white; background: #3159a5; }
        .panel[hidden] { display: none; }
        .connect-button {
            display: block;
            width: 100%;
            min-height: 64px;
            margin: 16px 0;
            font-size: 19px;
        }
        .connect-button:disabled { color: #526579; background: #dce3ed; cursor: not-allowed; }
        .notice { padding: 14px; border-left: 4px solid #d59b23; border-radius: 6px; background: #fff7df; }
    </style>
</head>
<body>
<main>
    <header>
        <h1>CastDeck</h1>
        <p>Choose a casting protocol to see the available connection options.</p>
    </header>
    <nav class="tabs" role="tablist" aria-label="Casting protocol">
        <button id="miracast-tab" class="tab active" role="tab" aria-selected="true" aria-controls="miracast-panel" onclick="showTab('miracast')">Miracast</button>
        <button id="google-tab" class="tab" role="tab" aria-selected="false" aria-controls="google-panel" onclick="showTab('google')">Cast by Google</button>
    </nav>
    <section id="miracast-panel" class="panel" role="tabpanel" aria-labelledby="miracast-tab">
        <h2>Miracast</h2>
        <p class="notice" id="miracast-note">{% if is_windows %}Windows manages Miracast discovery, pairing, and projection. This button opens the Windows wireless display picker with Win+K; select your display there.{% else %}Miracast connection is available only when CastDeck runs on Windows. The Windows display picker manages discovery and pairing.{% endif %}</p>
        <button class="connect-button" type="button" onclick="openMiracast()" {% if not is_windows %}disabled{% endif %}>Connect to devices (Miracast)</button>
        <p class="hint">Requires a Miracast-capable Windows PC and display. Windows manages the screen-mirroring connection.</p>
    </section>
    <section id="google-panel" class="panel" role="tabpanel" aria-labelledby="google-tab" hidden>
        <h2>Cast by Google</h2>
        <p class="hint">Your Chromecast must be on the same network, and the media URL must be reachable by the TV.</p>
        <button id="refresh" class="connect-button" onclick="refreshDevices()">Connect to devices (Google Cast)</button>
        <label for="device">Device</label>
        <select id="device"><option value="">Choose a device after connecting</option></select>
        <label for="media-url">Direct media URL</label>
        <input id="media-url" type="url" placeholder="https://example.com/video.mp4">
        <button onclick="castMedia()">Cast</button>
        <button class="secondary" onclick="control('play')">Play</button>
        <button class="secondary" onclick="control('pause')">Pause</button>
        <button class="secondary" onclick="control('stop')">Stop</button>
        <label for="volume">Volume</label>
        <input id="volume" type="range" min="0" max="1" step="0.05" value="0.5">
        <button class="secondary" onclick="setVolume()">Set volume</button>
    </section>
    <p id="message" role="status" aria-live="polite"></p>
</main>
<script>
const message = document.getElementById("message");
function selectedDevice() { return document.getElementById("device").value; }
function showTab(protocol) {
    const googleSelected = protocol === "google";
    document.getElementById("miracast-tab").classList.toggle("active", !googleSelected);
    document.getElementById("miracast-tab").setAttribute("aria-selected", String(!googleSelected));
    document.getElementById("google-tab").classList.toggle("active", googleSelected);
    document.getElementById("google-tab").setAttribute("aria-selected", String(googleSelected));
    document.getElementById("miracast-panel").hidden = googleSelected;
    document.getElementById("google-panel").hidden = !googleSelected;
}
async function post(path, body = {}) {
    const response = await fetch(path, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Request failed.");
    return result;
}
async function refreshDevices() {
    const button = document.getElementById("refresh");
    button.disabled = true;
    message.textContent = "Searching for Google Cast devices...";
    try {
        const response = await fetch("/api/devices");
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Device search failed.");
        const select = document.getElementById("device");
        select.replaceChildren();
        for (const device of result.devices) {
            const option = document.createElement("option");
            option.value = device.id;
            option.textContent = device.name;
            select.append(option);
        }
        message.textContent = result.devices.length
            ? `Found ${result.devices.length} device(s).`
            : "No Google Cast devices found on this network.";
    } catch (error) {
        message.textContent = error.message;
    } finally {
        button.disabled = false;
    }
}
async function castMedia() {
    try {
        const result = await post("/api/cast", {
            device_id: selectedDevice(),
            url: document.getElementById("media-url").value
        });
        message.textContent = result.message;
    } catch (error) {
        message.textContent = error.message;
    }
}
async function control(action) {
    try {
        const result = await post("/api/control", {device_id: selectedDevice(), action});
        message.textContent = result.message;
    } catch (error) {
        message.textContent = error.message;
    }
}
async function setVolume() {
    try {
        const result = await post("/api/control", {
            device_id: selectedDevice(),
            action: "volume",
            volume: Number(document.getElementById("volume").value)
        });
        message.textContent = result.message;
    } catch (error) {
        message.textContent = error.message;
    }
}
async function openMiracast() {
    try {
        const result = await post("/api/miracast");
        message.textContent = result.message;
    } catch (error) {
        message.textContent = error.message;
    }
}
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(PAGE, is_windows=os.name == "nt")


@app.before_request
def reject_cross_origin_posts():
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin and origin.rstrip("/") != request.host_url.rstrip("/"):
        return jsonify(error="Cross-origin requests are not allowed."), 403


@app.route("/api/devices")
def devices():
    import pychromecast
    from pychromecast.error import PyChromecastError

    browser = None
    try:
        discovered, browser = pychromecast.get_chromecasts(timeout=5)
        devices_found = []
        for cast in discovered:
            cast.wait(timeout=10)
            device_id = str(cast.uuid)
            with CASTS_LOCK:
                CASTS[device_id] = cast
            devices_found.append({"id": device_id, "name": cast.name})
    except (OSError, PyChromecastError, RuntimeError) as error:
        return jsonify(error=f"Google Cast discovery failed: {error}"), 503
    finally:
        if browser is not None:
            browser.stop_discovery()
    return jsonify(devices=devices_found)


@app.route("/api/cast", methods=["POST"])
def cast_media():
    from pychromecast.error import PyChromecastError

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send the device and media URL as JSON."), 400
    device_id = data.get("device_id")
    media_url = data.get("url")
    if not isinstance(media_url, str):
        return jsonify(error="Enter a valid HTTP or HTTPS media URL."), 400
    media_url = media_url.strip()
    try:
        parsed_url = urlparse(media_url)
    except ValueError:
        return jsonify(error="Enter a valid HTTP or HTTPS media URL."), 400
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        return jsonify(error="Enter a valid HTTP or HTTPS media URL."), 400
    if not isinstance(device_id, str):
        return jsonify(error="Select a discovered Google Cast device first."), 400

    with CASTS_LOCK:
        cast = CASTS.get(device_id)
    if cast is None:
        return jsonify(error="Select a discovered Google Cast device first."), 400

    content_type = mimetypes.guess_type(parsed_url.path)[0] or "video/mp4"
    try:
        cast.media_controller.play_media(media_url, content_type, title=parsed_url.path.rsplit("/", 1)[-1] or media_url)
    except (OSError, PyChromecastError, RuntimeError) as error:
        return jsonify(error=f"Could not start casting: {error}"), 502
    return jsonify(message=f"Playing on {cast.name}.")


@app.route("/api/control", methods=["POST"])
def control():
    from pychromecast.error import PyChromecastError

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send the device and control action as JSON."), 400
    device_id = data.get("device_id")
    action = data.get("action")
    if not isinstance(device_id, str):
        return jsonify(error="Select a discovered Google Cast device first."), 400
    with CASTS_LOCK:
        cast = CASTS.get(device_id)
    if cast is None:
        return jsonify(error="Select a discovered Google Cast device first."), 400

    if action == "volume":
        try:
            volume = float(data.get("volume"))
        except (TypeError, ValueError):
            return jsonify(error="Volume must be a number from 0 to 1."), 400
        if not 0 <= volume <= 1:
            return jsonify(error="Volume must be a number from 0 to 1."), 400
        try:
            cast.set_volume(volume)
        except (OSError, PyChromecastError, RuntimeError) as error:
            return jsonify(error=f"Volume control failed: {error}"), 502
        return jsonify(message=f"Volume set to {round(volume * 100)}%.")

    controls = {
        "play": cast.media_controller.play,
        "pause": cast.media_controller.pause,
        "stop": cast.media_controller.stop,
    }
    operation = controls.get(action)
    if operation is None:
        return jsonify(error="Unsupported playback control."), 400
    try:
        operation()
    except (OSError, PyChromecastError, RuntimeError) as error:
        return jsonify(error=f"Playback control failed: {error}"), 502
    return jsonify(message=f"{action.capitalize()} command sent to {cast.name}.")


@app.route("/api/miracast", methods=["POST"])
def open_miracast():
    if os.name != "nt":
        return jsonify(error="Miracast connection is available only on Windows."), 501
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        keybd_event = user32.keybd_event
        keybd_event(0x5B, 0, 0, 0)
        keybd_event(0x4B, 0, 0, 0)
        keybd_event(0x4B, 0, 0x0002, 0)
        keybd_event(0x5B, 0, 0x0002, 0)
    except OSError as error:
        return jsonify(error=f"Could not open the Windows display picker: {error}"), 500
    return jsonify(message="Windows display picker opened. Select your Miracast display.")


if __name__ == "__main__":
    import webbrowser

    webbrowser.open("http://127.0.0.1:5002")
    app.run(host="127.0.0.1", port=5002, debug=False)
