#!/usr/bin/env python3
# Audient EVO Control GUI for Linux
# Built on top of the evo_raw kernel module and EVOController backend by vanzaho

# Credits & Acknowledgments
# - **[vanzaho/audient-evo-py](https://github.com/vanzaho/audient-evo-py)** — 
# Special thanks to **vanzaho** for reverse-engineering the Audient EVO USB protocol and creating the `evo_raw` kernel module and `EVOController` Python backend that makes this GUI possible.

import sys
import os
import time
import json
import subprocess
import numpy as np
import sounddevice as sd
from tkinter import filedialog
import customtkinter as ctk
from evo.controller import EVOController
from evo.devices import EVO4, EVO8

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

APP_VERSION = "v1.0.0"

# Colors matching the EVO hardware LEDs
LED_OFF = "#2b2b2b"
LED_TEXT_OFF = "#888888"
LED_ACTIVE_GREEN = "#2ecc71"
LED_ACTIVE_AMBER = "#f39c12"
LED_TEXT_ON = "#111111"


def detect_device_spec():
    """Auto-detect connected EVO 8 or EVO 4, or honor --demo flags."""
    if "--demo-evo8" in sys.argv:
        return EVO8, False
    if "--demo-evo4" in sys.argv:
        return EVO4, False
    if os.path.exists(EVO8.dev_path):
        return EVO8, True
    if os.path.exists(EVO4.dev_path):
        return EVO4, True
    return EVO4, False


