"""
Builds the weapon lists of The Blazing Blade and The Sacred Stones from each game's own item table (the user's (U) ROMs,
scripts/gba_rom.py), and each game's other items (the Items tab):
  src/data/fe7/fe7Weapons.ts
  src/data/fe8/fe8Weapons.ts
  src/data/fe7/fe7Items.ts
  src/data/fe8/fe8Items.ts
Run:
    python scripts/build-gba-items.py

Items: 36-byte records (data-raw/fe7/README.md). The attribute bits and weapon effects were read in the battle code where noted
there (the reaver, brave, magic sword, Luna's ignored defence; the effects 1-5); the weapon locks follow the items that carry them.
Left out: the ballistae (attribute 0x80 on a bow: fixed to their tile), FE8's unused "Dummy" items, and anything that isn't a weapon,
staff, dragonstone or monster weapon.
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gba_rom import rom  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data')
STATS = ['hp', 'str', 'skl', 'spd', 'def', 'res', 'lck', 'mov', 'con']
RANKS = [(251, 'S'), (181, 'A'), (121, 'B'), (71, 'C'), (31, 'D'), (1, 'E')]

# Attribute bits (u32 at +8), the same in both games.
MAGIC = 0x02
UNBREAKABLE = 0x08
BRAVE = 0x20            # strikes twice
MAGIC_SWORD = 0x40      # a magic sword (MAGIC_SWORDS)
NO_COUNTER = 0x80       # ballistae and the long-range tomes
REAVER = 0x100          # reverses the triangle and doubles it (the triangle routine: FE7 0x0802A120, FE8 0x0802C76C)
NEGATE_DEFENCE = 0x20000  # the target's Def or Res counts as 0 (Luna; Flametongue, Wretched Air)
# An item's lock bit is checked against its wielder's class ability (CanUnitUseWeapon, FE7 0x080161A4, FE8 0x08016574): 0x400
# against 0x40000 (FE7: the two Fire Dragon classes alone; FE8: the Manaketes and some monsters, not the Bonewalkers, Wights,
# Cyclopes, Tarvos, Maelduins, Gargoyles or Deathgoyles), 0x1000 against 0x20000 (FE7: Myrmidons, Swordmasters, and Lyn's Lord and
# Blade Lord; FE8: Myrmidons, Swordmasters, Assassins, Eirika's Lord and Great Lord, and the sword Bonewalker and Wight); LOCK_CLASSES
# checks each against the class table. The monster classes are foe-only, and a weapon's notes never name the final boss (the Demon
# King): both left out of the wording. FE8's 0x400 lock lets the weapon be used at once, before the rank check (0x080166C8), so it
# needs no rank; its other locks still need it.
LOCKS = {
    'fe7': {0x400: 'Fire Dragons only', 0x1000: 'Myrmidons, Swordmasters and Lyn (Lord, Blade Lord) only', 0x40000: 'Eliwood only',
            0x80000: 'Hector only', 0x100000: 'Lyn only', 0x200000: 'Athos only'},
    'fe8': {0x400: 'Manaketes, Revenants, Entombed, Baels, Elder Baels, Mauthe Doogs, Gwyllgis, Mogalls, Arch Mogalls, Gorgons and '
                   'Draco Zombies only',
            0x1000: 'Myrmidons, Swordmasters, Assassins and Eirika only', 0x40000: 'Eirika only', 0x80000: 'Ephraim only'},
}
FE8_MONSTER_LOCK = 0x400
# FE8's unsellable bit: the shop's sell check (0x080B527C) refuses an item with it, so it has no price and can't be sold.
FE8_UNSELLABLE = 0x10
# Weapon effects (+0x1F), from the battle code (FE7 0x08028F3A and on, FE8 0x0802AE1A and on).
EFFECTS = {
    1: 'Poisons the target on a hit',
    2: 'Restores the HP of the damage it deals to its wielder',
    3: "Deals half the target's current HP, rounded up",
    4: 'May hurt its wielder instead: a (31 − Luck)% chance',
    5: 'Petrifies the target on a hit',
}
# FE8: these deal ×2 against what they're effective on instead of ×3 (the attack routine, 0x0802AABC).
FE8_DOUBLE = {0x3E, 0x85, 0x87, 0x8E, 0x91, 0x92, 0x93, 0x94}
FE8_STONE = 0xB5  # the Stone tome: its attack is set to 0 (0x0802AB5E)
# The magic swords (0x40), by item. The weapon setup (FE7 0x080288C0, FE8 0x0802A872) gives the Runesword the dark type at any range
# and the other two their magic type at range 2, clearing the battle's copy of 0x40 at range 1; the triangle reads that type (FE7
# 0x0802A180). Where the copy is set, the battle (FE7 0x08028EEC, FE8 0x0802ADD2) takes half the wielder's Str, rounded down, back
# off its attack and sets its crit to 0. The target's defence (FE7 0x08028A98, FE8 0x0802AA44) reads the item's own attributes, so
# it's Res at either range.
MAGIC_SWORDS = {
    'fe7': {0x10: 'Light', 0x11: 'Dark', 0x99: 'Anima'},
    'fe8': {0x10: 'Light', 0x11: 'Dark', 0xA1: 'Anima'},
}
RUNESWORD = 0x11  # magic at any range
LOCK_CLASSES = {
    'fe7': {0x400: (0x40000, {'Fire Dragon'}), 0x1000: (0x20000, {'Lord', 'Blade Lord', 'Myrmidon', 'Swordmaster'})},
    'fe8': {0x400: (0x40000, {'Manakete', 'Revenant', 'Entombed', 'Bael', 'Elder Bael', 'Mauthe Doog', 'Gwyllgi', 'Mogall',
                              'Arch Mogall', 'Gorgon', 'Draco Zombie', 'Demon King'}),
            0x1000: (0x20000, {'Lord', 'Great Lord', 'Myrmidon', 'Swordmaster', 'Assassin', 'Bonewalker', 'Wight'})},
}
# Of the four Lord classes only Eirika's (2, 4) have FE8's 0x20000; Ephraim's (1, 3) don't.
FE8_EIRIKA_CLASSES = {2, 4}
# The Blazing Blade's battle code (the audit, 2026-12-05): Eclipse (effect 3) gets crit 0 (0x08028F5E) and no follow-up attack
# (0x080290A2); a strike with magic (the battle's 0x40 or 0x400) gives no weapon EXP (0x08029B4E), so the Light Brand gains none from
# 2 tiles and the Runesword (whose 0x40 is never cleared) none at all outside the arena.
FE7_ECLIPSE, FE7_LIGHT_BRAND = 0x47, 0x10
# The Sacred Stones' battle code (the audit, 2026-12-05): Eclipse (effect 3) gets crit 0 (0x0802AE3E); the follow-up check refuses
# effect 3 and the Stone tome (0x0802AFF6); no weapon EXP while a magic sword's 0x40 is set (0x0802C108): the Light Brand and the
# Wind Sword from 2 tiles, the Runesword always. Stat bonuses come only from the equipped weapon (0x08019150-0x080192A4, through
# 0x08016B28, which returns weapons alone), so a staff's (Nightmare's Def +5 and Res +5) never apply.
FE8_ECLIPSE = 0x48
# The healing staves: the amount routine (FE7 0x08016B68, its jump table at 0x08016B8C; FE8 0x08016FB8) gives Heal 10, Mend 20,
# Recover 80, Physic 10 and Fortify 10, adds the user's Mag and holds it at 80; the area heal (FE7 0x0802C852, FE8 0x0802F196) gives
# every target that amount. The code's amounts replace the help text, which says Fortify restores all HP (the ruleset: the code
# wins). Recover's 80: FE7's units stop at 60 HP; FE8's of yours too, but its foes at 120 (0x080181C8).
HEALS = {
    'Heal': 'Restores Mag + 10 HP to an adjacent ally.',
    'Mend': 'Restores Mag + 20 HP to an adjacent ally.',
    'Physic': 'Restores Mag + 10 HP to an ally within range.',
    'Fortify': 'Restores Mag + 10 HP to every ally within range.',
}
RECOVER = {
    'fe7': "Restores all HP to an adjacent ally (Mag + 80, more than any unit's max of 60).",
    'fe8': 'Restores 80 HP to an adjacent ally (all HP to a unit of yours, whose HP stops at 60).',
}


def category(g, it, name):
    t = it['type']
    if t == 0xB:
        return 'Stone' if 'stone' in name.lower() or g == 'fe7' else 'Monster'
    return {0: 'Sword', 1: 'Lance', 2: 'Axe', 3: 'Bow', 4: 'Staff', 5: 'Anima', 6: 'Light', 7: 'Dark'}.get(t)


def targets(classes, names, g=None):
    """An effectiveness list of class ids -> the app's targets."""
    named = {names.get(c, '') for c in classes}
    if g == 'fe8' and 'Revenant' in named:
        # The Sacred Stones' sacred weapons' list (0x088ADF39: every monster class, Manakete and Phantom), and Nidhogg's and the
        # Beacon Bow's (0x088ADEF1: the same with the pegasi and wyverns).
        return (['flying'] if any('Peg' in n for n in named) else []) + ['fe8-monsters']
    if g == 'fe8' and 'Gargoyle' in named:
        # Its bows' list (0x088ADF2A, the Wind Sword's and the ballistae's too): pegasi, wyverns, Gargoyles, Deathgoyles, Manakete and
        # Draco Zombie, no other monster (the audit, 2026-12-05).
        return ['fe8-fliers']
    out = []
    if any('Peg' in n or 'Falco' in n for n in named):
        out.append('flying')
    elif any(n in named for n in ('Fire Dragon', 'Manakete', 'Draco Zombie', 'Wyvern Rider', 'Wyvern Lord', 'Wyvern Knight')):
        out.append('wyvern' if any('Wyvern' in n for n in named) else 'dragon')
    if any(n in named for n in ('Cavalier', 'Paladin')):
        out.append('horseback')
    if any(n in named for n in ('Knight', 'General')):
        out.append('armour')
    if any(n in named for n in ('Revenant', 'Bonewalker', 'Mogall', 'Gorgon', 'Cyclops', 'Gargoyle')):
        out.append('monster')
    if any(n in named for n in ('Myrmidon', 'Swordmaster')):
        # The Blazing Blade's Swordslayer list (0x08C97EAD) names Mercenaries, Heroes and Lyn's Blade Lord too.
        # The Sacred Stones' (0x088ADED7) names Mercenaries and Heroes.
        out.append('fe7-swordfighter' if g == 'fe7' and {'Mercenary', 'Hero', 'Blade Lord'} <= named else
                   'fe8-swordfighter' if g == 'fe8' and {'Mercenary', 'Hero'} <= named else 'swordfighter')
    return out


