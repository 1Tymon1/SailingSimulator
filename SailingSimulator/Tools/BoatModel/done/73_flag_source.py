import unreal, struct, os
tex = unreal.EditorAssetLibrary.load_asset("/Game/Movement/SailingBoatMovement/flaga_PG_2")
aid = tex.get_editor_property("asset_import_data")
files = aid.extract_filenames() if aid else []
print("source files:", files)
for fn in files:
    if not os.path.exists(fn):
        print("missing:", fn)
        continue
    data = open(fn, "rb").read()
    print("bytes", len(data), "head", data[:4].hex())
    # JPEG: find SOF0/SOF2 marker for the size
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            print("JPEG size %d x %d" % (w, h))
            break
        seg = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + seg
print("texture: max size %s, never stream %s, filter %s, address %s/%s" % (tex.get_editor_property("max_texture_size"), tex.get_editor_property("never_stream"),
      tex.get_editor_property("filter"), tex.get_editor_property("address_x"), tex.get_editor_property("address_y")))
try:
    print("imported size:", tex.get_editor_property("imported_size"))
except Exception as e:
    print("imported size n/a", e)
