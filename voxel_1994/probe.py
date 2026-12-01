import bpy
print("VER:", bpy.app.version_string)
print("ENGINES:", [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items])
prefs = bpy.context.preferences.addons["cycles"].preferences
types = [t.identifier for t in prefs.bl_rna.properties["compute_device_type"].enum_items]
print("CYCLES_TYPES:", types)
for t in types:
    if t == "NONE":
        continue
    try:
        prefs.compute_device_type = t
        prefs.get_devices()
        devs = [(d.name, d.type, d.use) for d in prefs.devices]
        if devs:
            print(f"  [{t}]:", devs)
    except Exception as e:
        print(f"  [{t}] err:", e)
