"""
Builds src/data/fe1/fe1Weapons.ts and fe1Items.ts: Shadow Dragon and the Blade of Light's weapons and staves, and its other items (the
Items tab), read from the cartridge's own item
arrays (scripts/fe1_rom.py), named from the Switch release's own text (scripts/fe1_names.py). Run:
    python scripts/build-fe1-items.py

Items: an array per field in the fixed bank, by item number (data-raw/fe1/README.md). What the fields do was read in the game's code:
the hit, damage and crit routines (15:$CBE5, $CC64, $CD16), effectiveness tripling Mt (the class lists at 15:$D937), the equip check
(6:$A35E: a personal lock names a character, else the unit's weapon level must reach the item's, and the item's type must be one its
class uses), the range flags (15:$D9C3, the Use bit too), the Devil weapons ($CE12), the Falchion lifting the damage cap ($CCD4), the
battle effects that keep a foe from striking (the effect number at 15:$D967, read from 15:$D1AA), the dragonstones' change (6:$AE48),
the Mercurius's level-ups (15:$D116), the Triangle Attack's sure critical (6:$9266, cleared at 15:$CBCF), what using a weapon does
(6:$95B5), and the staves' handlers (15:$D156, by the same effect number).
Left out: the dragons' forms (records with names the game never shows in English and no stats). The other items, by what using or
holding each does in the code, are below (ITEM_USES).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe1_rom as R  # noqa: E402
import fe1_names as N  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe1', 'fe1Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe1Items.ts')

# The equip check's item types (6:$A3D1: the first item number, + 1, past each) -> the weapon page's category.
TYPE_BOUNDS = 0xA3D1
CATEGORIES = ['Sword', 'Lance', 'Bow', 'Ballista', 'Axe', 'Dragonstone', 'Tome', 'Staff', 'Staff']
LEVIN, DEVIL_SWORD, DEVIL_AXE, FALCHION = 8, 9, 29, 10
MERCURIUS, JAVELIN, GRADIVUS, PARTHIA, THUNDERBOLT, STARLIGHT = 7, 14, 15, 20, 24, 52
AUM_EFFECT, FORTIFY_EFFECT = 9, 10
USE_BIT = 0x40  # the range byte's bit the Item command offers Use by (11:$8647)

# What a weapon's battle effect (15:$D967) does to who can strike its wielder: each sets the skip flag ($034F, read at 15:$CF4E) on
# an opponent it wards off (15:$D1AA on).
WARDS = {
    5: "Mages, Bishops and the Levin Sword can't strike its wielder",  # the Magestone (15:$D1F4)
    6: "Next to the foe, a foe that isn't a dragon, Mage, Bishop or Curate can't strike its wielder",  # the Falchion (15:$D20E)
    11: 'Only Starlight can strike its wielder',  # Imhullu (15:$D1DD, then $D1B7: the Falchion's exception is passed over)
    14: "Nothing strikes its wielder from 2 tiles away, nor do Mages, Bishops or the Levin Sword next to it",  # the Earthstone (15:$D1EC)
}
# What using a weapon does (6:$95B5): the weapons with the Use bit.
USES = {
    # All of the holder's HP (6:$95DB); at 255 uses it never spends one (6:$963C).
    FALCHION: 'Its holder can Use it to restore all of its HP, as often as it likes',
    GRADIVUS: 'Its holder can Use it to restore all of its HP (costs a use)',
    # As Pure Water: Res 7 (6:$95F0), 1 less each turn (6:$A234); nothing on a unit a Talisman already gives a lasting 7.
    PARTHIA: 'Its holder can Use it to raise its Res to 7, 1 less each turn, as Pure Water does (costs a use)',
}
# A Manakete (class 17) fighting with one of these is a dragon for the battle (6:$AE48): class 23, the Earthstone's 24 (Medeus), its Def
# raised by the table at 15:$ECF6 (by item - 0x1F) and lowered again after the battle (6:$AE95).
DRAGONSTONES, MANAKETE = (0x21, 0x22, 0x23, 0x25), 17
# The Triangle Attack's three (6:$9266: Catria, Palla or Est attacking a foe the three of them stand round makes both strikes critical,
# 15:$CE04); fighting with the Levin Sword or the Javelin clears it (15:$CBCF).
TRIANGLE, TRIANGLE_CANCELLED = ('Catria', 'Palla', 'Est'), (LEVIN, JAVELIN)
TRIANGLE_RULE = "Cancels the Triangle Attack (a sure critical for Catria, Palla or Est attacking a foe the three of them stand round)"
# Aum's Staff command (11:$852E): only in Chapter 24 ($7674), from row 22, column 15 ($0501, $0500), below the altar.
AUM_CHAPTER, AUM_ROW, AUM_COLUMN = 24, 22, 15

# The effectiveness lists' classes -> the weapon page's targets (each list must be one of these sets, or a union of them). Classes 23
# and 24 are the dragons a Manakete becomes (6:$AE48): the Earthstone, Medeus's, gives 24, the other stones 23.
TARGETS = [
    ('fe1-dragons-wyverns', {23, 5}), ('flying', {3, 5}), ('cavalier', {1, 4}), ('armour', {2, 22}), ('cavaliers-only', {1}),
    ('fe11-dragons', {23}), ('fe1-medeus', {24}), ('fe11-ballistician', {13}),
]

# The staves' handlers (15:$D156, by the effect number at 15:$D967) -> what each does, in the app's words.
STAFF_EFFECTS = {
    1: 'Restores 10 HP to an adjacent ally.',
    2: 'Restores 20 HP to an adjacent ally.',
    3: 'Restores 60 HP to an adjacent ally.',
    7: 'Sends an adjacent ally to another tile.',
    8: "Restores an adjacent ally's weapon to its full uses (not a personal weapon, nor one of weapon level 11 or more).",
    9: 'Brings a fallen ally back to life.',
    10: 'Restores 10 HP to every ally.',  # 6:$B43E, $B46F: every unit of the user's army, wherever it stands
    12: "Raises an adjacent ally's Res to 7, 1 less each turn.",  # 15:$D278; 6:$A234 lowers it each turn
    13: "Makes an adjacent ally's weapon never break (its uses become 255).",
}


def type_of(i):
    """The equip check's type of an item (0-8), or None past the last."""
    for t in range(9):
        if i + 1 < R.u8(6, TYPE_BOUNDS + t):
            return t
    return None


