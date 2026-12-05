"""
sound.py - Âm thanh tự tổng hợp bằng code (RECIPES) và SoundFX: hiệu ứng, âm nền, nhạc nền riêng trong thư mục music/,
âm lượng hiệu ứng / nhạc nền chỉnh riêng.
"""
import array
import math
import os
import random

import pygame

from config import SOUND_ON

# ---------------------------------------------------------------- ÂM THANH (tổng hợp bằng code)
TAU = math.tau


def _sine(f, tt):
    return math.sin(TAU * f * tt)


def _swp(f0, f1, dur, tt):
    """Sóng sin quét tần số tuyến tính từ f0 tới f1 trong `dur` giây."""
    return math.sin(TAU * (f0 * tt + (f1 - f0) * tt * tt / (2.0 * dur)))


def _dec(tt, k):
    return math.exp(-k * tt)


def _nz():
    return random.uniform(-1.0, 1.0)


def _note(f, tt, t0, k, harm=(1.0, 0.4, 0.15)):
    """Một nốt nhạc bắt đầu ở t0, tắt dần theo k, có họa âm."""
    if tt < t0:
        return 0.0
    x = tt - t0
    return math.exp(-k * x) * min(1.0, x / 0.006) * sum(a * math.sin(TAU * f * (i + 1) * x) for i, a in enumerate(harm))


def _seq(tt, notes, k, harm=(1.0, 0.4, 0.15)):
    return sum(_note(f, tt, t0, k, harm) for f, t0 in notes)


_KEY_NOTES = ((523.25, 0.0), (659.25, 0.09), (783.99, 0.18), (1046.5, 0.27))
_VICTORY_NOTES = ((523.25, 0.0), (523.25, 0.2), (523.25, 0.4), (659.25, 0.6), (783.99, 0.9),
                  (659.25, 1.3), (783.99, 1.55), (1046.5, 1.85))

