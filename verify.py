from importlib.machinery import SourceFileLoader
m = SourceFileLoader("ml", "mouse rgb mods").load_module()
print("libusb binding loaded")
print("VID=0x%04X PID=0x%04X" % (m.VID, m.PID))
print("MODES count:", len(m.MODES))
print("COLORS count:", len(m.COLORS))
print("sample mode 0x02:", m.MODES[0x02])
print("sample color 2:", m.COLORS["2"])
