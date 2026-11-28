# reads strings from .uasset (newer versions only)
import glob, os, hashlib, struct

IS_UE53 = True


def read_utf16(f, size):
    bytes = f.read(size)
    return bytes.decode('utf-16')

def read_utf8(f, size):
    bytes = f.read(size)
    return bytes.decode('utf-8')

def read_u64(f):
    data = f.read(0x08)
    return struct.unpack("<Q", data)[0]

def read_u32(f):
    data = f.read(0x04)
    return struct.unpack('<I', data)[0]

def read_u16be(f):
    data = f.read(0x02)
    return struct.unpack('>H', data)[0]


def detect_has_cell_offsets(f):
    f.seek(0x3C)
    test1 = read_u32(f)
    test2 = read_u32(f)
    test3 = read_u64(f)
    f.seek(0x00)

    if test1 > test2 and test1 > 0x100:
        return False
    if test3 != 0x00000000C1640000:
        return False
    return True

def read_lines(f):
    lines = []
    
    has_cell_offsets = detect_has_cell_offsets(f)

    bHasVersioningInfo = read_u32(f)
    HeaderSize = read_u32(f)
    NameIndex = read_u32(f)
    NameNumber = read_u32(f)

    if HeaderSize < 0x10 or HeaderSize > 0xFFFFFF:
        return lines

    # 10
    PackageFlags = read_u32(f)
    CookedHeaderSize = read_u32(f)
    ImportedPublicExportHashesOffset = read_u32(f)
    ImportMapOffset = read_u32(f)

    # 20
    ExportMapOffset = read_u32(f)
    ExportBundleEntriesOffset = read_u32(f)
    if IS_UE53:
        DependencyBundleHeadersOffset = read_u32(f)
        DependencyBundleEntriesOffset = read_u32(f)
        ImportedPackageNamesOffset = read_u32(f)

        GraphDataOffset = None
    else:
        GraphDataOffset = read_u32(f)
        DependencyBundleHeadersOffset = None
        DependencyBundleEntriesOffset = None
        ImportedPackageNamesOffset = None

    # 
    if bHasVersioningInfo:
        ZenVersion = read_u32(f)
        PackageVersion = read_u32(f)
        LicenseeVersion = read_u32(f)
        CustomVersionCount = read_u32(f)
        for i in range(CustomVersionCount):
            GUID = f.read(0x10) #TODO
            Version = read_u32(f)

    # 
    if has_cell_offsets:
        CellImportMapOffset = read_u32(f)
        CellExportMapOffset = read_u32(f)
    else:
        CellImportMapOffset = None
        CellExportMapOffset = None

    # 34 (ue53)
    NameCount = read_u32(f)
    StringBytes = read_u32(f)
    HashVersion = read_u64(f)

    hashes = []
    for i in range(NameCount):
        hash = read_u64(f)
        hashes.append(hash)

    name_sizes = []
    for i in range(NameCount):
        name_size = read_u16be(f)
        name_sizes.append(name_size)

    Names = []
    for name_size in name_sizes:
        if name_size & 0x8000:
            Name = read_utf16(f, (name_size & 0x7FFF) * 2)
        else:
            Name = read_utf8(f, name_size)
        Names.append(Name)

    return Names

def main():

    files = glob.glob("**/*.uasset", recursive=True)

    lines = []
    for file in files:
        lines.append(file)
        try:
            with open(file, 'rb') as f:
                lines += read_lines(f)
            lines.append('')
        except Exception as e:
            print("error", file, e)
            continue
    
    
    with open('ww_assets.txt', 'w') as f:
        f.write('\n'.join(lines))

if __name__ == "__main__":
    main()