def rank(v):
    for need, letter in RANKS:
        if v >= need:
            return letter
    return 'Prf'


def build(g):
    r = rom(g)
    names = r.item_names_apart()
    cls = r.class_names()
    for bit, (ability, expected) in LOCK_CLASSES.get(g, {}).items():
        have = {cls.get(c) for c in range(1, r.class_count()) if r.class_(c)['abilities'] & ability}
        assert have == expected, (g, hex(bit), have)
    if g == 'fe8':
        assert {c for c in range(1, 5) if r.class_(c)['abilities'] & 0x20000} == FE8_EIRIKA_CLASSES
    weapons = []
    for i in range(1, r.item_count()):
        it = r.item(i)
        name = names.get(i)
        if not name or name == 'Dummy':
            continue
        cat = category(g, it, name)
        a = it['attributes']
        if not cat or (cat == 'Bow' and a & NO_COUNTER) or not a & 0x05:
            # Not a weapon or a staff (0x01 weapon, 0x04 staff), or a ballista.
            continue
        lo, hi = it['range']
        rng = f'{lo}-Mag/2' if hi == 0 else 'Any' if hi == 0xF and lo == 0xF else str(lo) if lo == hi else f'{lo}-{hi}'
        stats = {}
        if it['stat_bonus'] and not (g == 'fe8' and cat == 'Staff'):
            o = r.off(it['stat_bonus'])
            stats = {k: (v - 256 if v > 127 else v) for k, v in zip(STATS, r.R[o:o + len(STATS)]) if v}
        rules = []
        if a & BRAVE:
            rules.append('Strikes twice in a row')
        if a & MAGIC_SWORD:
            kind = MAGIC_SWORDS[g][i]
            if i == RUNESWORD:
                rules.append(f"Strikes with {kind.lower()} magic ({kind} in the weapon triangle): half the wielder's Str adds to its Mt, "
                             "rounded up, the target defends with its Res, and it can't land critical hits")
            else:
                rules.append(f"Strikes with {kind.lower()} magic from 2 tiles away ({kind} in the weapon triangle): half the wielder's "
                             "Str adds to its Mt, rounded up, and it can't land critical hits")
                rules.append('The target defends with its Res at either range')
        if a & NO_COUNTER:
            rules.append("Can't be countered")
        if a & REAVER:
            rules.append('Reverses the weapon triangle and doubles it')
        if a & NEGATE_DEFENCE:
            rules.append("The target's Def or Res counts as 0")
        if it['weapon_effect'] in EFFECTS:
            rules.append(EFFECTS[it['weapon_effect']])
        if g == 'fe8' and i == FE8_STONE:
            rules.append('Deals no damage')
        if g == 'fe7' and it['weapon_effect'] == 3:
            assert i == FE7_ECLIPSE, i
            rules += ["Can't land critical hits", "Can't make a follow-up attack"]
        if g == 'fe8' and it['weapon_effect'] == 3:
            assert i == FE8_ECLIPSE, i
            rules += ["Can't land critical hits", "Can't make a follow-up attack"]
        if g == 'fe8' and i == FE8_STONE:
            rules.append("Can't make a follow-up attack")
        if a & MAGIC_SWORD:
            rules.append('Gives no weapon EXP' if i == RUNESWORD else 'Gives no weapon EXP from 2 tiles away')
        if g == 'fe8' and cat == 'Staff' and it['stat_bonus']:
            o = r.off(it['stat_bonus'])
            bonus = [f'{k.capitalize()} +{v}' for k, v in zip(STATS, r.R[o:o + len(STATS)]) if v]
            rules.append(f"Its record's {' and '.join(bonus)} never apply: only an equipped weapon's count, and a staff is never "
                         'equipped')
        if g == 'fe8' and a & FE8_UNSELLABLE:
            rules.append("Can't be sold")
        rules += [label for bit, label in LOCKS[g].items() if a & bit]
        eff = r.class_list(it['effective']) if it['effective'] else []
        tg = targets(eff, cls, g)
        if 'Dark Druid' in {cls.get(c) for c in eff}:
            rules.append('Effective against Nergal (Dark Druid)')
        w = {
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + ('' if name not in [x['name'] for x in weapons] else f'-{i}'),
            'name': name if name not in [x['name'] for x in weapons] else f'{name} ({i})',
            'romId': i,
            'category': cat,
            'rank': 'Prf' if g == 'fe8' and a & FE8_MONSTER_LOCK else rank(it['rank']),
            'range': rng,
            'uses': None if (a & UNBREAKABLE or not it['uses']) else it['uses'],
            'worth': None if g == 'fe8' and a & FE8_UNSELLABLE else it['uses'] * it['cost'] or None,
            'effective': tg,
            'rules': rules,
            'stats': stats,
            'exp': it['exp'],
        }
        if g == 'fe8' and i in FE8_DOUBLE and tg:
            w['effectiveMultiplier'] = 2
        if cat == 'Staff':
            # The description says what the staff does; a legendary one's (0x10, Latona) is flavour, so its use line instead.
            w['effect'] = r.text(it['use_id'] if a & 0x10 and it['use_id'] else it['desc_id'])
            if name in HEALS:
                w['effect'] = HEALS[name]
            elif name == 'Recover':
                w['effect'] = RECOVER[g]
        else:
            # Eclipse's Mt is a placeholder (255): its effect sets the damage.
            w.update({'mt': None if it['mt'] == 255 else it['mt'], 'hit': it['hit'], 'crit': it['crit'], 'wt': it['wt']})
        weapons.append(w)
    return weapons


