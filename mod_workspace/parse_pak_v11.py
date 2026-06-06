import struct, hashlib, os

def decode_var(buf, pos, nbytes):
    val = 0
    for i in range(nbytes):
        val |= buf[pos + i] << (i * 8)
    return val, pos + nbytes


def decode_encoded_entry(enc, pos):
    """Decode one FPakEntry from the v11 compact encoded entries blob."""
    if pos >= len(enc):
        return None, pos
    flags = enc[pos]; pos += 1

    # bits 7-6: offset byte count (0=1,1=2,2=4,3=8)
    # bits 5-4: compressed size byte count
    # bits 3-2: uncompressed size byte count
    # bit 1: encrypted
    # bit 0: has compression blocks
    off_sz    = 1 << ((flags >> 6) & 3)
    sz_sz     = 1 << ((flags >> 4) & 3)
    uncomp_sz = 1 << ((flags >> 2) & 3)
    encrypted  = bool(flags & 2)
    has_blocks = bool(flags & 1)

    offset, pos = decode_var(enc, pos, off_sz)
    size,   pos = decode_var(enc, pos, sz_sz)
    uncomp, pos = decode_var(enc, pos, uncomp_sz)

    blocks = []
    comp_method = 0
    if has_blocks:
        blk_count   = struct.unpack_from('<I', enc, pos)[0]; pos += 4
        comp_method = struct.unpack_from('<I', enc, pos)[0]; pos += 4
        for _ in range(blk_count):
            bs  = struct.unpack_from('<Q', enc, pos)[0]; pos += 8
            be_ = struct.unpack_from('<Q', enc, pos)[0]; pos += 8
            blocks.append((bs, be_))

    return {
        'offset': offset, 'size': size, 'uncomp': uncomp,
        'encrypted': encrypted, 'comp_method': comp_method,
        'blocks': blocks,
    }, pos


def parse_v11_pak(path):
    with open(path, 'rb') as f:
        data = f.read()

    MAGIC = b'\xe1\x12\x6f\x5a'
    fp = next(i for i in range(len(data) - 4, -1, -1) if data[i:i+4] == MAGIC)
    idx_offset, idx_size = struct.unpack_from('<QQ', data, fp + 8)
    idx = data[idx_offset: idx_offset + idx_size]

    p = 0
    slen = struct.unpack_from('<i', idx, p)[0]; p += 4
    if slen > 0:   p += slen
    elif slen < 0: p += (-slen * 2)

    p += 4   # NumEntries
    p += 8   # PathHashSeed

    bHasPathHash = struct.unpack_from('<i', idx, p)[0]; p += 4
    if bHasPathHash:
        p += 8 + 8 + 20  # PathHashOffset + Size + SHA

    bHasFullDir = struct.unpack_from('<i', idx, p)[0]; p += 4
    FullDirOffset, FullDirSize = 0, 0
    if bHasFullDir:
        FullDirOffset = struct.unpack_from('<Q', idx, p)[0]; p += 8
        FullDirSize   = struct.unpack_from('<Q', idx, p)[0]; p += 8
        p += 20  # SHA

    enc_count = struct.unpack_from('<i', idx, p)[0]; p += 4
    enc_data  = idx[p: p + enc_count]

    # Parse full directory index (absolute PAK offset)
    fdi = data[FullDirOffset: FullDirOffset + FullDirSize]

    def read_fstr(buf, pos):
        slen2 = struct.unpack_from('<i', buf, pos)[0]; pos += 4
        if slen2 > 0:
            s = buf[pos:pos + slen2].decode('utf-8', 'replace').rstrip('\x00'); pos += slen2
        elif slen2 < 0:
            bc = -slen2 * 2
            s = buf[pos:pos + bc].decode('utf-16-le', 'replace').rstrip('\x00'); pos += bc
        else:
            s = ''
        return s, pos

    fp2 = 0
    dir_count = struct.unpack_from('<i', fdi, fp2)[0]; fp2 += 4

    entries = {}   # full_path -> enc_idx
    for _ in range(dir_count):
        dirname, fp2 = read_fstr(fdi, fp2)
        file_count = struct.unpack_from('<i', fdi, fp2)[0]; fp2 += 4
        for _ in range(file_count):
            fname, fp2 = read_fstr(fdi, fp2)
            enc_idx = struct.unpack_from('<i', fdi, fp2)[0]; fp2 += 4
            full_path = dirname + fname
            entries[full_path] = enc_idx

    # Decode each entry and hash the raw stored bytes
    results = {}
    for full_path, enc_idx in entries.items():
        entry, _ = decode_encoded_entry(enc_data, enc_idx)
        if entry:
            raw = data[entry['offset']: entry['offset'] + entry['size']]
            results[full_path] = {
                'offset':  entry['offset'],
                'size':    entry['size'],
                'uncomp':  entry['uncomp'],
                'sha256':  hashlib.sha256(raw).hexdigest(),
            }
    return results


SHARED = [
    'DA_16pMod_Shared_Interpose.uasset',
    'DA_16pMod_Shared_Interpose.uexp',
    'DA_16pMod_Shared_UE4SS.uasset',
    'DA_16pMod_Shared_UE4SS.uexp',
    'SG_16pMod.uasset',
    'SG_16pMod.uexp',
]

workspace = os.path.join(os.path.dirname(os.path.abspath(__file__)), '16pMod')
path_i = os.path.join(workspace, '16pMod_Interpose.pak')
path_u = os.path.join(workspace, '16pMod_UE4SS.pak')

print("Parsing Interpose PAK...")
ri = parse_v11_pak(path_i)
print("Parsing UE4SS PAK...")
ru = parse_v11_pak(path_u)

print("\n=== Full Asset Inventory ===")
print("\nInterpose PAK:")
for k, v in sorted(ri.items()):
    print(f"  {k}  size={v['size']}  sha256={v['sha256'][:16]}...")
print("\nUE4SS PAK:")
for k, v in sorted(ru.items()):
    print(f"  {k}  size={v['size']}  sha256={v['sha256'][:16]}...")

print("\n=== Shared Asset Integrity Report ===\n")
all_identical = True
for asset in SHARED:
    key_i = next((k for k in ri if k.endswith(asset)), None)
    key_u = next((k for k in ru if k.endswith(asset)), None)
    if key_i and key_u:
        if ri[key_i]['sha256'] == ru[key_u]['sha256']:
            print(f"  IDENTICAL  {asset}  sha256={ri[key_i]['sha256'][:16]}...  size={ri[key_i]['size']}")
        else:
            all_identical = False
            print(f"  MISMATCH   {asset}")
            print(f"             Interpose: sha256={ri[key_i]['sha256'][:16]}...  size={ri[key_i]['size']}")
            print(f"             UE4SS:     sha256={ru[key_u]['sha256'][:16]}...  size={ru[key_u]['size']}")
    elif key_i:
        print(f"  ONLY_INTERPOSE  {asset}")
        all_identical = False
    elif key_u:
        print(f"  ONLY_UE4SS      {asset}")
        all_identical = False
    else:
        print(f"  MISSING_BOTH    {asset}")
        all_identical = False

print()
if all_identical:
    print("VERDICT: All shared assets are byte-for-byte identical. No action needed.")
else:
    print("VERDICT: MISMATCH or missing assets detected. See above.")
