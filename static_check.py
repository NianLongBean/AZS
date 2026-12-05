"""
static_check.py - Dò tên CHƯA ĐỊNH NGHĨA trong các module game (kiểu pyflakes rút gọn, không cần cài gì).
Chạy:  python tests/static_check.py
"""
import ast
import builtins
import importlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import pygame  # noqa: F401
except ImportError:
    import fake_pygame
    fake_pygame.install()

MODULES = ["config", "logic", "sound", "renderer", "zombie_maze", "shop", "menu", "pause", "ending", "savedata",
           "search", "sprites", "themes", "levelgen", "display", "keybinds", "keysettings"]


def bound_names(fn):
    names = set()
    args = fn.args
    for a in args.posonlyargs + args.args + args.kwonlyargs:
        names.add(a.arg)
    for a in (args.vararg, args.kwarg):
        if a:
            names.add(a.arg)
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for al in node.names:
                names.add((al.asname or al.name).split(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            names.update(node.names)
    return names


def check(modname):
    mod = importlib.import_module(modname)
    path = mod.__file__
    tree = ast.parse(open(path, encoding="utf-8").read())
    module_names = set(dir(mod)) | set(dir(builtins))
    problems = []

    def visit(node, inherited):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                if isinstance(child, ast.Lambda):
                    own = {a.arg for a in child.args.args + child.args.kwonlyargs}
                    if child.args.vararg:
                        own.add(child.args.vararg.arg)
                else:
                    own = bound_names(child)
                scope = inherited | own
                for sub in ast.walk(child):
                    if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load) and sub.id not in scope | module_names:
                        problems.append((child.lineno, getattr(sub, "lineno", 0), sub.id))
                visit(child, scope)
            else:
                visit(child, inherited)

    visit(tree, set())
    return sorted(set(problems))


if __name__ == "__main__":
    bad = 0
    for name in MODULES:
        for _fn, line, ident in check(name):
            print(f"{name}.py:{line}: tên chưa định nghĩa '{ident}'")
            bad += 1
    print("OK: không có tên chưa định nghĩa" if not bad else f"{bad} vấn đề")
    sys.exit(1 if bad else 0)
