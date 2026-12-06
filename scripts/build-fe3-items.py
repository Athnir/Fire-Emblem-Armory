"""
Builds src/data/fe3/fe3Weapons.ts and fe3Items.ts: Mystery of the Emblem's weapons and staves, and its other items (the Items tab),
read from the game's own item table (the user's clean ROM, scripts/fe3_rom.py), named from the translation patch
(scripts/fe3_names.py). Run:
    python scripts/build-fe3-items.py

Items: 14-byte records at $88:A6E9 (data-raw/fe3/README.md). What the fields do was read in the game's code: the hit and avoid
($83:B400: a tome's type bit, or a staff's, leaves the target's terrain avoid out), the damage ($83:B4D7: Str + Mt, the Levin Sword's
Mt alone; $83:B52E: against Def, Res for a tome's type bit, and a breath's against nothing unless the target fights with a breath
too), effectiveness tripling Mt ($83:B380, the class lists at $88:A633; none against a unit holding Iote's Shield or the Lightsphere,
$83:B364 and the flags $83:C11F sets from its item slots, said on those items), the weapon level or personal lock ($83:EF20, the lock lists at $88:A48E) and the classes that
may use each item ($83:EEB4, the lists at $88:A4B1), what a weapon becomes at 0 uses ($83:C054), the sale price ($87:9540), and the
weapons the battle code treats by id ($83:B1A3 the Devil weapons, $83:B4B4 the Levin Sword, $83:C102 the EXP doublers, $83:B28D
Imhullu and Starlight, $83:B720 Dulam, $83:B8CD Resire, $83:B111 the Shadow Dragon against tomes, $83:B15E Dark Breath).
Dragonstones (the user's call): each stone is listed with the breath its dragon fights with ($93:D305 the stone's class, $83:849F;
$93:D2C4 the class's breath, $83:84AD) and what the change does ($83:CF72). The breaths aren't listed on their own, nor anything that
isn't a weapon, a staff, a ballista or a stone. The staves' amounts were read in their handlers ($83:C4F3 by item); the rest of what
each does, and their ranges, are Serenes Forest's (its Mystery of the Emblem staves page), each row matched to the ROM's level, uses
and price first, in the app's own words.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe3_rom as r  # noqa: E402
from fe3_names import character_names, class_names, item_names  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe3', 'fe3Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe3Items.ts')
CATEGORY = {'Sword': 'Sword', 'Lance': 'Lance', 'Axe': 'Axe', 'Bow': 'Bow', 'Tome': 'Tome', 'Staff': 'Staff', 'Ballista': 'Ballista'}
LEVIN, DEVIL_SWORD, DEVIL_AXE = 0x09, 0x05, 0x22
EXP_DOUBLERS = {0x0A, 0x17, 0x1D}
STARLIGHT, IMHULLU, DULAM, RESIRE = 0x36, 0x37, 0x38, 0x39
DARK_BREATH, ICE_BREATH, MIST_BREATH = 0x2B, 0x2A, 0x2C
# The dragonstones and the dragon each makes ($93:D305), and each dragon's breath ($93:D2C4): 7 entries each.
DRAGON_CLASSES, STONES, BREATHS = 0x83849F, 0x8384A6, 0x8384AD
CLASS_TABLE = 0x88906C  # 9 bytes a class: +3 its Mov
ITEM_TABLE = 0x88A6E9   # 14 bytes an item: +11's low nibble its range code
# The two Manakete classes, one name to the game ($88:A4B1's user lists tell them apart): Bantu's (and the foes'), and Tiki's.
MANAKETES = {0x0F: 'Bantu', 0x1C: 'Tiki'}

# Effectiveness lists -> the weapon page's targets (each list must be one of these sets, or a union of them).
ARMOUR = {7, 8}
HORSEBACK = {3, 4}
FLYING = {9, 10, 40}
DRAGONS = {16, 38, 39, 40, 41, 42, 43, 44}
TARGETS = [
    ('dragons-all', DRAGONS | {10}),                 # Falchion: every dragon, and Dragon Knights
    ('dragons-most', DRAGONS - {41, 42} | {10}),     # Wyrmslayer: not Earth or Shadow Dragons
    ('armour', ARMOUR), ('cavalier', HORSEBACK), ('flying', FLYING), ('icedragon', {38}), ('firedragon', {16}),
    ('brigand', {19, 29, 30, 31}), ('mercenary', {17, 18, 32}),
]
BROKEN_FROM = {'Broken Sword': 'sword', 'Broken Lance': 'lance', 'Broken Bow': 'bow', 'Broken Axe': 'axe'}

# The staves whose range the game works out in their own handlers (range code 0), Serenes Forest's ranges for now.
SERENES_RANGES = {'Fortify', 'Silence', 'Aum', 'Aum (5 uses)', 'Unlock', 'Thief', 'Watch', 'Again'}
# Serenes Forest's staves (name there, weapon level or None for a lock, uses, price, range) -> what the staff does, by the patch's name.
STAVES = {
    'Heal': ('Live', 1, 20, 1000, '1', "Restores 10 HP plus its user's Str to an adjacent ally."),
    'Mend': ('Relive', 2, 16, 1600, '1', "Restores 20 HP plus its user's Str to an adjacent ally."),
    'Recover': ('Recover', 3, 12, 2400, '1', "Restores all of an adjacent ally's HP."),
    # Physic's handler ($83:CE4F, entry 2 of $83:C4F3) heals through Heal's routine ($83:CEC2).
    'Physic': ('Reblow', 7, 12, 2400, 'Any', "Restores 10 HP plus its user's Str to an ally at any distance."),
    'Fortify': ('Reserve', 8, 12, 9600, '-', "Restores 10 HP plus its user's Str to every ally."),
    'Warp': ('Warp', 5, 7, 14000, '1', 'Sends an adjacent ally to any tile it can stand on.'),
    'MagShield': ('M Shield', 8, 12, 9600, '1', "Raises an adjacent ally's Resistance by 7, 1 less each turn."),
    'Hammerne': ('Hammerne', None, 5, 50000, '1', "Repairs an adjacent ally's weapon to its full uses (not one with no price)."),
    'Silence': ('Silence', 10, 5, 10000, 'Any', 'Stops every unit, friend and foe, using tomes (Imhullu aside) and staves for a turn.'),
    'Rescue': ('Rescue', None, 5, 10000, 'Any', "Brings an ally to the user's side."),
    'Aum': ('Ohm', None, 1, 10000, '-', 'Brings a fallen ally back to life.'),
    'Aum (5 uses)': ('Ohm', None, 5, None, '-', 'Brings a fallen ally back to life.'),
    'Unlock': ('Unlock', 8, 5, 10000, '1-2', 'Opens a door.'),
    'Thief': ('Thief', None, 5, 10000, 'Any', 'Opens a chest at a distance.'),
    'Watch': ('Watch', 11, 5, 10000, 'Any', 'Shows what the roofs of buildings hide.'),
    'Again': ('Again', 20, 3, None, '-', 'Lets every ally that has already moved this turn move again.'),
}


def targets(classes):
    rest, out = set(classes), []
    for key, group in TARGETS:
        if group <= rest:
            out.append(key)
            rest -= group
    assert not rest, f'no target for classes {rest}'
    return out


def joined(names):
    names = list(dict.fromkeys(names))
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def plural(name):
    if name.endswith(' (F)'):
        return 'female ' + plural(name[:-4])
    if name.endswith('y'):
        return name[:-1] + 'ies'
    if name.endswith('s'):
        return name + 'es'
    return name + 's'


def sell_price(price, uses):
    """What a shop pays at full uses ($87:9540): half the value of the uses left, the price kept in tens and worked out per use, the
    remainder of a use's share in tenths (Again: 1,000 tens over 3 uses is 333 and 3 tenths a use, 999.9 tens in all, half 4,990
    gold), rounded down to tens. A weapon that never breaks: half its price."""
    tens = price // 10
    if not uses or uses == 0xFF:
        return max(10, price // 20 * 10)
    per, rest = divmod(tens, uses)
    return max(10, uses * (per * 10 + rest * 10 // uses) // 20 * 10)


# --- The Items tab: what isn't a weapon, a staff, a stone or a breath, by what the code does with it ---
#
# Using an item: its handler is the staves' table's ($83:C4F3, by item id - 0x40), on the unit in the buffer at $7F:4400 (+1 class,
# +2 level, +3 HP, +4 max HP, +8 Move, +9 Str, +A Skill, +B Spd, +C Def, +D Res, +E Luck, +F weapon level, +13 the Res bonus, +14 the
# class a unit dismounted indoors rides as, +16 its name). Its +2, a weapon's level, is the level a unit must have for an item
# ($83:EF2D: Lv 10 for the promotion items, 1 for the rest).
#   0x57 the Vulnerary ($83:C7A7): HP + 10, held at max HP.
#   0x58 the Door Key ($83:ED91 -> $83:E79F): a door (kind 5 of $8C:9AD3) on a tile beside the unit (the offsets at $83:83C3).
#   0x5A the Bridge Key ($83:E64F): a drawbridge. 0x5B the Chest Key ($83:ED96 -> $83:E886): a chest (kind 7) on the unit's own tile.
#     A Thief opens doors and lowers drawbridges with none ($83:E776, $83:E626). 0x59, the Silver Key, nothing in the game gives.
#   0x5C-0x64 the stat boosters ($83:D0F0 on): the field raised, held at 20 (the Boots' Move at 12; a stat already past it stays);
#     0x61, the Angelic Robe ($83:D22B), max HP + 7 to 52, a Manakete's (class 0x0F or 0x1C, whose dragon doubles it) to 26.
#   0x65 Holy Water ($83:D356): the Res bonus (+13) made 7, Res raised by what that adds; the start of its army's phase takes 1 off
#     both ($93:DEC8).
#   0x66-0x6A the promotion items ($83:D3B8, $83:FD2B): the class becomes its pair's at $83:FDE0, Lv 1; the classes each may be
#     used by are its user list ($88:A4B1), and $83:EF9B's checks: a Knight (classes 5 and 6, a Cavalier or a Pegasus Knight dismounted
#     indoors, +14 its mounted class) uses the Knight Crest or the Dragon Whip by that class and is promoted from it ($83:D400); a
#     Hunter that is a dismounted Horseman can't use Orion's Bolt; Xane (name 0x28) none of them.
#   0x6B the Geosphere's earthquake ($83:D5FA): every unit on the map but the fliers (classes 9, 0x0A, 0x28) and the Shadow and
#     Divine Dragons (0x2A, 0x2B) loses 5 + a random 0 to (21 - Luck) / 2 HP ($83:F687: a random byte times the count, its high
#     byte), never below 1.
# Held (the flags $83:C11F sets from a battle unit's items, $0AA3 by side, and the rest by item):
#   either Geosphere (0x3C, 0x6B): a unit of its holder's army fighting within 3 tiles of it gets 10 more hit, avoid, crit and crit
#     avoid ($83:B9E1, $83:BA41);
#   the Lifesphere (0x6C): all HP at the start of its army's phase ($93:DEE9);
#   Iote's Shield (0x6D, flag 0x10): no weapon is effective against its holder ($83:B364);
#   the Lightsphere (0x7D, flags 0x11): no effectiveness either; the foe it fights gets no terrain avoid ($83:B427); its own crit avoid
#     is 100 ($83:B575); its Devil weapon never turns on it ($83:B1B0); and it lets its holder hurt a foe holding the Darksphere;
#   the Darksphere (0x3E, flag 0x04 unless the other side holds the Lightsphere, $83:C174): nothing hurts its holder ($83:B17F);
#   the Starsphere (0x7E, flag 0x02): its weapon spends no use in battle ($83:B7FA), and every growth rate is 30 higher ($83:BD75);
#   the star shards (0x6E-0x78): each its own growth changes ($83:BDCC, 8 signed bytes a shard: Str, Def, Skill, Spd, Luck, Res,
#     max HP, weapon level; the eight growth routines from $83:BAF5), added up over the holder's four item slots, a growth held at 0;
#     Capricorn (0x79) the routine passes over ($83:BD88: below 0x79 only), so it changes nothing;
#   the Silver Card (0x7B): halves a shop's prices for the unit holding it ($87:932B, $87:AA78: its weapon or item slots);
#   the Member Card (0x7C): a secret shop's record wants the unit standing on it to hold it (condition 4, type 0: $87:AAA7).
# Left out: the Binding Shield and the Emblem (the story's), the Aum Shard and the Silver Key (nothing gives them).
VULNERARY, DOOR_KEY, SILVER_KEY, BRIDGE_KEY, CHEST_KEY, HOLY_WATER = 0x57, 0x58, 0x59, 0x5A, 0x5B, 0x65
BOOSTERS, ANGELIC_ROBE, PROMOTIONS = range(0x5C, 0x65), 0x61, range(0x66, 0x6B)
ORB_GEOSPHERE, DARKSPHERE, USED_GEOSPHERE, LIFESPHERE, IOTE = 0x3C, 0x3E, 0x6B, 0x6C, 0x6D
SHARDS, CAPRICORN, SILVER_CARD, MEMBER_CARD, LIGHTSPHERE, STARSPHERE = range(0x6E, 0x79), 0x79, 0x7B, 0x7C, 0x7D, 0x7E
ITEM_HANDLERS, HANDLER_BASE = 0x83C4F3, 0x40
FIELD_WORDS = {0x8: 'Move', 0x9: 'Str', 0xA: 'Skill', 0xB: 'Spd', 0xC: 'Def', 0xD: 'Res', 0xE: 'Luck', 0xF: 'weapon level'}
SHARD_TABLE, SHARD_STATS = 0x83BDCC, ['Str', 'Def', 'Skill', 'Spd', 'Luck', 'Res', 'max HP', 'weapon level']
PROMOTION_PAIRS = 0x83FDE0
DISMOUNTED = {0x66: 'Cavalier', 0x69: 'Pegasus Knight'}  # $83:EFC9, $83:F000: a Knight (5, 6) by the class it rides as
SPHERE_TRADE = 'fe3-2-20'
GEO_WORDS = 'A unit of its holder\'s army fighting within 3 tiles of it gets 10 more hit, avoid, crit and crit avoid'
SPHERES = {ORB_GEOSPHERE, DARKSPHERE, LIFESPHERE, LIGHTSPHERE, STARSPHERE}
TRADE_RULE = "In Book 2's Chapter 20, Hardin's fall takes it, with the other four spheres, for the Binding Shield"
HELD = {
    ORB_GEOSPHERE: GEO_WORDS + '.',
    LIFESPHERE: 'At the start of each of its army\'s phases, its holder recovers all its HP.',
    IOTE: 'While held, no weapon is effective against its holder.',
    LIGHTSPHERE: 'While held, no weapon is effective against its holder, it takes no critical hits, the foe it fights gets no avoid '
                 'from its terrain, its Devil weapon never turns on it, and it can hurt a foe holding the Darksphere.',
    DARKSPHERE: 'While held, nothing can hurt its holder but a foe holding the Lightsphere.',
    STARSPHERE: 'While held, every growth rate of its holder is 30 higher, and its weapon spends no uses in battle.',
    SILVER_CARD: 'Halves the prices at a shop for the unit holding it.',
}


def booster(i):
    """(field, amount, cap) of a stat booster, read off its handler: LDA $7F44ff / PHA / CLC / ADC #n / CMP #cap+1."""
    h = 0x830000 | r.u16(ITEM_HANDLERS + 2 * (i - HANDLER_BASE))
    code = r.R[r.lo(h):r.lo(h) + 0x40]
    k = next(k for k in range(len(code) - 9) if code[k] == 0xAF and code[k + 2:k + 4] == bytes([0x44, 0x7F]) and
             code[k + 4:k + 7] == bytes([0x48, 0x18, 0x69]))
    assert code[k + 8] == 0xC9, hex(h)
    return code[k + 1], code[k + 7], code[k + 9] - 1


