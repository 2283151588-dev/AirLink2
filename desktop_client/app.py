import io
import os
import socket
import sys
import threading
import urllib.request
from pathlib import Path

import qrcode
from flask import Flask, request, session, redirect, url_for, send_from_directory, send_file, jsonify, render_template
from werkzeug.utils import secure_filename
from werkzeug.serving import make_server


def app_home() -> Path:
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
SECRET = os.environ.get("AIRLINK_SECRET", "airlink-local-session-key-change-this")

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


def address():
    return f"http://{get_lan_ip()}:{PORT}"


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
    from functools import wraps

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
        address=address(),
    )


@app.route("/login", methods=["POST"])
def login():
    if request.form.get("pin", "") == PIN:
        session.clear()
        session["authenticated"] = True
        return redirect(url_for("index"))
    return render_template("index.html", authenticated=False, inbox=[], shared=[],
                           max_gb=MAX_GB, address=address(), error="密码错误，请重新输入。")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/qr.png")
def qr_image():
    img = qrcode.make(address())
    stream = io.BytesIO()
    img.save(stream, format="PNG")
    stream.seek(0)
    return send_file(stream, mimetype="image/png", max_age=0)


def unique_path(folder: Path, filename: str) -> Path:
    name = secure_filename(filename) or "upload"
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
    saved, names = 0, []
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
    return send_from_directory(SHARE, filename, as_attachment=True, download_name=Path(filename).name)


@app.route("/inbox/<path:filename>")
@login_required
def download_inbox(filename):
    return send_from_directory(INBOX, filename, as_attachment=True, download_name=Path(filename).name)


@app.errorhandler(413)
def too_large(_):
    return f"文件超过当前限制（{MAX_GB} GB）。", 413


