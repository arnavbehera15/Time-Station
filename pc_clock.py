#!/usr/bin/env python3
"""PC controller for the Arduino clock, stopwatch and timer."""

import sys
import time
import signal
import queue
import math
import re
import os
from datetime import datetime

import keyboard
import serial
import tkinter as tk

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM3"
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pc_clock.log")


def log(message):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as file:
            file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}\n")
    except OSError:
        pass


class ClockApp:
    def __init__(self, root):
        self.root = root
        self.root.withdraw()
        self.root.protocol("WM_DELETE_WINDOW", self.root.withdraw)

        self.commands = queue.Queue()
        self.ser = None
        self.next_connect = 0
        self.last_send = 0
        self.last_heartbeat = 0
        self.timer_window = None
        self.time_up_window = None

        self.state = {
            "mode": "clock",
            "sw_elapsed": 0.0,
            "sw_running": False,
            "sw_start": 0.0,
            "timer_duration": 0,
            "timer_remaining": 0.0,
            "timer_running": False,
            "timer_end": 0.0,
        }

        self.register_hotkeys()
        self.root.after(100, self.periodic)

    def register_hotkeys(self):
        keyboard.add_hotkey("shift+ctrl+alt+c", lambda: self.commands.put("clock"))
        keyboard.add_hotkey("shift+ctrl+alt+s", lambda: self.commands.put("stopwatch"))
        keyboard.add_hotkey("shift+ctrl+alt+t", lambda: self.commands.put("timer"))
        keyboard.add_hotkey("shift+ctrl+alt+u", lambda: self.commands.put("uptime"))
        keyboard.add_hotkey("ctrl+alt+t", self.set_timer_hotkey)
        keyboard.add_hotkey("ctrl+alt+s", self.toggle_hotkey)
        keyboard.add_hotkey("ctrl+alt+r", lambda: self.commands.put("reset"))

    def set_timer_hotkey(self):
        # Avoid also firing when Shift+Ctrl+Alt+T is pressed.
        if not keyboard.is_pressed("shift"):
            self.commands.put("set_timer")

    def toggle_hotkey(self):
        # Avoid also firing when Shift+Ctrl+Alt+S is pressed.
        if not keyboard.is_pressed("shift"):
            self.commands.put("toggle")

    def periodic(self):
        try:
            self.process_commands()
            self.update_timer()
            self.send_state()
            self.heartbeat()
        except Exception as exc:
            log(f"Periodic error: {exc}")
        self.root.after(100, self.periodic)

    def heartbeat(self):
        now = time.monotonic()
        if now - self.last_heartbeat >= 30:
            self.last_heartbeat = now
            log(f"Alive in {self.state['mode']} mode")

    def process_commands(self):
        while True:
            try:
                command = self.commands.get_nowait()
            except queue.Empty:
                break

            if command == "clock":
                self.state["mode"] = "clock"
            elif command == "stopwatch":
                self.state["mode"] = "stopwatch"
            elif command == "timer":
                self.state["mode"] = "timer"
            elif command == "uptime":
                self.state["mode"] = "uptime"
            elif command == "set_timer":
                self.show_timer_window()
            elif command == "toggle":
                self.toggle_active()
            elif command == "reset":
                self.reset_active()

    def toggle_active(self):
        if self.state["mode"] == "timer":
            self.toggle_timer()
        else:
            self.state["mode"] = "stopwatch"
            self.toggle_stopwatch()

    def toggle_stopwatch(self):
        now = time.monotonic()
        if self.state["sw_running"]:
            self.state["sw_elapsed"] += now - self.state["sw_start"]
            self.state["sw_running"] = False
        else:
            self.state["sw_start"] = now
            self.state["sw_running"] = True

    def toggle_timer(self):
        self.close_time_up_window()
        if self.state["timer_duration"] <= 0:
            self.show_timer_window()
            return

        now = time.monotonic()
        if self.state["timer_running"]:
            self.state["timer_remaining"] = max(0, self.state["timer_end"] - now)
            self.state["timer_running"] = False
        else:
            if self.state["timer_remaining"] <= 0:
                self.state["timer_remaining"] = self.state["timer_duration"]
            self.state["timer_end"] = now + self.state["timer_remaining"]
            self.state["timer_running"] = True
        self.state["mode"] = "timer"

    def reset_active(self):
        self.close_time_up_window()
        if self.state["mode"] == "timer":
            self.state["timer_running"] = False
            self.state["timer_remaining"] = self.state["timer_duration"]
        else:
            self.state["mode"] = "stopwatch"
            self.state["sw_running"] = False
            self.state["sw_elapsed"] = 0

    def update_timer(self):
        if self.state["timer_running"]:
            remaining = self.state["timer_end"] - time.monotonic()
            if remaining <= 0:
                self.state["timer_remaining"] = 0
                self.state["timer_running"] = False
                self.show_time_up_window()

    def show_timer_window(self):
        if self.timer_window is not None and self.timer_window.winfo_exists():
            self.timer_window.lift()
            self.timer_window.focus_force()
            return

        win = tk.Toplevel(self.root)
        self.timer_window = win
        win.title("Set Timer")
        win.resizable(False, False)
        win.geometry("260x160")

        tk.Label(win, text="Timer duration (MM:SS):").pack(pady=(10, 5))
        entry = tk.Entry(win, width=10, font=("Arial", 16))
        entry.pack()
        entry.insert(0, "05:00")
        entry.select_range(0, tk.END)

        error = tk.Label(win, text="", fg="red")
        error.pack(pady=5)

        def start_timer():
            text = entry.get().strip()
            match = re.fullmatch(r"(\d{1,2}):([0-5]\d)", text)
            if not match:
                error.config(text="Use MM:SS, for example 05:30")
                return

            minutes = int(match.group(1))
            seconds = int(match.group(2))
            duration = minutes * 60 + seconds
            if duration <= 0:
                error.config(text="Duration must be greater than zero")
                return

            self.state["timer_duration"] = duration
            self.state["timer_remaining"] = duration
            self.state["timer_end"] = time.monotonic() + duration
            self.state["timer_running"] = True
            self.state["mode"] = "timer"
            self.close_time_up_window()
            win.destroy()
            self.timer_window = None

        def cancel():
            win.destroy()
            self.timer_window = None

        tk.Button(win, text="Start", command=start_timer).pack(pady=5)
        tk.Button(win, text="Cancel", command=cancel).pack()
        win.protocol("WM_DELETE_WINDOW", cancel)
        entry.bind("<Return>", lambda event: start_timer())

        win.lift()
        win.focus_force()
        entry.focus_set()

    def show_time_up_window(self):
        if self.time_up_window is not None and self.time_up_window.winfo_exists():
            self.time_up_window.lift()
            self.time_up_window.focus_force()
            return

        win = tk.Toplevel(self.root)
        self.time_up_window = win
        win.title("Timer finished")
        win.resizable(False, False)
        win.geometry("280x120")
        win.attributes("-topmost", True)

        tk.Label(
            win,
            text="Time is up !",
            font=("Arial", 20, "bold"),
            fg="red",
        ).pack(expand=True, pady=20)
        tk.Button(win, text="Close", command=self.close_time_up_window).pack(pady=(0, 10))
        win.protocol("WM_DELETE_WINDOW", self.close_time_up_window)
        win.lift()
        win.focus_force()

    def close_time_up_window(self):
        if self.time_up_window is not None:
            self.time_up_window.destroy()
            self.time_up_window = None

    def current_stopwatch(self):
        if self.state["sw_running"]:
            return self.state["sw_elapsed"] + (time.monotonic() - self.state["sw_start"])
        return self.state["sw_elapsed"]

    def current_timer(self):
        if self.state["timer_running"]:
            return max(0, self.state["timer_end"] - time.monotonic())
        return self.state["timer_remaining"]

    def make_message(self):
        mode = self.state["mode"]

        if mode == "clock":
            now = datetime.now()
            value = now.hour * 100 + now.minute
            prefix = "C"
        elif mode == "stopwatch":
            elapsed = int(self.current_stopwatch())
            minutes = (elapsed // 60) % 100
            seconds = elapsed % 60
            value = minutes * 100 + seconds
            prefix = "S"
        elif mode == "timer":
            remaining = int(math.ceil(self.current_timer()))
            minutes = (remaining // 60) % 100
            seconds = remaining % 60
            value = minutes * 100 + seconds
            prefix = "T"
        else:  # Uptime mode: Arduino calculates uptime locally.
            value = 0
            prefix = "U"

        return f"{prefix},{value:04d}\n".encode("ascii")

    def ensure_serial(self):
        if self.ser is not None:
            return True
        if time.monotonic() < self.next_connect:
            return False

        try:
            self.ser = serial.Serial(PORT, 9600, timeout=1, write_timeout=1)
            # Send immediately; retries handle the Arduino restart.
            return True
        except (serial.SerialException, OSError) as exc:
            print(f"Could not open {PORT}: {exc}")
            log(f"Could not open {PORT}: {exc}")
            self.next_connect = time.monotonic() + 1
            return False

    def send_state(self):
        now = time.monotonic()
        if now - self.last_send < 0.2:
            return
        self.last_send = now

        if not self.ensure_serial():
            return

        try:
            self.ser.write(self.make_message())
            self.ser.flush()
        except (serial.SerialException, OSError) as exc:
            print(f"Serial error: {exc}")
            log(f"Serial error: {exc}")
            try:
                self.ser.close()
            except (serial.SerialException, OSError):
                pass
            self.ser = None
            self.next_connect = time.monotonic() + 1

    def run(self):
        self.root.mainloop()


def main():
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    except (ValueError, OSError):
        pass

    root = tk.Tk()
    app = ClockApp(root)

    print("PC clock controller started.")
    print("Hotkeys: Shift+Ctrl+Alt+C/S/T/U, Ctrl+Alt+T/S/R")
    log("Controller started")

    try:
        app.run()
    except Exception as exc:
        log(f"Fatal error: {exc}")
        raise
    finally:
        log("Controller stopped")
        keyboard.unhook_all()
        if app.ser is not None:
            app.ser.close()
        root.destroy()


if __name__ == "__main__":
    main()
