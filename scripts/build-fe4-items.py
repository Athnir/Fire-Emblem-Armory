"""
Builds src/data/fe4/fe4Weapons.ts and fe4Items.ts (its rings, the Items tab): Genealogy of the Holy War's weapons and staves, read from
the ROM alone: the item table
(scripts/fe4_rom.py), the holy weapons' bonus records and the code that reads them, and what the battle and staff code does with each
effect. The English names are Lil' Nordion's, read from its item name table by the ROM's item id (scripts/fe4_names.py). Run:
    python scripts/build-fe4-items.py
"""
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fe4_rom import ITEM_COUNT, R, item  # noqa: E402
import fe4_names as ln  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'src', 'data', 'fe4', 'fe4Weapons.ts')
ITEMS_OUT = os.path.join(ROOT, 'src', 'data', 'fe4', 'fe4Items.ts')

# --- The Items tab: the rings (ids 0x6A-0x79, kind 2, 10 bytes), the game's only items that aren't weapons or staves ---
# A ring works from anywhere in its holder's items. Its +5 picks a stat: $84:F1E8 turns it into a bit of the unit's ring mask (+0x0A,
# set by $84:97CD as the ring is taken), and each stat's routine adds 5 for its bit after the base is held at 30 ($84:9B2B Str, $84:9B86
# Mag, $84:9BE1 Skl, $84:9C3C Spd, $84:9CA8 Def, $84:9D14 Mdef), the Move routine 3 for the Leg Ring's ($84:9D71); one bit a stat, so
# two of a ring give no more. Its +8 and +9 are skill bits, as a weapon's +8 ($87:A2EF, the table at $87:A280; the patch's names).
RING_STAT_BITS = 0x4F1E8
RING_BITS = {0x80: ('Str', 0x49B2B), 0x40: ('Mag', 0x49B86), 0x20: ('Skl', 0x49BE1), 0x10: ('Spd', 0x49C3C), 0x08: ('Def', 0x49CA8),
             0x04: ('Mdef', 0x49D14), 0x02: ('Mov', 0x49D71)}
RING_SKILLS = {(8, 0x01): 'Steal', (8, 0x08): 'Miracle', (8, 0x10): 'Critical', (8, 0x20): 'Renewal', (8, 0x40): 'Paragon',
               (9, 0x01): 'Recover', (9, 0x02): 'Bargain', (9, 0x04): 'Return', (9, 0x08): 'Pursuit', (9, 0x10): 'Canto'}
# What a skill a ring gives does, where the code was read for it (README): the rest are named only.
SKILL_WORDS = {'Bargain': 'halving what it pays at the home castle for items and repairs'}

# The holy weapons' records, by an item's holy id (its +5, 1-13): 16 bytes each, +0 the weapon type, +1 the weapon itself, +2..+9
# growth bonuses, +10..+15 Str, Mag, Skl, Spd, Def and Res while it's equipped ($84:A6B6 reads them through the offsets at $83:89C9).
HOLY = 0x389E3
HOLY_STATS = ('str', 'mag', 'skl', 'spd', 'def', 'mdf')
# Holy ids past 13 aren't records ($84:A6CC ignores them): the Def and Res routines add 7 themselves for the Safeguard (0x0E) and
# the Barrier Blade (0x0F): `LDA #stat / JSL $84:A6B6 / ... CMP #id / BNE / ... ADC #7` at $84:9C8B (Def) and $84:9CF7 (Res).
FIXED = ((0x49C8B, 'def'), (0x49CF7, 'mdf'))
# What a weapon's +8 bits give while it's equipped ($87:A280 maps them to skills), named as the patch names them.
WEAPON_SKILLS = ((0x01, 'Steal'), (0x08, 'Miracle'), (0x10, 'Critical'), (0x20, 'Renewal'), (0x40, 'Paragon'))
# Effectiveness (+0x10) against a class's bits ($83:8016): 1 the mounted classes, 2 pegasi and wyverns, 8 the armours, Baron and Emperor.
TARGETS = ((1, 'horseback'), (2, 'flying'), (8, 'armour'))
STATUS = {4: 'silence', 5: 'sleep', 6: 'berserk'}
RANKED = {'Sword': 'swords', 'Lance': 'lances', 'Axe': 'axes', 'Bow': 'bows', 'Fire': 'fire magic', 'Thunder': 'thunder magic',
          'Wind': 'wind magic', 'Light': 'light magic', 'Dark': 'dark magic', 'Staff': 'staves'}