GAME_NAME = {'fe7': 'The Blazing Blade', 'fe8': 'The Sacred Stones'}

# --- The Items tab (The Blazing Blade): every item that isn't a weapon or a staff, by what the code does with it ---
# The use check (0x08026CF6: a switch on the item id - 0x4A, its table at 0x08026D10) and the use (0x0802D02E, its table at
# 0x0802D04C):
#   the stat boosters (0x0802CE60): the item's bonus list (+0xC) added, held at the class's caps (0x08017C64), offered while it would
#     raise something;
#   the promotion items (0x08027400): Lv 10 or more, the class in the item's list (the table at 0x0802742C: the lists at
#     0x08C97EDD on); the Heaven seal's list by story (0x0802752C, the chapter state's +0x1B): in Eliwood's story Lyn's and Hector's
#     Lords (0x08C97F16), in Hector's Eliwood's and Lyn's (0x08C97F21); each becomes its class's +5;
#   the Vulnerary 10 HP and the Elixir 80 (the heal amount routine, 0x08016B68: more than any unit's 60), offered while HP isn't full
#     (0x080272E4); Pure water (0x0802CA64) sets the barrier (+0x31's high nibble) to 7, offered while it isn't 7 (0x08027308);
#     the Torch (0x0802CAA0) the light (+0x31's low nibble) to 4, offered only in fog (the chapter state's +0xD) and while it isn't
#     4 (0x0802731C); the Antitoxin cures poison;
#   the keys (0x0802CB24): the Chest keys a chest its user stands on, the Door key a door beside it, the Lockpick either (and a
#     drawbridge), a thief's;
#   the Mine and the Light rune (0x0802CEC8, 0x0802CF0C) laid on a tile (a trap, 0x0802BACC; a rune, 0x0802C1E8);
#   the four dance rings (0x0802CF80): the dancer's target gets status 5 to 8 for the turn (0x08017600); what each status adds isn't
#     traced, so their help text says it (data-raw/fe7/README.md);
#   no use: the Delphi shield (effectiveness from the bow list, 0x08C97ED2, cancelled against its holder: 0x08016866), the Member card
#     (the secret shop asks for it: 0x08078624), the Silver card (a shop halves its prices for the unit holding it: 0x080B1D56), the
#     Iron rune (its help text: 'Negates enemies' critical attacks'; not traced) and the gems (their price alone).
# Left out: Gold and the two gold items (3,000 G, 5,000 G), the Emblem seal (the story's), Dance and Play (commands), and the 60-use
# Vulneraries no one gives.
FE7_BOOSTERS = range(0x5A, 0x63)
FE7_PROMOTIONS = {0x63, 0x64, 0x65, 0x66, 0x67, 0x87, 0x89, 0x8B, 0x96}
FE7_PROMOTION_TABLE = 0x0802742C
FE7_HEAVEN_SEAL, FE7_HEAVEN_ELIWOOD, FE7_HEAVEN_HECTOR = 0x89, 0x08C97F16, 0x08C97F21
FE7_AFAS_DROPS = 0x88
FE7_LEFT_OUT = {0x76, 0x97, 0x98, 0x8A, 0x9A, 0x9B, 0x9C, 0x9D, 0x9E}
FE7_STATS = {'hp': 'max HP', 'str': 'Str/Mag', 'skl': 'Skl', 'spd': 'Spd', 'def': 'Def', 'res': 'Res', 'lck': 'Lck', 'mov': 'Mov',
             'con': 'Con'}
