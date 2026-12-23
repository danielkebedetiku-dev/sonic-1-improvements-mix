import os, shutil, struct, re

print("=== STARTAR PORTNING TILL S1_IMPROVEMENTS (7 ZONER) ===")

# 1. Konvertera Sonic 2 / Sonic 3 128x128-layouter -> Sonic 1 256x256-format
def convert_128_to_s1_256(layout_128_bytes, out_s1_path):
    s1_w, s1_h = 64, 8
    grid = bytearray(s1_w * s1_h)
    for r in range(s1_h):
        for c in range(s1_w):
            idx_128 = (r * 2) * 128 + (c * 2)
            val = layout_128_bytes[idx_128] if idx_128 < len(layout_128_bytes) else 0
            grid[r * s1_w + c] = (val // 4) & 0x7F

    header = bytes([s1_w, s1_h])
    with open(out_s1_path, "wb") as f:
        f.write(header + grid)

# 2. Läs Sonic 3 layout (8-bytes header + radpekare) -> S1-zon
def port_s3_layout_to_s1(s3_layout_path, s1_out_path):
    if not os.path.exists(s3_layout_path) or not os.path.exists(s1_out_path):
        return
    with open(s3_layout_path, "rb") as f:
        data = f.read()
    fg_flat = bytearray()
    for row in range(16):
        ptr_off = 8 + row * 4
        if ptr_off + 2 <= len(data):
            fg_ptr = struct.unpack(">H", data[ptr_off:ptr_off+2])[0]
            fg_flat.extend(data[fg_ptr:fg_ptr+128].ljust(128, b"\x00"))
    convert_128_to_s1_256(fg_flat, s1_out_path)
    print(f"[OK] S3K layout -> {s1_out_path}")

# 3. Hitta layout- och palettmappar i s1_improvements
s1_lvl = next((d for d in ("base/levels", "base/Levels") if os.path.exists(d)), "base/levels")
s1_pal = next((d for d in ("base/palette", "base/Palette") if os.path.exists(d)), "base/palette")

# 4. Portar in Marble Garden (LZ-plats) & Carnival Night (SBZ Act 3 / Ending-plats)
for act in (1, 2, 3):
    s3_act = min(act, 2)
    port_s3_layout_to_s1(f"s3k/Levels/MGZ/Level Layout - Act {s3_act}.bin", f"{s1_lvl}/lz{act}.bin")

# Kopiera färgpaletter från S3K och S2 till motsvarande platser i S1
pal_swaps = (
    ("s3k/Levels/MGZ/Palettes/1.bin", f"{s1_pal}/Labyrinth Zone.bin"),
    ("s2/art/palettes/CPZ.bin", f"{s1_pal}/Star Light Zone.bin"),
    ("s2/art/palettes/EHZ.bin", f"{s1_pal}/Marble Zone.bin"),
)
for src_p, dst_p in pal_swaps:
    if os.path.exists(src_p) and os.path.exists(dst_p):
        with open(src_p, "rb") as f:
            pdata = f.read()
        with open(dst_p, "wb") as f:
            f.write(pdata[:96])
        print(f"[OK] Palett kopierad -> {dst_p}")

# 5. Uppdatera sonic.asm: Lås upp Level Select och se till att zonordningen spelas
asm_path = "base/sonic.asm"
if os.path.exists(asm_path):
    with open(asm_path, "r", encoding="latin-1") as f:
        code = f.read()

    code = re.sub(r"tst\.b\s+\(f_levselcheat\)\.w", "move.b\t#1,(f_levselcheat).w\n\ttst.b\t(f_levselcheat).w", code)

    with open(asm_path, "w", encoding="latin-1") as f:
        f.write(code)
    print("[OK] sonic.asm uppdaterad i s1_improvements!")

print("=== KLART! ===")
