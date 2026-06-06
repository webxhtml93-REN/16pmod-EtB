"""
Step 7 — Shared asset integrity check (read-only). v3.
Correctly decodes v11 compact encoded entries and reads inline entry headers
to locate and hash each shared asset's actual stored bytes.

Encoded entry layout (determined by empirical inspection of PAK bytes):
  12-byte entry (uncompressed, flags[0] != 0x7f):
    bytes 0-3:  packed flags (method=None encoded)
    bytes 4-7:  file offset (uint32 LE, absolute PAK position of inline header)
    bytes 8-11: stored size (uint32 LE)

  20-byte entry (Oodle-compressed, flags[0] == 0x7f):
    bytes 0-3:  packed flags (method=Oodle encoded)
    bytes 4-7:  uncompressed size (uint32 LE)
    bytes 8-11: file offset (uint32 LE, absolute PAK position of inline header)
    bytes 12-15: uncompressed size again (duplicate)
    bytes 16-19: compressed size (uint32 LE)

Inline entry header layout (v4+ without timestamp):
  offset(8) + size(8) + uncomp(8) + method(4) + SHA1(20)
  + [if method!=0: block_count(4) + blocks(N*16)]
  + bEncrypted(1) + comp_block_size(4)
  Uncompressed total: 53 bytes (no blocks)
  1-block Oodle total: 53 + 4 + 16 = 73 bytes
"""
import struct, hashlib, os


def read_u32(data, pos):
    return struct.unpack_from('<I', data, pos)[0]


def read_u64(data, pos):
    return struct.unpack_from('<Q', data, pos)[0]


def parse_full_dir_index(fdi_bytes):
    """Return {full_path: enc_byte_offset}."""
    pos = 0
    dir_count = struct.unpack_from('<i', fdi_bytes, pos)[0]; pos += 4
    result = {}

    def read_fstr(buf, p):
        slen = struct.unpack_from('<i', buf, p)[0]; p += 4
        if slen > 0:
            s = buf[p:p + slen].decode('utf-8', 'replace').rstrip('\x00'); p += slen
        elif slen < 0:
            bc = -slen * 2
            s = buf[p:p + bc].decode('utf-16-le', 'replace').rstrip('\x00'); p += bc
        else:
            s = ''
        return s, p

    for _ in range(dir_count):
        dirname, pos = read_fstr(fdi_bytes, pos)
        file_count = struct.unpack_from('<i', fdi_bytes, pos)[0]; pos += 4
        for _ in range(file_count):
            fname, pos = read_fstr(fdi_bytes, pos)
            enc_idx = struct.unpack_from('<i', fdi_bytes, pos)[0]; pos += 4
            result[dirname + fname] = enc_idx
    return result


def inline_header_size(data, file_offset):
    """Return (method, header_size, compressed_size) from the inline header."""
    method        = read_u32(data, file_offset + 24)   # after offset+size+uncomp
    base_size     = 48                                  # offset(8)+size(8)+uncomp(8)+method(4)+SHA(20)
    if method == 0:
        return method, base_size + 5, read_u64(data, file_offset + 8)
    # Compressed: base + block_count(4) + N*16 + encrypted(1) + comp_block_size(4)
    block_count   = read_u32(data, file_offset + base_size)
    comp_size     = read_u64(data, file_offset + 8)
    header_len    = base_size + 4 + block_count * 16 + 5
    return method, header_len, comp_size