FE7_ITEMS = {
    0x68: ('Key', 'Opens a chest its user stands on.'),
    0x69: ('Key', 'Opens a door beside its user.'),
    0x6A: ('Key', 'Opens a chest, a door or a drawbridge; only a thief can use it.'),
    0x6B: ('Consumable', 'Restores 10 HP.'),
    0x6C: ('Consumable', "Restores all HP (80, more than any unit's max of 60)."),
    0x6D: ('Consumable', "Raises its user's Res by 7, 1 less each turn; not while it's already at 7."),
    0x6E: ('Consumable', 'Cures poison.'),
    0x6F: ('Consumable', "In fog, lights the area round its user (a light of 4), dimmer each turn; not while it's already 4."),
    0x70: ('Held item', "While it's held, the bows, ballistae, Rienfleche and the Wind sword aren't effective against its holder."),
    0x71: ('Key', 'Lets the unit holding it buy at a secret shop.'),
    0x72: ('Held item', 'Halves the prices at a shop for the unit holding it.'),
    0x78: ('Key', 'Opens a chest its user stands on.'),
    0x79: ('Consumable', 'Laid on a tile, it hurts a unit that steps there.'),
    0x7A: ('Consumable', 'Laid on a tile, it keeps units from entering it.'),
    0x7B: ('Held item', "Negates enemies' critical attacks (its help text)."),
    0x7C: ('Consumable', "A dancer's: its dance raises the target's attack for a turn (its help text)."),
    0x7D: ('Consumable', "A dancer's: its dance raises the target's Def and Res for a turn (its help text)."),
    0x7E: ('Consumable', "A dancer's: its dance raises the target's critical rate for a turn (its help text)."),
    0x7F: ('Consumable', "A dancer's: its dance raises the target's avoid for a turn (its help text)."),
    FE7_AFAS_DROPS: ('Stat booster', 'Adds 5 to every growth rate of the unit that uses it, HP to Lck, for every level-up after.'),
}


