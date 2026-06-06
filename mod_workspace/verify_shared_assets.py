"""
Step 7 — Shared asset integrity check (read-only).
Compares DA_16pMod_Shared_Interpose, DA_16pMod_Shared_UE4SS, SG_16pMod
between 16pMod_Interpose.pak and 16pMod_UE4SS.pak.
"""
import struct, hashlib, os, sys

def read_pak_entries(path):
    """Extract {filename: bytes} for all files in a v11 PAK.

    v11 stores the file list in the path-hash index footer region.
    We recover names from the visible ASCII index section and then
    read each file's raw (potentially compressed) bytes.
    Returns dict: relative_path -> {'offset':int, 'size':int, 'hash': sha256_hex}
    """
    with open(path, 'rb') as f:
        data = f.read()

    MAGIC = b'\xe1\x12\x6f\x5a'
    pos = next(
        (i for i in range(len(data) - 4, -1, -1) if data[i:i+4] == MAGIC),
        None
    )
    if pos is None:
        raise ValueError(f"No PAK magic in {path}")

    idx_offset, idx_size = struct.unpack_from('<QQ', data, pos + 8)
    idx = data[idx_offset: idx_offset + idx_size]

    # Parse mount point
    p = 0
    slen = struct.unpack_from('<i', idx, p)[0]; p += 4
    if slen > 0:
        p += slen
    elif slen < 0:
        p += (-slen * 2)

    entry_count = struct.unpack_from('<i', idx, p)[0]; p += 4

    entries = {}
    for _ in range(entry_count):
        # filename FString
        slen2 = struct.unpack_from('<i', idx, p)[0]; p += 4
        if slen2 > 0:
            fname = idx[p:p + slen2].decode('utf-8', 'replace').rstrip('\x00'); p += slen2
        elif slen2 < 0:
            bc = -slen2 * 2
            fname = idx[p:p + bc].decode('utf-16-le', 'replace').rstrip('\x00'); p += bc
        else:
            fname = ''

        e_offset  = struct.unpack_from('<Q', idx, p)[0]; p += 8
        e_size    = struct.unpack_from('<Q', idx, p)[0]; p += 8
        e_uncomp  = struct.unpack_from('<Q', idx, p)[0]; p += 8
        comp_meth = struct.unpack_from('<I', idx, p)[0]; p += 4
        p += 20  # SHA hash

        if comp_meth != 0:
            bc2 = struct.unpack_from('<I', idx, p)[0]; p += 4
            p += bc2 * 16

        p += 1   # encrypted flag
        p += 4   # compression block size

        raw = data[e_offset: e_offset + e_size]
        entries[fname] = {
            'offset':       e_offset,
            'stored_size':  e_size,
            'uncomp_size':  e_uncomp,
            'comp_method':  comp_meth,
            'sha256':       hashlib.sha256(raw).hexdigest(),
        }

    return entries


def main():
    workspace = os.path.join(os.path.dirname(os.path.abspath(__file__)), '16pMod')
    pak_i = os.path.join(workspace, '16pMod_Interpose.pak')
    pak_u = os.path.join(workspace, '16pMod_UE4SS.pak')

    print("Reading Interpose PAK…")
    try:
        entries_i = read_pak_entries(pak_i)
    except Exception as ex:
        print(f"  ERROR: {ex}")
        entries_i = {}

    print("Reading UE4SS PAK…")
    try:
        entries_u = read_pak_entries(pak_u)
    except Exception as ex:
        print(f"  ERROR: {ex}")
        entries_u = {}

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
        # The PAK stores filenames as just the basename under 16pMod_Shared/
        key_i = next((k for k in entries_i if k.endswith(asset)), None)
        key_u = next((k for k in entries_u if k.endswith(asset)), None)

        if key_i is None and key_u is None:
            print(f"  MISSING_BOTH  {asset}")
            all_identical = False
        elif key_i is None:
            print(f"  ONLY_IN_UE4SS {asset}  sha256={entries_u[key_u]['sha256'][:16]}…")
            all_identical = False
        elif key_u is None:
            print(f"  ONLY_IN_INTERPOSE {asset}  sha256={entries_i[key_i]['sha256'][:16]}…")
            all_identical = False
        else:
            ei = entries_i[key_i]
            eu = entries_u[key_u]
            if ei['sha256'] == eu['sha256']:
                print(f"  IDENTICAL     {asset}  sha256={ei['sha256'][:16]}…  size={ei['stored_size']}")
            else:
                all_identical = False
                print(f"  MISMATCH      {asset}")
                print(f"                Interpose: sha256={ei['sha256'][:16]}… size={ei['stored_size']}")
                print(f"                UE4SS:     sha256={eu['sha256'][:16]}… size={eu['stored_size']}")
                print(f"                ACTION REQUIRED: rebuild from same source")

    print()
    if all_identical:
        print("VERDICT: All shared assets are byte-for-byte identical. No action needed.")
    else:
        print("VERDICT: MISMATCH detected. See above. Do not modify assets; report to mod author.")


if __name__ == '__main__':
    main()