def targets(classes):
    rest, out = set(classes), []
    for key, group in TARGETS:
        if group <= rest:
            out.append(key)
            rest -= group
    assert not rest, f'no target for classes {rest}'
    return out


def ranges(i):
    flags = R.u8(R.FIXED, 0xD9C3 + i)
    near, far = bool(flags & 2), bool(flags & 4)
    return '1-2' if near and far else '2' if far else '1'


def character_name(c):
    return N.name(R.string(R.FIXED, R.u16(R.FIXED, 0xDE2B + 2 * (c - 1))))


def class_name(c):
    """A class's full name (the Switch release's class pages), by its text number."""
    return N.class_info()[N.text_number(R.class_name_codes(c))]


def foe_name(char):
    return N.name(R.string(R.FIXED, R.u16(R.FIXED, R.ARMY_NAMES + 2 * ((char & 0x7F) - 1))))


def triangle_attack_from():
    """Where the Triangle Attack is first yours: the chapter the last of its three joins in (a recruit of that chapter: its recruit
    list, 3:$A3DA, or the talk table), counted from the next chapter where she arrives mid-chapter, as her gear is
    (build-fe1-maps.py's 'kit-later')."""
    talked_to = {foe for _, foe, _ in R.talks()}
    joins = {}
    for n in range(1, R.CHAPTERS + 1):
        recruits = {e[0] for e in R.recruit_conditions(n)} | talked_to
        for later, recs in ((False, R.foes(n)), (True, R.reinforcements(n))):
            for rec in recs:
                name = foe_name(rec[0])
                if name in TRIANGLE and rec[0] in recruits:
                    joins.setdefault(name, (n, later))
    assert set(joins) == set(TRIANGLE), joins
    n, later = max(joins.values())
    return {'mapId': f'fe1-{n}', **({'later': True} if later else {})}