class EvoControlApp(ctk.CTk):
    def __init__(self):
        super().__init__(className="evo4-control")

        self.spec, hw_present = detect_device_spec()
        self.is_evo8 = (self.spec.name == "evo8")

        self.title(f"{self.spec.display_name} Control")
        self.geometry("1060x540" if self.is_evo8 else "780x530")
        self.resizable(False, False)

        # Initialize EVO Controller
        self.ctrl = None
        self.connected = False
        if hw_present:
            try:
                self.ctrl = EVOController(self.spec)
                self.ctrl.get_volume(0)
                self.connected = True
            except Exception as e:
                print(f"Could not connect to {self.spec.display_name}: {e}")

        self.last_user_interaction = 0
        self.prev_hw = {}
        self.active_target = "volume"
        self.peaks_db = [-60.0] * (self.spec.num_inputs + 2)
        self.audio_stream = None

        # --- TOP HEADER & CLICKABLE HARDWARE LED BAR ---
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", padx=20, pady=(15, 8))

        ctk.CTkLabel(
            top_bar,
            text=f"AUDIENT {self.spec.display_name.upper()}",
            font=("Sans", 20, "bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            top_bar,
            text=APP_VERSION,
            font=("Sans", 11, "bold"),
            text_color="#888888",
        ).pack(side="left", padx=(8, 0), pady=(6, 0))

        led_frame = ctk.CTkFrame(top_bar, fg_color="#1a1a1a", corner_radius=20)
        led_frame.pack(side="right", padx=5)

        self.leds = {}
        for i in range(1, self.spec.num_inputs + 1):
            key = f"input{i}"
            self.leds[key] = self.create_led_button(led_frame, str(i), key)
        self.leds["mixer"] = self.create_led_button(led_frame, "MIXER", "mixer")
        self.leds["volume"] = self.create_led_button(led_frame, "MAIN VOL", "volume")

        # --- MAIN DYNAMIC MIXER CONTAINER ---
        strips_frame = ctk.CTkFrame(self, fg_color="transparent")
        strips_frame.pack(fill="both", expand=True, padx=16, pady=5)

        # Input Strips (2 for EVO 4, 4 for EVO 8)
        self.input_widgets = {}
        for i in range(1, self.spec.num_inputs + 1):
            target = f"input{i}"
            self.input_widgets[target] = self.create_input_strip(
                strips_frame, f"MIC / LINE {i}", target, col=i - 1
            )

        # Mixer Column (Loopback / Artist Mix)
        mixer_col = self.spec.num_inputs
        self.create_loopback_strip(strips_frame, col=mixer_col)

        # Master / Output Column
        master_col = self.spec.num_inputs + 1
        self.create_master_strip(strips_frame, col=master_col)

        total_cols = self.spec.num_inputs + 2
        strips_frame.grid_columnconfigure(tuple(range(total_cols)), weight=1, uniform="col")

        # --- BOTTOM PRESET, STEREO LINK & CONNECTION BAR ---
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="x", padx=20, pady=(5, 2))

        ctk.CTkButton(bottom_frame, text="Save Preset", width=100, command=self.save_preset).pack(side="left", padx=4)
        ctk.CTkButton(bottom_frame, text="Load Preset", width=100, fg_color="#3a3a3a", command=self.load_preset).pack(side="left", padx=4)
        ctk.CTkButton(bottom_frame, text="Load Default", width=100, fg_color="#3a3a3a", command=self.load_default_preset).pack(side="left", padx=4)

        # Stereo Link Switch(es): Link 1+2 (and Link 3+4 on EVO 8)
        self.link_vars = {
            "1+2": ctk.BooleanVar(value=False),
            "3+4": ctk.BooleanVar(value=False),
        }
        ctk.CTkSwitch(
            bottom_frame,
            text="Link 1+2",
            variable=self.link_vars["1+2"],
            progress_color="#f39c12",
            font=("Sans", 12, "bold"),
            command=lambda: self.on_stereo_link_toggle("1+2", 1, 2),
        ).pack(side="left", padx=12)

        if self.is_evo8:
            ctk.CTkSwitch(
                bottom_frame,
                text="Link 3+4",
                variable=self.link_vars["3+4"],
                progress_color="#f39c12",
                font=("Sans", 12, "bold"),
                command=lambda: self.on_stereo_link_toggle("3+4", 3, 4),
            ).pack(side="left", padx=8)

        # Permanent Hardware Connection Label
        conn_text = f"● Connected ({self.spec.display_name})" if self.connected else f"● {self.spec.display_name} Not Found"
        self.conn_label = ctk.CTkLabel(
            bottom_frame,
            text=conn_text,
            font=("Sans", 12, "bold"),
            text_color="#2ecc71" if self.connected else "#ff5555",
        )
        self.conn_label.pack(side="right", padx=8)

        # --- SECOND LINE: PRESET / ACTION STATUS BAR ---
        preset_status_frame = ctk.CTkFrame(self, fg_color="transparent")
        preset_status_frame.pack(fill="x", padx=24, pady=(0, 12))

        is_demo = any(flag in sys.argv for flag in ("--demo-evo4", "--demo-evo8"))
        default_status = f"Demo Mode ({self.spec.display_name} Preview)" if is_demo else "Active Preset: None"

        self.status_label = ctk.CTkLabel(
            preset_status_frame,
            text=default_status,
            font=("Sans", 11),
            text_color="#f39c12" if is_demo else "#999999",
        )
        self.status_label.pack(side="left")

        # Demo Preview Switcher Buttons (Right side of status line)
        if is_demo:
            ctk.CTkButton(
                preset_status_frame,
                text="Exit Demo",
                width=90,
                height=24,
                font=("Sans", 11, "bold"),
                fg_color="#e63946",
                hover_color="#c1121f",
                command=lambda: self.relaunch_mode([]),
            ).pack(side="right", padx=4)

        next_demo_flag = "--demo-evo4" if self.is_evo8 else "--demo-evo8"
        next_demo_label = "Demo EVO 4" if self.is_evo8 else "Demo EVO 8"
        ctk.CTkButton(
            preset_status_frame,
            text=next_demo_label,
            width=95,
            height=24,
            font=("Sans", 11),
            fg_color="#333333",
            hover_color="#4a4a4a",
            command=lambda: self.relaunch_mode([next_demo_flag]),
        ).pack(side="right", padx=4)

        # Bind Mouse Wheel (hover-scroll) and Arrow Keys
        self.bind_all("<Button-4>", lambda e: self.on_scroll(e, 1))
        self.bind_all("<Button-5>", lambda e: self.on_scroll(e, -1))
        self.bind_all("<MouseWheel>", lambda e: self.on_scroll(e, 1 if e.delta > 0 else -1))
        self.bind_all("<Up>", lambda e: self.nudge_active(1))
        self.bind_all("<Down>", lambda e: self.nudge_active(-1))

        # Start Hardware Sync & Metering Loops
        self.sync_from_hardware(force=True)
        self.select_target("volume")
        self.start_audio_metering()
        self.poll_hardware()
        self.update_meters()

    def create_led_button(self, parent, text, target_key):
        btn = ctk.CTkButton(
            parent,
            text=text,
            font=("Sans", 11, "bold"),
            fg_color=LED_OFF,
            text_color=LED_TEXT_OFF,
            hover_color="#3d3d3d",
            corner_radius=14,
            height=28,
            width=38 if len(text) == 1 else 90,
            command=lambda: self.select_target(target_key),
        )
        btn.pack(side="left", padx=4, pady=5)
        return btn

    def get_linked_pair(self, target):
        """Returns [target] if unlinked, or ['input1', 'input2'] / ['input3', 'input4'] if linked."""
        if target in ("input1", "input2") and self.link_vars["1+2"].get():
            return ["input1", "input2"]
        if target in ("input3", "input4") and self.link_vars["3+4"].get():
            return ["input3", "input4"]
        return [target]

    def select_target(self, active_key):
        """Activates the chosen LED pill (or both pills in a linked stereo pair)."""
        self.active_target = active_key
        lit_keys = set(self.get_linked_pair(active_key)) if active_key.startswith("input") else {active_key}

        for key, btn in self.leds.items():
            if key in lit_keys:
                color = LED_ACTIVE_AMBER if key.startswith("input") else LED_ACTIVE_GREEN
                hover = "#d68910" if key.startswith("input") else "#27ae60"
                btn.configure(fg_color=color, hover_color=hover, text_color=LED_TEXT_ON)
            else:
                btn.configure(fg_color=LED_OFF, hover_color="#3d3d3d", text_color=LED_TEXT_OFF)

    def on_scroll(self, event, step):
        """Scrolls whichever slider the mouse is hovering over, or nudges the active pill."""
        w = event.widget
        while w is not None:
            if isinstance(w, ctk.CTkSlider):
                min_val = w.cget("from_")
                max_val = w.cget("to")
                delta = step * 2 if (max_val - min_val) >= 90 else step
                new_val = max(min_val, min(max_val, w.get() + delta))
                w.set(new_val)
                cmd = w.cget("command")
                if cmd:
                    cmd(new_val)
                return
            w = w.master
        self.nudge_active(step)

    def nudge_active(self, step):
        """Adjusts the currently selected LED channel using arrow keys or background scroll."""
        g_min, g_max = int(self.spec.gain_db_min), int(self.spec.gain_db_max)
        if self.active_target in self.input_widgets:
            w = self.input_widgets[self.active_target]
            new_val = max(g_min, min(g_max, w["gain_slider"].get() + step))
            w["gain_slider"].set(new_val)
            w["on_gain"](new_val)
        elif self.active_target == "mixer":
            new_val = max(-60, min(6, self.lb_daw_slider.get() + step))
            self.lb_daw_slider.set(new_val)
            self.on_loopback_daw(new_val)
        elif self.active_target == "volume":
            new_val = max(-96, min(0, self.vol1_slider.get() + (step * 2)))
            self.vol1_slider.set(new_val)
            self.on_volume_change(0, new_val)

    def on_stereo_link_toggle(self, pair_key, ch_a, ch_b):
        """Matches ch_b Gain & Mute to ch_a (keeping +48V independent) and pans Mixer L/R."""
        self.last_user_interaction = time.time()
        linked = self.link_vars[pair_key].get()
        t_a, t_b = f"input{ch_a}", f"input{ch_b}"
        w_a, w_b = self.input_widgets[t_a], self.input_widgets[t_b]

        if linked:
            g_a = int(round(w_a["gain_slider"].get()))
            m_a = w_a["mute_var"].get()

            for ch_name, w in [(t_a, w_a), (t_b, w_b)]:
                w["gain_slider"].set(g_a)
                w["gain_label"].configure(text=f"Gain: {g_a} dB")
                w["mute_var"].set(m_a)
                if self.connected:
                    self.ctrl.set_gain(ch_name, float(g_a))
                    self.ctrl.set_mute(ch_name, m_a)

            if self.prev_hw:
                self.prev_hw[t_a]["g"] = g_a
                self.prev_hw[t_a]["m"] = m_a
                self.prev_hw[t_b]["g"] = g_a
                self.prev_hw[t_b]["m"] = m_a

            lb_a = self.lb_mic_sliders[ch_a].get()
            self.lb_mic_sliders[ch_b].set(lb_a)
            self.on_loopback_mic(ch_a, lb_a)
            self.select_target(t_a)
            self.status_label.configure(text=f"{pair_key} Linked (Stereo L/R)", text_color="#f39c12")
        else:
            self.on_loopback_mic(ch_a, self.lb_mic_sliders[ch_a].get())
            self.on_loopback_mic(ch_b, self.lb_mic_sliders[ch_b].get())
            self.select_target(self.active_target)
            self.status_label.configure(text=f"{pair_key} Unlinked (Mono)", text_color="#2ecc71")

    def create_input_strip(self, parent, title, target, col):
        frame = ctk.CTkFrame(parent, corner_radius=12)
        frame.grid(row=0, column=col, padx=6, pady=5, sticky="nsew")

        ctk.CTkLabel(frame, text=title, font=("Sans", 13, "bold")).pack(pady=(12, 4))

        # Live Peak Meter Bar
        meter_bar = ctk.CTkProgressBar(frame, height=8, corner_radius=4, progress_color="#2ecc71")
        meter_bar.set(0)
        meter_bar.pack(fill="x", padx=14, pady=(2, 2))

        meter_label = ctk.CTkLabel(frame, text="-inf dB", font=("Sans", 10), text_color="#888888")
        meter_label.pack(pady=(0, 6))

        # Dynamic Gain Range (-8..50 for EVO 4, 0..58 for EVO 8)
        g_min = int(self.spec.gain_db_min)
        g_max = int(self.spec.gain_db_max)
        gain_label = ctk.CTkLabel(frame, text=f"Gain: {max(0, g_min)} dB")
        gain_label.pack()

        def on_gain(val):
            self.last_user_interaction = time.time()
            self.select_target(target)
            db = int(round(val))
            for t_name in self.get_linked_pair(target):
                w = self.input_widgets[t_name]
                w["gain_slider"].set(db)
                w["gain_label"].configure(text=f"Gain: {db} dB")
                if self.connected:
                    self.ctrl.set_gain(t_name, float(db))
                if self.prev_hw and t_name in self.prev_hw:
                    self.prev_hw[t_name]["g"] = db

        gain_slider = ctk.CTkSlider(
            frame, from_=g_min, to=g_max, number_of_steps=(g_max - g_min), command=on_gain
        )
        gain_slider.pack(padx=12, pady=(2, 16))

        # +48V Phantom Power Switch (Always independent per channel)
        phantom_var = ctk.BooleanVar(value=False)

        def on_phantom():
            self.last_user_interaction = time.time()
            self.select_target(target)
            state = bool(phantom_var.get())
            if self.connected:
                self.ctrl.set_phantom(target, state)
            if self.prev_hw and target in self.prev_hw:
                self.prev_hw[target]["p"] = state

        ctk.CTkSwitch(
            frame,
            text="+48V Phantom",
            variable=phantom_var,
            progress_color="#e63946",
            command=on_phantom,
        ).pack(pady=8)

        # Input Mute Toggle (Follows Stereo Link)
        mute_var = ctk.BooleanVar(value=False)

        def on_in_mute():
            self.last_user_interaction = time.time()
            self.select_target(target)
            state = bool(mute_var.get())
            for t_name in self.get_linked_pair(target):
                w = self.input_widgets[t_name]
                w["mute_var"].set(state)
                if self.connected:
                    self.ctrl.set_mute(t_name, state)
                if self.prev_hw and t_name in self.prev_hw:
                    self.prev_hw[t_name]["m"] = state

        ctk.CTkSwitch(
            frame,
            text="Mute Input",
            variable=mute_var,
            progress_color="#f39c12",
            command=on_in_mute,
        ).pack(pady=8)

        return {
            "gain_label": gain_label,
            "gain_slider": gain_slider,
            "phantom_var": phantom_var,
            "mute_var": mute_var,
            "on_gain": on_gain,
            "meter_bar": meter_bar,
            "meter_label": meter_label,
        }

    def create_loopback_strip(self, parent, col):
        frame = ctk.CTkFrame(parent, corner_radius=12)
        frame.grid(row=0, column=col, padx=6, pady=5, sticky="nsew")

        title = "ARTIST / LOOPBACK" if self.is_evo8 else "LOOPBACK MIXER"
        ctk.CTkLabel(frame, text=title, font=("Sans", 13, "bold")).pack(pady=(12, 4))

        # EVO 8 has 2 stereo mix output buses (0=Out 1+2, 1=Out 3+4)
        self.mix_bus_var = ctk.StringVar(value="Out 1+2")
        if self.is_evo8:
            bus_seg = ctk.CTkSegmentedButton(
                frame,
                values=["Out 1+2", "Out 3+4"],
                variable=self.mix_bus_var,
                height=24,
            )
            bus_seg.pack(padx=12, pady=(2, 6))

        self.lb_mic_labels = {}
        self.lb_mic_sliders = {}

        for i in range(1, self.spec.num_inputs + 1):
            lbl = ctk.CTkLabel(frame, text=f"Mic {i} Send: Off", font=("Sans", 11 if self.is_evo8 else 12))
            lbl.pack()
            sld = ctk.CTkSlider(
                frame,
                from_=-60,
                to=6,
                number_of_steps=66,
                height=14 if self.is_evo8 else 16,
                command=lambda v, idx=i: self.on_loopback_mic(idx, v),
            )
            sld.set(-60)
            sld.pack(padx=12, pady=(1, 5 if self.is_evo8 else 10))
            self.lb_mic_labels[i] = lbl
            self.lb_mic_sliders[i] = sld

        # PC Audio (OUT 1+2) Loopback Send
        self.lb_daw_label = ctk.CTkLabel(frame, text="PC Audio: 0 dB", font=("Sans", 11 if self.is_evo8 else 12))
        self.lb_daw_label.pack()
        self.lb_daw_slider = ctk.CTkSlider(
            frame,
            from_=-60,
            to=6,
            number_of_steps=66,
            height=14 if self.is_evo8 else 16,
            command=self.on_loopback_daw,
        )
        self.lb_daw_slider.set(0)
        self.lb_daw_slider.pack(padx=12, pady=(1, 8))

    def create_master_strip(self, parent, col):
        frame = ctk.CTkFrame(parent, corner_radius=12)
        frame.grid(row=0, column=col, padx=6, pady=5, sticky="nsew")

        ctk.CTkLabel(frame, text="MASTER / OUTPUT", font=("Sans", 13, "bold")).pack(pady=(12, 4))

        # Stereo Output Peak Meter Bars (L & R)
        self.out_meter_l = ctk.CTkProgressBar(frame, height=6, corner_radius=3, progress_color="#2ecc71")
        self.out_meter_l.set(0)
        self.out_meter_l.pack(fill="x", padx=14, pady=(2, 2))

        self.out_meter_r = ctk.CTkProgressBar(frame, height=6, corner_radius=3, progress_color="#2ecc71")
        self.out_meter_r.set(0)
        self.out_meter_r.pack(fill="x", padx=14, pady=(0, 2))

        self.out_meter_label = ctk.CTkLabel(frame, text="-inf dB", font=("Sans", 10), text_color="#888888")
        self.out_meter_label.pack(pady=(0, 4))

        # EVO 4 has EU56 Direct Monitor Blend; EVO 8 has Dual Output Pairs (Out 1+2 and Out 3+4)
        if self.spec.has_monitor:
            self.mon_label = ctk.CTkLabel(frame, text="Monitor Mix: 50%")
            self.mon_label.pack()
            self.mon_slider = ctk.CTkSlider(
                frame, from_=0, to=100, number_of_steps=100, command=self.on_monitor_change
            )
            self.mon_slider.pack(padx=12, pady=(2, 12))

        # Main Output 1+2 Volume
        vol1_title = "Out 1+2 Vol" if self.is_evo8 else "Main Volume"
        self.vol1_label = ctk.CTkLabel(frame, text=f"{vol1_title}: -20 dB")
        self.vol1_label.pack()
        self.vol1_slider = ctk.CTkSlider(
            frame, from_=-96, to=0, number_of_steps=96, command=lambda v: self.on_volume_change(0, v)
        )
        self.vol1_slider.pack(padx=12, pady=(2, 12))

        # Secondary Output 3+4 Volume (EVO 8 only)
        if self.is_evo8:
            self.vol2_label = ctk.CTkLabel(frame, text="Out 3+4 Vol: -20 dB")
            self.vol2_label.pack()
            self.vol2_slider = ctk.CTkSlider(
                frame, from_=-96, to=0, number_of_steps=96, command=lambda v: self.on_volume_change(1, v)
            )
            self.vol2_slider.pack(padx=12, pady=(2, 12))

        # Output Mute Toggle
        self.out_mute_var = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(
            frame,
            text="Mute Output",
            variable=self.out_mute_var,
            command=self.on_mute_change,
        ).pack(pady=8)

    def _current_mix_bus(self):
        return 1 if (self.is_evo8 and self.mix_bus_var.get() == "Out 3+4") else 0

    def on_loopback_mic(self, mic_num, val):
        self.last_user_interaction = time.time()
        self.select_target("mixer")
        db = int(round(val))
        send_db = -128.0 if db <= -60 else float(db)
        text = "Off" if db <= -60 else f"{db} dB"
        bus = self._current_mix_bus()

        pair_key = "1+2" if mic_num in (1, 2) else "3+4"
        if self.link_vars[pair_key].get():
            ch_l = 1 if pair_key == "1+2" else 3
            ch_r = ch_l + 1
            self.lb_mic_sliders[ch_l].set(db)
            self.lb_mic_sliders[ch_r].set(db)
            self.lb_mic_labels[ch_l].configure(text=f"Mic {ch_l} (L): {text}")
            self.lb_mic_labels[ch_r].configure(text=f"Mic {ch_r} (R): {text}")
            if self.connected:
                self.ctrl.set_mixer_input(ch_l, send_db, pan=-100.0, mix_output=bus)
                self.ctrl.set_mixer_input(ch_r, send_db, pan=100.0, mix_output=bus)
        else:
            self.lb_mic_labels[mic_num].configure(text=f"Mic {mic_num} Send: {text}")
            if self.connected:
                self.ctrl.set_mixer_input(mic_num, send_db, pan=0.0, mix_output=bus)

    def on_loopback_daw(self, val):
        self.last_user_interaction = time.time()
        self.select_target("mixer")
        db = int(round(val))
        send_db = -128.0 if db <= -60 else float(db)
        text = "Off" if db <= -60 else f"{db} dB"
        self.lb_daw_label.configure(text=f"PC Audio: {text}")
        if self.connected:
            self.ctrl.set_mixer_output(send_db, mix_output=self._current_mix_bus())

    def on_monitor_change(self, val):
        self.last_user_interaction = time.time()
        self.select_target("volume")
        pct = int(round(val))
        self.mon_label.configure(text=f"Monitor Mix: {pct}%")
        if self.connected and self.spec.has_monitor:
            self.ctrl.set_monitor(pct)

    def on_volume_change(self, output_pair, val):
        self.last_user_interaction = time.time()
        self.select_target("volume")
        db = int(round(val))
        if output_pair == 0:
            title = "Out 1+2 Vol" if self.is_evo8 else "Main Volume"
            self.vol1_label.configure(text=f"{title}: {db} dB")
        else:
            self.vol2_label.configure(text=f"Out 3+4 Vol: {db} dB")
        if self.connected:
            self.ctrl.set_volume(float(db), output_pair=output_pair)

    def on_mute_change(self):
        self.last_user_interaction = time.time()
        self.select_target("volume")
        if self.connected:
            self.ctrl.set_mute("output", self.out_mute_var.get())

    def sync_from_hardware(self, force=False):
        # Skip live hardware checks while in offline Demo mode
        if any(flag in sys.argv for flag in ("--demo-evo4", "--demo-evo8")):
            return

        dev_exists = os.path.exists(self.spec.dev_path)

        # 1. Handle USB disconnection cleanly
        if not dev_exists:
            if self.connected:
                self.connected = False
                self.ctrl = None
                self.prev_hw = {}
                self.conn_label.configure(
                    text=f"● Disconnected ({self.spec.display_name})",
                    text_color="#ff5555",
                )
                self.status_label.configure(
                    text="Device unplugged — waiting for reconnect...",
                    text_color="#f39c12",
                )
                # Stop audio meter stream cleanly so it can restart on reconnect
                if self.audio_stream is not None:
                    try:
                        self.audio_stream.stop()
                        self.audio_stream.close()
                    except Exception:
                        pass
                    self.audio_stream = None
                    self.peaks_db = [-60.0] * (self.spec.num_inputs + 2)
            return

        # 2. Handle USB reconnection automatically
        if not self.connected and dev_exists:
            try:
                self.ctrl = EVOController(self.spec)
                self.ctrl.get_volume(0)
                self.connected = True
                force = True
                self.conn_label.configure(
                    text=f"● Connected ({self.spec.display_name})",
                    text_color="#2ecc71",
                )
                self.status_label.configure(
                    text=f"Reconnected to {self.spec.display_name}",
                    text_color="#2ecc71",
                )
                # Give PipeWire 1 second to register the audio device, then restart meters
                self.after(1000, self.start_audio_metering)
            except Exception:
                return

        if not force and (time.time() - self.last_user_interaction < 1.0):
            return

        try:
            vol1 = int(round(self.ctrl.get_volume(0)))
            vol2 = int(round(self.ctrl.get_volume(1))) if self.is_evo8 else vol1
            mon = int(round(self.ctrl.get_monitor())) if self.spec.has_monitor else 50
            out_mute = bool(self.ctrl.get_mute("output"))

            inputs_now = {}
            for i in range(1, self.spec.num_inputs + 1):
                t = f"input{i}"
                inputs_now[t] = {
                    "g": int(round(self.ctrl.get_gain(t))),
                    "p": bool(self.ctrl.get_phantom(t)),
                    "m": bool(self.ctrl.get_mute(t)),
                }

            # Mirror hardware knob/mute changes across linked stereo pairs
            if self.prev_hw:
                for pair_key, (a, b) in [("1+2", (1, 2)), ("3+4", (3, 4))]:
                    if b <= self.spec.num_inputs and self.link_vars[pair_key].get():
                        ta, tb = f"input{a}", f"input{b}"
                        if (inputs_now[ta]["g"], inputs_now[ta]["m"]) != (self.prev_hw[ta]["g"], self.prev_hw[ta]["m"]):
                            inputs_now[tb]["g"] = inputs_now[ta]["g"]
                            inputs_now[tb]["m"] = inputs_now[ta]["m"]
                            self.ctrl.set_gain(tb, float(inputs_now[ta]["g"]))
                            self.ctrl.set_mute(tb, inputs_now[ta]["m"])
                        elif (inputs_now[tb]["g"], inputs_now[tb]["m"]) != (self.prev_hw[tb]["g"], self.prev_hw[tb]["m"]):
                            inputs_now[ta]["g"] = inputs_now[tb]["g"]
                            inputs_now[ta]["m"] = inputs_now[tb]["m"]
                            self.ctrl.set_gain(ta, float(inputs_now[tb]["g"]))
                            self.ctrl.set_mute(ta, inputs_now[tb]["m"])

                # Highlight active LED pill if physical dial/button changed a parameter
                for i in range(1, self.spec.num_inputs + 1):
                    t = f"input{i}"
                    if inputs_now[t] != self.prev_hw.get(t):
                        self.select_target(t)
                        break
                else:
                    if (vol1, vol2, mon, out_mute) != (
                        self.prev_hw.get("vol1"), self.prev_hw.get("vol2"),
                        self.prev_hw.get("mon"), self.prev_hw.get("out_mute"),
                    ):
                        self.select_target("volume")

            self.prev_hw = {"vol1": vol1, "vol2": vol2, "mon": mon, "out_mute": out_mute, **inputs_now}

            # Update Master UI
            vol1_title = "Out 1+2 Vol" if self.is_evo8 else "Main Volume"
            self.vol1_slider.set(max(-96, min(0, vol1)))
            self.vol1_label.configure(text=f"{vol1_title}: {vol1} dB")

            if self.is_evo8:
                self.vol2_slider.set(max(-96, min(0, vol2)))
                self.vol2_label.configure(text=f"Out 3+4 Vol: {vol2} dB")

            if self.spec.has_monitor:
                self.mon_slider.set(max(0, min(100, mon)))
                self.mon_label.configure(text=f"Monitor Mix: {mon}%")

            self.out_mute_var.set(out_mute)

            # Update Input Strips UI
            g_min, g_max = int(self.spec.gain_db_min), int(self.spec.gain_db_max)
            for t, st in inputs_now.items():
                w = self.input_widgets[t]
                w["gain_slider"].set(max(g_min, min(g_max, st["g"])))
                w["gain_label"].configure(text=f"Gain: {st['g']} dB")
                w["phantom_var"].set(st["p"])
                w["mute_var"].set(st["m"])

        except Exception:
            # Suppress transient read errors during mid-unplug
            pass

    def poll_hardware(self):
        self.sync_from_hardware(force=False)
        self.after(300, self.poll_hardware)

    def start_audio_metering(self):
        """Opens a non-blocking capture stream to read live input and loopback output peaks."""
        num_ch = self.spec.num_inputs + 2

        def audio_callback(indata, frames, time_info, status):
            peaks = np.max(np.abs(indata), axis=0)
            for i in range(min(num_ch, len(peaks))):
                db = max(-60.0, min(0.0, 20.0 * np.log10(peaks[i] + 1e-7)))
                if db > self.peaks_db[i]:
                    self.peaks_db[i] = db
                else:
                    self.peaks_db[i] = max(db, self.peaks_db[i] - 2.5)

        try:
            dev_idx = None
            target_tag = "EVO8" if self.is_evo8 else "EVO4"
            for idx, dev in enumerate(sd.query_devices()):
                if target_tag in dev["name"] and dev["max_input_channels"] >= num_ch:
                    dev_idx = idx
                    break

            if dev_idx is not None:
                self.audio_stream = sd.InputStream(
                    device=dev_idx,
                    channels=num_ch,
                    samplerate=48000,
                    blocksize=1024,
                    callback=audio_callback,
                )
                self.audio_stream.start()
        except Exception as e:
            print(f"Metering unavailable: {e}")

    def update_meters(self):
        """Updates GUI peak level bars at ~20 FPS."""
        def style_bar(bar, label, db):
            norm = max(0.0, min(1.0, (db + 60.0) / 60.0))
            bar.set(norm)
            if db >= -3.0:
                bar.configure(progress_color="#e74c3c")
            elif db >= -12.0:
                bar.configure(progress_color="#f1c40f")
            else:
                bar.configure(progress_color="#2ecc71")
            if label:
                label.configure(text="-inf dB" if db <= -59.5 else f"{db:.1f} dB")

        for i in range(1, self.spec.num_inputs + 1):
            w = self.input_widgets[f"input{i}"]
            style_bar(w["meter_bar"], w["meter_label"], self.peaks_db[i - 1])

        out_l_idx = self.spec.num_inputs
        out_r_idx = self.spec.num_inputs + 1
        out_max = max(self.peaks_db[out_l_idx], self.peaks_db[out_r_idx])
        style_bar(self.out_meter_l, None, self.peaks_db[out_l_idx])
        style_bar(self.out_meter_r, self.out_meter_label, self.peaks_db[out_r_idx])
        self.out_meter_label.configure(text="-inf dB" if out_max <= -59.5 else f"{out_max:.1f} dB")
        self.after(50, self.update_meters)

    def save_preset(self):
        preset_dir = os.path.expanduser("~/evo-gui/presets")
        os.makedirs(preset_dir, exist_ok=True)
        suggested_name = "Default_EVO8.json" if self.is_evo8 else "Default_EVO4.json"
        file_path = filedialog.asksaveasfilename(
            initialdir=preset_dir,
            initialfile=suggested_name,
            title=f"Save {self.spec.display_name} Preset",
            defaultextension=".json",
            filetypes=[("EVO Preset Files", "*.json"), ("All Files", "*.*")],
        )

        if not file_path:
            return

        preset_data = {
            "device": self.spec.name,
            "link_1_2": self.link_vars["1+2"].get(),
            "link_3_4": self.link_vars["3+4"].get(),
            "inputs": {},
            "loopback": {
                "mics": {str(i): int(round(self.lb_mic_sliders[i].get())) for i in range(1, self.spec.num_inputs + 1)},
                "daw": int(round(self.lb_daw_slider.get())),
            },
            "master": {
                "monitor": int(round(self.mon_slider.get())) if self.spec.has_monitor else 50,
                "volume": int(round(self.vol1_slider.get())),
                "volume_3_4": int(round(self.vol2_slider.get())) if self.is_evo8 else -20,
                "mute": self.out_mute_var.get(),
            },
        }

        for i in range(1, self.spec.num_inputs + 1):
            t = f"input{i}"
            w = self.input_widgets[t]
            preset_data["inputs"][t] = {
                "gain": int(round(w["gain_slider"].get())),
                "phantom": w["phantom_var"].get(),
                "mute": w["mute_var"].get(),
            }

        try:
            with open(file_path, "w") as f:
                json.dump(preset_data, f, indent=4)
            self.status_label.configure(text=f"Saved: {os.path.basename(file_path)}", text_color="#2ecc71")
        except Exception as e:
            self.status_label.configure(text=f"Save failed: {e}", text_color="#ff5555")

    def load_preset(self):
        preset_dir = os.path.expanduser("~/evo-gui/presets")
        os.makedirs(preset_dir, exist_ok=True)
        file_path = filedialog.askopenfilename(
            initialdir=preset_dir,
            title=f"Load {self.spec.display_name} Preset",
            filetypes=[("EVO Preset Files", "*.json"), ("All Files", "*.*")],
        )
        if file_path:
            self._apply_preset_file(file_path)

    def load_preset(self):
        preset_dir = os.path.expanduser("~/evo-gui/presets")
        os.makedirs(preset_dir, exist_ok=True)
        file_path = filedialog.askopenfilename(
            initialdir=preset_dir,
            title=f"Load {self.spec.display_name} Preset",
            filetypes=[("EVO Preset Files", "*.json"), ("All Files", "*.*")],
        )
        if file_path:
            self._apply_preset_file(file_path)

    def load_default_preset(self):
        preset_dir = os.path.expanduser("~/evo-gui/presets")
        if self.is_evo8:
            default_path = os.path.join(preset_dir, "Default_EVO8.json")
            missing_msg = "Default_EVO8.json not found!"
        else:
            default_path = os.path.join(preset_dir, "Default_EVO4.json")
            if not os.path.exists(default_path):
                default_path = os.path.join(preset_dir, "Default.json")
            missing_msg = "Default_EVO4.json not found!"

        if not os.path.exists(default_path):
            self.status_label.configure(text=missing_msg, text_color="#ff5555")
            return
        self._apply_preset_file(default_path)

    def relaunch_mode(self, flags):
        """Cleanly closes the audio meter stream and relaunches the GUI in the chosen mode."""
        if self.audio_stream is not None:
            try:
                self.audio_stream.stop()
                self.audio_stream.close()
            except Exception:
                pass
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)] + flags)

    def _apply_preset_file(self, file_path):
        try:
            with open(file_path, "r") as f:
                data = json.load(f)

            self.last_user_interaction = time.time()

            # Support both new multi-device format and earlier EVO 4 preset format
            self.link_vars["1+2"].set(bool(data.get("link_1_2", data.get("stereo_link", False))))
            self.link_vars["3+4"].set(bool(data.get("link_3_4", False)))

            g_min, g_max = int(self.spec.gain_db_min), int(self.spec.gain_db_max)
            inputs_dict = data.get("inputs", data)

            for i in range(1, self.spec.num_inputs + 1):
                t = f"input{i}"
                ch = inputs_dict.get(t, {})
                w = self.input_widgets[t]
                g = max(g_min, min(g_max, int(ch.get("gain", 0))))
                p = bool(ch.get("phantom", False))
                m = bool(ch.get("mute", False))

                w["gain_slider"].set(g)
                w["gain_label"].configure(text=f"Gain: {g} dB")
                w["phantom_var"].set(p)
                w["mute_var"].set(m)

                if self.connected:
                    self.ctrl.set_gain(t, float(g))
                    self.ctrl.set_phantom(t, p)
                    self.ctrl.set_mute(t, m)

            # Apply Loopback Mixer settings
            lb = data.get("loopback", {})
            mics_lb = lb.get("mics", {"1": lb.get("mic1", -60), "2": lb.get("mic2", -60)})
            for i in range(1, self.spec.num_inputs + 1):
                val = max(-60, min(6, int(mics_lb.get(str(i), -60))))
                self.lb_mic_sliders[i].set(val)
                self.on_loopback_mic(i, val)

            lbdaw = max(-60, min(6, int(lb.get("daw", 0))))
            self.lb_daw_slider.set(lbdaw)
            self.on_loopback_daw(lbdaw)

            # Apply Master settings
            mst = data.get("master", {})
            if self.spec.has_monitor:
                mon = max(0, min(100, int(mst.get("monitor", 50))))
                self.mon_slider.set(mon)
                self.mon_label.configure(text=f"Monitor Mix: {mon}%")
                if self.connected:
                    self.ctrl.set_monitor(mon)

            vol1 = max(-96, min(0, int(mst.get("volume", -20))))
            self.on_volume_change(0, vol1)
            self.vol1_slider.set(vol1)

            if self.is_evo8:
                vol2 = max(-96, min(0, int(mst.get("volume_3_4", -20))))
                self.on_volume_change(1, vol2)
                self.vol2_slider.set(vol2)

            out_m = bool(mst.get("mute", False))
            self.out_mute_var.set(out_m)
            if self.connected:
                self.ctrl.set_mute("output", out_m)

            subprocess.run(["evoctl", "save"])
            self.status_label.configure(text=f"Loaded: {os.path.basename(file_path)}", text_color="#2ecc71")

        except Exception as e:
            self.status_label.configure(text=f"Load failed: {e}", text_color="#ff5555")

if __name__ == "__main__":
    app = EvoControlApp()
    app.mainloop()


