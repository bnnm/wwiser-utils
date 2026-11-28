# renames (number).bnk to (name).bnk from a wwnames.txt file
#
#------------------------------------------------------------------------------

import glob, os, struct, argparse

DEFAULT_FILES = "**/*.bnk"
SFX_LANG = 393239870

rename_internal_id = False #renames to internal ID, for bad extractors
rename_langs = False #moves localized to (lang)/.bnk
force_internal_id = False #use internal data to get bank ID rather than filename
undo_rename = False # rename from (name).bnk to (fnv-number).bnk


class BankInfo:
    def __init__(self):
        self.path = None
        self.dwSoundBankID = None
        self.dwLanguageID = None


def fnv(name):
    namebytes = bytes(name.lower(), 'UTF-8')
    hash = 2166136261 #FNV offset basis

    for namebyte in namebytes:  #for i in range(len(namebytes)):
        hash = hash * 16777619 #FNV prime
        hash = hash ^ namebyte #FNV xor
        hash = hash & 0xFFFFFFFF #python clamp
    return hash


def read_wwnames(names):
    try:
        with open("wwnames.txt", 'r') as infile:
            for line in infile:
                if line.startswith('#'):
                    continue

                line = line.strip()
                # for "id: name" results
                if ':' in line:
                    line = line.split(':')[1].strip()
                key = fnv(line)
                names[key] = line
    except:
        print("can't open wwnames.txt")
        #return # ok when renaming to internal ID

def read_langs(names):
    LANGS = [
        "SFX",
        "Arabic",
        "Bulgarian",
        "Chinese(HK)",
        "Chinese(PRC)",
        "Chinese(Taiwan)",
        "Czech",
        "Danish",
        "Dutch",
        "English(Australia)",
        "English(India)",
        "English(UK)",
        "English(US)",
        "Finnish",
        "French(Canada)",
        "French(France)",
        "German",
        "Greek",
        "Hebrew",
        "Hungarian",
        "Indonesian",
        "Italian",
        "Japanese",
        "Japanese(JP)",
        "Korean",
        "Latin",
        "Norwegian",
        "Polish",
        "Portuguese(Brazil)",
        "Portuguese(Portugal)",
        "Romanian",
        "Russian",
        "Slovenian",
        "Spanish(Mexico)",
        "Spanish(Spain)",
        "Spanish(US)",
        "Swedish",
        "Turkish",
        "Ukrainian",
        "Vietnamese",

        # not official but seen in some games
        "English",
        "English(Censored)",
        "French",
        "French(FR)",
        "French(CA)",
        "Spanish",
        "Spanish(ES)",
        "Spanish(419)",
        "Spanish(Castillian)",
        "Spanish(MX)",
        "LatinAmericanSpanish",
        "Latin_American_Spanish",
        "Portuguese",
        "Portuguese(PT)",
        "Portuguese(BR)",
        "BrazillianPortuguese",
        "Brazillian_Portuguese",
        "Italian(IT)",
        "Korean(KR)",
        "Japanese(JP)",
        "Chinese",
        "Chinese(CN)",
        "Chinese(TW)",
        "Chinese(zh-CN)",
        "Thai(TH)",
        "Dutch(NL)",
        "German(DE)",

        "Latin",
        "Swahili",

        "en",
        "jp",
        "ar",
        "da",
        "de",
        "es",
        "fr",
        "it",
        "ja",
        "cn",
        "ru",
        "pt",
        "uk",
        "latam",
        "enus",
        "en-US",
        "en-UK",
        "es-ES",
        "es-MX",
        "fr-FR",
        "pt-BR",
        "pt-PT",
        "it-IT",
        "fr-CA",
        "de-DE",
        "ja-JP",
        "ko-KR",
        "en_US",
    ]
    
    for lang in LANGS:
        lang = lang.strip()
        key = fnv(lang)
        names[key] = lang


def read_basenames(names, bnks):

    for bnk in bnks:
        path = os.path.splitext(bnk.path)[0]
        items = path.replace('\\', '/').split('/')

        # TODO: filter wrong nnames
        for item in items:
            key = fnv(item)
            names[key] = item


def parse_files(args):
    files = glob.glob(args.files, recursive=True)

    banks = []
    for file in files:
        with open(file, 'rb') as f:
            data = f.read(0x100)
        if data[0:4] != b'BKHD':
            continue

        test_be, = struct.unpack_from('>I', data, 0x04)
        test_le, = struct.unpack_from('<I', data, 0x04)
        if test_le > test_be:
            bnk_id, lang_id = struct.unpack_from('>II', data, 0x0c)
        else:
            bnk_id, lang_id = struct.unpack_from('<II', data, 0x0c)

        bank = BankInfo()
        bank.path = file
        bank.dwSoundBankID = bnk_id
        bank.dwLanguageID = lang_id
        banks.append(bank)
        
        #print(f"{file}: {lang_id}/{bnk_id}")

    return banks

def make_renames(args, bnks, names):
    items = []
    
    dir_langs = {}
    for bnk in bnks:
        basedir = os.path.dirname(bnk.path)

        langs = dir_langs.setdefault(basedir, [])
        if bnk.dwLanguageID not in langs:
            langs.append(bnk.dwLanguageID)


    for bnk in bnks:
        basedir = os.path.dirname(bnk.path)
        basename = os.path.basename(bnk.path)

        lang_name = names.get(bnk.dwLanguageID, str(bnk.dwLanguageID))
        if bnk.dwLanguageID == SFX_LANG:
            lang_name = ''
        if len(dir_langs[basedir]) < 2: 
            lang_name = ''

        bank_name = names.get(bnk.dwSoundBankID)
        if args.id_name:
            bank_name = str(bnk.dwSoundBankID)

        if bank_name:
            bank_name += '.bnk'
        else:
            #leave original name (may be moved to subdir)
            bank_name = basename

        src = bnk.path
        dst = os.path.join(basedir, lang_name, bank_name)
    
        items.append((src,dst))

    return items


def rename_files(args, items):

    for src, dst in items:
        if src == dst:
            continue

        # already renamed
        if not os.path.isfile(src):
            continue

        # double dupes name? renamed
        if os.path.isfile(dst):
            print("warning: filename already exists")
            print(f'  src: {src}\n  dst: {dst}')
            continue

        if args.list:
            print(f'- {src}\n  {dst}')
            continue

        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.rename(src, dst)
        except:
            print("couldn't rename file")
            print(f'  src: {src}\n  dst: {dst}')


def parse():
    p = argparse.ArgumentParser(description="Renames bank files from wwnames.txt")
    p.add_argument("files", nargs="?", default=DEFAULT_FILES, help="glob pattern or file list")
    p.add_argument("-l", "--list", action="store_true", help="list renames only")
    p.add_argument("-in", "--id-name", action="store_true", help="rename using .bnk's internal ID (undo rename)")
    #p.add_argument("-ln", "--localized-name", action="store_true", help="move localized banks to subdirs (default: auto)")
    args = p.parse_args()

    return args


def main():
    args = parse()

    print("reading files")
    bnks = parse_files(args)

    print("reading names")
    names = {}
    read_wwnames(names)
    read_langs(names)
    read_basenames(names, bnks)

    print("preparing renames")
    items = make_renames(args, bnks, names)

    print("renaming files")
    rename_files(args, items)

    print("done")


if __name__ == "__main__":
    main()
