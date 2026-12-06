"""
Builds src/data/fe6/fe6Weapons.ts from The Binding Blade's own item table (the user's clean Japanese ROM, scripts/fe6_rom.py), with
the English names (and the staves' effect lines) from the FE6 Localization patch (scripts/fe6_names.py). Run:
    python scripts/build-fe6-items.py

Items: 32-byte records at 0x60B648 (data-raw/fe6/README.md). What each attribute bit and weapon effect does was read in the battle code
where noted there; the rest follows the items that carry them. Left out: the map's ballistae (attribute 0x80 on a bow: fixed to their
tile), items the patch leaves unnamed (unused: the Watch staff, a dragonstone, the drawbridge key) and anything that isn't a weapon,
staff or dragonstone.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe6_rom as rom  # noqa: E402
from fe6_names import class_names, item_names, patched, TEXT_POINTER, CHARS  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe6', 'fe6Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe6Items.ts')
CATEGORY = {0: 'Sword', 1: 'Lance', 2: 'Axe', 3: 'Bow', 4: 'Staff', 5: 'Anima', 6: 'Light', 7: 'Dark', 0xB: 'Stone'}
STATS = ['hp', 'str', 'skl', 'spd', 'def', 'res', 'lck', 'mov', 'con']

# Attribute bits (u32 at +8).
MAGIC = 0x02
UNBREAKABLE = 0x08
BRAVE = 0x20          # strikes twice
MAGIC_SWORD = 0x40    # the Light Brand's 10 damage from 2 tiles away (main)
NO_COUNTER = 0x80     # ballistae and the long-range tomes
REAVER = 0x100        # battle code 0x8025a90: reverses the triangle
# 0x400: ability 0x40000 on the character or class (0x080165B0), the Manakete and Demon Dragon classes: 'Dragons only' (the user's
# call: it shouldn't name the final boss).
LOCKS = {0x400: 'Dragons only', 0x800: 'Roy only', 0x1000: 'Myrmidons and Swordmasters only', 0x2000: 'Zephiel only'}
DELPHI_LIST = 0x086615DB   # the bows' and Aircalibur's list: no effect on a target holding an item of attribute 0x4000 (0x08016A4E)
BINDING_BLADE, TINAS_STAFF = 15, 118
# Weapon effects (+0x1F), from the battle code (0x8024e8c and on).
EFFECTS = {
    1: 'Poisons the target on a hit',
    2: 'Restores the HP of the damage it deals to its wielder',
    # 0x08024A50: the attack becomes the target's HP less 1 (at least 1, so a target at 1 HP falls), its defence and the crit 0;
    # 0x08024BA0: a unit whose weapon has it never strikes twice.
    3: 'Leaves the target with 1 HP; a target already at 1 HP falls',
    # 0x08024EC4: one roll on a hit against 21 less the unit's level (+0x08), which a promotion starts again at 1.
    4: 'May hurt its wielder instead, on a hit: a (21 − level)% chance (a promoted unit\'s level starts again at 1, so 20% just '
       'after promotion)',
}
ECLIPSE_RULES = ["Can't land critical hits", 'Never strikes twice']
# What a staff heals (0x08016C88: the item's amount, plus the healer's power for a staff, held at 80), its reach where its range nibble
# is 0 ((power + its weapon's bonus) / 2 + 5, 0x08018160) and its status staves' hit (0x08025F50), from the code: the patch's lines
# say less ('Restores HP', 'Restores all HP') and Tina's staff's is flavour ('Wielded by Tina').
STAFF_EFFECTS = {
    67: 'Restores 10 + Mag HP to an adjacent ally.',
    68: 'Restores 20 + Mag HP to an adjacent ally.',
    69: 'Restores all HP to an adjacent ally.',   # 80, past any unit's 60
    70: 'Restores 10 + Mag HP to an ally within its reach.',
    71: 'Restores 10 + Mag HP to every ally within its reach.',
    TINAS_STAFF: 'Restores 15 + Mag HP to an adjacent ally.',
    # CanUnitUseStaff refuses a silenced unit (status 3, 0x08016668).
    75: 'Stops an enemy using magic and staves for several turns.',
}
STATUS_HIT = 'Hit: 30 + Skl + 6 × (Mag − the target\'s Res) − the distance, not the Hit shown'


def description(item_id):
    """The patch's description line for an item, as plain text."""
    import struct
    p = patched()
    table = struct.unpack_from('<I', p, TEXT_POINTER)[0] - 0x08000000
    out = []
    for v in rom.huffman(p, table, rom.item(item_id)['desc_id']):
        c = v if v < 0x100 else (v & 0xFF) << 8 | v >> 8
        out.append(' ' if c == 1 else CHARS.get(c, ''))
    return re.sub(r'\s+', ' ', ''.join(out)).strip()


