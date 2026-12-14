"""
Builds src/data/fe16/fe16Weapons.ts: Three Houses' weapons, read from the game's own item table (fixed_data.bin section 0,
scripts/fe16_data.py) and named from its English text. Run:
    python scripts/build-fe16-items.py

The record's fields are in data-raw/fe16/README.md. What they do was read in the game's code: effectiveness triples Mt (`0xd99a0`,
the weapon's +14 against the defender's class type bits), a crit triples damage (`0xdc1ec`); the rest (strikes twice, magic, against
Res, no follow-up, leaves 1 HP) are the record's flags as the Three Houses Research Team's templates name them.
Left out: Unarmed, the five broken weapons (what a weapon at 0 uses fights as, never an item of its own), the blank records, and
weapons no table names. Spells aren't items: each unit learns them, so they're the Unit Planner's. The Rusted weapons (Mt 0, Hit 30,
five of each kind named alike) are items you're given to have forged: each is named for the weapon it's forged into
(fe16_data.weapon_label).
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe16_data as D  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe16', 'fe16Weapons.ts')
FORGE_OUT = os.path.join(os.path.dirname(OUT), 'fe16Forge.ts')
CATEGORIES = ['Sword', 'Lance', 'Axe', 'Bow', 'Gauntlets']
RANKS = ['E', 'D', 'C', 'B', 'A', 'S']
# Effectiveness bits (+14) -> the weapon page's targets; bit 0 (infantry) no weapon sets. Bit 0x10 matches the classes whose type (+81)
# has 0x10: the Demonic Beasts and their kin (the Black Beast, the White Beast, The Immaculate One, the Lords of the Desert and the
# Lake, the King of Beasts, the Umbral Beast), never the wyverns, which are fliers (0x08): a label of its own.
TARGETS = [(2, 'armour'), (4, 'horseback'), (8, 'flying'), (16, 'fe16-dragon'), (32, 'monster')]
# +14's 0x80 matches no class: the follow-up check (0xd6be8) gives no follow-up with it when the two units are 1 tile apart.
NO_ADJACENT_FOLLOW_UP = 0x80
CRESTS = {}
# Crests 44 and 45 (the Agarthan Crest, the Crest of the Forge) are markers no person bears (every person record's +0x2c/+0x2d read):
# they pick an item's icon or menu group, never a crest's effect, so they aren't said.
MARKER_CRESTS = {44, 45}
# fixed_data.bin section 7, the combat arts (80 x 18): u16 +0 the global item (weapon + 10) a relic's art needs; its name text 6014 + art.
ART_NAME = 6014
# The relics (+22 0x80): after each combat a unit with no Crest at all loses 10 HP, never below 1 (0x15d770: min(10, HP - 1), the 10 at
# 0x1a2720c, the no-Crest check 0x422ad0); the Sword of the Creator and the Sublime Creator Sword (globals 0x48, 0xbf) are exempt
# (0x40cc90). A relic's art needs its Crest, major or minor (0x40ee50 through 0x40ef60, which counts a held Dragon Sign of it too); the
# Creator swords' arts are Byleth's (0x40ee44).
RELIC = 0x80
NO_RECOIL = {0x48 - 10, 0xbf - 10}
# The weapons' effects (+20/+21, their values +2/+3), read in the code:
REGEN_CREST = 91   # the Church's Crest weapons: at the start of the wielder's turn (0x188c28 -> 0x189ac0) a share of max HP by the
#                    wielder's level of the weapon's Crest (0x40ef60): 10% with none, 20% minor, 30% major, 15% from a Dragon Sign
#                    (0x1a27254, 0x1a2725c, 0x1a27260, 0x1a27258).
REGEN = 29         # the Blessed Lance and Bow: the turn-start heal (0x188bd8, 0x15e0b4) counts its value in percent, as Renewal's.
RECOIL = 82        # the Devil weapons and the Cursed Ashiya Sword: after combat the wielder loses the value, never below 1 (0x15d574,
#                    0x15d678).
CREATOR_WT = 84    # the Creator swords: Wt +10 for anyone but Byleth (the attack speed 0xc5164, the menu 0x10f9ec, the 10 at 0x1a27248).
# A max range of 150: the range routine (0xaffe0, its table at 0xcda108) gives 2 to Byleth (persons 0 and 1) or Nemesis (56), else 1
# (0xb00b4).
OWNER_RANGE = 150
# fixed_shopdata.bin section 0, a record per weapon number (20 bytes): +0 the price, +4 what a shop pays (read as the sale price:
# Bullion's record in section 2 pays half, a Vulnerary's a third, a relic's a quarter; the sell screen isn't traced), +13 the material
# a repair takes and +14 how much.
WEAPON_SHOP = 0
FORGE_MATERIAL = 5056
PROFESSOR_LEVELS = ['E', 'E+', 'D', 'D+', 'C', 'C+', 'B', 'B+', 'A', 'A+', 'S', 'S+']


def crest_name(c):
    """A crest's name, from the text's crest list (found by the Crest of Seiros, crest 2)."""
    if not CRESTS:
        t = D.texts()[1]
        base = t.index('Crest of Seiros') - 2
        for k in range(0, 86):
            CRESTS[k] = t[base + k]
    return CRESTS.get(c)


def weapon_range(w):
    lo, hi = w['min_range'], w['max_range']
    if hi == OWNER_RANGE:
        hi = 2   # its owner's (rules_of says whose)
    return str(lo) if lo == hi else f'{lo}-{hi}'


def relic_arts():
    """{weapon number: its art's name} (fixed_data.bin section 7's +0, a global item number)."""
    out = {}
    for a, r in enumerate(D.table(D.FIXED_DATA, 7)):
        g = struct.unpack_from('<H', r, 0)[0]
        if g != 0xFFFF:
            out[g - 10] = D.text(ART_NAME + a)
    return out


def rules_of(w, arts):
    out = []
    f = w['flags']
    n = w['id']
    crest = crest_name(w['crest']) if w['crest'] != 86 and w['crest'] not in MARKER_CRESTS else None
    effects = {w['effect1']: w['value1'], w['effect2']: w['value2']}
    creator = w['max_range'] == OWNER_RANGE
    owner = 'Nemesis' if creator and CREATOR_WT not in effects else 'Byleth'
    if f & 0x20:
        out.append('Strikes twice when its wielder starts the fight')
    if f & 0x02:
        out.append("Fought against the foe's Res")
    if f & 0x10:
        out.append('No follow-up attack')
    if w['effective'] & NO_ADJACENT_FOLLOW_UP:
        out.append('No follow-up attack against an adjacent foe')
    if f & 0x04:
        out.append('Leaves the foe at 1 HP')
    if creator:
        heavy = ', and its Wt is 10 more' if CREATOR_WT in effects else ''
        art = f' Its art, {arts[n]}, is {owner}\'s alone.' if n in arts else ''
        out.append(f'Range 1-2 for {owner}; for anyone else range 1{heavy}.{art}'.rstrip('.'))
    if crest:
        out.append(f'Linked to the {crest}')
    if f & RELIC:
        if n in arts and not creator:
            out.append(f'{arts[n]}, its combat art, needs the {crest}, major or minor')
        if n not in NO_RECOIL:
            out.append('A wielder with no Crest at all loses 10 HP after each combat (never below 1)')
    if REGEN_CREST in effects:
        out.append(f"Restores 10% of its wielder's max HP at the start of each turn: 20% for a wielder with the minor {crest}, 30% "
                   'with the major one, 15% from a Dragon Sign of it')
    if w['extra'] == 6:
        # The Sword of Seiros's extra effect (+4): its game text, "restores HP equal to 50% of damage dealt" (not traced).
        out.append('Restores half the damage it deals to its wielder (its description)')
    if REGEN in effects:
        out.append(f"Restores {effects[REGEN]}% of its wielder's max HP at the start of each turn")
    if RECOIL in effects:
        out.append(f'Its wielder loses {effects[RECOIL]} HP after each combat (never below 1)')
    if w['status'] == 6:
        out.append('Poisons the foe')
    return out


def forge_data(kept):
    """{weapon number: {'forge': the recipes it starts, 'repair': the material and amount}} for the datasheet's forge section."""
    shop = D.table(D.SHOPDATA, WEAPON_SHOP)
    stats = {w['id']: w for w in D.weapons()}
    out = {}
    for f in D.forge_list():
        if f['from'] == f['made'] or f['from'] not in kept or f['made'] not in kept:
            continue
        m = stats[f['made']]
        out.setdefault(f['from'], {}).setdefault('forge', []).append({
            'into': D.weapon_label(f['made']), 'price': f['price'], 'material': D.text(FORGE_MATERIAL + f['material']),
            'amount': f['amount'], 'level': PROFESSOR_LEVELS[f['level']],
            'mt': m['mt'], 'hit': m['hit'], 'crit': m['crit'], 'wt': m['wt'], 'uses': m['uses'],
        })
    for n in sorted(k for k in kept if k < len(shop)):
        r = shop[n]
        assert struct.unpack_from('<H', r, 8)[0] == n
        if r[14] and r[13] < 200:
            out.setdefault(n, {})['repair'] = {'material': D.text(FORGE_MATERIAL + r[13]), 'amount': r[14]}
    return out


ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe16Items.ts')
# Equipment (fixed_data.bin section 5, global 600 on) by its kind (+13), items (section 6, 1000 on) by theirs.
EQUIPMENT_KINDS = {0: 'Shield', 1: 'Ring', 2: 'Staff', 3: 'Gem'}
ITEM_KINDS = {4: 'Consumable', 7: 'Consumable', 5: 'Seal', 6: 'Treasure', 8: 'Key', 9: 'Stat booster', 11: 'Dragon Sign'}
# Story and event items the Items tab leaves out: the Crest Stone (the Church's, a cutscene's), the Spellbreak Key (Cindered Shadows'
# statues) and the Trade Secret (a token for the quest 'A Peculiar Trend').
EVENT_ITEMS = {1147, 1160, 1161}
# A stat booster's stat (+17) and how much (+16): the stat index the stat function (0xb0240) takes, 9 the max HP.
BOOSTER_STATS = ['Str', 'Mag', 'Dex', 'Spd', 'Lck', 'Def', 'Res', 'Mov', 'Cha', 'max HP']
# The equipment's effects (+20/+21, their values +2/+3) are skill properties: the property sum (0x15dd50) adds an equipped weapon's
# (unit +0x2e) and equipment's (+0x30) to the abilities' (0x15e0b4, 0x15e140), so a property means what it means on the abilities that
# use it (fixed_skill.bin section 0, their help texts with their values: Speed +2's 7, Hit +20's 14, Warding Blow's 'Res +6 during
# combat' 19, Fiendish Blow's 'Mag +6 during combat' 23, Renewal's 29, Miracle's 33, the Effect Nulls' 34 by bits, Vital Defense's 36,
# White Magic Heal's 37, Canto's 46, Paragon's 55, Discipline's 57, Counterattack's 85).
EQUIPMENT_STATS = {7: 'spd', 8: 'lck', 11: 'mov', 12: 'cha', 14: 'hit', 15: 'crit', 16: 'avo', 19: 'rsl', 23: 'mag'}
MAGIC_RANGE = 27   # the range routine adds it to a spell's max range when the spell attacks (its +4 0, 5 or 6: 0x9d8b4), never to healing
NULL_BITS = [(1, 'infantry'), (2, 'armored units'), (4, 'cavalry'), (8, 'fliers'), (16, 'dragons'), (32, 'monsters')]


