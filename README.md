# EKSA EM500 Linux RGB Controller

I was bored and wanted to change my mouse RGB light to match my setup sooo... yeah✨
<p align="center">
  <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNW44cXdvcTRseWhjYm5wbTV6a2t3NHJ5OHIxajVsdjJwbHhraHRwOSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/78Z2WxiyuSxSDdz1w6/giphy.gif" width="400" alt="mouse-eating" />
  <br>
  
  
Control the EKSA EM500 (Holtek `04d9:a09f`) mouse RGB lighting on Linux.


## Download

Clone this repo:

```
git clone https://github.com/EslamKareem/EKSA-EM500-app-but-for-linux.git
cd EKSA-EM500-app-but-for-linux
```

## Dependencies

**Arch Linux (pacman):**

```
sudo pacman -S python python-pip libusb
pip install --break-system-packages PySide6
```

**Debian / Ubuntu (apt):**

```
sudo apt update
sudo apt install python3 python3-pip libusb-1.0-0
pip install --break-system-packages PySide6
```

## udev rule (optional)

So the device node is accessible without manual permission tweaks, create:

`/etc/udev/rules.d/99-em500-mouse.rules`

```
SUBSYSTEM=="usb", ATTR{idVendor}=="04d9", ATTR{idProduct}=="a09f", MODE="0666", GROUP="plugdev"
```

Then reload:

```
sudo udevadm control --reload-rules
sudo udevadm trigger
```

> Root is still required to write to the USB device; the app elevates automatically via `pkexec` (graphical password dialog). The udev rule only eases device node access.

## Usage

**Desktop app (start menu shortcut):**

```
python3 mouse_app.py
```

Opens a real window. Pick a mode + color, hit **Apply**. A pkexec password dialog appears the first time — enter your password and the color sends to the mouse. The mouse keeps working as a normal pointer between clicks. No manual `usbhid` unbind needed.

**CLI:**

```
sudo python3 "mouse rgb mods"
```

Choose a mode number or `c` for custom RGB.

**Web GUI:**

```
python3 mouse_gui.py [port]
```

Open `http://localhost:8765` in your browser.

Root is needed to write to the USB device; the app/helper handles elevation automatically. Plug the mouse in before running.