def targets(classes, names):
    """An effectiveness list of class ids -> the app's targets."""
    named = {names.get(c, '') for c in classes}
    out = []
    if 'Peg Knight' in named:
        out.append('flying')
    elif any(n in named for n in ('Fire Dragon', 'Manakete', 'Divine Dragon')):
        out.append('wyvern' if 'Wyvern Rider' in named else 'dragon')
    if 'Cavalier' in named or 'Paladin' in named:
        # Only classes 32-35 (0x086615BC; the Rapier's adds the armours): no Troubadours, Valkyries or Nomads.
        out.append('cavalier')
    if 'Knight' in named or 'General' in named:
        out.append('armour')
    return out


def rank(v):
    for need, letter in rom.RANKS:
        if v >= need:
            return letter
    return 'Prf'


def main():
    names = item_names()
    cls = class_names()
    weapons = []
    for i in range(1, 128):
        it = rom.item(i)
        category = CATEGORY.get(it['type'])
        name = names.get(i)
        if not category or not name or (category == 'Bow' and it['attributes'] & NO_COUNTER):
            continue
        a = it['attributes']
        lo, hi = it['range']
        # A range of 15-15 (byte 0xFF): the Saint's Staff, whose targets are every unit of your army on the map (0x08021AA8).
        rng = f'{lo}-(Mag/2 + 5)' if hi == 0 else 'Any' if (lo, hi) == (15, 15) else str(lo) if lo == hi else f'{lo}-{hi}'
        stats = {}
        if it['stat_bonus']:
            raw = rom.R[rom.off(it['stat_bonus']):rom.off(it['stat_bonus']) + len(STATS)]
            stats = {k: (v - 256 if v > 127 else v) for k, v in zip(STATS, raw) if v}
        rules = []
        if a & BRAVE:
            rules.append('Strikes twice in a row')
        if a & MAGIC_SWORD:
            # The weapon setup (0x080246E0) gives it the light type at range 2, which the triangle reads (0x08025AA2), and clears
            # the battle's copy of 0x40 at range 1. Where the copy is set, 0x08024A1C, after the attack, the target's defence and
            # supports are in, sets its attack to 10, the target's defence to 0 and its crit to 0. The target's defence (0x08024844)
            # checks only the magic bit, so next to its target it's a sword like any other.
            rules.append("Strikes with light magic from 2 tiles away: it deals 10 damage whatever its Mt, the wielder's Str and the "
                         "target's Def or Res, and it can't land critical hits (the weapon triangle takes it as Light, which changes "
                         "only its hit)")
        if a & NO_COUNTER:
            rules.append("Can't be countered")
        if a & REAVER:
            rules.append('Reverses the weapon triangle')
        if it['weapon_effect'] in EFFECTS:
            rules.append(EFFECTS[it['weapon_effect']])
        if it['weapon_effect'] == 3:
            rules += ECLIPSE_RULES
        if i == BINDING_BLADE:
            # Its own case in the item-use check (0x08023214) and the use (0x080281EE): 30 HP (0x08016CD4), one use off (0x08025ED0).
            rules.append("Can be used from the item menu to restore 30 HP to Roy; each use costs one of its uses")
        if name == 'Hammerne':
            # IsItemRepairable (0x08016D58): any weapon or staff but Hammerne (0x200), the dragonstones (0x400) and the unbreakable (0x008).
            rules.append('Repairs a weapon or staff, the legendary weapons and the Binding Blade included, but not Hammerne itself '
                         'or a dragonstone')
        if name in ('Silence', 'Sleep', 'Berserk'):
            rules.append(STATUS_HIT)
        rules += [label for bit, label in LOCKS.items() if a & bit]
        w = {
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + ('' if name not in [x['name'] for x in weapons] else f'-{i}'),
            'name': name,
            'romId': i,
            'category': category,
            'rank': rank(it['rank']),
            'range': rng,
            'uses': None if (a & UNBREAKABLE or not it['uses']) else it['uses'],
            'worth': it['uses'] * it['cost'] or None,
            'effective': targets(rom.class_list(it['effective']), cls) if it['effective'] else [],
            'rules': rules,
            'stats': stats,
        }
        if category == 'Staff':
            w['effect'] = STAFF_EFFECTS.get(i) or description(i)
        else:
            # Eclipse's Mt is a placeholder (255): its effect sets the damage.
            w.update({'mt': None if it['mt'] == 255 else it['mt'], 'hit': it['hit'], 'crit': it['crit'], 'wt': it['wt']})
        weapons.append(w)

    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe6-items.py from The Binding Blade's own item table (the ROM), with the FE6 Localization patch's",
        ' * English names. Do not edit by hand.',
        ' */',
        'export const FE6_WEAPONS: ChapterWeapon[] = [',
        *[f'  {json.dumps(w, ensure_ascii=False)},' for w in weapons],
        ']',
    ]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(len(weapons), 'weapons')
    items = build_items(names, cls)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe6-items.py from The Binding Blade's own item table and item code (the ROM), with the FE6",
        " * Localization patch's English names. Do not edit by hand. The Items tab: every non-weapon item the player can come across.",
        ' */',
        'export const FE6_ITEMS: ChapterWeapon[] = [',
        *[f'  {json.dumps(w, ensure_ascii=False)},' for w in items],
        ']',
    ]
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(len(items), 'items')