def equipment_rules(r, crest):
    """What a piece of equipment does besides its stats, from its two effects (`EQUIPMENT_STATS`' note) and flags."""
    out = []
    for prop, v in ((r[20], r[2]), (r[21], r[3])):
        if prop == MAGIC_RANGE:
            out.append(f'Range +{v} for magic that attacks (not for healing or other spells)')
        elif prop == REGEN:
            out.append(f"Restores {v}% of its wearer's max HP at the start of each turn")
        elif prop == REGEN_CREST:
            out.append(f"Restores 10% of its wearer's max HP at the start of each turn: 20% for a wearer with the minor {crest}, 30% "
                       'with the major one, 15% from a Dragon Sign of it')
        elif prop == 33:
            out.append('Miracle: a lethal blow leaves its wearer at 1 HP instead, at a chance equal to its Lck (if its HP is above 1)')
        elif prop == 34:
            kinds = [k for bit, k in NULL_BITS if v & bit]
            out.append('Weapons effective against ' + (', '.join(kinds[:-1]) + ' or ' + kinds[-1] if len(kinds) > 1 else kinds[0])
                       + " aren't effective against its wearer")
        elif prop == 35:
            out.append(f'Monsters deal its wearer {v}% less damage (its help text)')
        elif prop == 36:
            out.append('No critical hits against its wearer')
        elif prop == 37:
            out.append(f'Its wearer heals {v} more HP with white magic')
        elif prop == 46:
            out.append('Canto: its wearer can move again after certain actions, with the movement it has left')
        elif prop == 55:
            out.append(f'Multiplies the EXP its wearer earns by {(100 + v) / 100:g}')
        elif prop == 57:
            out.append(f'Multiplies the skill EXP its wearer earns in battle by {(100 + v) / 100:g}')
        elif prop == 85:
            out.append('Its wearer can counterattack at any distance')
        elif prop and prop not in EQUIPMENT_STATS:
            raise ValueError(f'equipment effect {prop} not read')
    if crest:
        out.append(f'Linked to the {crest}')
    if r[22] & RELIC:
        # The halving its help text names, with the Crest (the Aegis Shield) or not (Thyrsus, the Rafail Gem, the Fetters of Dromi),
        # isn't traced; the recoil is (0x15d850: the equipped equipment's relic flag, as the weapon's at 0x15d770).
        out.append('May halve the damage its wearer takes (its help text)')
        out.append('A wearer with no Crest at all loses 10 HP after each combat (never below 1)')
    return out


