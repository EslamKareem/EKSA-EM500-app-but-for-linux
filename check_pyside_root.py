import sys, importlib
print("python:", sys.executable)
print("version:", sys.version)
print("paths:")
for p in sys.path:
    print("  ", p)
try:
    import PySide6
    print("PySide6:", PySide6.__file__, PySide6.__version__)
except Exception as e:
    print("PySide6 FAIL:", type(e).__name__, e)