# --- The Items tab: every non-weapon item (type 9), by what it does in the code ---
#
# The item menu's use (0x08027FB8: a switch on the item id less 15, the table at 0x08027FD8) and its check (0x08022FE0, the table at
# 0x08022FFC):
#   use 18-26, the stat boosters (0x08027E4C): the item's bonus list (+0xC) added to the unit, held at the class's caps; usable only
#     while it would raise something (0x080237F4);
#   use 27-31, the promotion items (0x08027CCC): Lv 10 or more and the unit's class in the item's list (0x08023770: the lists at
#     0x086615E2, 0x086615EA, 0x086615EF, 0x086615F4 and, for the Guiding ring, the literal at 0x080237F0);
#   use 32, the Chest key: a chest tile (terrain 0x21) the unit stands on (0x080236C4); 33, the Door key: a door beside it
#     (0x08023700); 35, the Lockpick: a unit whose class or character has ability 0x04 (the thieves), on a chest, door or drawbridge
#     (0x08023728); 34 is the drawbridge key the patch leaves unnamed, unused;
#   36, the Vulnerary: 10 HP (0x08027AC8, the amount at 0x08016C88); 37, the Elixir: all HP (0x08027B2C); 38, Pure water: the unit's
#     barrier (+0x2F high nibble) set to 7 (0x08027B98), added to Res (0x080184C4), one less each turn (0x08017FEC), not while it's
#     already 7 (0x08023678); 39, the Torch: the light (+0x2F low nibble) set to 4 (0x08027BD4), one less each turn, only in fog and
#     not while it's already 4 (0x0802368C); 40, the Antitoxin: the status cleared (0x08027C10), only on a poisoned unit (status 1,
#     0x080236B0).
# Items with no use: the Member card the Secret shop command looks for; the Silver card, which halves a shop's prices for its holder
# (0x0809755A: item 0x6E, the price halved at 0x08097568); the Delphi shield (attribute 0x4000: the bows' and Aircalibur's list,
# 0x086615DB, isn't effective against a unit holding it, 0x08016A4E); the gems, kept only for their price. Gold (111, the chests' gold)
# and the unnamed drawbridge key are left out.
ITEM = 9
STAT_WORDS = {'hp': 'max HP', 'str': 'Str', 'skl': 'Skl', 'spd': 'Spd', 'def': 'Def', 'res': 'Res', 'lck': 'Lck', 'mov': 'Mov', 'con': 'Con'}
BOOSTERS, PROMOTIONS = range(18, 27), range(27, 32)
PROMOTION_LISTS = {95: 0x086615E2, 96: 0x086615EA, 97: 0x086615EF, 98: 0x086615F4, 99: 0x086615F8}
USES = {
    32: ('Key', 'Opens a chest the unit stands on.'),
    33: ('Key', 'Opens a door beside the unit.'),
    35: ('Key', 'Opens a chest, a door or a drawbridge; only a thief can use it.'),
    36: ('Consumable', 'Restores 10 HP.'),
    37: ('Consumable', 'Restores all HP.'),
    38: ('Consumable', "Raises Res by 7, 1 less each turn; not while it's already at 7."),
    39: ('Consumable', 'In fog, lights the area round its user, 4 tiles out, 1 fewer each turn.'),
    40: ('Consumable', 'Cures poison.'),
}
MEMBER_CARD, SILVER_CARD, GOLD = 109, 110, 111
HELD = {
    MEMBER_CARD: ('Key', 'Lets its holder buy from a secret shop.'),
    SILVER_CARD: ('Held item', 'Halves the prices at a shop for the unit holding it.'),
}
DELPHI = 0x4000