# The items whose effect is their help text's (not traced in the code), in the app's words.
HELP_WORDS = {
    1011: 'Cures poison', 1012: "Raises its user's Res by 7, the bonus wearing off as the turns pass",
    1007: 'Lights up the area round its user in fog', 1013: 'Opens a door', 1014: 'Opens a chest', 1015: 'Opens a door or a chest',
    1158: 'Lets a unit take the certification exam for a beginner class',
    1003: 'Lets a unit take the certification exam for an intermediate class',
    1004: 'Lets a unit take the certification exam for an advanced class',
    1005: 'Lets a unit take the certification exam for a combined class',
    1006: 'Lets a unit take the certification exam for a master class',
    1157: 'Lets a unit take the certification exam for a class that uses dark magic',
    1159: 'Lets a unit take the certification exam for an unusual class',
}


def item_effect(g, r, help_text):
    """An item's effect: what its record says (a potion's HP, a booster's stat and amount), else its help text, said so."""
    kind, use = r[13], r[4]
    if kind == 4 and use == 1:
        return f'Restores {r[16]} HP.'
    if kind == 9:
        return f"Raises its user's {BOOSTER_STATS[r[17]]} by {r[16]} for good."
    if kind == 6:
        return 'Has no use but to be sold.'
    if g in HELP_WORDS:
        return f'{HELP_WORDS[g]} (its help text).'
    if kind == 11:
        return help_text.split(',')[0].replace('Holder acquires', 'Its holder bears') + ' (its help text).'
    raise ValueError(f'item {g} {D.global_item_name(g)} not read')


