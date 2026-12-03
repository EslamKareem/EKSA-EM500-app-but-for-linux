#!/usr/bin/env python3
"""Headless USB helper for EKSA EM500 Mouse RGB.

Run as root (via pkexec from mouse_app.py):
    python3 mouse_usb_helper.py <mode> <r> <g> <b>
    python3 mouse_usb_helper.py off

Temporarily unbinds the kernel usbhid driver from this mouse so libusb can
write the lighting command, then rebinds it so the mouse keeps working as a
normal pointer. Fully automatic - no manual unbind commands needed.
"""

import importlib.util
import importlib.machinery
import os
import sys
import time

_HELPER_DIR = os.path.dirname(os.path.abspath(__file__))
_VID = 0x04D9
_PID = 0xA09F


def _load_driver():
    _loader = importlib.machinery.SourceFileLoader(
        "ml", os.path.join(_HELPER_DIR, "mouse rgb mods"))
    _spec = importlib.util.spec_from_loader("ml", _loader)
    _mod = importlib.util.module_from_spec(_spec)
    _loader.exec_module(_mod)
    return _mod


def _device_entries():
    """Yield (sysfs_dir, subinterface) for this mouse's usbhid interfaces."""
    base = "/sys/bus/usb/devices"
    try:
        entries = os.listdir(base)
    except OSError:
        return
    vid_hex = "%04x" % _VID
    pid_hex = "%04x" % _PID
    for entry in entries:
        iv = os.path.join(base, entry, "idVendor")
        ip = os.path.join(base, entry, "idProduct")
        try:
            with open(iv) as fh:
                vid = fh.read().strip()
            with open(ip) as fh:
                pid = fh.read().strip()
        except OSError:
            continue
        if vid.lower() != vid_hex or pid.lower() != pid_hex:
            continue
        dev_dir = os.path.join(base, entry)
        try:
            subs = os.listdir(dev_dir)
        except OSError:
            subs = []
        for sub in subs:
            if ":" in sub:
                yield dev_dir, sub
        break


def _write_driver(path, value):
    try:
        with open(path, "w") as fh:
            fh.write(value + "\n")
    except OSError:
        pass


def _unbind():
    if os.geteuid() != 0:
        return
    for dev_dir, sub in _device_entries():
        _write_driver("/sys/bus/usb/drivers/usbhid/unbind", sub)


def _rebind():
    if os.geteuid() != 0:
        return
    for dev_dir, sub in _device_entries():
        _write_driver("/sys/bus/usb/drivers/usbhid/bind", sub)


def main():
    if len(sys.argv) not in (2, 5):
        print("usage: mouse_usb_helper.py <mode> <r> <g> <b>", file=sys.stderr)
        print("       mouse_usb_helper.py off", file=sys.stderr)
        return 2

    mod = _load_driver()

    if sys.argv[1] == "off":
        mode, r, g, b = 0x00, 0, 0, 0
    else:
        try:
            mode = int(sys.argv[1], 0)
            r = int(sys.argv[2])
            g = int(sys.argv[3])
            b = int(sys.argv[4])
        except ValueError:
            print("error: invalid numeric arguments", file=sys.stderr)
            return 2
        if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
            print("error: RGB values must be 0-255", file=sys.stderr)
            return 2
        if mode not in mod.MODES:
            print("error: mode 0x%02x not in MODES" % mode, file=sys.stderr)
            return 2

    _unbind()
    time.sleep(0.1)
    try:
        mouse = mod.Mouse()
        try:
            mouse.set_mode_color(int(mode), 0xFF, 0x00, int(r), int(g), int(b))
        finally:
            mouse.close()
    except Exception as e:  # noqa: BLE001
        _rebind()
        time.sleep(0.1)
        print("error: %s" % e, file=sys.stderr)
        return 1
    _rebind()
    time.sleep(0.1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
