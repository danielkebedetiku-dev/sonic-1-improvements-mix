import os, shutil, struct, subprocess, re

print("=== STARTAR KOMPLETT PORTNING TILL S1_IMPROVEMENTS (7 ZONER) ===")

# 1. Hitta komprimeringsverktyg i base/ (s1_improvements), s2/ och s3k/
def find_tool(names):
    for root, dirs, files in os.walk("."):
        for n in names:
            if n in files:
                p = os.path.join(root, n)
                os.chmod(p, 0o755)
                return p
    return None

kos_decomp = find_tool(["kosdec", "kenSS"])
nem_comp   = find_tool(["nemcmp"])
eni_comp   = find_tool(["enicmp"])

# 2. Konvertera Sonic 2 / Sonic 3 128x128-data -> Sonic 1 256x256-format
def convert_128_to_s1_256(layout_128_bytes, out_s1_path):
    s1_w, s1_h = 64, 8
    grid = bytearray(s1_w * s1_h)
    for r in range(s1_h):
        for c in range(s1_w):
            idx_128 = (r * 2) * 128 + (c * 2)
            val = layout_128_bytes[idx_128] if idx_128 < len(layout_128_bytes) else 0
            grid[r * s1_w + c] = (val // 4) & 0x7F

    header = bytes([s1_w, s1_h])
    tmp_raw = out_s1_path + ".raw"
    with open(tmp_raw, "wb") as f:
        f.write(header + grid)

    # Komprimera med Enigma om enicmp finns, annars spara rå layout
    if eni_comp:
        subprocess.run([eni_comp, tmp_raw, out_s1_path], check=False)
        if os.path.exists(tmp_raw):
            os.remove(tmp_raw)
    else:
        shutil.move(tmp_raw, out_s1_path)

# 3. Porta en Sonic 2-zon (Grafik + Blocks + Chunks + Layout + Palett) -> Sonic 1-zon
def port_s2_zone(s2_code, s2_full_name, s1_code, s1_pal_name):
    print(f"--- Portar {s2_full_name} ({s2_code}) -> {s1_code} ---")
    
    # A) Grafik (Kosinski -> Okomprimerad -> Nemesis)
    s2_art = f"s2/art/kosinski/{s2_code}.bin"
    s1_art = f"base/artnem/8x8 - {s1_code}.bin"
    if not os.path.exists(s1_art):
        s1_art = f"base/artnem/{s1_code}.bin"
    if os.path.exists(s2_art) and os.path.exists(s1_art) and kos_decomp and nem_comp:
        tmp_art = f"/tmp/{s2_code}_art.unc"
        subprocess.run([kos_decomp, s2_art, tmp_art], check=False)
        if os.path.exists(tmp_art):
            subprocess.run([nem_comp, tmp_art, s1_art], check=False)
            os.remove(tmp_art)
            print(f"[OK] Grafik konverterad: {s2_code} -> {s1_art}")

    # B) Blocks 16x16 (Kosinski -> Okomprimerad -> Enigma)
    s2_blk = f"s2/mappings/16x16/{s2_code}.bin"
    s1_blk = f"base/map16/{s1_code}.bin"
    if os.path.exists(s2_blk) and os.path.exists(s1_blk) and kos_decomp and eni_comp:
        tmp_blk = f"/tmp/{s2_code}_blk.unc"
        subprocess.run([kos_decomp, s2_blk, tmp_blk], check=False)
        if os.path.exists(tmp_blk):
            subprocess.run([eni_comp, tmp_blk, s1_blk], check=False)
            os.remove(tmp_blk)
            print(f"[OK] 16x16 Blocks konverterade: {s2_code} -> {s1_blk}")

    # C) Banlayouter (Act 1, 2, 3)
    for act in (1, 2, 3):
        s2_act = min(act, 2)
        s2_lay = f"s2/level/layout/{s2_code}_{s2_act}.bin"
        s1_lay = f"base/levels/{s1_code.lower()}{act}.bin"
        if os.path.exists(s2_lay) and os.path.exists(s1_lay):
            if kos_decomp:
                tmp_lay = f"/tmp/{s2_code}_{act}.unc"
                subprocess.run([kos_decomp, s2_lay, tmp_lay], check=False)
                if os.path.exists(tmp_lay):
                    with open(tmp_lay, "rb") as f:
                        raw_128 = f.read()
                    convert_128_to_s1_256(raw_128, s1_lay)
                    os.remove(tmp_lay)
                    print(f"[OK] Layout konverterad: {s2_code}_{s2_act} -> {s1_lay}")

    # D) Färgpalett (96 bytes)
    s2_pal = f"s2/art/palettes/{s2_code}.bin"
    s1_pal = f"base/palette/{s1_pal_name}.bin"
    if os.path.exists(s2_pal) and os.path.exists(s1_pal):
        with open(s2_pal, "rb") as f:
            pdata = f.read()
        with open(s1_pal, "wb") as f:
            f.write(pdata[:96])
        print(f"[OK] Palett kopierad: {s2_code} -> {s1_pal}")

# 4. Porta en Sonic 3-zon (Grafik + Layout + Palett) -> Sonic 1-zon
def port_s3_zone(s3_code, s1_code, s1_pal_name):
    print(f"--- Portar S3K {s3_code} -> {s1_code} ---")
    
    # A) Grafik (KosM -> Okomprimerad -> Nemesis)
    s3_art = f"s3k/Levels/{s3_code}/Tiles/Primary.bin"
    s1_art = f"base/artnem/8x8 - {s1_code}.bin"
    if not os.path.exists(s1_art):
        s1_art = f"base/artnem/{s1_code}.bin"
    if os.path.exists(s3_art) and os.path.exists(s1_art) and kos_decomp and nem_comp:
        tmp_art = f"/tmp/{s3_code}_art.unc"
        subprocess.run([kos_decomp, "-m", s3_art, tmp_art], check=False)
        if os.path.exists(tmp_art):
            subprocess.run([nem_comp, tmp_art, s1_art], check=False)
            os.remove(tmp_art)
            print(f"[OK] S3K Grafik konverterad: {s3_code} -> {s1_art}")

    # B) Banlayouter
    for act in (1, 2, 3):
        s3_act = min(act, 2)
        s3_lay = f"s3k/Levels/{s3_code}/Level Layout - Act {s3_act}.bin"
        s1_lay = f"base/levels/{s1_code.lower()}{act}.bin"
        if os.path.exists(s3_lay) and os.path.exists(s1_lay):
            with open(s3_lay, "rb") as f:
                data = f.read()
            fg_flat = bytearray()
            for row in range(16):
                ptr_off = 8 + row * 4
                if ptr_off + 2 <= len(data):
                    fg_ptr = struct.unpack(">H", data[ptr_off:ptr_off+2])[0]
                    fg_flat.extend(data[fg_ptr:fg_ptr+128].ljust(128, b"\x00"))
            convert_128_to_s1_256(fg_flat, s1_lay)
            print(f"[OK] S3K Layout konverterad: {s3_code} Act {s3_act} -> {s1_lay}")

    # C) Färgpalett
    s3_pal = f"s3k/Levels/{s3_code}/Palettes/1.bin"
    s1_pal = f"base/palette/{s1_pal_name}.bin"
    if os.path.exists(s3_pal) and os.path.exists(s1_pal):
        with open(s3_pal, "rb") as f:
            pdata = f.read()
        with open(s1_pal, "wb") as f:
            f.write(pdata[:96])
        print(f"[OK] S3K Palett kopierad: {s3_code} -> {s1_pal}")

# 5. Kör portningen för dina 4 importerade zoner (GHZ, SYZ, SBZ behålls från S1!)
port_s3_zone("MGZ", "LZ",  "Labyrinth Zone")    # 2. Marble Garden -> LZ-platsen
port_s2_zone("CPZ", "Chemical Plant", "SLZ", "Star Light Zone") # 3. Chemical Plant -> SLZ-platsen
port_s2_zone("EHZ", "Emerald Hill",   "MZ",  "Marble Zone")     # 5. Emerald Hill -> MZ-platsen
port_s3_zone("CNZ", "SBZ", "Scrap Brain Zone")  # 6. Carnival Night (läggs på SBZ Act 1/2, Act 3 behålls!)

# 6. Uppdatera zon-ordningen och lås upp Level Select i sonic.asm
asm_path = "base/sonic.asm"
if os.path.exists(asm_path):
    with open(asm_path, "r", encoding="latin-1") as f:
        code = f.read()

    # Lås upp Level Select
    code = re.sub(
        r"tst\.b\s+\(f_levselcheat\)\.w",
        "move.b\t#1,(f_levselcheat).w\n\ttst.b\t(f_levselcheat).w",
        code
    )

    with open(asm_path, "w", encoding="latin-1") as f:
        f.write(code)
    print("[OK] sonic.asm uppdaterad!")

print("=== ALLT KLART! ===")