# What each staff does (its +6), as the staff code does it: $87:E86A heals 10 + the caster's Mag (twice that for Mend, 80 for
# Recover: no unit has more HP); status staves land when the caster's Mag beats the target's Res, with no roll ($84:EE51).
STAVES = {
    1: "Restores an ally's HP by 10 + the caster's Mag.",
    2: "Restores an ally's HP by (10 + the caster's Mag) x 2.",
    3: "Restores 80 HP to an ally: all of it, as no unit has more.",
    4: "Restores an ally's HP by 10 + the caster's Mag, from afar.",
    5: "Restores 10 + the caster's Mag HP to every ally in range.",
    6: 'Sends an ally back to your home castle.',
    7: 'Sends an ally to any castle of yours.',
    8: 'Brings an ally next to the caster.',
    10: "Cures an ally's status.",
    11: 'Brings a fallen ally back to life; used in the home castle.',
    12: "Silences a foe, if the caster's Mag is higher than its Mdef.",
    13: "Puts a foe to sleep, if the caster's Mag is higher than its Mdef.",
    14: "Berserks a foe, if the caster's Mag is higher than its Mdef.",
}


def fixed_bonuses():
    """{holy id: (stat, amount)} the Def and Res routines add themselves."""
    out = {}
    for o, stat in FIXED:
        code = R[o:o + 40]
        m = re.search(rb'\xC9(.)\x00\xD0\x08\xA5\x4C\x18\x69(.)\x00', code, flags=re.S)
        assert m, hex(o)
        out[m.group(1)[0]] = (stat, m.group(2)[0])
    assert set(out) == {0x0E, 0x0F}, out
    return out


def holy_record(k):
    rec = R[HOLY + 16 * (k - 1):HOLY + 16 * k]
    return rec[1], {s: v for s, v in zip(HOLY_STATS, rec[10:16]) if v}


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()).strip('-')


