# Time-Station

A Windows PC-controlled Arduino clock with a TM1637 four-digit display.

## Features

- PC real-time clock in `HH:MM` format
- Stopwatch in `MM:SS` format with start, pause, and reset
- Countdown timer with `MM:SS` input
- Floating **Time is up !** window when the timer finishes; no buzzer
- Arduino power-on uptime in `HH:MM` format
- Optional hidden Windows startup runner

## Hardware connections

Connect the TM1637 display to the Arduino UNO as follows:

| TM1637 pin | Arduino UNO pin |
| --- | --- |
| VCC | 5V |
| GND | GND |
| DIO | D4 |
| CLK | D5 |

Prefer 5V USB power. If using a battery, use VIN/the barrel connector with the correct voltage and polarity. Never connect a 9V battery to the 5V pin.

## Setup

1. Install Python and the required packages:

   ```bat
   pip install keyboard pyserial
   ```

2. Install the **TM1637Display** library in the Arduino IDE.
3. Upload `clock_display.ino` to the Arduino UNO.
4. Close Serial Monitor.
5. Start the controller, replacing `COM3` if your Arduino uses another port:

   ```bat
   python pc_clock.py COM3
   ```

6. Optional: run `install_startup.bat` once to configure hidden startup at Windows sign-in.

## Hotkeys

| Shortcut | Action |
| --- | --- |
| `Shift+Ctrl+Alt+C` | Show PC clock |
| `Shift+Ctrl+Alt+S` | Show stopwatch |
| `Shift+Ctrl+Alt+T` | Show timer |
| `Shift+Ctrl+Alt+U` | Show Arduino uptime |
| `Ctrl+Alt+T` | Open timer-input window |
| `Ctrl+Alt+S` | Start/pause the active stopwatch or timer |
| `Ctrl+Alt+R` | Reset the active stopwatch or timer |

## Project files

- `pc_clock.py` — Windows controller
- `clock_display.ino` — Arduino firmware
- `start_clock.vbs` — background startup runner
- `install_startup.bat` — startup installer
- `pc_clock.log` — generated runtime log; not uploaded to GitHub

Startup items run at Windows sign-in, not before the login screen.
