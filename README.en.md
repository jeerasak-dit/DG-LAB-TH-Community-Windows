<div align="center">
  <p>
    <a href="README.md">🇹🇭 ภาษาไทย</a> &nbsp;|&nbsp;
    <strong>🇺🇸 English</strong>
  </p>

  <img src="app/app_logo.png" alt="DG-LAB TH Community Logo" width="120" />
  <h1>DG-LAB TH Community for Windows (v1.0)</h1>
  <p><strong>Unofficial Open-Source Windows Desktop Client (Python 3.13 + PySide6) for COYOTE 3.0 and Accessories</strong><br/>
  100% Offline Direct BLE (No Socket V4) • OLED Black &amp; Thai Gold Themes (20 Themes) • Bilingual Thai 🇹🇭 / English 🇺🇸 • WASAPI Loopback • Floating Controls • Portable EXE</p>

  <p>
    <a href="https://github.com/jeerasak-dit/DG-LAB-TH-Community-Windows/releases/latest">
      <img src="https://img.shields.io/badge/Download-Windows%20EXE%20v1.0-0d9488?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows EXE v1.0" />
    </a>
    <a href="https://github.com/jeerasak-dit/DG-LAB-TH-Community">
      <img src="https://img.shields.io/badge/Android-APK%20Version-15803d?style=for-the-badge&logo=android&logoColor=white" alt="Android Version" />
    </a>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-GPL%20v3.0-blue?style=for-the-badge" alt="GNU GPL v3.0" />
    </a>
    <img src="https://img.shields.io/badge/Windows-10%2F11%20x64-1e293b?style=for-the-badge&logo=windows&logoColor=2dd4bf" alt="Windows 10/11 x64" />
    <img src="https://img.shields.io/badge/Offline-100%25%20Direct%20BLE-15803d?style=for-the-badge" alt="100% Offline" />
  </p>

  <p>
    <a href="#-key-features-in-v10">Features</a> •
    <a href="#-download-and-run-portable-exe">Installation</a> •
    <a href="#-run-and-build-from-source">Build from Source</a> •
    <a href="DISCLAIMER.md">Disclaimer</a> •
    <a href="PRIVACY.md">Privacy</a> •
    <a href="CREDITS.md">Credits</a> •
    <a href="THIRD_PARTY_NOTICES.md">Third-Party Notices</a>
  </p>
</div>

> **Unofficial Community Project Notice:**  
> This desktop application is an independent, free, open-source project built for the COYOTE 3.0 user community on Windows. It is distributed completely free of charge with no sales, subscriptions, or ads. This project is **not affiliated with, endorsed by, or sponsored by** Dungeon Lab (DG-LAB) or any hardware manufacturer.  
> All third-party product names and trademarks belong to their respective owners — see [DISCLAIMER.md](DISCLAIMER.md) for full details.

---

## ✨ Key Features in v1.0

- **100% Offline Direct Windows BLE:** All Socket V4 server relay (`Bridge`) code and external network dependencies have been removed. Connects directly to COYOTE 3.0 via WinRT Bluetooth (`bleak`) or runs in Demo simulation mode.
- **24 Clean-Room Community Wave Presets:** Matches the 24 newly designed community presets from the Android v1.0 client (with original structures and unique English names), while supporting imports of `.pulse`, `.json`, `.zip`, and offline QR waveform images.
- **20 Color Themes & Bilingual UI (Thai 🇹🇭 / English 🇺🇸):** Adds **OLED Black / Mint Teal (`oled_teal`)**, **Thai Gold (`thai_gold`)**, and **Crimson Red (`crimson_red`)** alongside 17 classic dark and light palettes.
- **Windows System Audio Sync (WASAPI Loopback) & Audio Files:** Captures live speaker/headset output via `PyAudioWPatch` or streams audio files (`WAV/FLAC/OGG`) with Bass/Mid/Treble band analysis and fail-closed silence gating.
- **Complete Playback Modes:** Basic Waves, Timed Sequence, multi-axis **Funscript**, Audio Sync, Auto-Play profiles, and **Axiom Offline** (8 built-in procedural mathematical patterns).
- **Full Accessory Ecosystem:** **Civet** (live `kPa` pressure graph with red/blue thresholds & automated rules), **Love Spouse** (Windows GATT BLE + USB Phone Relay), **Opossum V1**, **PawPrint V1.1**, and **Offline Rules**.
- **Floating Controls & System Tray:** Always-on-top mini controller for A/B levels, playback clock, pin toggle, and global **`■ Stop · Esc`** emergency stop.
- **Single-File Portable EXE:** Runs directly on Windows 10/11 x64 without installing Python or external dependencies.

---

## 📥 Download and Run Portable EXE

1. Go to the **[Latest Releases](https://github.com/jeerasak-dit/DG-LAB-TH-Community-Windows/releases/latest)** page and download **`DG-LAB-TH-Community-v1.0-Windows-Portable.exe`** *(requires Windows 10 / 11 64-bit)*.
2. Double-click to launch directly (if Windows SmartScreen prompts for an unsigned open-source binary, click **More info → Run anyway**).
3. Enable Windows Bluetooth and choose **Direct Windows Bluetooth** to scan and connect your device.

---

## 🛠️ Run and Build from Source

Requires **Windows 10/11 (x64)** and **Python 3.13 (64-bit)**:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app\main.py
```

### Run Unit Tests and Build Portable EXE
```powershell
.venv\Scripts\python.exe -m pytest app -q
.venv\Scripts\python.exe -m PyInstaller --noconfirm DG-LAB-TH-Community-Windows.spec
```

The compiled portable executable will be output to `dist\DG-LAB-TH-Community-v1.0-Windows-Portable.exe`.

---

## 🤖 Automated Build and Release with GitHub Actions

This repository includes `.github/workflows/build-windows.yml` (`windows-latest` + Python 3.13 x64):
- **Push to `main`:** Runs `pytest app -q`, packages the `.exe` with PyInstaller, executes the `--self-test` verification suite, and uploads the executable as an Artifact.
- **Publish a GitHub Release with EXE:**
  1. Go to **Actions → Build & Release DG-LAB TH Community Windows EXE → Run workflow** and check the automatic Release option, or
  2. Push a version tag such as `git tag v1.0 && git push origin v1.0`.

---

## 📚 Project Documentation

| Document | Description |
| :--- | :--- |
| [LICENSE](LICENSE) | Primary source code license (**GNU General Public License v3.0**) |
| [DISCLAIMER.md](DISCLAIMER.md) | Unofficial status, trademarks, electrical/hardware safety warnings, and liability disclaimer |
| [PRIVACY.md](PRIVACY.md) | Privacy policy, 100% offline architecture, and Windows hardware access details |
| [CREDITS.md](CREDITS.md) | Project credits, protocol references, and open-source acknowledgments |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Python/Qt libraries and protocol notices with license details |

---

## 📄 License

This project's source code is licensed under the **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)**.  
This software is distributed in the hope that it will be useful, but **WITHOUT ANY WARRANTY (AS IS)**. Please read [DISCLAIMER.md](DISCLAIMER.md) before using it with physical hardware.
