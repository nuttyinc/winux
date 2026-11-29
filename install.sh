#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
  -h|--help)
    cat <<'HELP'
Usage: bash install.sh
Installs Winux for your Linux user. Run Winux from your application menu.
Requires Python 3.11+, Python GI bindings, GTK 4.6+, and PyYAML.
A standalone download needs curl and tar. Wine, Winetricks, and GameMode
are optional system packages. See https://github.com/nuttyinc/winux.
HELP
    exit 0
    ;;
  '') ;;
  *) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
esac

if [[ $(uname -s) != Linux || $EUID -eq 0 ]]; then
  printf '%s\n' 'Run this installer on Linux as your regular desktop user.' >&2
  exit 1
fi

python=$(command -v python3 || true)
if [[ -x /usr/bin/python3 ]]; then python=/usr/bin/python3; fi
if [[ -z $python ]] || ! "$python" - <<'PY'
import sys
import tarfile
assert sys.version_info >= (3, 11) and hasattr(tarfile, "data_filter")
import gi
import yaml
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
assert (Gtk.get_major_version(), Gtk.get_minor_version()) >= (4, 6)
PY
then
  printf '%s\n' 'Install Python 3.11+ with current security updates, GTK 4.6+, PyGObject and PyYAML.' >&2
  printf '%s\n' 'Debian/Ubuntu: sudo apt install python3-gi gir1.2-gtk-4.0 python3-yaml' >&2
  printf '%s\n' 'Fedora: sudo dnf install python3-gobject gtk4 python3-pyyaml' >&2
  exit 1
fi

source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
if [[ ! -f $source_dir/winux/__main__.py || ! -f $source_dir/LICENSE ]]; then
  command -v curl >/dev/null || { printf '%s\n' 'Install curl and run the installer again.' >&2; exit 1; }
  stage=$(mktemp -d)
  trap 'rm -rf -- "$stage"' EXIT
  curl --proto '=https' --proto-redir '=https' --fail --silent --show-error --location \
    https://codeload.github.com/nuttyinc/winux/tar.gz/refs/heads/main \
    --output "$stage/winux.tar.gz"
  tar -xzf "$stage/winux.tar.gz" -C "$stage" --strip-components=1
  source_dir=$stage
fi

"$python" - "$source_dir" <<'PY'
import hashlib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

source = Path(sys.argv[1])
home = Path.home()
data = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
data = data if data.is_absolute() else home / ".local/share"
config = config if config.is_absolute() else home / ".config"
install = data / "winux" / "app"
launcher = home / ".local/bin/winux"


def atomic_write(path, value, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        temp = Path(directory) / path.name
        temp.write_text(value, encoding="utf-8")
        temp.chmod(mode)
        temp.replace(path)


sources = sorted((source / "winux").glob("*.py")) + [source / "LICENSE", source / "site/winux.svg"]
digest = hashlib.sha256()
for file in sources:
    digest.update(file.name.encode())
    digest.update(hashlib.sha256(file.read_bytes()).digest())
install.mkdir(parents=True, exist_ok=True)
version = install / digest.hexdigest()[:24]
if not version.exists():
    with TemporaryDirectory(dir=install) as directory:
        stage = Path(directory) / "release"
        (stage / "winux").mkdir(parents=True)
        for file in sources:
            destination = stage / "winux" if file.suffix == ".py" else stage
            shutil.copy2(file, destination / file.name)
        try:
            stage.rename(version)
        except OSError:
            if not version.is_dir():
                raise

atomic_write(launcher, "#!/bin/sh\n"
             f"cd -- {shlex.quote(str(version))} || exit 1\n"
             f"exec {shlex.quote(sys.executable)} -m winux \"$@\"\n", 0o755)


def exec_quote(path, desktop=False):
    special = '\\"$' + chr(96) if desktop else '\\"'
    value = "".join("\\" + char if char in special else char for char in str(path))
    value = value.replace("%", "%%")
    if desktop:
        value = value.replace("\\", "\\\\")
    return '"' + value + '"'


icons = data / "icons/hicolor/scalable/apps"
atomic_write(icons / "com.nuttyinc.Winux.svg", (version / "winux.svg").read_text(encoding="utf-8"))
atomic_write(data / "applications/com.nuttyinc.Winux.desktop",
             "[Desktop Entry]\nType=Application\nName=Winux\n"
             "Comment=Run Windows apps and games on Linux\n"
             f"Exec={exec_quote(launcher, desktop=True)}\n"
             "Icon=com.nuttyinc.Winux\nTerminal=false\nCategories=Utility;Game;\n")
units = config / "systemd/user"
atomic_write(units / "winux-recharge.service",
             "[Unit]\nDescription=Winux Recharge catalog check\n"
             "[Service]\nType=oneshot\n"
             f"ExecStart={exec_quote(launcher)} --recharge\n"
             "TimeoutStartSec=3min\n")
atomic_write(units / "winux-recharge.timer",
             "[Unit]\nDescription=Daily Winux Recharge catalog check\n"
             "[Timer]\nOnCalendar=daily\nRandomizedDelaySec=1h\nPersistent=true\n"
             "[Install]\nWantedBy=timers.target\n")
if shutil.which("systemctl"):
    subprocess.run(["systemctl", "--user", "daemon-reload"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, check=False)
print(f"Winux installed. Open it from the application menu or run {shlex.quote(str(launcher))}.")
PY
