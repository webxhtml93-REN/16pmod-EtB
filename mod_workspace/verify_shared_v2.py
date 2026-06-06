"""
Step 7 — Shared asset integrity check (read-only). v2.
Uses the v11 full directory index + encoded entries + inline entry headers
to locate and hash each shared asset's actual stored bytes.
"""
import struct, hashlib, os


def read_u32(data, pos):
    return struct.unpack_from('<I', data, pos)[0]


def read_u64(data, pos):
    return struct.unpack_from('<Q', data, pos)[0]


def decode_encoded_entries(enc_bytes):
    """
    Decode all entries from the compact encoded entries blob.
    Each entry is stored as:
      bytes 0-3: flags/method packed (e0 upper byte = Oodle present in PAK)
      bytes 4-7: file offset (uint32 LE, absolute in PAK)
      bytes 8-11: stored size (uint32 LE)
    Total 12 bytes per entry for simple (no-block) files,
    or 20 bytes for multi-block (0x7f flag byte) entries.
    """
    pos = 0
    entries = []
    while pos < len(enc_bytes):
        if pos + 12 > len(enc_bytes):
            break
        # Peek at the flag byte (little-endian, so byte 0 first)
        flag_lo = enc_bytes[pos]
        if flag_lo == 0x7f:
            # multi-block entry: 20 bytes
            # structure: flags(4) + offset(4) + comp_size(4) + uncomp(4) + hash/block_info(4)
            if pos + 20 > len(enc_bytes):
                break
            raw_offset    = read_u32(enc_bytes, pos + 4)
            raw_comp_size = read_u32(enc_bytes, pos + 8)
            entries.append({'offset': raw_offset, 'size': raw_comp_size,
                             'entry_len': 20, 'compressed': True})
            pos += 20
        else:
            # simple entry: 12 bytes
            raw_offset = read_u32(enc_bytes, pos + 4)
            raw_size   = read_u32(enc_bytes, pos + 8)
            entries.append({'offset': raw_offset, 'size': raw_size,
                             'entry_len': 12, 'compressed': False})
            pos += 12
    return entries


def parse_full_dir_index(fdi_bytes):
    """
    Parse the v11 full directory index.
    Returns {full_path: enc_byte_offset} where enc_byte_offset indexes
    into the encoded entries blob.
    """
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


def extract_pak_file_hashes(pak_path):
    """
    Return {full_path: {'sha256', 'size', 'offset'}} for all files in the PAK.
    Reads actual raw stored bytes (post-inline-header) from the PAK.
    """
    with open(pak_path, 'rb') as f:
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

    if struct.unpack_from('<i', idx, p)[0]:   # bHasPathHash
        p += 4 + 8 + 8 + 20
    else:
        p += 4

    fdo, fds = 0, 0
    if struct.unpack_from('<i', idx, p)[0]:   # bHasFullDir
        p += 4
        fdo = struct.unpack_from('<Q', idx, p)[0]; p += 8
        fds = struct.unpack_from('<Q', idx, p)[0]; p += 8
        p += 20
    else:
        p += 4

    enc_count = struct.unpack_from('<i', idx, p)[0]; p += 4
    enc_bytes  = idx[p: p + enc_count]

    fdi = data[fdo: fdo + fds]
    path_to_enc_idx = parse_full_dir_index(fdi)
    enc_entries = decode_encoded_entries(enc_bytes)

    # Convert enc byte offset → entry index
    # (enc entries are stored sequentially; we need to map byte offset → entry)
    byte_to_entry = {}
    cur_byte = 0
    for i, e in enumerate(enc_entries):
        byte_to_entry[cur_byte] = e
        cur_byte += e['entry_len']

    results = {}
    for full_path, enc_idx in path_to_enc_idx.items():
        entry = byte_to_entry.get(enc_idx)
        if not entry:
            results[full_path] = {'error': f'enc_idx {enc_idx} not found in decoded entries'}
            continue

        file_offset = entry['offset']

        # Determine inline entry header size at file_offset
        # Inline header: offset(8)+size(8)+uncomp(8)+method(4)+SHA(20)+enc(1)+blocksize(4)=53B
        # PLUS if compressed: block_count(4)+N×block(16)
        method = read_u32(data, file_offset + 24)
        if method == 0:
            header_len = 53
        else:
            blk_count  = read_u32(data, file_offset + 53)
            header_len = 53 + 4 + blk_count * 16

        data_start = file_offset + header_len
        data_size  = entry['size']

        raw = data[data_start: data_start + data_size]
        results[full_path] = {
            'offset':    file_offset,
            'data_start': data_start,
            'size':      data_size,
            'sha256':    hashlib.sha256(raw).hexdigest(),
        }
    return results


# ── Main ──────────────────────────────────────────────────────

workspace = os.path.join(os.path.dirname(os.path.abspath(__file__)), '16pMod')
path_i = os.path.join(workspace, '16pMod_Interpose.pak')
path_u = os.path.join(workspace, '16pMod_UE4SS.pak')

print("Parsing 16pMod_Interpose.pak …")
ri = extract_pak_file_hashes(path_i)
print("Parsing 16pMod_UE4SS.pak …")
ru = extract_pak_file_hashes(path_u)

print("\n=== Full Asset Inventory ===")
print("\n16pMod_Interpose.pak:")
for k in sorted(ri):
    v = ri[k]
    if 'error' in v:
        print(f"  {k}  ERROR: {v['error']}")
    else:
        print(f"  {k}  size={v['size']}  sha256={v['sha256'][:16]}…")

print("\n16pMod_UE4SS.pak:")
for k in sorted(ru):
    v = ru[k]
    if 'error' in v:
        print(f"  {k}  ERROR: {v['error']}")
    else:
        print(f"  {k}  size={v['size']}  sha256={v['sha256'][:16]}…")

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
            print(f"  IDENTICAL   {asset}  sha256={vi['sha256'][:16]}…  size={vi['size']}")
        else:
            all_identical = False
            print(f"  MISMATCH    {asset}")
            print(f"              Interpose sha256={vi['sha256'][:16]}…  size={vi['size']}")
            print(f"              UE4SS     sha256={vu['sha256'][:16]}…  size={vu['size']}")
    elif not ki:
        print(f"  ONLY_UE4SS      {asset}")
        all_identical = False
    elif not ku:
        print(f"  ONLY_INTERPOSE  {asset}")
        all_identical = False
    else:
        print(f"  ERROR  {asset}: {vi.get('error','')} / {vu.get('error','')}")
        all_identical = False

print()
if all_identical:
    print("VERDICT: All shared assets byte-for-byte identical. No action needed.")
else:
    print("VERDICT: MISMATCH detected. Report only — do not modify assets.")
