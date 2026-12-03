from importlib.machinery import SourceFileLoader
m = SourceFileLoader("ml", "mouse rgb mods").load_module()
entries = list(m._usbhid_device_entries())
print("device entries found:", entries)
if entries:
    dev_dir, sub = entries[0]
    print("dev_dir:", dev_dir)
    print("subinterface:", sub)
    # verify we can read idVendor/idProduct
    with open(f"{dev_dir}/idVendor") as fh:
        print("idVendor:", fh.read().strip())
    with open(f"{dev_dir}/idProduct") as fh:
        print("idProduct:", fh.read().strip())
