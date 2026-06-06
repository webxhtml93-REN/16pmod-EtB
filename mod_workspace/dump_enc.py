import struct, os

def dump_pak_structure(path):
    with open(path, 'rb') as f:
        data = f.read()
    name = os.path.basename(path)

    MAGIC = b'\xe1\x12\x6f\x5a'
    fp = next(i for i in range(len(data)-4,-1,-1) if data[i:i+4] == MAGIC)
    idx_offset, idx_size = struct.unpack_from('<QQ', data, fp+8)
    idx = data[idx_offset: idx_offset+idx_size]

    p = 0
    slen = struct.unpack_from('<i', idx, p)[0]; p += 4
    if slen > 0: p += slen
    elif slen < 0: p += (-slen*2)
    p += 4   # NumEntries
    p += 8   # PathHashSeed
    bHPH = struct.unpack_from('<i', idx, p)[0]; p += 4
    if bHPH: p += 8+8+20
    bHFD = struct.unpack_from('<i', idx, p)[0]; p += 4
    FDO, FDS = 0, 0
    if bHFD:
        FDO = struct.unpack_from('<Q', idx, p)[0]; p += 8
        FDS = struct.unpack_from('<Q', idx, p)[0]; p += 8
        p += 20
    enc_count = struct.unpack_from('<i', idx, p)[0]; p += 4
    enc_data = idx[p: p+enc_count]

    print(f"\n{name}: FDO=0x{FDO:x}({FDO}) FDS={FDS} EncBytes={enc_count}")
    print(f"EncBytes hex:  {enc_data.hex()}")

    fdi = data[FDO: FDO+FDS]
    print(f"FullDirIdx ({len(fdi)}B): {fdi.hex()}")

for pak in [
    r'C:\Users\ibfli\ClaudeRoom\mod_workspace\16pMod\16pMod_Interpose.pak',
    r'C:\Users\ibfli\ClaudeRoom\mod_workspace\16pMod\16pMod_UE4SS.pak',
]:
    dump_pak_structure(pak)
