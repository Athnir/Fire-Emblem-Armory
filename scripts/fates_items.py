"""
Fates' item table (GameData.bin, and each DLC item file): every record, weapons and the rest, with the fields the generators read.

A record is 104 bytes: 8 flag bytes, then the IID pointer and the rest (offsets below count from the IID pointer, as the generators'
`r` does; the program's own item objects start at the flags, so its offsets are 8 more). The 64 flag bits are named in GameData.bin
itself, by its ISID_ labels in order (bit n = byte n // 8, bit n % 8): ISID_必殺奥義禁止 (27) the no-crit flag the battle code reads
at 0x347de8, ISID_追撃禁止 (28) no follow-up, ISID_魔法武器 (1) magic, ISID_外せない (8) can't be traded or removed, ISID_吸収半分 (13)
Nosferatu's half drain.
"""
import glob
import os
import struct

from fates_lz import decompress
from fates_maps import RAW

B = 0x20
RECORD = 104
STATS = ['hp', 'str', 'mag', 'skl', 'spd', 'lck', 'def', 'res']
# +0x44..+0x4f: what each shop stocks at levels 1 to 3 (0xff unlimited, 0 not sold), the shops in this order.
SHOPS = ['Dawn Armory', 'Dusk Armory', 'Rod Store', 'Staff Store']
# The item use kinds (+0x13), named in GameData.bin's IUID_ labels in order; the program resolves the ones it acts on by name (the
# item effect routine 0x3d7b94: 強化, 武器レベル強化, 章強化, 回復+章強化, 支援強化, スキル習得, 竜脈習得).
IUID = ['none', 'heal', 'heal adjacent', 'heal all', 'revive', 'boost', 'weapon rank', 'support', 'chapter boost',
        'heal + chapter boost', 'shout', 'class change', 'skill', 'rescue', 'entrap', 'freeze', 'silence', 'curse', 'weakness',
        'dragon vein']
# Items the game gives one name: the generators suffix the second (the ruleset).
SUFFIX = {'IID_ドロー（B027）': ' (Conquest 27)'}


def files():
    """The main item table, then each DLC item's own file (the same record layout)."""
    return [os.path.join(RAW, 'GameData.bin.lz')] + sorted(glob.glob(os.path.join(RAW, 'dlc', '*', '*', 'GameData', 'Item', '*.bin.lz')))


def flag_names():
    """GameData.bin's 64 ISID_ labels, in order: bit n of an item's flags."""
    d = decompress(open(files()[0], 'rb').read())
    out, o = [], 0
    while (o := d.find(b'ISID_', o)) >= 0:
        e = d.index(b'\0', o)
        out.append(d[o:e].decode('shift_jis'))
        o = e
    assert len(out) == 64 and out[27] == 'ISID_必殺奥義禁止' and out[28] == 'ISID_追撃禁止', out
    return out


def signed(b):
    return b - 256 if b > 127 else b


def records(path):
    """Every item record in one file: (iid, r, flags) with r the 96 bytes from the IID pointer and flags the 8 before it."""
    d = decompress(open(path, 'rb').read())

    def s(ptr):
        o = B + ptr
        if not 0 < ptr < len(d) - B:
            return None
        try:
            return d[o:d.index(b'\0', o)].decode('shift_jis')
        except (ValueError, UnicodeDecodeError):
            return None

    u32 = lambda o: struct.unpack_from('<I', d, o)[0]  # noqa: E731
    for o in range(B, len(d) - 8, 4):
        iid = s(u32(o))
        if (iid or '').startswith('IID_') and (s(u32(o + 4)) or '').startswith('MIID') and o + RECORD - 8 <= len(d):
            yield iid, d[o:o + RECORD - 8], d[o - 8:o]


def has(flags, names, name):
    n = names.index(name)
    return bool(flags[n // 8] >> (n % 8) & 1)


def stock(r):
    """{shop: [level 1, 2, 3]} for each shop that stocks it: None for unlimited."""
    out = {}
    for i, shop in enumerate(SHOPS):
        levels = [None if b == 0xff else b for b in r[0x44 + 3 * i:0x47 + 3 * i]]
        if any(x != 0 for x in levels):
            out[shop] = levels
    return out