def fe7_class_list(r, p):
    out, o = [], r.off(p)
    while r.R[o]:
        out.append(r.R[o])
        o += 1
    return out


def fe7_promotes(r, classes, cls):
    pairs = list(dict.fromkeys((cls.get(c), cls.get(r.class_(c)['promotes_to'])) for c in classes))
    return ', '.join(f'{a} to {b}' for a, b in pairs)


def build_items_fe7():
    r = rom('fe7')
    names, cls = r.item_names_apart(), r.class_names()
    out = []
    for i in range(1, r.item_count()):
        it = r.item(i)
        name = names.get(i)
        if not name or i in FE7_LEFT_OUT or it['attributes'] & 0x05 or it['type'] not in (0x9, 0xC):
            continue
        a, uses = it['attributes'], it['uses']
        if i in FE7_BOOSTERS:
            o = r.off(it['stat_bonus'])
            gains = [(k, v) for k, v in zip(STATS, r.R[o:o + len(STATS)]) if v]
            category = 'Stat booster'
            effect = ' and '.join(f'Raises {FE7_STATS[k]} by {v}' for k, v in gains) + " for good, up to the class's cap."
        elif i == FE7_HEAVEN_SEAL:
            category = 'Promotion item'
            el = fe7_promotes(r, fe7_class_list(r, FE7_HEAVEN_ELIWOOD), cls)
            he = fe7_promotes(r, fe7_class_list(r, FE7_HEAVEN_HECTOR), cls)
            assert (el, he) == ('Lord to Blade Lord, Lord to Great Lord', 'Lord to Knight Lord, Lord to Blade Lord'), (el, he)
            effect = ("Promotes a Lord of Lv 10 or more: in Eliwood's story Lyn and Hector (to Blade Lord and Great Lord), in Hector's "
                      'story Eliwood and Lyn (to Knight Lord and Blade Lord); never the story\'s own lord.')
        elif i in FE7_PROMOTIONS:
            k = i - 0x63
            case = struct.unpack_from('<I', r.R, r.off(FE7_PROMOTION_TABLE) + 4 * k)[0]
            # Each case is `ldr r4, [pc, #n]; b ...`: the literal is its class list.
            ins = r.R[r.off(case)] | r.R[r.off(case) + 1] << 8
            assert ins >> 11 == 0b01001, (hex(i), hex(ins))
            lit = struct.unpack_from('<I', r.R, r.off(((case + 4) & ~3) + (ins & 0xFF) * 4))[0]
            category = 'Promotion item'
            effect = f'Promotes a unit of Lv 10 or more: {fe7_promotes(r, fe7_class_list(r, lit), cls)}.'
        elif i in FE7_ITEMS:
            category, effect = FE7_ITEMS[i]
            if category == 'Held item' or i == 0x71:
                uses = None
        elif not it['use_effect'] and it['cost']:
            category, effect, uses = 'Treasure', 'Has no use but its price.', None
        else:
            raise AssertionError(f'item {i:#x} ({name}) has no use read')
        out.append({
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'), 'name': name, 'romId': i, 'category': category, 'rank': '',
            'range': '', 'uses': uses or None, 'worth': (it['uses'] or 1) * it['cost'] or None, 'effect': effect, 'rules': [],
        })
    return out


