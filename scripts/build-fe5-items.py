"""
Builds src/data/fe5/fe5Weapons.ts and fe5Items.ts: Thracia 776's weapons and staves, and its other items (the Items tab), read from
the game's own item table (the user's clean ROM, scripts/fe5_rom.py), named from Lil' Manster (scripts/fe5_names.py). Run:
    python scripts/build-fe5-items.py

Items: 23-byte records at $B0:80AB (data-raw/fe5/README.md). What each field does was read in the battle code where noted there:
effectiveness triples Mt ($83:D347), the magic swords strike with their second type's magic at 2 range ($83:CF77 and on), the weapon
effects ($83:E0D5 and on), the price (uses x the per-use cost, + 200 for weapons and staves, $83:B00D).
Left out: the ballistae (fixed to their tile), the broken items, and the skill manuals (the Roster's: they teach skills); what
isn't a weapon or a staff goes to the Items tab (ITEM_USES below). The staves' effects
aren't in the item records: they're Serenes Forest's (its Thracia 776 staves page), each row matched to the ROM's rank, uses and
price first, in the app's own words.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fe5_names import character_names, generic_names, item_names  # noqa: E402
from fe5_rom import BALLISTA, BROKEN, STAFF, TYPES, UNBREAKABLE, UNSELLABLE, WEAPON, R, item, lo, taken_as, u16, u8  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe5', 'fe5Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe5Items.ts')

# --- The Items tab: what isn't a weapon or a staff, by its use effect (+0x11) ---
# Each use effect / 2 picks a record at $87:AE5A of five long pointers: the check that offers Use (carry set), then the routine that
# does it. Read there:
#   2-18 the rings ($87:BC34, $87:BCBF): one level-up roll with the growths of the row at $88:8297 (by (effect - 2) / 2, kept / 4:
#     75 is 300%, +3), held at the cap at $87:BCAD (20; max HP 80), offered while the stat is under it;
#   20 the Master Seal ($87:C09E, $87:C0DF): Lv 10 or more and a class in the promotion table by character ($88:82F1, $83:A9A6);
#     22, the Master Crown, nothing gives;
#   24 the Chest Key ($87:BE2F): a chest (terrain 0x21 or 0x2B) on the user's own tile; 26 the Door Key and 28 the Bridge Key
#     ($87:BE60, $87:BE65): a door (terrain 0x20) or a drawbridge (0x24) on the four tiles beside it ($83:9969); 30 the Lockpick
#     ($87:BEB8): any of the three, for a unit with Steal (+0x1C bit 0x02, the thieves);
#   32 the Vulnerary ($87:BF8F): HP made max HP, offered while it's under; 34 Pure Water ($87:BFEF): the Magic bonus (+0x16) made 7,
#     offered while it isn't 7, added to Magic as a battle unit is built ($83:9164); 36 the Torch ($87:BF61): the unit's light (+0x17)
#     made 10, offered only in fog ($0E17, set at $84:948F from the chapter's vision) and while it isn't 10; 38 the Antitoxin
#     ($87:C44A): the status (+0x15) cleared, offered only while it's poison (3); 102 the Stamina Drink ($87:C6B0): fatigue (+0x14)
#     cleared, offered while there is some and never to Leif (character 1);
#   0 no Use ($87:A34D): the scrolls, whose growth bonuses ($88:8054, 10 bytes: the item, then HP, Str, Mag, Skl, Spd, Def, Con, Lck
#     and Mov, signed) count from anywhere in the holder's items and add up ($83:DDE0), and the Member Card, which the Secret Shop
#     command asks for ($87:8B59).
#   40-58 teach a skill ($87:BD9C): the manuals, left out.
ITEM_USE_EFFECTS = 0x87AE5A
RING_ROWS, RING_EFFECTS, RING_CAPS = 0x888297, 0x87BC65, 0x87BCAD
SCROLL_TABLE, SCROLL_COUNT = 0x888054, 12
GAME_STATS = ['HP', 'Str', 'Mag', 'Skl', 'Spd', 'Def', 'Con', 'Lck', 'Mov']
MEMBER_CARD, MASTER_CROWN, TORCH_ITEM = 0x91, 0x87, 0x8F
ITEM_USES = {
    0x14: ('Promotion item', "Promotes a unit of Lv 10 or more whose character the game's promotion table names, into the class it "
                             'gives that character.'),
    0x18: ('Key', 'Opens a chest its user stands on.'),
    0x1A: ('Key', 'Opens a door beside its user.'),
    0x1C: ('Key', 'Lowers a drawbridge beside its user.'),
    0x1E: ('Key', 'Opens a chest its user stands on, or a door or drawbridge beside it; only a unit with Steal (the thieves) can '
                  'use it.'),
    0x20: ('Consumable', 'Restores all HP.'),
    0x22: ('Consumable', "Gives its user a Magic bonus of 7, over its Magic (which also defends against magic); not while the bonus "
                         "is 7."),
    0x24: ('Consumable', 'In fog, lights the area round its user.'),
    0x26: ('Consumable', 'Cures poison.'),
    0x66: ('Consumable', "Clears its user's fatigue (not Leif's, who has none)."),
}
RANKS = {50: 'E', 100: 'D', 150: 'C', 200: 'B', 250: 'A'}
STATS = ['str', 'mag', 'skl', 'spd', 'def', 'con', 'lck', 'mov']
SKILLS2 = {0x01: 'Adept', 0x02: 'Charm', 0x08: 'Miracle', 0x10: 'Vantage', 0x20: 'Accost', 0x40: 'Pavise', 0x80: 'Nihil'}
SKILLS3 = {0x01: 'Wrath', 0x02: 'Astra', 0x04: 'Luna', 0x08: 'Sol', 0x10: 'Paragon'}
BRAVE = 0x40  # skills3: strikes twice
# Weapon effects (+0x12, an offset into the table at $83:E0xx), from their routines.
EFFECTS = {
    # Each status routine first skips a target with the Immortal bit (skills 3, 0x80): poison $83:E112, berserk $83:E213, sleep
    # $83:E257; the Devil Axe's $83:E141 never turns on its wielder against one.
    2: "Poisons the target on a hit, but only when an enemy or another army wields it, and never a unit that can't die",
    4: "May turn on its wielder: a (21 − Luck)% chance, but never against a unit that can't die",
    6: 'Restores the HP of the damage it deals to its wielder',
    8: 'Petrifies the target on a hit',
    10: 'Leaves the target with 1 HP',
    12: "Berserks the target on a hit, except on a throne or gate or a unit that can't die",
    14: "Puts the target to sleep on a hit, except on a throne or gate or a unit that can't die",
}
# Class ids in an effectiveness list (bank $B0) -> the app's targets.
ARMOUR, CAVALIER, PEGASUS, DRACO = 0x1A, 0x01, 0x10, 0x12
# Serenes Forest's staves (name there, rank, uses, price) -> what the staff does, by Lil' Manster's name.
STAVES = {
    'Heal': ('Live', 'E', 20, 2200, 'Restores HP to an adjacent ally.'),
    'Mend': ('Relive', 'D', 15, 2300, 'Restores more HP to an adjacent ally than Heal.'),
    'Recover': ('Recover', 'C', 10, 2200, "Restores all of an adjacent ally's HP."),
    'Physic': ('Reblow', 'C', 5, 1700, 'Restores HP to an ally at a distance.'),
    'Fortify': ('Reserve', 'B', 3, 1700, 'Restores the HP of every ally.'),
    'Rescue': ('Rescue', 'B', 3, 2000, "Brings an ally to the user's side."),
    'Warp': ('Warp', 'A', 3, 2000, 'Sends an adjacent ally to any tile it can stand on.'),
    'Restore': ('Rest', 'C', 5, 3200, "Cures an ally's status, except stone."),
    'Silence': ('Silence', 'B', 3, 1400, "Stops an enemy using magic and staves; not on a throne or gate, nor a unit that can't die."),
    'Sleep': ('Sleep', 'C', 3, 1700, "Puts an enemy to sleep; not on a throne or gate, nor a unit that can't die."),
    'Torch': ('Torch', 'D', 5, 2200, "Lights 10 tiles around the user in fog, 1 fewer each turn."),
    'Return': ('Return', 'A', 3, None, 'Lets an ally escape the map (unused).'),
    'Hammerne': ('Repair', None, 5, None, "Repairs an ally's weapon or staff."),
    'Thief': ('Thief', None, 4, None, "Steals an enemy's weapon, staff or item."),
    'Watch': ('Watch', 'C', 4, 1800, 'Unused: meant to show what roofs hide.'),
    'Berserk': ('Berserk', 'A', 3, 2000, "Berserks an enemy; not on a throne or gate, nor a unit that can't die."),
    'Unlock': ('Unlock', None, 3, None, 'Opens a door, drawbridge or chest the user can see.'),
    'Ensorcel': ('M Up', 'C', 5, 2200, "Raises an ally's Magic by 7, 1 less each turn."),
    'Rewarp': ('Rewarp', 'A', 5, 1200, 'Sends the user to any tile it can stand on.'),
    'Kia': ('Kia', None, 5, None, "Cures an ally's stone status."),
}
# Where a staff reaches, by its use effect (+0x11, through $87:AE5A to its targeting routine): the item record's range byte is never
# read. The four tiles beside the caster ($83:9969): Heal, Mend, Recover ($87:B838), Warp ($87:BA1E), Restore ($87:B9B9), Hammerne
# ($87:C282), Ensorcel ($87:BA65), Kia ($87:C715); anyone of the caster's side on the map ($83:9825): Physic and Fortify ($87:B8A9),
# Rescue ($87:BAC8); any foe on the map ($83:989F): Silence, Sleep, Berserk ($87:C78B), Thief ($87:C803); the caster: Torch, Rewarp
# ($87:B2AC); every door, drawbridge and chest the user can see: Unlock ($87:C3E1). Return and Watch are unused: their byte kept.
STAFF_RANGES = {60: '1', 62: '1', 64: '1', 66: 'Any', 68: 'Any', 70: 'Any', 72: '1', 74: '1', 76: 'Any', 78: 'Any', 80: 'Self',
                84: '1', 86: 'Any', 90: 'Any', 92: 'Sight', 94: '1', 96: 'Self', 104: '1'}
# UNSELLABLE (trait 0x40): the sell menu greys it out with no price ($85:A123) and refuses it ($85:CA3E).
VULNERARY_USE = 0x20   # a non-staff item's use effect: Use from the item menu ($87:AC25) sets HP to its max ($87:BF8F)
LOPTRIAN_FANG, BRAGIS_BLADE = 0x0C, 0x0D   # $83:D365, by item id


def class_list(p):
    out, a = set(), 0xB00000 | p
    while (c := u8(a)):
        out.add(c)
        a += 1
    return out


def targets(p):
    cl = class_list(p)
    t = []
    if ARMOUR in cl:
        t.append('armour')
    if CAVALIER in cl:
        t.append('horseback')
    if PEGASUS in cl:
        t.append('flying')
    elif DRACO in cl:
        t.append('wyvern')
    return t


def lock(p, names):
    """A weapon lock ($B0 list of character ids, ended by 0): the named characters on it, and whether generic foes are too."""
    who, foes, a = [], False, 0xB00000 | p
    while (c := u16(a)):
        if names[c] in generic_names():
            foes = True
        else:
            who.append(names[c])
        a += 2
    return list(dict.fromkeys(who)), foes


def rng(r):
    lo_, hi = r
    return str(lo_) if lo_ == hi else f'{lo_}-{hi}'


def main():
    names = item_names()
    people = character_names()
    turns_into = taken_as()
    out, seen = [], {}
    for i in range(1, 0xA0):
        it = item(i)
        if not it['traits'] & (WEAPON | STAFF) or it['traits'] & (BROKEN | BALLISTA):
            continue
        name = names[i]
        if name in seen:
            # Forseti's second record: the same tome without uses.
            assert it['traits'] & UNBREAKABLE, name
            name = f'{name} (unbreakable)'
        seen[name] = i
        cat = TYPES[it['type']]
        rules, skills = [], []
        if it['rank'] in RANKS:
            rank = RANKS[it['rank']]
        else:
            who, foes = lock(it['rank'], people)
            rank = 'Prf'
            if who:
                rules.append(f"{' and '.join(who) if len(who) < 3 else ', '.join(who[:-1]) + ' and ' + who[-1]} only"
                             + (' (and some foes)' if foes else ''))
            else:
                rules.append('Foes only' if foes else 'No one is on its list of wielders')
        if it['skills3'] & BRAVE:
            rules.append('Strikes twice in a row')
        skills += [v for k, v in SKILLS2.items() if it['skills2'] & k]
        skills += [v for k, v in SKILLS3.items() if it['skills3'] & k]
        if it['traits'] & 0x02:
            rules.append(f"Strikes with {TYPES[it['alt_type']].lower()} magic from 2 tiles away: the wielder's Magic adds to its Mt, "
                         "and the target defends with its Magic")
        if it['weapon_effect'] in EFFECTS:
            rules.append(EFFECTS[it['weapon_effect']])
        if it['traits'] & UNBREAKABLE:
            rules.append('Never breaks')
        if it['use_effect'] == VULNERARY_USE and not it['traits'] & STAFF:
            rules.append("Can be used from the item menu to restore all of its wielder's HP, as a Vulnerary does")
        if i == LOPTRIAN_FANG:
            rules.append("Halves the attack of anyone fighting its wielder, unless they use Bragi's Blade")
        if i == BRAGIS_BLADE:
            rules.append('Not halved by the Loptrian Fang')
        if i in turns_into:
            rules.append(f"Taken from a foe (captured or stolen), it becomes {'an' if names[turns_into[i]][0] in 'AEIOU' else 'a'} "
                         f"{names[turns_into[i]]}: you never hold one")
        if it['traits'] & UNSELLABLE:
            rules.append("Can't be sold")
        b = lo(0xB00000 | it['bonuses'])
        bonus = R[b:b + 8]
        stats = {STATS[k]: v for k, v in enumerate(bonus) if v}
        w = {
            'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', '').replace('á', 'a').replace('ö', 'o'),
            'name': name, 'romId': i, 'category': cat, 'rank': rank, 'range': rng(it['range']),
            'uses': None if it['uses'] < 0 else it['uses'], 'worth': None if it['traits'] & UNSELLABLE else it['price'] or None,
            'effective': targets(it['effective']), 'rules': rules, 'stats': stats,
        }
        if skills:
            w['skills'] = skills
        if cat == 'Staff':
            sname, srank, suses, sprice, effect = STAVES[name]
            assert suses == it['uses'] and (srank is None or srank == rank) and (sprice is None or sprice == it['price']), (name, sname)
            w['effect'] = effect
            w['range'] = STAFF_RANGES.get(it['use_effect'], w['range'])
        else:
            w.update({'mt': it['mt'] if it['mt'] >= 0 else None, 'hit': it['hit'], 'crit': it['crit'], 'wt': it['wt']})
        out.append(w)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe5-items.py from Thracia 776's own item table (the ROM), named from Lil' Manster. Do not edit by",
        ' * hand.',
        ' */',
        'export const FE5_WEAPONS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in out]
    lines.append(']')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(out), 'weapons and staves')
    items = build_items(names)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe5-items.py from Thracia 776's own item table and item code (the ROM), named from Lil' Manster.",
        ' * Do not edit by hand. The Items tab: what isn\'t a weapon or a staff, the skill manuals aside.',
        ' */',
        'export const FE5_ITEMS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in items]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(items), 'items')


def build_items(names):
    ring_effects = [u16(RING_EFFECTS + 2 * k) for k in range(9)]
    scrolls = {}
    for k in range(SCROLL_COUNT):
        o = lo(SCROLL_TABLE + 10 * k)
        scrolls[R[o]] = [(s, v - 256 if v > 127 else v) for s, v in zip(GAME_STATS, R[o + 1:o + 10]) if v]
    out = []
    for i in range(1, len(names)):
        it = item(i)
        use = it['use_effect']
        if it['traits'] & (WEAPON | STAFF | BALLISTA | BROKEN) or i == MASTER_CROWN:
            continue
        name = 'Torch (item)' if i == TORCH_ITEM else names[i]  # apart from the Torch staff, as the maps' sources name it
        if 2 <= use <= 0x12:
            k = ring_effects.index(use)
            row = lo(RING_ROWS + 10 * ((use - 2) // 2))
            (stat, growth), = [(s, R[row + j]) for j, s in enumerate(GAME_STATS) if R[row + j]]
            assert growth * 4 % 100 == 0, (name, growth)
            stat_words = 'max HP' if stat == 'HP' else stat
            category = 'Stat booster'
            effect = f'Raises {stat_words} by {growth * 4 // 100} for good, up to {u16(RING_CAPS + 2 * k)}.'
        elif use in ITEM_USES:
            category, effect = ITEM_USES[use]
        elif use == 0 and i in scrolls:
            category = 'Held item'
            effect = ("While held, anywhere in its holder's items, its growth rates change: " +
                      ', '.join(f'{s} {v:+d}%' for s, v in scrolls[i]) + '; several scrolls add up.')
        elif use == 0 and i == MEMBER_CARD:
            category, effect = 'Key', 'Lets the unit holding it buy at the secret shop.'
        elif 0x28 <= use <= 0x3A:
            continue  # the skill manuals: the Roster's (they teach skills)
        else:
            raise AssertionError(f'item {i:#x} ({name}) has no use read: {use:#x}')
        out.append({
            'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', ''), 'name': name, 'romId': i,
            'category': category, 'rank': '', 'range': '', 'uses': it['uses'] if it['uses'] > 0 else None,
            'worth': it['price'] or None, 'effect': effect, 'rules': [],
        })
    return out


if __name__ == '__main__':
    main()