# --- The Items tab: the items past the staves, by what the code does with each ---
#
# Using an item (the Item command's Use, 6:$95B5, by the item's value, its number + 1):
#   0x40, the Vulnerary: 10 HP, held at the unit's max HP (6:$9653);
#   0x41, Pure Water: Res (+15) set to 7 (6:$95F0), 1 less each turn (6:$A234); nothing while bit 7, a Talisman's lasting 7, is set;
#   0x42-0x44, the keys (6:$9690): a door (tile 0x3D) or a raised drawbridge (0x40) on the four tiles beside the unit, the Door Key the
#     one, the Bridge Key the other, the Master Key either, only for a Thief (class 9, 6:$96AA);
#   0x46-0x4F, the stat boosters (6:$978C): the unit's field at 15:$E3AF raised by 15:$E3B9, held at 15:$E3C3; no use where it
#     changes nothing (6:$97B2). The Talisman's +135 sets Res to 7 with bit 7, which no turn lowers;
#   0x50-0x54, the promotion items (6:$97DA): a unit of Lv 10 or more of the class at 6:$989D or 6:$98A2 becomes 6:$98A7's;
#   0x55, the Geosphere (6:$98BB): after the quake, one roll of 4-12 (random(9) + 4) for your army ($6A90) and one of 8-15 for the
#     foes ($7078), each unit losing it less its Luck (+11), never below 1 HP (6:$9975).
# Held (no Use bit): the Starsphere makes a battle spend no weapon use (15:$D34C counts it in your unit's items, $0482; 15:$CEC6), the
# Lightsphere clears the foe's terrain Avoid ($0311, 15:$D343; the hit routine at 15:$CC05 reads it), the VIP Card opens the secret
# shops and the Silver Card halves the prices ($05F5 bits 0 and 7, set at 6:$8F40 for the unit selected; 11:$A2C2, 6:$9A4A). A village
# in Chapter 22 takes both spheres for Starlight (3:$9BD4).
FIRST_ITEM, VULNERARY, PURE_WATER, DOOR_KEY, BRIDGE_KEY, MASTER_KEY = 63, 63, 64, 65, 66, 67
GEOSPHERE, STARSPHERE, VIP_CARD, SILVER_CARD, LIGHTSPHERE = 84, 87, 88, 89, 90
BOOSTERS, PROMOTIONS, TALISMAN = range(69, 79), range(79, 84), 70
BOOST_FIELD, BOOST_BY, BOOST_CAP = 0xE3AF, 0xE3B9, 0xE3C3
PROMOTE_FROM, PROMOTE_FROM_TOO, PROMOTE_TO = 0x989D, 0x98A2, 0x98A7
FIELD_WORDS = {4: 'max HP', 7: 'Str', 8: 'Skill', 9: 'weapon level', 10: 'Spd', 11: 'Luck', 12: 'Def', 13: 'Move'}
SPHERE_TRADE = 22
ITEM_USES = {
    VULNERARY: ('Consumable', 'Restores 10 HP.'),
    PURE_WATER: ('Consumable', "Raises its user's Res to 7, 1 less each turn; does nothing for a unit a Talisman has given a lasting 7."),
    DOOR_KEY: ('Key', 'Opens a door beside its user.'),
    BRIDGE_KEY: ('Key', 'Lowers a raised drawbridge beside its user.'),
    MASTER_KEY: ('Key', 'Opens a door or lowers a drawbridge beside its user; only a Thief can use it.'),
    GEOSPHERE: ('Consumable', 'An earthquake: every unit of your army loses one roll of 4 to 12 HP and every foe one roll of 8 to 15, each '
                              'less its own Luck; no one drops below 1 HP.'),
    STARSPHERE: ('Held item', 'While your unit holds it, the weapon it fights with spends no uses.'),
    VIP_CARD: ('Key', 'Lets the unit holding it buy at a secret shop.'),
    SILVER_CARD: ('Held item', 'Halves the prices at a shop for the unit holding it.'),
    LIGHTSPHERE: ('Held item', 'While your unit holds it, the foe it fights gets no Avoid from its terrain.'),
}