def main():
    names = ln.item_names()
    fixed = fixed_bonuses()
    for _, skill in WEAPON_SKILLS:
        assert ln.in_text(skill) or ln.in_text(skill[:6]), skill
    # The weapon each holy record locks ($84:F66E): the Valkyrie Staff's holy id is 0, but record 11 names it.
    locked = {holy_record(k)[0] for k in range(1, 14)}
    out = []
    for rom_id in range(ITEM_COUNT):
        it = item(rom_id)
        if it['kind'] == 'ring':
            continue
        if it['uses'] == 0:
            continue   # broken stubs and drained tomes (what a weapon becomes), and the Charm and Thief Staves no one has
        if it['kind'] == 'weapon' and it['effect'] == 5 and it['uses'] == 255:
            continue   # the ballistae's arches, fixed to the map: Ballisticians never move (Mov 0, movement type 13)
        name = names[rom_id]
        holy = it['rank'] == '*'
        w = {
            'id': slug(name), 'name': name, 'romId': rom_id, 'category': it['type'], 'rank': 'Holy' if holy else it['rank'],
            'uses': it['uses'], 'worth': None if holy or it['price'] == 65535 else it['price'],
            'range': '—' if it['range'] == (0, 0) else f"{it['range'][0]}" if it['range'][0] == it['range'][1] else f"{it['range'][0]}-{it['range'][1]}",
        }
        rules = []
        if rom_id in locked:
            rules.append(f"Only a unit with its Major holy blood and a rank in {RANKED[it['type']]} can wield it.")
        if holy:
            rules.append("Can't be sold.")   # $84:B2DF: the shop refuses rank 0xFF
        if it['kind'] == 'staff':
            # A cast earns price / uses / 20 + 10 experience, at most 100 ($84:F99D).
            w['exp'] = min(100, it['price'] // it['uses'] // 20 + 10)
            w['effect'] = STAVES[it['staff_effect']]
        else:
            w.update(mt=it['mt'] if it['mt'] != 255 else None, hit=it['hit'], wt=it['wt'])
            w['effective'] = [t for bit, t in TARGETS if it['effective'] & bit]
            assert not it['effective'] & ~0b1011, (name, it['effective'])
            if w['effective']:
                # $84:E27F sets the crit rate to 100 against a class the weapon is effective on, and a crit doubles the whole attack
                # before Def or Res is taken off ($84:E6A9); no crit lands on a foe with Nihil.
                rules.append('Against them every hit is a critical, the whole attack doubled, unless the foe has Nihil.')
            w['skills'] = [s for bit, s in WEAPON_SKILLS if it['skills'] & bit]
            assert not it['skills'] & ~0x79, (name, it['skills'])
            e, arg = it['effect'], it['effect_arg']
            if e in (1, 2):
                # From 2 tiles away $84:DB25 swaps the whole item for the spell.
                rules.append(f"From 2 tiles away it attacks as {names[arg]}: the spell's Mt, Hit and Wt, Mag against Mdef, in the magic triangle.")
            if e in (2, 3):
                rules.append('Drains HP: the damage it deals heals the user.')
                # The drain handler ($84:EC80, by the effect table at $84:E49F) skips the defender's Pavise roll ($84:E5ED) that the
                # plain, magic sword and status sword handlers make.
                rules.append('Pavise never stops it.')
            elif e == 4:
                rules.append('Strikes twice in a row.')   # $84:E2FD doubles the strikes
            elif e == 5:
                rules.append("Attacks from far off and can't be countered.")   # $84:D9CF clears the target's weapon
            elif e == 6:
                rules.append(f"After a hit, a (30 - the foe's Mdef)% chance to inflict {STATUS[arg]}.")   # $84:E8C0
                # $84:E8C7 works out 30 - Mdef as a 16-bit number and $84:EF9C compares the 0-99 roll with it unsigned, so a foe with
                # Mdef 31 or more (base stats stop at 30, holy weapon and ring bonuses go on top: $84:9CED) always gets it.
                rules.append('A foe with more than 30 Mdef always gets it: the game reads the negative chance as a sure one.')
            elif e == 7:
                rules.append(f"Halves the foe's attack, unless the foe wields {names[0x50]}.")   # $84:DAF0
            elif e == 8:
                rules.append(f"Takes away {names[arg]}'s halving of its wielder's attack.")
            elif e == 9:
                rules.append("Reduces the foe's HP to 1.")   # $84:E904
                # Its handler skips both the Pavise roll and the crit roll.
                rules.append('It never crits, and Pavise never stops it.')
            elif e == 0x0A:
                rules.append('Women only.')   # $84:F61E: the unit's $84:A3E5 must be 1
            else:
                assert e in (0, 1, 2, 3), (name, e)
            if it['holy'] and it['holy'] <= 13:
                record_item, stats = holy_record(it['holy'])
                assert record_item == rom_id, (name, record_item)
                w['stats'] = stats
            elif it['holy'] in fixed:
                stat, amount = fixed[it['holy']]
                w['stats'] = {stat: amount}
        if rules:
            w['rules'] = rules
        # Repairs cost price x uses spent / uses ($87:E25D).
        if it['price'] != 65535:
            w['repair'] = round(it['price'] / it['uses'], 2)
        out.append(w)
    lines = [
        "import type { Fe4Weapon } from './types'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe4-items.py from Genealogy of the Holy War's own item table and code (the ROM), with Lil' Nordion's",
        ' * English names. Do not edit by hand.',
        ' */',
        'export const FE4_WEAPONS: Fe4Weapon[] = [',
    ]
    for w in out:
        lines.append('  ' + json.dumps(w, ensure_ascii=False) + ',')
    lines.append(']')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', OUT, len(out), 'weapons and staves')
    rings = build_rings()
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe4-items.py from Genealogy of the Holy War's own item table and code (the ROM), with Lil' Nordion's",
        ' * English names. Do not edit by hand. The Items tab: its rings, the only items that are neither weapons nor staves.',
        ' */',
        'export const FE4_ITEMS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in rings]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('wrote', ITEMS_OUT, len(rings), 'rings')


def ring_amount(at):
    """The amount a stat routine adds for its ring bit: `JSL $84:97BA / BIT #bit / BEQ / LDA $4C / CLC / ADC #n` (the Move
    routine's `LDA #n / STA $4C`)."""
    code = R[at:at + 16]
    assert code[:4] == bytes([0x22, 0xBA, 0x97, 0x84]) and code[4] == 0x89, hex(at)
    k = code.index(0x69, 7) if 0x69 in code[7:] else code.index(0xA9, 7)
    return code[k + 1]


def build_rings():
    names = ln.item_names()
    out = []
    for i in range(ITEM_COUNT):
        it = item(i)
        if it['kind'] != 'ring':
            continue
        e = 0x3E9D0 + (R[0x3E9D0 + 2 * i] | R[0x3E9D0 + 2 * i + 1] << 8)
        stat_id = R[e + 5]
        name = names[i]
        if stat_id:
            stat, at = RING_BITS[R[RING_STAT_BITS + stat_id]]
            by = ring_amount(at)
            past = ', past the cap of 30' if stat != 'Mov' else ''
            effect = f"Raises its holder's {stat} by {by}{past}, from anywhere in its items; a second {name} adds nothing."
        else:
            skills = [s for (byte, bit), s in RING_SKILLS.items() if R[e + byte] & bit]
            assert len(skills) == 1, (name, skills)
            skill = skills[0]
            how = f', {SKILL_WORDS[skill]}' if skill in SKILL_WORDS else ''
            effect = f'Gives its holder the {skill} skill{how}, from anywhere in its items.'
        out.append({
            'id': re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-'), 'name': name, 'romId': i, 'category': 'Held item', 'rank': '',
            'range': '', 'uses': None, 'worth': None if it['price'] == 65535 else it['price'], 'effect': effect, 'rules': [],
        })
    return out


if __name__ == '__main__':
    main()