def promotion_words(i, classes):
    pairs, a = {}, PROMOTION_PAIRS
    while r.u8(a) != 0xFF:
        pairs[r.u8(a)] = r.u8(a + 1)
        a += 2
    by_target = {}
    for c in r.users(i):
        if c in pairs:
            by_target.setdefault(classes[pairs[c]].replace(' (F)', ''), []).append(classes[c].replace(' (F)', ''))
    words = ', '.join(f"{' or '.join(dict.fromkeys(froms))} to {to}" for to, froms in by_target.items())
    text = f'Promotes a unit of Lv {r.item(i)["rank"]} or more: {words}'
    if i in DISMOUNTED:
        text += f' (a {DISMOUNTED[i]} dismounted indoors too)'
    return text + '.'


def shard_words(i):
    o = r.lo(SHARD_TABLE) + 8 * (i - SHARDS.start)
    gains = [(s, v - 256 if v > 127 else v) for s, v in zip(SHARD_STATS, r.R[o:o + 8]) if v]
    return 'While held, its holder\'s growth rates change: ' + ', '.join(f'{s} {v:+d}%' for s, v in gains) + '.'


def build_items(names, classes):
    out = []
    for i in [*range(VULNERARY, STARSPHERE + 1), ORB_GEOSPHERE, DARKSPHERE]:
        if i in (SILVER_KEY, 0x7A):
            continue  # nothing gives them
        it, rules, rules_from = r.item(i), [], {}
        if i == VULNERARY:
            category, effect = 'Consumable', 'Restores 10 HP.'
        elif i == DOOR_KEY:
            category, effect = 'Key', 'Opens a door beside its user (a Thief needs none).'
        elif i == BRIDGE_KEY:
            category, effect = 'Key', 'Lowers a drawbridge (a Thief needs none).'
        elif i == CHEST_KEY:
            category, effect = 'Key', 'Opens a chest its user stands on.'
        elif i == ANGELIC_ROBE:
            category, effect = 'Stat booster', "Raises max HP by 7 for good, up to 52 (a Manakete's, whose dragon doubles it, up to 26)."
        elif i in BOOSTERS:
            field, by, cap = booster(i)
            category, effect = 'Stat booster', f'Raises {FIELD_WORDS[field]} by {by} for good, up to {cap}.'
        elif i == HOLY_WATER:
            category = 'Consumable'
            effect = "Raises its user's Res by 7, 1 less each turn; used again, it only tops the bonus back up to 7."
        elif i in PROMOTIONS:
            category, effect = 'Promotion item', promotion_words(i, classes)
        elif i == USED_GEOSPHERE:
            category = 'Consumable'
            effect = ('An earthquake: every unit on the map, of every army, loses 5 HP plus a random 0 to (21 − its Luck) ÷ 2, never '
                      'below 1 HP; fliers and the Shadow and Divine Dragons are spared.')
            rules.append(GEO_WORDS)
        elif i in SHARDS:
            category, effect = 'Held item', shard_words(i)
        elif i == CAPRICORN:
            category, effect = 'Held item', 'Changes no growth rate: the growth routine passes it over.'
        elif i == MEMBER_CARD:
            category, effect = 'Key', 'Lets the unit holding it buy at a secret shop.'
        elif i in HELD:
            category, effect = 'Held item', HELD[i]
        else:
            continue  # the shards' own Starsphere aside, nothing else between: the Lifesphere and the rest are HELD
        if i in SPHERES:
            rules.append(TRADE_RULE)
            rules_from[TRADE_RULE] = {'mapId': SPHERE_TRADE}
        name = names[i]
        w = {
            'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', ''),
            'name': name, 'romId': i, 'category': category, 'rank': '', 'range': '',
            'uses': None if it['uses'] == 0xFF else it['uses'], 'worth': it['price'] if it['price'] < 655350 else None,
            'effect': effect, 'rules': rules,
        }
        if w['worth'] and sell_price(w['worth'], it['uses']) != w['worth'] // 2:
            w['sell'] = sell_price(w['worth'], it['uses'])
        if rules_from:
            w['rulesFrom'] = rules_from
        out.append(w)
    return out


