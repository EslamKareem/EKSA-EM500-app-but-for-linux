import ctypes.util
print("usb-1.0 ->", ctypes.util.find_library("usb-1.0"))
print("libusb-1.0 ->", ctypes.util.find_library("libusb-1.0"))
try:
    import tkinter
    print("tkinter OK", tkinter.TkVersion)
except Exception as e:
    print("tkinter FAIL", repr(e))
