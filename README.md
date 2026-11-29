# Winux

Winux is a Linux desktop app for running Windows programs and games in individual Wine bottles. It uses the bottle model and Soda runner maintained by [Bottles](https://usebottles.com/) and provides an independent GTK 4 interface.

## Install

Install the GTK and Python dependencies from your distribution. Python needs an up-to-date `tarfile` module with its extraction filter.

| Distribution | Packages |
| --- | --- |
| Debian or Ubuntu | `sudo apt install python3-gi gir1.2-gtk-4.0 python3-yaml curl` |
| Fedora | `sudo dnf install python3-gobject gtk4 python3-pyyaml curl` |
| Arch Linux | `sudo pacman -S python-gobject gtk4 python-yaml curl` |

[Download install.sh](https://raw.githubusercontent.com/nuttyinc/winux/main/install.sh), then run this as your regular user in the download directory.

```sh
bash install.sh
```

Open Winux from the application menu or run `~/.local/bin/winux`. Run the same installer to update the app. A copy of the repository works offline for the installer when its system dependencies are present.

## Runners

| Runner | Setup |
| --- | --- |
| Soda | In **Runners**, choose **Install latest stable**. Winux checks the [Bottles catalog](https://github.com/bottlesdevs/components/blob/main/input_files/3-soda.yml) for your Linux architecture and verifies the archive before installing it. Existing Soda bottles stay on their selected version until you update them in Settings. |
| NuttyRedux 1.0 | In **Runners**, import a trusted, unpacked NuttyRedux 1.0 Wine build with executable `bin/wine` and `bin/wineserver`. The build is supplied separately. |
| System Wine | Install Wine through your package manager. The Wine and wineserver executables need to be on your PATH. |

Wine requires the host's graphics and runtime libraries. Follow your distribution's Wine installation instructions for 32-bit support where needed. Soda builds in the upstream catalog target x86_64 and aarch64 Linux. Winux currently targets Linux desktops. ChromeOS Linux container compatibility remains unverified.

## Bottle tools

- Create a fresh bottle or copy a Bottles or Wine prefix. Close Windows processes in the source before copying. Import the directory containing `system.reg` and `drive_c`. Winux copies the prefix files. Recreate launch shortcuts and choose runner settings in Winux.
- Run `.exe` and `.msi` installers, add shortcuts, open Wine settings and Windows uninstaller, stop Wine, and view launch logs from a bottle.
- Install Winetricks dependencies, including graphics translation components, from the bottle tools. Available component versions depend on your installed Winetricks and GPU drivers.
- Take a snapshot while a bottle is idle and restore it as a new bottle. Shortcuts into the bottle follow the copy. Shortcuts to external files still refer to the original files. Archiving moves the bottle directory into Winux's data archive.
- Use **Optimize** for the Performance profile. It reduces Wine logging and wraps Windows launches with GameMode when available. Balanced uses the default launch environment. Diagnostics increases Wine log detail.
- Use **Recharge** to check for stable Soda releases. The installer includes an opt-in systemd user timer for daily checks. Recharge checks release information and reports when a newer runner is available.

Wine prefixes keep application configuration and files separate. They can access host files as your Linux user. Run Windows software from sources you trust.

## Development and website

Run `python3 -m winux` from the repository with the dependencies installed. Run `python3 -m unittest discover -s tests -v` for the runner and storage checks.

The GitHub Pages workflow packages the site from `site/` and publishes a copy of `install.sh` pinned to the deployed revision. Select **GitHub Actions** as the source in [repository Pages settings](https://github.com/nuttyinc/winux/settings/pages). The project site is then served at [nuttyinc.github.io/winux](https://nuttyinc.github.io/winux/).

Winux is licensed under [GPL-3.0](LICENSE).
