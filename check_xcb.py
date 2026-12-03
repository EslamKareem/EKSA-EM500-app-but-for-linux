import os, glob
print("DISPLAY:", os.environ.get("DISPLAY"))
print("XAUTHORITY:", os.environ.get("XAUTHORITY"))
print("user site-packages PySide6 plugins:")
for p in glob.glob("/home/eslam/.local/lib/python3.14/site-packages/PySide6/**/libqxcb*", recursive=True):
    print("  ", p)
