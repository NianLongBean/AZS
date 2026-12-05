"""
savedata.py - Lưu kỷ lục phá đảo và cài đặt âm lượng vào file JSON (không phụ thuộc pygame).

File: zombie_maze_save.json nằm cạnh các file .py. Cấu trúc:
    {"records": {"easy": [{"time": 812.4, "gold": 640, "date": "2026-11-10"}, ...], "hard": [...], ...},
     "settings": {"sfx": 1.0, "music": 1.0, "fullscreen": 1.0},
     "keys": {"up": [119, 1073741906], "flashlight": [113, null], ...}}      (phím tắt tuỳ chỉnh, xem keybinds.py)
Mỗi độ khó giữ tối đa TOP_N kỷ lục nhanh nhất. File hỏng / không ghi được thì game vẫn chạy bình thường.
"""
import datetime
import json
import os

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zombie_maze_save.json")
TOP_N = 5
DEFAULT_SETTINGS = {"sfx": 1.0, "music": 1.0, "fullscreen": 1.0}      # fullscreen: 1.0 = bật, 0.0 = cửa sổ


class SaveData:
    def __init__(self, path=SAVE_PATH):
        self.path = path
        self.records = {}
        self.settings = dict(DEFAULT_SETTINGS)
        self.keys = {}
        self.load()

    # ---- đọc / ghi
    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            for diff, runs in data.get("records", {}).items():
                self.records[diff] = sorted(
                    [r for r in runs if isinstance(r.get("time"), (int, float))], key=lambda r: r["time"])[:TOP_N]
            if isinstance(data.get("keys"), dict):
                self.keys = data["keys"]
            for k, v in data.get("settings", {}).items():
                if k in DEFAULT_SETTINGS and isinstance(v, (int, float)):
                    self.settings[k] = max(0.0, min(1.0, float(v)))
        except (OSError, ValueError, AttributeError):
            pass                                            # chưa có file hoặc file hỏng: dùng mặc định

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"records": self.records, "settings": self.settings, "keys": self.keys}, f, ensure_ascii=False, indent=2)
            return True
        except OSError:
            return False

    # ---- kỷ lục
    def best_time(self, diff):
        runs = self.records.get(diff)
        return runs[0]["time"] if runs else None

    def add_run(self, diff, seconds, gold, today=None):
        """Ghi một lần phá đảo. Trả về hạng (1 = kỷ lục mới) nếu lọt top, ngược lại None."""
        runs = self.records.setdefault(diff, [])
        run = {"time": round(float(seconds), 1), "gold": int(gold), "date": today or datetime.date.today().isoformat()}
        runs.append(run)
        runs.sort(key=lambda r: r["time"])
        rank = runs.index(run) + 1
        del runs[TOP_N:]
        self.save()
        return rank if rank <= TOP_N else None

    def set_volume(self, key, value):
        self.settings[key] = max(0.0, min(1.0, float(value)))
        self.save()

    def set_keys(self, keys):
        """Lưu phím tắt tuỳ chỉnh (dict từ KeyBindings.to_dict())."""
        self.keys = keys
        self.save()

    @property
    def fullscreen(self):
        return self.settings["fullscreen"] >= 0.5

    def set_fullscreen(self, on):
        self.settings["fullscreen"] = 1.0 if on else 0.0
        self.save()
