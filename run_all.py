"""Chạy mọi test_* trong test_game.py mà không cần pytest.   python tests/run_all.py"""
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import conftest  # noqa: F401  (thêm sys.path và cài pygame giả nếu cần)
import test_game

failed = 0
tests = [(n, f) for n, f in vars(test_game).items() if n.startswith("test_") and callable(f)]
for name, fn in tests:
    t0 = time.time()
    try:
        fn()
        print(f"  ok   {name}  ({time.time() - t0:.1f}s)")
    except Exception:
        failed += 1
        print(f"  FAIL {name}")
        traceback.print_exc()
print(f"\n{len(tests) - failed}/{len(tests)} test đạt")
sys.exit(1 if failed else 0)
