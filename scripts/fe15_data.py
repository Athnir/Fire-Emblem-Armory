"""
Echoes: Shadows of Valentia's tables (Data/*.bin.lz, read with scripts/fe15_bin.py) and English text (m/@NOA_EN), shared by the
generators. Formats are in data-raw/fe15/README.md.
"""
import os
from functools import lru_cache

import fates_text
from fe15_bin import ROMFS, load, table

TEXT = os.path.join(ROMFS, 'm', '@NOA_EN')
# Item.bin's 種類 (kind).
KINDS = {1: 'Sword', 2: 'Lance', 3: 'Axe', 4: 'Bow', 5: 'Black magic', 6: 'White magic', 7: 'Monster', 8: 'Valuable', 9: 'Shield',
         10: 'Ring', 11: 'Provision', 12: 'Headgear', 13: 'Silver mark', 14: 'Gold mark', 15: 'Other'}
# Skill.bin's 特効 (effective against): the class kinds a class's 種別 marks.
EFFECTIVE = {2: 'horseback', 4: 'armour', 8: 'flying', 32: 'terror'}


@lru_cache(None)
def text(name):
    path = os.path.join(TEXT, name + '.bin.lz')
    return fates_text.read(path) if os.path.exists(path) else {}


def say(label, *files):
    """A label's English text from the first file that has it."""
    for f in files or ('Name', 'Item', 'Skill', 'Job', 'GameData'):
        t = text(f).get(label)
        if t is not None:
            return t
    return None


@lru_cache(None)
def items():
    return table('Data/Item.bin.lz')


@lru_cache(None)
def skills():
    return table('Data/Skill.bin.lz')


@lru_cache(None)
def jobs():
    return table('Data/Job.bin.lz')


@lru_cache(None)
def persons():
    return table('Data/Person.bin.lz')


@lru_cache(None)
def chapters():
    return table('Data/Chapter.bin.lz')


@lru_cache(None)
def item_bin():
    return load('Data/Item.bin.lz')


# Item.bin's three stat sets: the first counts while the item is equipped, the second is added for good when it's used (0x356968,
# to the unit's gained points), the third to the growths at each level-up while it's equipped (0x356238).
STAT_FIELDS = ['HP+', '力+', '技+', '速さ+', '運+', '守備+', '魔防+', '移動+']


def on_items_tab(r):
    """An item the Armory's Items tab lists (the second audit, 2026-12-13): one used for a lasting gain (the Boots, and the provisions
    that raise a stat for good or give EXP: their second stat set, 経験成長) or a keepsake held for its stats (the Dragon Scale: kind 8
    with a first-set stat). Not the meals, the keepsakes that do nothing held, the cosmetics, the marks, nor the story's prisms and
    cogs."""
    if r['種類'] not in (8, 11):
        return False
    gain = any(r[f + '#2'] for f in STAT_FIELDS) or r['経験成長']
    held = r['種類'] == 8 and any(r[f] for f in STAT_FIELDS)
    return bool(gain or held)


def item_name(iid):
    r = items().by_id.get(iid)
    return say(r['名前'], 'Item') if r else None


@lru_cache(None)
def _shared_names():
    seen, shared = set(), set()
    for r in items().rows:
        n = say(r['名前'], 'Item') if r['名前'] else None
        if n in seen:
            shared.add(n)
        seen.add(n)
    return shared


def item_label(iid):
    """An item's name for the app: a copy the game names like others that evolves into its own weapon (each Rusted copy) gets that
    weapon beside it, 'Rusted Sword (Astra)', so each is an entry of its own."""
    r = items().by_id.get(iid)
    if not r:
        return None
    name = say(r['名前'], 'Item')
    if name in _shared_names() and r['進化']:
        into = evolve(r['進化'])
        if len(into) == 1:
            return f"{name} ({item_name(into[0]['into'])})"
    return name


def lists(b, label, size):
    """A [name, count, pointer] header's records: the raw bytes of each (Item.bin's forge and evolution lists, Access.bin, Dispos)."""
    o = b.at[label]
    n, p = b.u32(o + 4), b.u32(o + 8)
    return [(p + i * size, b.d[0x20 + p + i * size:0x20 + p + (i + 1) * size]) for i in range(n)]


def forge(label):
    """A weapon's forge list (Item.bin's 錬成): the first row is its value in marks; each further row a star, with what that star
    costs and the weapon's total bonuses at it. Rows: u16 silver, u16 gold, s8 Mt, s8 Wt, u8 Hit, u8 Crit, 2 unused."""
    b = item_bin()
    rows = []
    for _, raw in lists(b, label, 10):
        s = lambda i: raw[i] - 256 if raw[i] > 127 else raw[i]
        rows.append({'silver': raw[0] | raw[1] << 8, 'gold': raw[2] | raw[3] << 8, 'mt': s(4), 'wt': s(5), 'hit': raw[6], 'crit': raw[7]})
    return rows


def evolve(label):
    """What a weapon evolves into (Item.bin's 進化): [target IID, u16 silver, u16 gold, u8 stars needed, 3 unused]."""
    b = item_bin()
    out = []
    for o, raw in lists(b, label, 12):
        out.append({'into': b.str(o), 'silver': raw[4] | raw[5] << 8, 'gold': raw[6] | raw[7] << 8, 'stars': raw[8]})
    return out