# tên: (độ dài giây, hàm mẫu âm(tt), âm lượng). Âm thanh được tạo lần đầu cần dùng rồi lưu lại.
RECIPES = {
    "step": (0.28, lambda tt: (0.75 * _swp(110, 45, 0.28, tt) + 0.25 * _nz()) * _dec(tt, 12), 0.9),
    "pstep": (0.09, lambda tt: (0.6 * _nz() + 0.4 * _sine(190, tt)) * _dec(tt, 55), 0.28),
    "zstep": (0.18, lambda tt: (0.85 * _swp(95, 48, 0.18, tt) + 0.15 * _nz()) * _dec(tt, 16), 0.6),
    "groan": (0.95, lambda tt: (math.sin(TAU * 82 * tt - 4.5 * math.cos(TAU * 4 * tt))
                                + 0.5 * math.sin(TAU * 164 * tt - 9 * math.cos(TAU * 4 * tt)) + 0.15 * _nz())
              * min(1.0, tt / 0.15) * max(0.0, 1 - tt / 0.95) ** 1.5, 0.5),
    "rage": (0.9, lambda tt: (math.sin(TAU * 70 * tt - 6 * math.cos(TAU * 7 * tt))
                              + 0.6 * math.sin(TAU * 140 * tt - 12 * math.cos(TAU * 7 * tt)) + 0.35 * _nz())
             * min(1.0, tt / 0.06) * max(0.0, 1 - tt / 0.9) ** 1.2, 0.6),
    "gasp": (0.45, lambda tt: (0.7 * _nz() + 0.3 * _swp(400, 150, 0.45, tt)) * _dec(tt, 5) * min(1.0, tt / 0.02), 0.45),
    "chime": (0.18, lambda tt: _swp(660, 990, 0.18, tt) * _dec(tt, 9), 0.5),
    "chest": (0.3, lambda tt: (0.8 * _swp(300, 620, 0.3, tt) + 0.2 * _nz()) * _dec(tt, 7), 0.55),
    "coin": (0.4, lambda tt: (_note(1318.5, tt, 0.0, 12, (1, .35)) + _note(1760, tt, 0.07, 12, (1, .35))) * 0.8, 0.55),
    "key": (0.9, lambda tt: _seq(tt, _KEY_NOTES, 5.0, (1, .45, .2)) * 0.5, 0.65),
    "unlock": (0.6, lambda tt: ((0.8 * _swp(140, 60, 0.2, tt) + 0.3 * _nz()) * _dec(tt, 22) if tt < 0.25 else 0.0)
               + _note(880, tt, 0.12, 8, (1, .5)) * 0.6 + _note(1318.5, tt, 0.2, 8, (1, .3)) * 0.4, 0.7),
    "empty": (0.32, lambda tt: (0.5 * _nz() + 0.5 * _sine(120, tt)) * _dec(tt, 10) * 0.5, 0.5),
    "locked": (0.22, lambda tt: (1.0 if math.sin(TAU * 120 * tt) > 0 else -1.0) * _dec(tt, 8) * 0.4, 0.5),
    "shield": (0.3, lambda tt: _swp(520, 180, 0.3, tt) * _dec(tt, 8), 0.5),
    "speed": (0.5, lambda tt: (0.5 * _swp(200, 900, 0.5, tt) + 0.3 * _nz()) * _dec(tt, 4.5) * min(1.0, tt / 0.03), 0.5),
    "cloak": (0.8, lambda tt: (_sine(900 + 600 * tt, tt) + 0.6 * _sine(1350 + 700 * tt, tt)) * _dec(tt, 3.2)
              * (0.55 + 0.45 * math.sin(TAU * 13 * tt)), 0.4),
    "flash": (0.3, lambda tt: (_nz() * _dec(tt, 90) + 0.6 * _swp(300, 1000, 0.3, tt) * _dec(tt, 9)) * 0.6, 0.55),
    "pellet": (0.1, lambda tt: (_note(1760, tt, 0.0, 30, (1, .3)) + 0.6 * _note(2349, tt, 0.03, 40, (1, .2))) * 0.8, 0.5),
    "boots": (0.4, lambda tt: (0.5 * _nz() + 0.5 * _swp(500, 250, 0.4, tt)) * _dec(tt, 6) * 0.6, 0.4),
    "drill": (0.6, lambda tt: ((2.0 * ((95 * tt) % 1.0) - 1.0) * 0.6 + 0.4 * _nz()) * min(1.0, tt / 0.05) * _dec(tt, 2.2), 0.5),
    "drill_ready": (0.14, lambda tt: (_nz() * _dec(tt, 90) + (_nz() * _dec(tt - 0.06, 90) if tt > 0.06 else 0.0)) * 0.7, 0.5),
    "holy": (1.1, lambda tt: _note(880, tt, 0.0, 4.2, (1, .5, .25)) + 0.5 * _note(1318.5, tt, 0.12, 4.2, (1, .4)), 0.55),
    "transform": (1.2, lambda tt: _seq(tt, ((523.25, 0.0), (659.25, 0.12), (783.99, 0.24), (1046.5, 0.36), (1318.5, 0.5)), 2.6, (1, .5, .3))
                  + 0.4 * _swp(300, 1200, 0.7, tt) * _dec(tt, 3), 0.5),
    "trap_set": (0.22, lambda tt: ((_nz() + _sine(620, tt)) * _dec(tt, 70)
                                   + ((_nz() + _sine(480, tt - 0.1)) * _dec(tt, 70) if tt > 0.1 else 0.0)) * 0.5, 0.5),
    "snap": (0.15, lambda tt: (0.3 * _swp(300, 80, 0.15, tt) + 0.7 * _nz()) * _dec(tt, 25), 0.8),
    "caught": (0.55, lambda tt: (0.7 * _swp(160, 60, 0.55, tt) + 0.3 * _nz()) * _dec(tt, 5), 0.85),
    "heart": (0.9, lambda tt: _seq(tt, ((392.0, 0.0), (329.6, 0.2), (261.6, 0.4)), 4.5, (1, .3)), 0.55),
    "respawn": (1.0, lambda tt: _seq(tt, ((261.6, 0.0), (329.6, 0.15), (392.0, 0.3), (523.25, 0.45)), 3.2, (1, .4, .1)), 0.5),
    "gameover": (1.3, lambda tt: (0.8 * _swp(220, 55, 1.3, tt) + 0.2 * _nz()) * _dec(tt, 1.8), 0.7),
    "levelup": (0.9, lambda tt: _seq(tt, ((523.25, 0.0), (659.25, 0.1), (783.99, 0.2), (1046.5, 0.3)), 3.8, (1, .4, .15)), 0.55),
    "victory": (2.6, lambda tt: _seq(tt, _VICTORY_NOTES, 2.6, (1, .5, .25)) * 0.45, 0.7),
    "charge": (0.8, lambda tt: _swp(180, 1500, 0.8, tt) * (0.3 + 0.7 * tt / 0.8) * (0.6 + 0.4 * math.sin(TAU * 18 * tt)), 0.5),
    "boom": (1.2, lambda tt: 0.8 * _swp(75, 26, 1.2, tt) * _dec(tt, 3.0) + 0.7 * _nz() * _dec(tt, 6.0), 0.95),
    "tick": (0.05, lambda tt: (0.5 * _nz() + 0.5 * _sine(950, tt)) * _dec(tt, 110), 0.35),
    "select": (0.16, lambda tt: _swp(500, 900, 0.16, tt) * _dec(tt, 13), 0.5),
    "cash": (0.55, lambda tt: _note(1568, tt, 0.0, 11, (1, .3)) + _note(2093, tt, 0.09, 11, (1, .3)) + _nz() * _dec(tt, 60) * 0.5, 0.5),
    "deny": (0.26, lambda tt: (1.0 if math.sin(TAU * (220 - 100 * tt / 0.26) * tt) > 0 else -1.0) * _dec(tt, 8) * 0.4, 0.5),
    # hai đoạn nhạc nền lặp: tần số là bội của 0,25 Hz nên khớp liền mạch sau đúng 4 giây
    "amb_calm": (4.0, lambda tt: (0.30 * _sine(55.0, tt) + 0.20 * _sine(82.5, tt) + 0.16 * _sine(110.0, tt)
                                  + 0.07 * _sine(164.5, tt)) * (1.0 + 0.35 * math.sin(TAU * 0.5 * tt)), 0.5),
    "amb_dark": (4.0, lambda tt: (0.32 * _sine(41.25, tt) + 0.22 * _sine(55.0, tt) + 0.14 * _sine(58.0, tt)
                                  + 0.08 * _sine(87.0, tt)) * (1.0 + 0.4 * math.sin(TAU * 0.25 * tt)), 0.5),
}


MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music")
MUSIC_EXTS = (".ogg", ".mp3", ".wav")
# Cảnh -> tên ambient tự tổng hợp dùng khi không có nhạc nền riêng
SCENE_AMBIENT = {"menu": "amb_calm", "calm": "amb_calm", "dark": "amb_dark", "victory": None}


class SoundFX:
    """
    Âm thanh tự tổng hợp bằng code + nhạc nền của bạn. Không có thiết bị âm thanh thì tự tắt, không gây lỗi.

    NHẠC NỀN RIÊNG: bỏ file vào thư mục `music/` cạnh game, tên theo cảnh (đuôi .ogg / .mp3 / .wav):
        menu     nhạc ở menu               calm     các màn có đèn
        dark     các màn tắt đèn           victory  màn chúc mừng
        bgm      nhạc dùng chung cho mọi cảnh chưa có file riêng
    Cảnh nào không tìm thấy file thì dùng âm nền tổng hợp như cũ.
    """

    AMBIENT_VOLUME = 0.2
    BGM_GAIN = 0.55                                   # nhạc nền thật chạy nhỏ hơn hiệu ứng một chút ở âm lượng 100%

    def __init__(self):
        self.ok, self.muted, self.cache = False, not SOUND_ON, {}
        self.rate, self.amb_name, self.amb = 22050, None, None
        self.sfx_vol, self.music_vol = 1.0, 1.0
        self.scene_name, self.music_file = None, None
        try:
            info = pygame.mixer.get_init()
            if info and info[1] == -16 and info[2] == 2:
                self.rate = info[0]
                pygame.mixer.set_reserved(1)
                self.amb = pygame.mixer.Channel(0)          # kênh riêng cho âm nền tổng hợp
                self.ok = True
        except Exception:
            self.ok = False

    def _render(self, name):
        """Tạo mẫu âm 16-bit stereo cho âm thanh `name`."""
        dur, fn, vol = RECIPES[name]
        n, buf, inv = int(self.rate * dur), array.array("h"), 1.0 / self.rate
        looped = name.startswith("amb")
        for i in range(n):
            tt = i * inv
            edge = 1.0 if looped else min(1.0, tt / 0.003, (dur - tt) / 0.012)
            s = int(max(-1.0, min(1.0, fn(tt) * vol * edge)) * 32767)
            buf.append(s)
            buf.append(s)
        return buf

    def _sound(self, name):
        snd = self.cache.get(name)
        if snd is None:
            snd = self.cache[name] = pygame.mixer.Sound(buffer=self._render(name).tobytes())
        return snd

    # ---- âm lượng
    def _apply_volumes(self):
        try:
            if self.amb is not None:
                self.amb.set_volume(0.0 if self.muted else self.AMBIENT_VOLUME * self.music_vol)
            if self.music_file:
                pygame.mixer.music.set_volume(0.0 if self.muted else self.BGM_GAIN * self.music_vol)
        except Exception:
            pass

    def set_sfx(self, v):
        self.sfx_vol = max(0.0, min(1.0, v))

    def set_music(self, v):
        self.music_vol = max(0.0, min(1.0, v))
        self._apply_volumes()

    def toggle(self):
        self.muted = not self.muted
        self._apply_volumes()

    def play(self, name, volume=1.0, pan=0.0):
        if not self.ok or self.muted:
            return
        try:
            ch = self._sound(name).play()
            if ch:
                v = volume * self.sfx_vol
                ch.set_volume(v * (1 - max(0.0, pan)), v * (1 + min(0.0, pan)))
        except Exception:
            pass

    def warm(self, names):
        """Tạo sẵn các âm thanh nặng để lần đầu phát không bị khựng."""
        if self.ok:
            for n in names:
                try:
                    self._sound(n)
                except Exception:
                    pass

    # ---- nhạc nền / âm nền
    def ambient(self, name):
        """Âm nền tổng hợp lặp: "amb_calm", "amb_dark" hoặc None (tắt)."""
        if not self.ok or self.amb is None or name == self.amb_name:
            return
        self.amb_name = name
        try:
            self.amb.stop()
            if name:
                self.amb.play(self._sound(name), loops=-1)
                self.amb.set_volume(0.0 if self.muted else self.AMBIENT_VOLUME * self.music_vol)
        except Exception:
            pass

    @staticmethod
    def find_music(scene, folder=None):
        """Đường dẫn file nhạc cho cảnh `scene` (hoặc file bgm dùng chung); None nếu không có."""
        folder = folder or MUSIC_DIR
        for stem in (scene, "bgm"):
            for ext in MUSIC_EXTS:
                path = os.path.join(folder, stem + ext)
                if os.path.isfile(path):
                    return path
        return None

    def scene(self, name):
        """Chọn nhạc cho cảnh hiện tại ("menu" | "calm" | "dark" | "victory"): có file riêng thì phát nhạc của bạn,
        không thì dùng âm nền tổng hợp. Gọi mỗi khung hình cũng được (chỉ đổi khi cảnh đổi)."""
        if name == self.scene_name:
            return
        self.scene_name = name
        path = self.find_music(name) if self.ok or pygame.mixer.get_init() else None
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        self.music_file = None
        if path:
            try:
                pygame.mixer.music.load(path)
                self.music_file = path
                pygame.mixer.music.set_volume(0.0 if self.muted else self.BGM_GAIN * self.music_vol)
                pygame.mixer.music.play(0 if name == "victory" else -1, fade_ms=700)
                self.ambient(None)
                return
            except Exception:
                self.music_file = None                 # file hỏng / định dạng lạ: quay về âm nền tổng hợp
        self.ambient(SCENE_AMBIENT.get(name))
