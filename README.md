<p align="center">
  <img src="./assets/readme/hero.gif" width="100%" alt="MicroClicker Pro animated preview showing F6 toggling the 62x62 floating HUD from OFF to ON and skipping game dialogue via DirectInput scancode 0x21 without stealing window focus">
</p>

<p align="center">
  <a href="https://github.com/AhmedContainAssem/auto-clicker/releases/latest">
    <img src="https://img.shields.io/github/v/release/AhmedContainAssem/auto-clicker?label=Release&style=for-the-badge&color=38bdf8&labelColor=0f172a" alt="Latest Release" />
  </a>
  <a href="#download--start-in-10-seconds">
    <img src="https://img.shields.io/badge/Platform-Windows_10_%2F_11-22c55e?style=for-the-badge&logo=windows&logoColor=22c55e&labelColor=0f172a" alt="Windows 10 and 11" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-38bdf8?style=for-the-badge&labelColor=0f172a" alt="MIT License" />
  </a>
  <a href="#architecture-source--build">
    <img src="https://img.shields.io/badge/Python-StdLib_Only-4ade80?style=for-the-badge&logo=python&logoColor=4ade80&labelColor=0f172a" alt="Pure Python Standard Library" />
  </a>
</p>

<br/>

<p align="center" id="download--start-in-10-seconds">
  <img src="./assets/readme/section-download.svg" width="100%" alt="01 Download and Start in 10 Seconds">
</p>

<div align="center">

<table>
  <tr>
    <td align="center" width="840">
      <br/>
      <a href="https://github.com/AhmedContainAssem/auto-clicker/releases/latest/download/AutoClickerPro.exe">
        <img src="https://img.shields.io/badge/DOWNLOAD_NOW-AutoClickerPro.exe_(Windows_EXE)-22c55e?style=for-the-badge&logo=windows&logoColor=090d16&labelColor=22c55e&color=0f172a" height="50" alt="Download AutoClickerPro.exe" />
      </a>
      <br/><br/>
      <h3>
        👉 <a href="https://github.com/AhmedContainAssem/auto-clicker/releases/latest/download/AutoClickerPro.exe"><b>Click Here to Download AutoClickerPro.exe (No Python Required)</b></a>
      </h3>
      <p>
        <sub>
          Need all release files? Visit the <a href="https://github.com/AhmedContainAssem/auto-clicker/releases/latest"><b>GitHub Releases Page</b></a>.
        </sub>
      </p>
      <hr/>
      <p align="left">
        <b>3 Simple Steps to Start:</b><br/>
        1️⃣ <b>Download:</b> Click the link above to save <code>AutoClickerPro.exe</code>.<br/>
        2️⃣ <b>Open:</b> Double-click <code>AutoClickerPro.exe</code> and click <b>Yes</b> on the Windows Administrator prompt (required so elevated games like Genshin Impact accept the keypresses).<br/>
        3️⃣ <b>Use in Game:</b> Press <b><code>F6</code></b> on your keyboard to turn auto-<code>F</code> <b>ON / OFF</b>. In Borderless Windowed mode, you can also click the small floating box directly or <b>right-click</b> it to change keys and speed.
      </p>
    </td>
  </tr>
</table>

</div>

<br/>

<p align="center">
  <img src="./assets/readme/section-showcase.svg" width="100%" alt="02 Interface, Quick Settings and System Tray">
</p>

<p align="center">
  <img src="./assets/readme/showcase.svg" width="100%" alt="Three-panel UI showcase: 62x62 magnetic HUD states, Quick Settings modal with Administrator status, and Win32 System Tray menu">
</p>

### Controls & Presets

| Action | Result |
|---|---|
| **`F6` Key** | Global toggle **ON / OFF** from inside any game |
| **Left-Click HUD** | Toggle **ON / OFF** without stealing game focus |
| **Drag & Release HUD** | Reposition anywhere and magnetically snap 12px from the nearest screen edge |
| **Double-Click HUD** | Switch between `rapid` and `hold` modes |
| **Right-Click HUD** | Open Quick Settings (`target`, `mode`, `delay`, `humanize`, Admin status) or quit |
| **System Tray Icon** | Left-click to toggle; right-click for menu (`Start/Stop`, `Show/Hide HUD`, `Settings`, `Exit`) |