def items():
    """The Items tab's list: the equipment and the items (not the meals, gifts or event items), with what each does and its price."""
    secs = D.sections(D.archive_file(D.SHOPDATA))
    prices = {}
    for k, base in ((1, 600), (2, 1000)):
        for r in D.records(secs[k]):
            prices[struct.unpack_from('<H', r, 8)[0] + base] = struct.unpack_from('<II', r, 0)
    out = []
    for g in list(range(600, 650)) + list(range(1000, 1200)):
        name = D.global_item_name(g)
        if not D.listed_item(g) or g in EVENT_ITEMS or not name or name == '0' or name.startswith(('Item ', 'Spare slot', 'Dish ')):
            continue
        r = D.item_record(g)
        crest = crest_name(r[9]) if r[9] != 86 and r[9] not in MARKER_CRESTS else None
        e = {'id': f'fe16-item-{g}', 'name': name, 'romId': g, 'rank': '', 'range': '', 'rules': []}
        if g < 1000:
            e['category'] = EQUIPMENT_KINDS[r[13]]
            stats = {}
            if r[16]:
                stats['prt'] = r[16]
            for prop, v in ((r[20], r[2]), (r[21], r[3])):
                if prop in EQUIPMENT_STATS:
                    stats[EQUIPMENT_STATS[prop]] = v
            if stats:
                e['stats'] = stats
            e['wt'] = r[19]
            e['rules'] = equipment_rules(r, crest)
        else:
            e['category'] = ITEM_KINDS[r[13]]
            e['effect'] = item_effect(g, r, D.text(4856 + g - 1000))
        e['uses'] = r[11] if r[11] < 100 else None
        # As the weapons: the regalia (+22 0x40) get no price; the others their record's price and what a shop pays (+4).
        price, sale = prices.get(g, (0, 0))
        if price > 1 and not r[22] & 0x40:
            e['worth'] = price
            e['sell'] = sale
        out.append(e)
    assert len({e['name'] for e in out}) == len(out)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe16-items.py from Three Houses' own equipment and item tables (fixed_data.bin sections 5 and 6)",
        ' * and their prices (fixed_shopdata.bin sections 1 and 2). Do not edit by hand.',
        ' */',
        'export const FE16_ITEMS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(e, ensure_ascii=False) + ',' for e in out]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', len(out), 'items')