def plural(name):
    if name.endswith('s'):
        return name
    return name[:-1] + 'ies' if name.endswith('y') and name[-2:-1] not in 'aeiou' else name + 's'


def class_words(classes, cls):
    words = [plural(n) for n in dict.fromkeys(cls.get(c) for c in classes if cls.get(c))]
    return words[0] if len(words) == 1 else ', '.join(words[:-1]) + ' and ' + words[-1]


def build_items(names, cls):
    out = []
    for i in range(1, 128):
        it = rom.item(i)
        name = names.get(i)
        if it['type'] != ITEM or not name or i == GOLD:
            continue
        use, a = it['use_effect'], it['attributes']
        uses = it['uses']
        if use in BOOSTERS:
            raw = rom.R[rom.off(it['stat_bonus']):rom.off(it['stat_bonus']) + len(STATS)]
            gains = [(k, v) for k, v in zip(STATS, raw) if v]
            category = 'Stat booster'
            effect = ' and '.join(f'Raises {STAT_WORDS[k]} by {v}' for k, v in gains) + " for good, up to the class's cap."
        elif use in PROMOTIONS:
            category = 'Promotion item'
            effect = f'Promotes a unit of Lv 10 or more that is one of these: {class_words(rom.class_list(PROMOTION_LISTS[i]), cls)}.'
        elif use in USES:
            category, effect = USES[use]
        elif i in HELD:
            category, effect = HELD[i]
            uses = None
        elif a & DELPHI:
            category, effect = 'Held item', "While it's held, bows and Aircalibur aren't effective against its holder."
            uses = None
        elif use == 0 and it['cost']:
            category, effect = 'Treasure', 'Has no use but its price.'
            uses = None
        else:
            continue
        out.append({
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'), 'name': name, 'romId': i, 'category': category, 'rank': '',
            'range': '', 'uses': uses, 'worth': (it['uses'] or 1) * it['cost'] or None, 'effect': effect,
        })
    return out


if __name__ == '__main__':
    main()