| Game / Use Case | Target | Mode | Delay | Humanize |
|---|---|---|---|---|
| **Genshin Impact (Dialogue / Loot)** | `f` | `rapid` | `0.05s` | `true` |
| **ARPGs (Loot Pickup / Skills)** | `f` / `1` | `rapid` | `0.04s` | `false` |
| **Minecraft (Mining / Attack)** | `left` | `hold` / `rapid` | `0.05s` | `true` |
| **Shooters (Semi-Auto Rapid)** | `left` | `rapid` | `0.08s` | `true` |

More presets in [docs/GAME_PROFILES.md](docs/GAME_PROFILES.md). Settings persist in `config.json` next to `AutoClickerPro.exe` (or `main.py`). *(Check each game's Terms of Service before using input automation.)*

<br/>

<p align="center">
  <img src="./assets/readme/section-how.svg" width="100%" alt="03 Why It Works Inside Elevated Games">
</p>

<p align="center">
  <img src="./assets/readme/workflow.svg" width="100%" alt="Three-step workflow: UAC elevation for Windows UIPI, WS_EX_NOACTIVATE plus MA_NOACTIVATE to avoid stealing focus, and KEYEVENTF_SCANCODE via SendInput">
</p>

Standard auto-clickers fail inside elevated Windows games because Windows **UIPI** silently drops `SendInput` and `GetAsyncKeyState` from non-admin tools, and clicking a normal overlay steals foreground focus so fullscreen games minimize.

- **Matches Game Privileges (`win32_platform.py`):** Embeds a UAC Administrator manifest (`--uac-admin` in `build.py`) and auto-elevates via `ShellExecuteW("runas")` when launched from source.
- **Never Steals Focus (`overlay_ui.py`):** Applies `WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW` and subclasses `WM_MOUSEACTIVATE` to return `MA_NOACTIVATE` (`3`), keeping the game active when clicking or dragging the HUD in Borderless Windowed mode.
- **Hardware Scancodes (`hardware_input.py`):** Pre-allocates a single reusable Win32 `INPUT` struct and dispatches `KEYEVENTF_SCANCODE` with `1ms` OS timer resolution (`timeBeginPeriod(1)`).

> **Exclusive Fullscreen Tip:** Use the **`F6` hotkey** directly inside Exclusive Fullscreen games. Windows DXGI minimizes Exclusive Fullscreen if any external window receives a mouse click; switch to **Borderless Windowed** if you prefer clicking the floating HUD.

<br/>

<p align="center" id="architecture-source--build">
  <img src="./assets/readme/section-presets.svg" width="100%" alt="04 Architecture, Source and Build">
</p>

<p align="center">
  <img src="./assets/readme/architecture.svg" width="100%" alt="Modular architecture connecting main.py to auto_clicker.py, hardware_input.py, overlay_ui.py, win32_platform.py, and tray_manager.py">
</p>

| File | Responsibility |
|---|---|
| [main.py](main.py) | UAC launch check, DPI awareness, `config.json` persistence, and `F6` hotkey listener |
| [auto_clicker.py](auto_clicker.py) | `rapid` and `hold` worker loops with `HumanTimingProfile` (bell-curve `30–65ms` dwell, AR(1) tempo drift, and micro-pauses) |
| [hardware_input.py](hardware_input.py) | Zero-allocation `ctypes` `SendInput` driver with DirectInput scancode mapping |
| [overlay_ui.py](overlay_ui.py) | `62×62` floating HUD, 4-edge magnetic snapping, and Quick Settings dialog |
| [win32_platform.py](win32_platform.py) | UAC elevation (`ShellExecuteW`), `MA_NOACTIVATE` subclassing, and frozen `.exe` path resolution |
| [tray_manager.py](tray_manager.py) | Native Win32 `Shell_NotifyIconW` system tray icon and context menu |
| [build.py](build.py) | PyInstaller `--onefile --uac-admin` build pipeline for `dist/AutoClickerPro.exe` |
| [test_clicker.py](test_clicker.py) | Unit test suite (`unittest`) for scancodes, engine stop timing, and Win32 styles |

### Run from Source or Build EXE

Runs on **100% Python Standard Library** (Python 3.11+ on Windows 10/11).

```powershell
git clone https://github.com/AhmedContainAssem/auto-clicker.git
cd auto-clicker

# Run directly (prompts UAC; pass --no-elevate to skip elevation)
python main.py

# Run unit tests
python test_clicker.py

# Build standalone elevated executable (requires pyinstaller)
python build.py
```

---

## 📄 License

Distributed under the **MIT License**. Copyright (c) 2026 **ENG Ahmed Assem**. See [LICENSE](LICENSE).