# --- The Items tab (The Sacred Stones), by what the code does with each item (the audit, 2026-12-06) ---
#   the stat boosters (use effects 0x10-0x18): the item's bonus list (+0xC) added, held at the class's caps (0x080181C8);
#   the promotion items (the use check 0x080291B0): a class in the item's list and Lv 10 or more (0x080291F6; the lists through the
#     table at 0x0802921C, by item - 0x64); the Lunar and Solar Braces for Eirika (character 1) and Ephraim (0x0F) at any level, their
#     lists Eirika's Lord (2) and Ephraim's (1); each class becomes one of its promotions (0x0895DFA4: two a class);
#   the Vulnerary 10 HP and the Elixir 80 (the heal amount routine, 0x08016FB8), Pure Water the barrier (+0x31's high nibble) to 7
#     (0x0802F468), offered while it isn't 7 (0x080290A0); the Torch the light (+0x31's low nibble) to 4 (0x0802F48C), offered only in
#     fog (the chapter state's +0xD) and while it isn't 4 (0x080290B8); the Antitoxin cures poison;
#   Metis's Tome sets the unit's state bit 0x2000 (0x0802F820): 5 more to every growth, HP to Lck, at each level-up after (0x0802BA8A);
#   no use: the Fili Shield (the target's items' attributes, ORed, 0x4000: no effectiveness from the bows' list, 0x088ADF2A, or
#     Nidhogg's, 0x088ADEF1, 0x08016C36), the Hoplon Guard (0x8000: the crit routine sets an attacker's crit to 0 against a unit
#     holding it, 0x0802AC90), the Member Card (the secret shop asks for it, 0x08083A59), the Silver Card (the buy price routine
#     halves for a unit holding it, 0x080B5220) and the gems (their price alone).
# Left out: Gold and the gold items, Dance, the unused 'Dummy' items, and the three 60-use Vulneraries and the Juna Fruit, which
# nothing gives.
FE8_BOOSTERS = range(0x5B, 0x64)
FE8_PROMOTIONS = {0x64, 0x65, 0x66, 0x67, 0x68, 0x88, 0x97, 0x98, 0x99}
FE8_PROMOTION_TABLE, FE8_BRANCHES = 0x0802921C, 0x0895DFA4
FE8_BRACES = {0x98: ('Eirika', 2), 0x99: ('Ephraim', 1)}
FE8_MASTER_SEAL = 0x88
FE8_LEFT_OUT = {0x77, 0x9A, 0x9B, 0x9C, 0x9D, 0x9E, 0x9F, 0xA0, 0xB8, 0xB9, 0xA2, 0xA3, 0xA4, 0xA5, 0xB7}
# The trainees' classes go by stage, as the Roster names them (each stage shares its name in the game).
FE8_TRAINEES = {61: 'Journeyman', 62: 'Pupil', 71: 'Recruit', 126: 'Journeyman (2)', 127: 'Pupil (2)', 55: 'Recruit (2)',
                56: 'Journeyman (3)', 57: 'Pupil (3)', 58: 'Recruit (3)'}
