#!/usr/bin/python3
# -*- coding: utf-8 -*-
# ******************************************************************************
# Vitalium Wavetable Synth Workstation Widget for Zynthian (V5 800x480)
# Built on zyngui.zynthian_widget_touch.ZynthianTouchWidget
#
# 6 workstation sections + automatic More fallback + ECO CPU tamer:
#   Macro | Osc | Filter | Env | LFO | FX  (+ More)   [ECO]
# ******************************************************************************

import math
import re

from zyngui.zynthian_widget_touch import (
    TouchSection,
    TouchSubpage,
    ZynthianTouchWidget,
    mix_hex,
    set_zctrl_norm,
    zctrl_norm,
    zctrl_set_enum_index,
)

MULTI_INSTANCE = True

SECTION_ACCENTS = {
    "Macro":  "#4dabf7",
    "Osc":    "#cc5de8",
    "Filter": "#ff922b",
    "Env":    "#51cf66",
    "LFO":    "#ffd43b",
    "FX":     "#2ecc9a",
    "More":   "#8b98a8",
}

FILTER_COLS = ("#ff922b", "#38d9a9")


def _norm_key(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name or "").strip().lower()).strip("_")


class zynthian_widget_vitalium(ZynthianTouchWidget):
    """Vitalium wavetable synthesizer workstation widget on ZynthianTouchWidget."""

    MULTI_INSTANCE = True
    SHOW_ENCODER_BADGES = False
    SLIDER_CAP_STYLE = "rect"
    short_bold_cuias = ("arrow_up", "arrow_down")

    def __init__(self, parent):
        super().__init__(parent)
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        self.eco_on = False
        self._eco_backup = {}
        self._drag_kind = None
        self._drag_payload = None
        self.pal.update({
            "bg": "#13171e",
            "panel": "#1e2430",
            "panel_hi": "#2a3242",
            "bevel": "#3c465a",
            "lcd": "#0b0f15",
            "border": "#333d50",
            "border_hi": "#586680",
            "cap": "#3a4456",
            "cap_hi": "#9aa8be",
            "grid": "#1d2430",
            "track": "#12161d",
            "accent": SECTION_ACCENTS["Macro"],
            "text": "#eef3fa",
            "text_sub": "#c0cad8",
            "dim": "#8593a8",
        })
        try:
            self.widget_canvas.configure(bg=self.pal["bg"])
        except Exception:
            pass

    def font(self, size, bold=False):
        return self.fit_font("", 0, size, bold=bold)

    def on_processor_changed(self, processor):
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        self.eco_on = False
        self._eco_backup = {}
        if not processor:
            return
        cdict = getattr(processor, "controllers_dict", None) or {}
        for sym, z in cdict.items():
            if z is None:
                continue
            self._ctrl_by_sym[sym] = z
            ns = _norm_key(sym)
            if ns:
                self._ctrl_by_norm.setdefault(ns, z)
            for attr in ("symbol", "name", "short_name"):
                val = getattr(z, attr, None)
                if val:
                    nk = _norm_key(val)
                    if nk:
                        self._ctrl_by_norm.setdefault(nk, z)

    def _get(self, key):
        if not self.processor:
            return None
        z = self._ctrl_by_sym.get(key)
        if z is not None:
            return z
        return self._ctrl_by_norm.get(_norm_key(key))

    def _norm(self, key, default=0.0):
        z = self._get(key)
        return zctrl_norm(z) if z is not None else default

    def _raw(self, key, default=0.0):
        z = self._get(key)
        if z is None:
            return default
        try:
            return float(z.get_value() if hasattr(z, "get_value") else z.value)
        except Exception:
            return default

    def _sub(self, title, keys):
        ctrls = [self._get(k) for k in keys if self._get(k) is not None]
        return TouchSubpage(title, ctrls[:4]) if ctrls else None

    def build_sections(self):
        if not self._ctrl_by_sym and self.processor:
            self.on_processor_changed(self.processor)

        sections = []

        # 1. MACRO / MASTER / VOICE
        macro_subs = []
        for title, keys in [
            ("Macros", ["macro_control_1", "macro_control_2", "macro_control_3", "macro_control_4"]),
            ("Master", ["volume", "voice_transpose", "voice_tune", "portamento_time"]),
            ("Voice",  ["polyphony", "legato", "oversampling", "velocity_track"]),
            ("Perf",   ["pitch_bend_range", "mod_wheel", "stereo_mode", "stereo_routing"]),
        ]:
            sp = self._sub(title, keys)
            if sp:
                macro_subs.append(sp)
        if macro_subs:
            sections.append(TouchSection("Macro", SECTION_ACCENTS["Macro"], macro_subs))

        # 2. OSC (Oscillator 1..3 x 5 banks + Sample) — exact Vitalium LV2 symbols
        osc_subs = []
        for oi in (1, 2, 3):
            for suf, keys in [
                ("Wave", [f"oscillator_{oi}_switch", f"oscillator_{oi}_level", f"oscillator_{oi}_wave_frame", f"oscillator_{oi}_frequency_morph_amount"]),
                ("Uni",  [f"oscillator_{oi}_unison_voices", f"oscillator_{oi}_unison_detune", f"oscillator_{oi}_stereo_spread", f"oscillator_{oi}_stack_style"]),
                ("Dist", [f"oscillator_{oi}_distortion_type", f"oscillator_{oi}_distortion_amount", f"oscillator_{oi}_distortion_phase", f"oscillator_{oi}_frequency_morph_type"]),
                ("Tune", [f"oscillator_{oi}_transpose", f"oscillator_{oi}_tune", f"oscillator_{oi}_pan", f"oscillator_{oi}_phase"]),
                ("Opt",  [f"oscillator_{oi}_destination", f"oscillator_{oi}_phase_randomization", f"oscillator_{oi}_unison_frame_spread", f"oscillator_{oi}_spectral_unison"]),
            ]:
                sp = self._sub(f"O{oi} {suf}", keys)
                if sp:
                    osc_subs.append(sp)
        for title, keys in [
            ("Smplr",    ["sample_switch", "sample_level", "sample_transpose", "sample_tune"]),
            ("Smpl Opt", ["sample_pan", "sample_loop", "sample_keytrack", "sample_destination"]),
        ]:
            sp = self._sub(title, keys)
            if sp:
                osc_subs.append(sp)
        if osc_subs:
            sections.append(TouchSection("Osc", SECTION_ACCENTS["Osc"], osc_subs))

        # 3. FILTER (Filter 1, Filter 2) — exact Vitalium LV2 symbols
        flt_subs = []
        for fi in (1, 2):
            for suf, keys in [
                ("Core",  [f"filter_{fi}_switch", f"filter_{fi}_cutoff", f"filter_{fi}_resonance", f"filter_{fi}_drive"]),
                ("Shape", [f"filter_{fi}_blend", f"filter_{fi}_mix", f"filter_{fi}_model", f"filter_{fi}_style"]),
                ("Mod",   [f"filter_{fi}_key_track", f"filter_{fi}_formant_x", f"filter_{fi}_formant_y", f"filter_{fi}_filter_input"]),
            ]:
                sp = self._sub(f"F{fi} {suf}", keys)
                if sp:
                    flt_subs.append(sp)
        if flt_subs:
            sections.append(TouchSection("Filter", SECTION_ACCENTS["Filter"], flt_subs))

        # 4. ENV (Envelope 1..6) — exact Vitalium LV2 symbols
        env_subs = []
        for ei in (1, 2, 3, 4, 5, 6):
            sp = self._sub(f"Env {ei}", [f"envelope_{ei}_attack", f"envelope_{ei}_decay", f"envelope_{ei}_sustain", f"envelope_{ei}_release"])
            if sp:
                env_subs.append(sp)
            if ei <= 3:
                sp2 = self._sub(f"E{ei} Shp", [f"envelope_{ei}_delay", f"envelope_{ei}_hold", f"envelope_{ei}_attack_power", f"envelope_{ei}_decay_power"])
                if sp2:
                    env_subs.append(sp2)
        if env_subs:
            sections.append(TouchSection("Env", SECTION_ACCENTS["Env"], env_subs))

        # 5. LFO (LFO 1..8 + Random LFO 1..4) — exact Vitalium LV2 symbols
        lfo_subs = []
        for li in (1, 2, 3, 4, 5, 6, 7, 8):
            sp = self._sub(f"LFO {li}", [f"lfo_{li}_frequency", f"lfo_{li}_tempo", f"lfo_{li}_sync", f"lfo_{li}_sync_type"])
            if sp:
                lfo_subs.append(sp)
            if li <= 4:
                sp2 = self._sub(f"L{li} Opt", [f"lfo_{li}_phase", f"lfo_{li}_delay", f"lfo_{li}_fade_in", f"lfo_{li}_smooth_time"])
                if sp2:
                    lfo_subs.append(sp2)
        for ri in (1, 2, 3, 4):
            sp = self._sub(f"Rnd {ri}", [f"random_lfo_{ri}_frequency", f"random_lfo_{ri}_style", f"random_lfo_{ri}_sync", f"random_lfo_{ri}_stereo"])
            if sp:
                lfo_subs.append(sp)
        if lfo_subs:
            sections.append(TouchSection("LFO", SECTION_ACCENTS["LFO"], lfo_subs))

        # 6. FX (all 9 Vitalium FX racks with exact *_switch / *_mix symbols + secondary tone pages)
        fx_subs = []
        for title, keys in [
            ("Chorus",   ["chorus_switch", "chorus_mix", "chorus_feedback", "chorus_mod_depth"]),
            ("Chr Opt",  ["chorus_voices", "chorus_frequency", "chorus_filter_cutoff", "chorus_tempo"]),
            ("Comp",     ["compressor_switch", "compressor_mix", "compressor_attack", "compressor_release"]),
            ("Cmp Band", ["compressor_enabled_bands", "compressor_low_gain", "compressor_band_gain", "compressor_high_gain"]),
            ("Delay",    ["delay_switch", "delay_mix", "delay_feedback", "delay_tempo"]),
            ("Dly Opt",  ["delay_style", "delay_filter_cutoff", "delay_filter_spread", "delay_sync"]),
            ("Dist",     ["distortion_switch", "distortion_drive", "distortion_mix", "distortion_type"]),
            ("Dst Flt",  ["distortion_filter_order", "distortion_filter_cutoff", "distortion_filter_resonance", "distortion_filter_blend"]),
            ("EQ Gain",  ["eq_switch", "eq_low_gain", "eq_band_gain", "eq_high_gain"]),
            ("EQ Freq",  ["eq_low_cutoff", "eq_band_cutoff", "eq_high_cutoff", "eq_band_resonance"]),
            ("Flanger",  ["flanger_switch", "flanger_mix", "flanger_feedback", "flanger_mod_depth"]),
            ("Flg Opt",  ["flanger_center", "flanger_frequency", "flanger_phase_offset", "flanger_sync"]),
            ("Phaser",   ["phaser_switch", "phaser_mix", "phaser_feedback", "phaser_mod_depth"]),
            ("Phs Opt",  ["phaser_center", "phaser_frequency", "phaser_blend", "phaser_sync"]),
            ("Reverb",   ["reverb_switch", "reverb_mix", "reverb_decay_time", "reverb_size"]),
            ("Rev Tone", ["reverb_pre_low_cutoff", "reverb_pre_high_cutoff", "reverb_chorus_amount", "reverb_delay"]),
            ("Flt FX",   ["filter_fx_switch", "filter_fx_cutoff", "filter_fx_resonance", "filter_fx_mix"]),
            ("FFX Shp",  ["filter_fx_drive", "filter_fx_blend", "filter_fx_model", "filter_fx_style"]),
        ]:
            sp = self._sub(title, keys)
            if sp:
                fx_subs.append(sp)
        if fx_subs:
            sections.append(TouchSection("FX", SECTION_ACCENTS["FX"], fx_subs))

        if not sections and self._ctrl_by_sym:
            all_c = list(self._ctrl_by_sym.values())[:12]
            sections.append(TouchSection("Main", SECTION_ACCENTS["Macro"], [TouchSubpage("Main", all_c[:4])]))
        return sections

    def state_snapshot(self):
        sec_idx = self.active_section_idx
        sub_idx = self.active_subpage_idx
        watched = []
        if 0 <= sec_idx < len(self._sections):
            sec = self._sections[sec_idx]
            if 0 <= sub_idx < len(sec.subpages):
                for z in sec.subpages[sub_idx].controls:
                    watched.append((getattr(z, "symbol", ""), round(zctrl_norm(z), 4)))
        for k in ("polyphony", "oversampling", "filter_1_cutoff", "filter_1_resonance", "filter_2_cutoff", "filter_2_resonance"):
            z = self._get(k)
            if z is not None:
                watched.append((k, round(zctrl_norm(z), 4)))
        return (sec_idx, sub_idx, self.width, self.height, self.eco_on, tuple(watched))

    def _toggle_eco(self):
        if not self.processor:
            return
        if self.eco_on:
            for k, orig in self._eco_backup.items():
                z = self._get(k)
                if z is not None:
                    z.set_value(orig, send=True)
            self._eco_backup.clear()
            self.eco_on = False
            return
        backup = {}
        zp = self._get("polyphony")
        if zp is not None:
            v = self._raw("polyphony", 8.0)
            if v > 4.0:
                backup["polyphony"] = v
                zp.set_value(4.0, send=True)
        zo = self._get("oversampling")
        if zo is not None:
            v = self._raw("oversampling", 0.0)
            if v > 0.0:
                backup["oversampling"] = v
                zctrl_set_enum_index(zo, 0)
        for oi in (1, 2, 3):
            k = f"oscillator_{oi}_unison_voices"
            zu = self._get(k)
            if zu is not None:
                v = self._raw(k, 1.0)
                if v > 4.0:
                    backup[k] = v
                    zu.set_value(4.0, send=True)
        self._eco_backup = backup
        self.eco_on = True

    def draw_custom_body(self, rx0, ry0, rx1, ry1):
        c = self.widget_canvas
        if not self._sections or self.active_section_idx >= len(self._sections):
            return
        section = self._sections[self.active_section_idx]
        if not section.subpages or self.active_subpage_idx >= len(section.subpages):
            return
        subpage = section.subpages[self.active_subpage_idx]
        w, h = rx1 - rx0, ry1 - ry0
        if w < 90 or h < 70:
            return

        accent = section.accent or self.pal["accent"]
        pad = max(4, int(min(w, h) * 0.02))
        sec_title = section.title

        bar_h = max(22, min(26, int(h * 0.09)))
        bx0, by0, bx1, by1 = rx0 + pad, ry0 + pad, rx1 - pad, ry0 + pad + bar_h
        eco_w = 56
        self.draw_led_pill(bx1 - eco_w, by0, bx1, by1, "ECO", self.eco_on, "#51cf66", "vt_eco", None)
        self._draw_slot_bar(bx0, by0, bx1 - eco_w - 6, by1, sec_title, subpage.title, accent)

        body_y0 = by1 + pad
        if len(section.subpages) > 1 and (ry1 - body_y0) > 110:
            sb_h = max(20, min(24, int(h * 0.08)))
            self.draw_subpage_bar(rx0 + pad, body_y0, rx1 - pad, body_y0 + sb_h)
            body_y0 += sb_h + pad

        body_h = ry1 - pad - body_y0
        if body_h < 48:
            return

        if sec_title == "Macro" and subpage.title == "Macros" and len(subpage.controls) >= 4:
            gap = 8
            fw = (rx1 - rx0 - 2 * pad - gap * 3) / 4.0
            for i, z in enumerate(subpage.controls[:4]):
                fx0 = rx0 + pad + i * (fw + gap)
                self.draw_vfader(fx0, body_y0, fx0 + fw, ry1 - pad, z, label=f"MACRO {i + 1}", accent=accent, enc_idx=i)
            return

        viz_h = max(54, int(body_h * 0.46))
        vx0, vy0, vx1, vy1 = rx0 + pad, body_y0, rx1 - pad, body_y0 + viz_h
        self.draw_rounded_rect(vx0, vy0, vx1, vy1, radius=8, fill=self.pal["lcd"], outline=self.pal["border"])

        if sec_title == "Filter":
            self._draw_filter_graph(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, subpage.title)
        elif sec_title == "Osc":
            self._draw_osc_scope(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, subpage.title, accent)
        elif sec_title == "Env":
            self._draw_env_graph(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, subpage.title, accent)
        elif sec_title == "LFO":
            self._draw_lfo_scope(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, subpage.title, accent)
        else:
            self._draw_fx_or_macro_viz(c, vx0 + 8, vy0 + 6, vx1 - 8, vy1 - 6, sec_title, subpage.title, accent)

        cy0, cy1 = vy1 + pad, ry1 - pad
        if cy1 - cy0 >= 32 and subpage.controls:
            self.draw_control_grid(rx0 + pad, cy0, rx1 - pad, cy1, zctrls=subpage.controls, accent=accent)

    def _draw_slot_bar(self, x0, y0, x1, y1, sec_title, sub_title, accent):
        w = x1 - x0
        if w < 60:
            return
        if sec_title == "Osc":
            items = [("O1 ", "OSC 1"), ("O2 ", "OSC 2"), ("O3 ", "OSC 3"), ("Smpl", "SMPLR")]
        elif sec_title == "Filter":
            items = [("F1 ", "FLT 1"), ("F2 ", "FLT 2")]
        elif sec_title == "Env":
            items = [("Env 1", "ENV 1"), ("Env 2", "ENV 2"), ("Env 3", "ENV 3")]
        elif sec_title == "LFO":
            items = [("LFO 1", "LFO 1"), ("LFO 2", "LFO 2"), ("LFO 3", "LFO 3"), ("LFO 4", "LFO 4")]
        else:
            self.widget_canvas.create_text(x0 + 4, (y0 + y1) * 0.5, text=f"Vitalium · {sec_title} — {sub_title}",
                                           anchor="w", fill=self.pal["text_sub"], font=self.font(10, bold=True))
            return
        gap = 4
        pw = (w - gap * (len(items) - 1)) / len(items)
        for idx, (pref, lbl) in enumerate(items):
            px0 = x0 + idx * (pw + gap)
            active = sub_title.startswith(pref) or (pref.startswith("Env ") and sub_title.startswith(f"E{pref[-1]} ")) or (pref.startswith("LFO ") and sub_title.startswith(f"L{pref[-1]} "))
            self.draw_pill(px0, y0, px0 + pw, y1, lbl, active, accent, "vt_jump", pref)

    def _draw_osc_scope(self, c, x0, y0, x1, y1, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        mid_y = y0 + h * 0.52
        c.create_line(x0, mid_y, x1, mid_y, fill=self.pal["grid"], width=1)
        oi = 1
        for k in (1, 2, 3):
            if sub_title.startswith(f"O{k} "):
                oi = k
        wf = self._norm(f"oscillator_{oi}_wave_frame", 0.25)
        mr = self._norm(f"oscillator_{oi}_frequency_morph_amount", 0.0)
        ds = self._norm(f"oscillator_{oi}_distortion_amount", 0.0)
        pts = []
        for i in range(49):
            t = i / 48.0
            ph = t * 2.0 * math.pi
            y = math.sin(ph + ds * 1.5 * math.sin(ph)) * (1.0 - wf * 0.45) + 0.45 * wf * math.sin(ph * 2.0 + mr * 3.0) + 0.2 * wf * math.sin(ph * 3.0)
            pts.extend([x0 + t * w, mid_y - max(-1.0, min(1.0, y)) * (h * 0.40)])
        c.create_line(*pts, fill=accent, width=2, smooth=True)
        c.create_text(x0 + 4, y0 + 2, text=f"Osc {oi} Wavetable / Spectral Morph", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def _draw_filter_graph(self, c, x0, y0, x1, y1, sub_title):
        w, h = x1 - x0, y1 - y0
        c.create_line(x0, y0 + h * 0.54, x1, y0 + h * 0.54, fill=self.pal["grid"], width=1)
        cur_f = 2 if sub_title.startswith("F2") else 1
        for fi in (1, 2):
            cut = self._norm(f"filter_{fi}_cutoff", 0.65)
            res = self._norm(f"filter_{fi}_resonance", 0.2)
            col = FILTER_COLS[fi - 1]
            is_act = (fi == cur_f)
            pts = []
            for i in range(41):
                t = i / 40.0
                slope = 1.0 / (1.0 + math.exp((t - cut) * 14.0))
                peak = res * 0.62 * math.exp(-((t - cut) / 0.065) ** 2)
                g = max(0.04, min(1.0, slope * 0.68 + peak))
                pts.extend([x0 + t * w, y1 - 4 - g * (h - 10)])
            c.create_line(*pts, fill=col if is_act else mix_hex(self.pal["lcd"], col, 0.42), width=2 if is_act else 1, smooth=True)
            if is_act:
                hx = x0 + cut * w
                hy = y1 - 4 - min(1.0, 0.34 + res * 0.62) * (h - 10)
                c.create_oval(hx - 6, hy - 6, hx + 6, hy + 6, fill=col, outline="#ffffff", width=1)
                self.add_hitbox(x0, y0, x1, y1, "vt_flt_xy", (fi, x0, y0, x1, y1))

    def _draw_env_graph(self, c, x0, y0, x1, y1, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        ei = 1
        for k in (1, 2, 3, 4, 5, 6):
            if f"Env {k}" in sub_title or f"E{k} " in sub_title:
                ei = k
        a = self._norm(f"envelope_{ei}_attack", 0.08)
        d = self._norm(f"envelope_{ei}_decay", 0.3)
        s = self._norm(f"envelope_{ei}_sustain", 0.7)
        r = self._norm(f"envelope_{ei}_release", 0.25)
        xa = x0 + w * (0.04 + a * 0.26)
        xd = xa + w * (0.06 + d * 0.28)
        xs = xd + w * 0.18
        xr = min(x1 - 4, xs + w * (0.06 + r * 0.22))
        yt, yb = y0 + 14, y1 - 4
        ys = yb - s * (yb - yt)
        pts = [x0 + 4, yb, xa, yt, xd, ys, xs, ys, xr, yb]
        c.create_polygon(*pts, fill=mix_hex(self.pal["lcd"], accent, 0.28), outline="")
        c.create_line(*pts, fill=accent, width=2)
        c.create_text(x0 + 4, y0 + 2, text=f"Envelope {ei} (A / D / S / R)", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def _draw_lfo_scope(self, c, x0, y0, x1, y1, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        mid_y = y0 + h * 0.52
        c.create_line(x0, mid_y, x1, mid_y, fill=self.pal["grid"], width=1)
        li = 1
        for k in (1, 2, 3, 4):
            if f"LFO {k}" in sub_title or f"L{k} " in sub_title:
                li = k
        rate = self._norm(f"lfo_{li}_frequency", 0.35)
        pts = []
        for i in range(49):
            t = i / 48.0
            y = math.sin(t * (1.5 + rate * 4.5) * 2.0 * math.pi)
            pts.extend([x0 + t * w, mid_y - y * (h * 0.38)])
        c.create_line(*pts, fill=accent, width=2, smooth=True)
        c.create_text(x0 + 4, y0 + 2, text=f"LFO {li} Modulation Scope", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def _draw_fx_or_macro_viz(self, c, x0, y0, x1, y1, sec_title, sub_title, accent):
        w, h = x1 - x0, y1 - y0
        mid_y = y0 + h * 0.54
        c.create_line(x0, mid_y, x1, mid_y, fill=self.pal["grid"], width=1)
        pts = []
        for i in range(41):
            t = i / 40.0
            pts.extend([x0 + t * w, mid_y - math.sin(t * 4.5 * math.pi) * (h * 0.30) * math.exp(-t * 0.8)])
        c.create_line(*pts, fill=accent, width=2, smooth=True)
        c.create_text(x0 + 4, y0 + 2, text=f"Vitalium · {sec_title}: {sub_title}", anchor="nw", fill=self.pal["dim"], font=self.font(9, bold=True))

    def on_custom_press(self, kind, payload, event):
        if kind == "vt_eco":
            self._toggle_eco()
            return True
        if kind == "vt_jump":
            for sp in self._sections[self.active_section_idx].subpages:
                if sp.title.startswith(payload):
                    self.select_page(sp.title)
                    self._last_snapshot = None
                    self.redraw()
                    break
            return True
        if kind == "vt_flt_xy":
            self._drag_kind = kind
            self._drag_payload = payload
            self._apply_flt_xy(payload, event.x, event.y)
            return True
        return False

    def on_custom_drag(self, event):
        if self._drag_kind == "vt_flt_xy" and self._drag_payload is not None:
            self._apply_flt_xy(self._drag_payload, event.x, event.y)
            return True
        return False

    def on_custom_release(self, event):
        self._drag_kind = None
        self._drag_payload = None
        return False

    def _apply_flt_xy(self, payload, x, y):
        fi, x0, y0, x1, y1 = payload
        nx = max(0.0, min(1.0, (x - x0) / max(1.0, x1 - x0)))
        ny = max(0.0, min(1.0, 1.0 - (y - y0) / max(1.0, y1 - y0)))
        zc = self._get(f"filter_{fi}_cutoff")
        zr = self._get(f"filter_{fi}_resonance")
        if zc is not None:
            set_zctrl_norm(zc, nx)
        if zr is not None:
            set_zctrl_norm(zr, ny)