def build_items():
    out = []
    for i in range(FIRST_ITEM, R.ITEMS):
        it = R.item(i)
        name = N.name(it['name_codes'])
        if name is None or name == 'None':
            continue  # unused records
        rules, rules_from = [], {}
        if i in BOOSTERS:
            k = i - BOOSTERS.start
            field, by, cap = (R.u8(R.FIXED, a + k) for a in (BOOST_FIELD, BOOST_BY, BOOST_CAP))
            category = 'Stat booster'
            if i == TALISMAN:
                assert (field, by, cap) == (15, 0x87, 0x87)
                effect = 'Raises Res to a lasting 7, which no turn lowers.'
            else:
                effect = f'Raises {FIELD_WORDS[field]} by {by} for good, up to {cap}.'
        elif i in PROMOTIONS:
            k = i - PROMOTIONS.start
            olds = list(dict.fromkeys(R.u8(6, a + k) for a in (PROMOTE_FROM, PROMOTE_FROM_TOO)))
            category = 'Promotion item'
            olds_text = " or ".join(class_name(c) for c in olds)
            effect = (f"Promotes {'an' if olds_text[0] in 'AEIOU' else 'a'} {olds_text} of Lv 10 or more to "
                      f'{class_name(R.u8(6, PROMOTE_TO + k))}.')
        elif i in ITEM_USES:
            category, effect = ITEM_USES[i]
        else:
            raise AssertionError(f'item {i} ({name}) has no use read')
        if i in (STARSPHERE, LIGHTSPHERE):
            other = N.name(R.item(LIGHTSPHERE if i == STARSPHERE else STARSPHERE)['name_codes'])
            trade = f'A village in Chapter {SPHERE_TRADE} takes it, with the {other}, for Starlight'
            rules.append(trade)
            # Under the spoiler block it waits for the chapter, as a weapon's rule about later chapters does.
            rules_from[trade] = {'mapId': f'fe1-{SPHERE_TRADE}'}
        w = {
            'id': name.lower().replace("'", '').replace(' ', '-'), 'name': name, 'romId': i, 'category': category, 'rank': '',
            'range': '', 'uses': None if it['uses'] == 0xFF else it['uses'],
            'worth': None if it['price'] in (0, 0xFF) else it['price'] * 10, 'effect': effect, 'rules': rules,
        }
        if rules_from:
            w['rulesFrom'] = rules_from
        out.append(w)
    return out


def recruit_uses(i):
    """Where a recruit brings item i with other uses than the item table's: (who, uses), from its record's +23..+26 (3:$9466)."""
    for n in range(1, R.CHAPTERS + 1):
        for rec in R.village_recruits(n):
            for k, v in enumerate(rec[19:23]):
                if v == i + 1 and rec[23 + k] != R.item(i)['uses']:
                    return character_name(rec[0]), rec[23 + k]
    return None


