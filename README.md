To change that RGB light when am changing my wallpaper 
alr alr i just got bored, god forbid a man doing some random things 
<p align="center">
  <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNW44cXdvcTRseWhjYm5wbTV6a2t3NHJ5OHIxajVsdjJwbHhraHRwOSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/78Z2WxiyuSxSDdz1w6/giphy.gif" width="500" alt="rat eating mm lonely alone" />
  <br>

## Download

Clone this repo:

```
git clone https://github.com/EslamKareem/mouse-that-can-change-colors.git
cd mouse-that-can-change-colors
```

## Usage

This controls the EKSA EM500 (Holtek `04d9:a09f`) mouse RGB lighting.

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
