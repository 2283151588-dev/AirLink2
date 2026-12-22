import io
import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path
from functools import wraps

import qrcode
from flask import Flask, request, session, redirect, url_for, abort, render_template, send_from_directory, send_file, jsonify
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix

def app_home() -> Path:
    # In a PyInstaller one-file build, keep user files beside the EXE, not in its temp folder.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

HOME = app_home()
INBOX = HOME / "AirLink_接收文件"
SHARE = HOME / "AirLink_共享文件"
INBOX.mkdir(exist_ok=True)
SHARE.mkdir(exist_ok=True)

PIN = os.environ.get("AIRLINK_PIN", "246810")
PORT = int(os.environ.get("AIRLINK_PORT", "8765"))
MAX_GB = int(os.environ.get("AIRLINK_MAX_GB", "10"))
SECRET = os.environ.get("AIRLINK_SECRET", "change-this-local-secret-before-public-use")

app = Flask(__name__)
app.secret_key = SECRET
app.config["MAX_CONTENT_LENGTH"] = MAX_GB * 1024 * 1024 * 1024

def get_lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

def pretty_size(n):
    value = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"
        value /= 1024

def safe_files(folder):
    result = []
    for p in sorted(folder.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if p.is_file() and not p.is_symlink():
            result.append({"name": p.name, "size": pretty_size(p.stat().st_size)})
    return result

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("authenticated"):
            return redirect(url_for("index"))
        return fn(*args, **kwargs)
    return wrapped

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

@app.route("/", methods=["GET"])
def index():
    return render_template(
        "index.html",
        authenticated=session.get("authenticated", False),
        inbox=safe_files(INBOX) if session.get("authenticated") else [],
        shared=safe_files(SHARE) if session.get("authenticated") else [],
        max_gb=MAX_GB,
        address=f"http://{get_lan_ip()}:{PORT}",
    )

@app.route("/login", methods=["POST"])
def login():
    if request.form.get("pin", "") == PIN:
        session.clear()
        session["authenticated"] = True
        return redirect(url_for("index"))
    return render_template("index.html", authenticated=False, inbox=[], shared=[],
                           max_gb=MAX_GB, address=f"http://{get_lan_ip()}:{PORT}",
                           error="密码错误，请重新输入。")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/qr.png")
def qr_image():
    img = qrcode.make(f"http://{get_lan_ip()}:{PORT}")
    stream = io.BytesIO()
    img.save(stream, format="PNG")
    stream.seek(0)
    return send_file(stream, mimetype="image/png", max_age=0)

def unique_path(folder: Path, filename: str) -> Path:
    name = secure_filename(filename)
    if not name:
        name = "upload"
    target = folder / name
    stem, suffix = target.stem, target.suffix
    index = 1
    while target.exists():
        target = folder / f"{stem}_{index}{suffix}"
        index += 1
    return target

@app.route("/upload", methods=["POST"])
@login_required
def upload():
    saved = 0
    names = []
    for f in request.files.getlist("files"):
        if f and f.filename:
            target = unique_path(INBOX, f.filename)
            f.save(target)
            saved += 1
            names.append(target.name)
    return jsonify(ok=True, count=saved, names=names,
                   message=f"已接收 {saved} 个文件，保存在 AirLink_接收文件。")

@app.route("/shared/<path:filename>")
@login_required
def download_shared(filename):
    # send_from_directory safely confines the requested path to SHARE.
    return send_from_directory(SHARE, filename, as_attachment=True, download_name=Path(filename).name)

@app.route("/inbox/<path:filename>")
@login_required
def download_inbox(filename):
    return send_from_directory(INBOX, filename, as_attachment=True, download_name=Path(filename).name)

@app.errorhandler(413)
def too_large(_):
    return f"文件超过当前限制（{MAX_GB} GB）。", 413

def open_browser_later():
    import time
    time.sleep(1.0)
    webbrowser.open(f"http://127.0.0.1:{PORT}")

def main():
    ip = get_lan_ip()
    print("\\n==============================================")
    print(" AirLink 2.0 - iPhone / Windows 无线快传")
    print("==============================================")
    print(f" iPhone 访问地址： http://{ip}:{PORT}")
    print(f" 连接密码：       {PIN}")
    print(f" 接收目录：       {INBOX}")
    print(f" 共享目录：       {SHARE}")
    print(" 请让 iPhone 与电脑连接同一个 Wi-Fi。")
    print(" 首次运行请在 Windows 防火墙中允许专用网络访问。")
    print(" 按 Ctrl+C 退出。")
    print("==============================================\\n")
    threading.Thread(target=open_browser_later, daemon=True).start()
    # threaded server allows simultaneous uploads and downloads.
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)

if __name__ == "__main__":
    main()