def main():
    effects = R.read(R.FIXED, 0xD967, R.ITEMS)
    triangle_from = triangle_attack_from()
    # Aum's tile, in the app's terms (from (1, 1) at the bottom left), just below Chapter 24's altar (graphic tile 0x3C).
    rows, _, aum_grid = R.map_grid(AUM_CHAPTER)
    assert aum_grid[AUM_ROW - 1][AUM_COLUMN] == 0x3C, 'no altar above Aum\'s tile'
    aum_tile = (AUM_COLUMN, rows - 2 + 1 - AUM_ROW)
    out, seen = [], {}
    for i in range(R.ITEMS):
        it = R.item(i)
        t = type_of(i)
        if t is None:
            continue
        name = N.name(it['name_codes'])
        if name is None:
            continue  # the dragons' forms: no English, no stats
        cat = CATEGORIES[t]
        if name in seen:
            # The second Magestone record (item 41): the same name, its own stats.
            name = f'{name} (item {i})'
        seen[name] = i
        rules = []
        level = it['level']
        if level & 0x80:
            rank = 'Prf'
            rules.append(f'{character_name(level & 0x7F)} only')
        else:
            rank = str(level)
        if i == LEVIN:
            rules.append("Generals can't use it")
        if i == LEVIN or cat == 'Tome':
            rules.append("Magic: its Hit is less the foe's Luck, and its damage is its Mt less the foe's Res (Str isn't added)")
        if i in (DEVIL_SWORD, DEVIL_AXE):
            # $CE12 reads only your unit's battle item ($0320: 6:$AD46 always puts your unit there), once, on its first strike next
            # to the foe that would hit; the hit roll ($CE7E, a byte x 10 / 25) at or below 21 - Luck comes up about (22 - Luck)
            # times in 100, and the wielder takes Str + Mt - its own Def.
            rules.append("May turn on your unit wielding it (a foe's never does): when its first strike next to the foe would hit, about "
                         "a (22 − Luck)% chance it hurts the wielder instead, by Str + Mt less the wielder's own Def")
        if cat != 'Staff' and effects[i] in WARDS:
            rules.append(WARDS[effects[i]])
        if i in DRAGONSTONES:
            form = 'the Earth Dragon' if i >= 0x25 else 'a dragon'
            rules.append(f'A Manakete fighting with it fights as {form}, Def +{R.u8(R.FIXED, 0xECF6 + i - 0x1F)}')
        assert bool(R.u8(R.FIXED, 0xD9C3 + i) & USE_BIT) == (i in USES), (i, name)
        if i in USES:
            rules.append(USES[i])
        if i == MERCURIUS:
            # 15:$D116: two bits of the frame counter ($30, masks at 15:$D12F) both clear give 2.
            rules.append('When its wielder levels up fighting with it, each stat that rises has about a 1 in 4 chance of rising by 2 '
                         'instead of 1')
        if i == STARLIGHT:
            rules.append('The only weapon that can strike a unit fighting with Imhullu')
        if i == FALCHION:
            # $CCD4 reads your unit's battle item.
            rules.append("In a battle where your unit fights with it, neither side's damage is held at 40")
        if i in TRIANGLE_CANCELLED:
            rules.append(TRIANGLE_RULE)
        if i == THUNDERBOLT:
            # The foes' copies are their first items, which never drop (6:$AD79), so the recruit's is the only one you get.
            who, uses = recruit_uses(i)
            rules.append(f"{who}'s copy, the only one you get, comes with {uses} uses")
        if it['uses'] == 0xFF:
            rules.append('Never breaks')
        w = {
            'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', ''),
            'name': name, 'romId': i, 'category': cat, 'rank': rank, 'range': ranges(i),
            'uses': None if it['uses'] == 0xFF else it['uses'],
            'worth': None if it['price'] in (0, 0xFF) else it['price'] * 10,
            'effective': targets(R.effective_classes(it['effective'])), 'rules': rules,
        }
        if i == LEVIN:
            w['magic'] = True
        if i in TRIANGLE_CANCELLED:
            # Under the spoiler block the rule waits until the Triangle Attack is yours (the user's call, 2026-11-29).
            w['rulesFrom'] = {TRIANGLE_RULE: triangle_from}
        if cat == 'Staff':
            w['effect'] = STAFF_EFFECTS[effects[i]]
            if effects[i] in (1,) and R.u8(R.FIXED, 0xD9C3 + i) & 0x20:
                w['effect'] = 'Restores 10 HP to an ally at any distance.'
            w['range'] = 'Any' if R.u8(R.FIXED, 0xD9C3 + i) & 0x20 else '1'
            if effects[i] == FORTIFY_EFFECT:
                w['range'] = '-'
            if effects[i] == AUM_EFFECT:
                # Its target is picked from a list of the fallen (6:$B4F5), not a tile.
                w['range'] = '-'
                rules.append(f'Can be used only in Chapter {AUM_CHAPTER}, by a unit standing just below the altar, at ({aum_tile[0]}, '
                             f'{aum_tile[1]})')
        else:
            w.update({'mt': it['mt'], 'hit': it['hit'], 'crit': it['crit'], 'wt': it['wt']})
        out.append(w)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe1-items.py from Shadow Dragon and the Blade of Light's own item arrays (the cartridge), named from",
        " * the Switch release's own text. Do not edit by hand.",
        ' */',
        'export const FE1_WEAPONS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in out]
    lines.append(']')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(out), 'weapons and staves')
    items = build_items()
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe1-items.py from Shadow Dragon and the Blade of Light's own item arrays and item code (the",
        " * cartridge), named from the Switch release's own text. Do not edit by hand. The Items tab: every item that isn't a weapon or a",
        ' * staff.',
        ' */',
        'export const FE1_ITEMS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in items]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(items), 'items')


if __name__ == '__main__':
    main()
