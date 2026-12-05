"""Cấu hình pytest: thêm thư mục game vào sys.path; không có pygame thật thì dùng bản giả (tests/fake_pygame.py)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import pygame  # noqa: F401
    if os.environ.get("ZM_FAKE_PYGAME"):
        raise ImportError
except ImportError:
    import fake_pygame
    fake_pygame.install()