FE8_ITEM_EFFECTS = {
    0x69: ('Key', 'Opens a chest its user stands on.'),
    0x6A: ('Key', 'Opens a door beside its user.'),
    0x6B: ('Key', 'Opens a chest or a door; only a thief can use it.'),
    0x6C: ('Consumable', 'Restores 10 HP.'),
    0x6D: ('Consumable', 'Restores 80 HP (all HP to a unit of yours, whose HP stops at 60).'),
    0x6E: ('Consumable', "Raises its user's Res by 7, 1 less each turn; not while it's already at 7."),
    0x6F: ('Consumable', 'Cures poison.'),
    0x70: ('Consumable', "In fog, lights the area round its user (a light of 4), dimmer each turn; not while it's already 4."),
    0x72: ('Key', 'Lets the unit holding it buy at a secret shop.'),
    0x73: ('Held item', 'Halves the prices at a shop for the unit holding it.'),
    0x79: ('Key', 'Opens a chest its user stands on.'),
    0x7C: ('Held item', "While it's held, no critical hit lands on its holder."),
    0x89: ('Stat booster', 'Adds 5 to every growth rate of the unit that uses it, HP to Lck, for every level-up after.'),
}
FE8_FILI_SHIELD = 0x71
FE8_BOW_LIST, FE8_NIDHOGG_LIST = 0x088ADF2A, 0x088ADEF1


def fe8_class_name(cls, c):
    return FE8_TRAINEES.get(c) or cls.get(c, '?').replace(' Kn.', ' Knight')


