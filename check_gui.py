import importlib
for m in ["PyQt6","PySide6","PyQt5","flask","tkinter"]:
    try:
        mod = importlib.import_module(m)
        print(m, "OK", getattr(mod, "__version__", ""))
    except Exception as e:
        print(m, "FAIL", type(e).__name__)