def extract_pak_file_hashes(pak_path):
    """Return {full_path: {'sha256', 'size', 'offset', 'method'}} for all files."""
    with open(pak_path, 'rb') as f:
        data = f.read()

    MAGIC = b'\xe1\x12\x6f\x5a'
    fp = next(i for i in range(len(data) - 4, -1, -1) if data[i:i+4] == MAGIC)
    idx_offset = read_u64(data, fp + 8)
    idx_size   = read_u64(data, fp + 16)
    idx        = data[idx_offset: idx_offset + idx_size]

    p = 0
    slen = struct.unpack_from('<i', idx, p)[0]; p += 4
    if slen > 0:   p += slen
    elif slen < 0: p += (-slen * 2)

    p += 4   # NumEntries
    p += 8   # PathHashSeed

    if struct.unpack_from('<i', idx, p)[0]:   # bHasPathHash
        p += 4 + 8 + 8 + 20
    else:
        p += 4

    fdo, fds = 0, 0
    if struct.unpack_from('<i', idx, p)[0]:   # bHasFullDir
        p += 4
        fdo = read_u64(idx, p); p += 8
        fds = read_u64(idx, p); p += 8
        p += 20
    else:
        p += 4

    enc_count  = struct.unpack_from('<i', idx, p)[0]; p += 4
    enc_bytes  = idx[p: p + enc_count]

    # NOTE: FullDirOffset is an absolute offset in the PAK file, not relative to idx
    fdi = data[fdo: fdo + fds]
    path_to_enc_idx = parse_full_dir_index(fdi)

    results = {}
    for full_path, enc_idx in path_to_enc_idx.items():
        if enc_idx < 0 or enc_idx >= len(enc_bytes):
            results[full_path] = {'error': f'enc_idx {enc_idx} out of range ({len(enc_bytes)}B)'}
            continue

        flag_byte = enc_bytes[enc_idx]
        if flag_byte == 0x7f:
            # 20-byte Oodle-compressed entry
            file_offset = read_u32(enc_bytes, enc_idx + 8)
        else:
            # 12-byte uncompressed (or other method) entry
            file_offset = read_u32(enc_bytes, enc_idx + 4)

        if file_offset + 28 > len(data):
            results[full_path] = {
                'error': f'offset {file_offset} (0x{file_offset:x}) beyond PAK size {len(data)}'
            }
            continue

        try:
            method, hdr_len, comp_size = inline_header_size(data, file_offset)
        except Exception as ex:
            results[full_path] = {'error': f'header parse failed at 0x{file_offset:x}: {ex}'}
            continue

        data_start = file_offset + hdr_len
        data_end   = data_start + comp_size

        if data_end > len(data):
            results[full_path] = {
                'error': f'data [{data_start}:{data_end}] exceeds PAK size {len(data)}'
            }
            continue

        raw = data[data_start: data_end]
        results[full_path] = {
            'offset':     file_offset,
            'data_start': data_start,
            'size':       comp_size,
            'method':     method,
            'sha256':     hashlib.sha256(raw).hexdigest(),
        }
    return results


# ── Main ──────────────────────────────────────────────────────

workspace  = os.path.join(os.path.dirname(os.path.abspath(__file__)), '16pMod')
path_i     = os.path.join(workspace, '16pMod_Interpose.pak')
path_u     = os.path.join(workspace, '16pMod_UE4SS.pak')

print("Parsing 16pMod_Interpose.pak …")
ri = extract_pak_file_hashes(path_i)
print("Parsing 16pMod_UE4SS.pak …")
ru = extract_pak_file_hashes(path_u)

COMP_NAMES = {0: 'None', 1: 'Oodle'}   # as used in these PAKs

print("\n=== Full Asset Inventory ===")
print("\n16pMod_Interpose.pak:")
for k in sorted(ri):
    v = ri[k]
    if 'error' in v:
        print(f"  {k}  ERROR: {v['error']}")
    else:
        print(f"  {k}  size={v['size']}  method={COMP_NAMES.get(v['method'], v['method'])}  sha256={v['sha256'][:16]}…")

print("\n16pMod_UE4SS.pak:")
for k in sorted(ru):
    v = ru[k]
    if 'error' in v:
        print(f"  {k}  ERROR: {v['error']}")
    else:
        print(f"  {k}  size={v['size']}  method={COMP_NAMES.get(v['method'], v['method'])}  sha256={v['sha256'][:16]}…")

SHARED = [
    'DA_16pMod_Shared_Interpose.uasset',
    'DA_16pMod_Shared_Interpose.uexp',
    'DA_16pMod_Shared_UE4SS.uasset',
    'DA_16pMod_Shared_UE4SS.uexp',
    'SG_16pMod.uasset',
    'SG_16pMod.uexp',
]

print("\n=== Shared Asset Integrity Report ===\n")
all_identical = True
for asset in SHARED:
    ki = next((k for k in ri if k.endswith(asset)), None)
    ku = next((k for k in ru if k.endswith(asset)), None)
    vi = ri.get(ki, {}) if ki else {}
    vu = ru.get(ku, {}) if ku else {}

    if 'sha256' in vi and 'sha256' in vu:
        if vi['sha256'] == vu['sha256']:
            print(f"  IDENTICAL   {asset}")
            print(f"              sha256={vi['sha256'][:32]}…  size={vi['size']}")
        else:
            all_identical = False
            print(f"  MISMATCH    {asset}")
            print(f"              Interpose  sha256={vi['sha256'][:32]}…  size={vi['size']}")
            print(f"              UE4SS      sha256={vu['sha256'][:32]}…  size={vu['size']}")
    elif not ki:
        print(f"  ONLY_UE4SS      {asset}")
        all_identical = False
    elif not ku:
        print(f"  ONLY_INTERPOSE  {asset}")
        all_identical = False
    else:
        print(f"  ERROR  {asset}:")
        if 'error' in vi: print(f"         Interpose: {vi['error']}")
        if 'error' in vu: print(f"         UE4SS:     {vu['error']}")
        all_identical = False

print()
if all_identical:
    print("VERDICT: All shared assets are byte-for-byte identical. No action needed.")
else:
    print("VERDICT: Differences detected. Report only — do not modify assets.")