class AirLinkServer:
    def __init__(self):
        self.server = make_server("0.0.0.0", PORT, app, threaded=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.server.shutdown()


def self_test():
    """Headless smoke test used by the Windows cloud build."""
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200, f"Home page returned {response.status_code}"
    qr = client.get("/qr.png")
    assert qr.status_code == 200 and qr.mimetype == "image/png", "QR endpoint failed"
    print("AirLink self-test passed: desktop package imports and phone web endpoints respond.")


class AirLinkWindow:
    def __init__(self):
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtGui import QPixmap, QFont
        from PySide6.QtWidgets import (
            QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
            QLabel, QPushButton, QFrame, QMessageBox, QLineEdit, QFormLayout
        )
        self.Qt = Qt
        self.QTimer = QTimer
        self.QPixmap = QPixmap
        self.QFont = QFont
        self.QMessageBox = QMessageBox
        self.window = QMainWindow()
        self.window.setWindowTitle("AirLink 3.0 - 无线快传")
        self.window.setMinimumSize(760, 570)
        self.window.resize(900, 650)
        self.window.setStyleSheet("""
            QMainWindow, QWidget { background: #f3f6fb; color: #17243b; font-family: 'Microsoft YaHei UI'; font-size: 14px; }
            QFrame#hero { background: #17365f; border-radius: 16px; }
            QLabel#heroTitle { color: white; font-size: 27px; font-weight: 700; }
            QLabel#heroSub { color: #d9e7fa; font-size: 13px; }
            QFrame#panel { background: white; border: 1px solid #e3eaf3; border-radius: 14px; }
            QLabel#section { font-size: 17px; font-weight: 700; }
            QLabel#muted { color: #64748b; }
            QLabel#address { color: #1756a9; font-size: 18px; font-weight: 700; }
            QPushButton { background: #2867d8; color: white; border: 0; border-radius: 8px; padding: 10px 16px; font-weight: 600; }
            QPushButton:hover { background: #1e55b7; }
            QPushButton#secondary { background: #e9eff8; color: #24466f; }
            QPushButton#secondary:hover { background: #dce7f5; }
            QLineEdit { background: white; border: 1px solid #d5deea; border-radius: 7px; padding: 8px; }
        """)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(16)

        hero = QFrame(); hero.setObjectName("hero")
        hl = QVBoxLayout(hero); hl.setContentsMargins(22, 18, 22, 18)
        title = QLabel("AirLink 3.0"); title.setObjectName("heroTitle")
        sub = QLabel("iPhone ↔ Windows 无线快传  ·  同一 Wi-Fi 直连  ·  文件保存在本机"); sub.setObjectName("heroSub")
        hl.addWidget(title); hl.addWidget(sub); layout.addWidget(hero)

        panel = QFrame(); panel.setObjectName("panel")
        pl = QHBoxLayout(panel); pl.setContentsMargins(20, 18, 20, 18); pl.setSpacing(24)
        left = QVBoxLayout(); left.setSpacing(10)
        section = QLabel("连接 iPhone"); section.setObjectName("section")
        self.status = QLabel("● 服务正在启动…"); self.status.setObjectName("muted")
        self.addr_label = QLabel(address()); self.addr_label.setObjectName("address")
        self.pin_label = QLabel(f"连接密码：{PIN}")
        hint = QLabel("让 iPhone 与电脑连接同一个 Wi-Fi，然后用相机扫描二维码。\n也可以在 iPhone Safari 输入上方地址。"); hint.setObjectName("muted")
        hint.setWordWrap(True)
        left.addWidget(section); left.addWidget(self.status); left.addSpacing(4)
        left.addWidget(QLabel("手机访问地址")); left.addWidget(self.addr_label); left.addWidget(self.pin_label); left.addWidget(hint)
        buttons = QHBoxLayout()
        copy_btn = QPushButton("复制连接地址"); copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(address()))
        buttons.addWidget(copy_btn)
        left.addLayout(buttons)
        pl.addLayout(left, 1)
        self.qr_label = QLabel(); self.qr_label.setFixedSize(190, 190); self.qr_label.setAlignment(Qt.AlignCenter)
        self.qr_label.setStyleSheet("background:white; border:1px solid #e3eaf3; border-radius:10px;")
        qr = qrcode.make(address()).convert("RGB")
        import tempfile
        self.qr_file = Path(tempfile.gettempdir()) / "airlink_qr.png"
        qr.save(self.qr_file)
        self.qr_label.setPixmap(QPixmap(str(self.qr_file)).scaled(176, 176, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        pl.addWidget(self.qr_label)
        layout.addWidget(panel)

        files_panel = QFrame(); files_panel.setObjectName("panel")
        fl = QVBoxLayout(files_panel); fl.setContentsMargins(20, 16, 20, 16); fl.setSpacing(12)
        files_title = QLabel("文件管理"); files_title.setObjectName("section"); fl.addWidget(files_title)
        self.inbox_count = QLabel(); self.share_count = QLabel()
        self.inbox_count.setObjectName("muted"); self.share_count.setObjectName("muted")
        row = QHBoxLayout()
        col1 = QVBoxLayout(); col1.addWidget(QLabel("手机发送到电脑")); col1.addWidget(self.inbox_count)
        col2 = QVBoxLayout(); col2.addWidget(QLabel("电脑共享给手机")); col2.addWidget(self.share_count)
        row.addLayout(col1, 1); row.addLayout(col2, 1); fl.addLayout(row)
        btnrow = QHBoxLayout()
        inbox_btn = QPushButton("打开接收文件夹"); inbox_btn.setObjectName("secondary"); inbox_btn.clicked.connect(lambda: self.open_folder(INBOX))
        share_btn = QPushButton("打开共享文件夹"); share_btn.setObjectName("secondary"); share_btn.clicked.connect(lambda: self.open_folder(SHARE))
        btnrow.addWidget(inbox_btn); btnrow.addWidget(share_btn); fl.addLayout(btnrow)
        layout.addWidget(files_panel)

        foot = QLabel("AirLink 3.0 · 文件仅在局域网内传输，不经过云端。首次运行请允许 Windows 防火墙访问专用网络。")
        foot.setObjectName("muted"); foot.setWordWrap(True); layout.addWidget(foot)
        self.window.setCentralWidget(root)
        self.server = AirLinkServer()
        self.server.start()
        self.timer = QTimer(); self.timer.timeout.connect(self.refresh_counts); self.timer.start(2000)
        self.refresh_counts()
        self.status.setText(f"● 已启动 · 等待 iPhone 连接（端口 {PORT}）")

    def open_folder(self, folder):
        import os
        os.startfile(str(folder))

    def refresh_counts(self):
        self.inbox_count.setText(f"{len(safe_files(INBOX))} 个文件 · {INBOX}")
        self.share_count.setText(f"{len(safe_files(SHARE))} 个文件 · {SHARE}")

    def close_event(self, event):
        self.server.stop()
        event.accept()


def main():
    if "--self-test" in sys.argv:
        self_test()
        return
    from PySide6.QtWidgets import QApplication
    app_qt = QApplication(sys.argv)
    app_qt.setApplicationName("AirLink 3.0")
    ui = AirLinkWindow()
    app_qt.aboutToQuit.connect(ui.server.stop)
    ui.window.show()
    sys.exit(app_qt.exec())


if __name__ == "__main__":
    main()