def main():
    items()
    out = []
    made = {f['from']: f['made'] for f in D.forge_list()}
    arts = relic_arts()
    shop = D.table(D.SHOPDATA, WEAPON_SHOP)
    for w in D.weapons():
        n = w['id']
        if not D.kept_weapon(w):
            continue  # Unarmed, the broken weapons, blank records
        name = D.weapon_label(n)
        stone = bool(w['flags1'] & 0x80) or w['raw'][0] == 0
        cat = 'Monster' if stone else CATEGORIES[w['type']]
        rank = '' if stone else RANKS[w['rank']] if w['rank'] < len(RANKS) else str(w['rank'])
        e = {
            'id': f'fe16-{n}', 'name': name, 'romId': n, 'category': cat, 'rank': rank, 'range': weapon_range(w),
            'mt': w['mt'], 'hit': w['hit'], 'crit': w['crit'], 'wt': w['wt'], 'uses': w['uses'],
            'effective': [key for bit, key in TARGETS if w['effective'] & bit], 'rules': rules_of(w, arts),
        }
        # The relics and other regalia (+22 0x40) get no price: whether a shop takes them isn't traced.
        price, sale = struct.unpack_from('<II', shop[n], 0) if n < len(shop) else (0, 0)
        if price > 1 and not w['flags'] & 0x40:
            e['worth'] = price
            e['sell'] = sale
        if w['flags1'] & 0x40 and n in made:
            # A Rusted weapon is there to be forged (fixed_shopdata.bin section 4): the blacksmith makes it into its own weapon.
            into = D.weapon_name(made[n])
            article = '' if ' ' not in into or into.endswith('s') else 'an ' if into[0] in 'AEIOU' else 'a '
            e['rules'].append(f'The blacksmith forges it into {article}{into}')
        if w['flags'] & 0x01:
            e['magic'] = True
        out.append(e)
    assert len({e['name'] for e in out}) == len(out), 'two weapons share a name (fe16_data.weapon_label)'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe16-items.py from Three Houses' own item table (fixed_data.bin), named from its English text.",
        ' * Do not edit by hand.',
        ' */',
        'export const FE16_WEAPONS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(e, ensure_ascii=False) + ',' for e in out]
    lines.append(']')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    forge = forge_data({e['romId'] for e in out})
    with open(FORGE_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write("/*\n * GENERATED by scripts/build-fe16-items.py from Three Houses' blacksmith (fixed_shopdata.bin sections 4 and 0). Do not "
                "edit by hand.\n */\nexport interface Fe16Recipe {\n  into: string\n  price: number\n  material: string\n  amount: number\n"
                "  level: string\n  mt: number\n  hit: number\n  crit: number\n  wt: number\n  uses: number\n}\n\n"
                "/** By weapon name: the weapons the blacksmith forges it into (gold, material, professor level) and what a repair takes. */\n"
                "export const FE16_FORGE: Record<string, { forge?: Fe16Recipe[]; repair?: { material: string; amount: number } }> = {\n"
                + ''.join(f'  {json.dumps(D.weapon_label(n), ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)},\n'
                          for n, v in sorted(forge.items())) + '}\n')
    print('wrote', len(out), 'weapons', len(forge), 'forge entries')


if __name__ == '__main__':
    main()
