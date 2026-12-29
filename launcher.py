"""Запуск сайта. При первом запуске сам устанавливает всё нужное (нужен интернет)."""
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import webbrowser
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
REQUIREMENTS = BACKEND / "requirements.txt"
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
MARK = VENV / "installed.txt"
PORT = int(os.environ.get("CODECLASS_PORT", "8000"))


def prepare():
    if sys.version_info < (3, 10):
        sys.exit("Нужен Python 3.10 или новее. Скачайте его с https://www.python.org/downloads/")
    requirements = REQUIREMENTS.read_text(encoding="utf-8")
    if not PYTHON.exists() or not MARK.exists():
        print("Первый запуск: готовим рабочее окружение...")
        subprocess.check_call([sys.executable, "-m", "venv", "--clear", str(VENV)])
    if not MARK.exists() or MARK.read_text(encoding="utf-8") != requirements:
        print("Устанавливаем Django и другие библиотеки, это займёт пару минут...")
        try:
            subprocess.check_call([str(PYTHON), "-m", "pip", "install", "--disable-pip-version-check",
                                   "-q", "-r", str(REQUIREMENTS)])
        except subprocess.CalledProcessError:
            sys.exit("Не удалось установить библиотеки. Проверьте интернет и запустите ещё раз.")
        MARK.write_text(requirements, encoding="utf-8")


def backup():
    """Одна копия базы в день, хранятся последние 14."""
    from config.settings import DATA_DIR
    source = DATA_DIR / "db.sqlite3"
    folder = DATA_DIR / "backups"
    target = folder / f"{date.today()}.sqlite3"
    if not source.exists() or target.exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    src, dst = sqlite3.connect(source), sqlite3.connect(target)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    for old in sorted(folder.glob("*.sqlite3"))[:-14]:
        old.unlink()


def lan_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))   # ничего не отправляет, только выбирает сетевую карту
            return s.getsockname()[0]
        except OSError:
            return None


def serve():
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", PORT)) == 0:
            sys.exit(f"Сайт уже запущен в другом окне (порт {PORT}).")
    if not (ROOT / "frontend" / "dist" / "index.html").exists():
        sys.exit("Нет папки frontend/dist. Скопируйте проект целиком или соберите фронтенд: см. docs/ARCHITECTURE.md")
    backup()
    subprocess.check_call([sys.executable, str(BACKEND / "manage.py"), "migrate", "-v", "0"])
    from waitress import serve as run

    from config.wsgi import application
    address = lan_address()
    print()
    print("=" * 60)
    print("  Сайт работает. Не закрывайте это окно во время урока.")
    print(f"  На этом компьютере:      http://localhost:{PORT}")
    if address:
        print(f"  На компьютерах учеников: http://{address}:{PORT}")
    print("  Чтобы остановить сайт, закройте окно.")
    print("=" * 60)
    if not os.environ.get("CODECLASS_NO_BROWSER"):
        threading.Timer(1.5, webbrowser.open, [f"http://localhost:{PORT}/teacher/login/"]).start()
    run(application, host="0.0.0.0", port=PORT, threads=16)


if __name__ == "__main__":
    os.chdir(ROOT)
    if "--serve" in sys.argv:
        sys.path.insert(0, str(BACKEND))
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        serve()
    else:
        prepare()
        sys.exit(subprocess.call([str(PYTHON), str(ROOT / "launcher.py"), "--serve"]))