def build_items_fe8():
    r = rom('fe8')
    names, cls = r.item_names_apart(), r.class_names()
    R = r.R
    out = []
    for i in range(1, r.item_count()):
        it = r.item(i)
        name = names.get(i)
        if not name or name == 'Dummy' or i in FE8_LEFT_OUT or it['attributes'] & 0x05 or it['type'] not in (0x9, 0xC):
            continue
        uses = it['uses']
        if i in FE8_BOOSTERS:
            o = r.off(it['stat_bonus'])
            gains = [(k, v) for k, v in zip(STATS, R[o:o + len(STATS)]) if v]
            category = 'Stat booster'
            effect = ' and '.join(f'Raises {FE7_STATS[k]} by {v}' for k, v in gains) + " for good, up to the class's cap."
        elif i in FE8_PROMOTIONS:
            case = struct.unpack_from('<I', R, r.off(FE8_PROMOTION_TABLE) + 4 * (i - 0x64))[0]
            # Each case is `ldr r4, [pc, #n]; b ...`: the literal is its class list.
            ins = R[r.off(case)] | R[r.off(case) + 1] << 8
            assert ins >> 11 == 0b01001, (hex(i), hex(ins))
            classes = fe7_class_list(r, struct.unpack_from('<I', R, r.off(((case + 4) & ~3) + (ins & 0xFF) * 4))[0])
            category = 'Promotion item'
            if i in FE8_BRACES:
                lord, c = FE8_BRACES[i]
                assert classes == [c], (hex(i), classes)
                effect = f"Promotes {lord} (Lord to Great Lord) at any level."
            elif i == FE8_MASTER_SEAL:
                # Every class with promotions (0x0895DFA4) but the Lords' and the monsters' (0x34, 0x52-0x66).
                b = r.off(FE8_BRANCHES)
                promotes = {c for c in range(1, r.class_count()) if R[b + 2 * c] or R[b + 2 * c + 1]}
                assert set(classes) == promotes - {1, 2, 0x34} - set(range(0x52, 0x67)), sorted(classes)
                effect = ("Promotes a unit of Lv 10 or more in any unpromoted class but a Lord's (the trainees' at each stage too), to one "
                          "of its class's promotions.")
            else:
                who = list(dict.fromkeys(fe8_class_name(cls, c) for c in classes))
                listed = f"{', '.join(who[:-1])} or {who[-1]}" if len(who) > 1 else who[0]
                effect = f"Promotes {'an' if listed[0] in 'AEIOU' else 'a'} {listed} of Lv 10 or more, to one of its class's promotions."
        elif i == FE8_FILI_SHIELD:
            bows = [names[j] for j in range(1, r.item_count()) if r.item(j)['effective'] == FE8_BOW_LIST]
            others = [names[j] for j in range(1, r.item_count()) if r.item(j)['effective'] == FE8_NIDHOGG_LIST]
            assert [b for b in bows if 'bow' not in b.lower() and 'Ballista' not in b] == ['Wind Sword', 'Alacalibur'], bows
            assert sorted(others) == ['Beacon Bow', 'Nidhogg'], others
            category, uses = 'Held item', None
            effect = ("While it's held, the bows, the ballistae, the Wind Sword and Alacalibur aren't effective against its holder, nor "
                      'are Nidhogg and the Beacon Bow at all.')
        elif i in FE8_ITEM_EFFECTS:
            category, effect = FE8_ITEM_EFFECTS[i]
            if category == 'Held item' or i == 0x72:
                uses = None
        elif not it['use_effect'] and it['cost']:
            category, effect, uses = 'Treasure', 'Has no use but its price.', None
        else:
            raise AssertionError(f'item {i:#x} ({name}) has no use read')
        item = {
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'), 'name': name, 'romId': i, 'category': category, 'rank': '',
            'range': '', 'uses': uses or None, 'worth': None if it['attributes'] & FE8_UNSELLABLE else (it['uses'] or 1) * it['cost'] or None,
            'effect': effect, 'rules': ["Can't be sold"] if it['attributes'] & FE8_UNSELLABLE else [],
        }
        out.append(item)
    return out


def write_items(g, items):
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        f" * GENERATED by scripts/build-gba-items.py from {GAME_NAME[g]}'s own item table and item code (the ROM). Do not edit by",
        " * hand. The Items tab: every item that isn't a weapon or a staff.",
        ' */',
        f'export const {g.upper()}_ITEMS: ChapterWeapon[] = [',
        *[f'  {json.dumps(w, ensure_ascii=False)},' for w in items],
        ']',
    ]
    with open(os.path.join(ROOT, g, f'{g}Items.ts'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(g, len(items), 'items')


def main():
    for g in ('fe7', 'fe8'):
        weapons = build(g)
        const = g.upper() + '_WEAPONS'
        lines = [
            "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
            '',
            '/*',
            f" * GENERATED by scripts/build-gba-items.py from {GAME_NAME[g]}'s own item table (the ROM). Do not edit by hand.",
            ' */',
            f'export const {const}: ChapterWeapon[] = [',
            *[f'  {json.dumps(w, ensure_ascii=False)},' for w in weapons],
            ']',
        ]
        out = os.path.join(ROOT, g, f'{g}Weapons.ts')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        print(g, len(weapons), 'weapons')
    write_items('fe7', build_items_fe7())
    write_items('fe8', build_items_fe8())


if __name__ == '__main__':
    main()