def stones():
    """{stone id: (the dragon class it makes, that dragon's breath)}."""
    return {r.u8(STONES + k): (r.u8(DRAGON_CLASSES + k), r.u8(BREATHS + k)) for k in range(7)}


def main():
    names, people, classes = item_names(), character_names(), class_names()
    out, seen = [], {}
    dragonstones = stones()
    # The classes a category's ordinary weapon (its iron one) may be used by: a weapon whose list is narrower says who.
    usual = {cat: set(r.users(i)) for i, cat in ((0x00, 'Sword'), (0x0F, 'Lance'), (0x1E, 'Axe'), (0x18, 'Bow'), (0x2D, 'Tome'),
                                                 (0x40, 'Staff'))}
    for i in range(r.ITEM_COUNT):
        it = r.item(i)
        cat = 'Dragonstone' if i in dragonstones else CATEGORY.get(it['type'])
        if not cat:
            continue
        name = names[i]
        assert name not in seen, name
        seen[name] = i
        stat_from = it
        rules = []
        if i in dragonstones:
            # The stone's own record holds no stats: its dragon fights with its class's breath.
            dragon, breath = dragonstones[i]
            stat_from = r.item(breath)
            a = 'an' if classes[dragon][0] in 'AEIOU' else 'a'
            rules.append(f"Turns a Manakete into {a} {classes[dragon]} for 5 turns plus a random 0 to half its Luck, its HP and max HP "
                         'doubled (held at 52)')
            if breath == MIST_BREATH:
                # A Divine Dragon fights with Ice Breath before chapter 21 ($93:D2DA).
                mist = r.item(MIST_BREATH)
                stat_from = r.item(ICE_BREATH)
                rules.append(f"Its dragon fights with Ice Breath in Book 1, and with Mist Breath in Book 2 (Mt {mist['mt']}, Hit "
                             f"{mist['hit']}, effective against every dragon and Dragon Knights)")
            else:
                rules.append(f'Its dragon fights with {names[breath]}')
            rules.append("A breath strikes past the foe's Def, unless the foe fights with a breath too")
            if breath == DARK_BREATH:
                rules.append('Dark Breath halves the attack of whoever fights its dragon')
        if it['lock'] is not None:
            rank = 'Prf'
            rules.append(f"{joined(people[c] for c in r.lock(it['lock']))} only")
        else:
            rank = str(it['rank'])
        who = set(r.users(i))
        if cat == 'Dragonstone':
            # Who may use a stone, by who is in each Manakete class (the user's call, 2026-11-29: name them).
            assert who <= set(MANAKETES) and all(classes[c] == 'Manakete' for c in MANAKETES), (name, who)
            rules.insert(0, f"Manaketes only: {joined(MANAKETES[c] for c in sorted(who))}"
                            + ('' if who == set(MANAKETES) else f" ({joined(MANAKETES[c] for c in sorted(set(MANAKETES) - who))}'s "
                                                                 "Manakete class can't use it)"))
        elif (cat not in usual or who < usual[cat]) and it['lock'] is None:
            text = f"{joined(plural(classes[c]) for c in sorted(who))} only"
            rules.insert(0, text[0].upper() + text[1:])
        if cat == 'Ballista':
            assert who == {0x23} and r.u8(CLASS_TABLE + 9 * 0x23 + 3) == 0, who
            rules.append("A Shooter can't move (Mov 0)")
        if name in BROKEN_FROM:
            kind = BROKEN_FROM[name]
            rules.append(f"What {'an' if kind[0] in 'aeiou' else 'a'} {kind} becomes when its uses run out (a tome or staff is used up "
                         'instead)')
        if i == LEVIN:
            rules.append("Its attack is its Mt alone: the wielder's Strength isn't added")
        if cat == 'Tome':
            rules.append("Its attack is its wielder's Str plus its Mt")
        if cat == 'Tome' or i == LEVIN:
            rules.append("Fought against Res, and terrain gives the foe no avoid against it")
            rules.append('Your unit can\'t hurt the Shadow Dragon with it')
        if i in (DEVIL_SWORD, DEVIL_AXE):
            rules.append("May turn on your unit wielding it: a (21 − Luck)% chance each strike (a foe's never does)")
        if i in EXP_DOUBLERS:
            rules.append('Doubles the EXP its wielder gains')
        if i == STARLIGHT:
            rules.append('The only weapon that can hurt a foe wielding Imhullu')
        if i == IMHULLU:
            rules.append('No attack against its wielder lands unless it is made with Starlight')
        if i == DULAM:
            rules.append('Leaves the target with 1 HP')
        if i == RESIRE:
            rules.append('Restores the HP of the damage it deals to its wielder')
        if it['uses'] == 0xFF:
            rules.append('Never breaks')
        effective = targets(r.effective(stat_from['id']))
        rng = stat_from['range']
        w = {
            'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', ''),
            'name': name, 'romId': i, 'category': cat, 'rank': rank,
            'range': (str(rng[0]) if rng[0] == rng[1] else f'{rng[0]}-{rng[1]}') if rng else '1',
            'uses': None if it['uses'] == 0xFF else it['uses'], 'worth': it['price'] if it['price'] < 655350 else None,
            'effective': effective, 'rules': rules,
        }
        if w['worth'] and sell_price(w['worth'], it['uses']) != w['worth'] // 2:
            w['sell'] = sell_price(w['worth'], it['uses'])
        if i == LEVIN:
            w['magic'] = True
        if cat == 'Staff':
            sname, srank, suses, sprice, srange, effect = STAVES[name]
            assert suses == it['uses'] and (srank is None) == (rank == 'Prf') and (srank is None or str(srank) == rank) and \
                (sprice is None or sprice == it['price']), (name, sname, it)
            w['effect'] = effect
            w['exp'] = it['hit']  # a staff's +4 is the EXP it gives
            w['range'] = srange
            # Range code 0 (+11's low nibble: Fortify, Silence, Aum, Unlock, Thief, Watch, Again): the staff's own handler works out where
            # it reaches ($83:C4F3), not traced, so its range is Serenes Forest's until the user checks it in the game (the user's call,
            # 2026-11-29; the app doesn't say where data comes from: data-raw/fe3/README.md lists them).
            assert (r.u8(ITEM_TABLE + 14 * i + 11) & 0x0F == 0) == (name in SERENES_RANGES), name
        else:
            w.update({'mt': None if stat_from['mt'] == 0xFF else stat_from['mt'], 'hit': stat_from['hit'], 'crit': stat_from['crit'],
                      'wt': stat_from['wt']})
        out.append(w)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe3-items.py from Mystery of the Emblem's own item table (the ROM), named from the translation patch.",
        ' * Do not edit by hand.',
        ' */',
        'export const FE3_WEAPONS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in out]
    lines.append(']')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(out), 'weapons and staves')
    items = build_items(names, classes)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe3-items.py from Mystery of the Emblem's own item table and item code (the ROM), named from the",
        ' * translation patch. Do not edit by hand. The Items tab: what isn\'t a weapon, a staff, a dragonstone or a breath.',
        ' */',
        'export const FE3_ITEMS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in items]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(items), 'items')


if __name__ == '__main__':
    main()
