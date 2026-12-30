# Falcor's PLY loader (Assimp) skips a newline byte that directly follows the header. If the first coordinate starts with 0x0A, the data are
# misaligned and the mesh is dropped. The least significant byte is changed to 0x0B (relative change of one coordinate: 1e-7). Originals: scenes/ply_original
import pathlib,shutil,struct
for p in sorted(pathlib.Path('scenes/bitterli').glob('*/models/*.ply')):
    b=bytearray(p.read_bytes()); k=b.index(b'end_header\n')+11
    if b[k]!=10: continue
    bk=pathlib.Path('scenes/ply_original')/p.parent.parent.name/p.name; bk.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,bk)
    a=struct.unpack_from('<f',b,k)[0]; b[k]=11; p.write_bytes(b); print(p.parent.parent.name,p.name,a,'->',struct.unpack_from('<f',b,k)[0])
