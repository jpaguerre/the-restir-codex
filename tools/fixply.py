"""Avoids an error of Falcor's PLY loader, which skips a newline byte that follows the header.

Such a first byte is changed from 0x0A to 0x0B (relative change of one coordinate: 1e-7)."""

import pathlib, shutil, struct

ROOT = pathlib.Path(__file__).resolve().parents[1]
HEADER_END = b"end_header\n"

for path in sorted((ROOT / "scenes/bitterli").glob("*/models/*.ply")):
    data = bytearray(path.read_bytes())
    begin = data.index(HEADER_END) + len(HEADER_END)
    if data[begin] != 0x0A:
        continue
    scene = path.parent.parent.name
    backup = ROOT / "scenes/ply_original" / scene / path.name
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, backup)
    old = struct.unpack_from("<f", data, begin)[0]
    data[begin] = 0x0B
    path.write_bytes(data)
    print(scene, path.name, old, "->", struct.unpack_from("<f", data, begin)[0])
