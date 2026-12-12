"""
Fire Emblem Awakening's weapons, staves, stones and monsters' weapons from the game's own item table (data/GameData.bin's ItemData,
56 bytes each), named and described from the game's English text (m/E/GameData.bin).

    python scripts/build-fe13-items.py   ->   src/data/fe13/fe13Weapons.ts, src/data/fe13/fe13Items.ts (the Items tab: what each item
                                             does, from the use routine 0x2ec198 and the use check 0x2d4d3c)

Formats in data-raw/fe13/README.md.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fe13_data as D  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe13', 'fe13Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data', 'fe13', 'fe13Items.ts')

CATEGORY = {'sword': 'Sword', 'lance': 'Lance', 'axe': 'Axe', 'bow': 'Bow', 'tome': 'Tome', 'staff': 'Staff', 'dragonstone': 'Stone',
            'beaststone': 'Stone', 'claw': 'Monster', 'breath': 'Monster'}
# Item +48: the class categories it's effective against (the same bits as a class's +90), as the weapon page's targets.
TARGETS = {0x01: 'flying', 0x02: 'wyvern', 0x04: 'fe13-beast', 0x08: 'revenant', 0x10: 'armour', 0x20: 'grima'}
# Item +4 and +5: who may use it. Class categories (a class's +91) or one character. The use check (0x2e772c, 0x2e78f0) lets
# ISID_主人公専用 go to a unit with SID_主人公 (Chrom) or SID_旧マルス (the DLC's Marth, a Lodestar), and ISID_マルス専用 to SID_マルス
# (Lucina: PID_マルス, named Lucina) or SID_旧マルス.
LOCK4 = {0x04: 'chrom', 0x08: 0x01, 0x10: 0x02, 0x20: 0x04, 0x40: 0x08, 0x80: 'marth'}
LOCK5 = {0x01: 'walhart', 0x02: 'owain'}
PEOPLE = {'chrom': 'Chrom and the Lodestar Marth', 'marth': 'Lucina and the Lodestar Marth', 'walhart': 'Walhart', 'owain': 'Owain'}
# Item +2 and +3: the effects the battle code reads from them (named after the skill each gives the wielder).
EFFECT2 = {
    0x01: 'Restores HP to its wielder equal to half the damage it deals',
    0x02: "May strike five times at half damage (the Astra skill: a chance of half the wielder's Skill)",
    0x04: "May restore HP equal to half the damage dealt (the Sol skill: a chance of the wielder's Skill)",
    0x08: "May halve the foe's Def or Res (the Luna skill: a chance of the wielder's Skill)",
    0x20: "May add half the damage its wielder has taken (the Vengeance skill: a chance of twice the wielder's Skill)",
    0x40: "May yield a Bullion (S) when its target falls (the Despoil skill: a chance of the wielder's Luck)",
    0x80: 'Hit and Avoid +50 against a foe with a sword equipped',
}
EFFECT3 = {
    0x01: 'Hit and Avoid +50 against a foe with a lance equipped',
    0x02: 'Hit and Avoid +50 against a foe with an axe equipped',
    0x04: 'Hit and Avoid +50 against a foe with a bow equipped',
    0x08: 'Hit and Avoid +50 against a foe with a tome equipped',
    0x10: 'Hit and Avoid +10 when its wielder is attacked',
    # ISID_下剋上 (0x21a90c): the wielder's level below the foe's, a promoted class's (SID_上級職) counting 20 more.
    0x20: "Hit and Avoid +15 while its wielder's level is below the foe's (a promoted class's level counts 20 more)",
}
STAT_NAMES = {'str': 'Str', 'mag': 'Mag', 'skl': 'Skill', 'spd': 'Spd', 'lck': 'Lck', 'def': 'Def', 'res': 'Res'}
# ISID_遠距離 (Mire's alone): the battle setup sets the side's long-range bit (0x3ef8f4), which the attack count (0x3eec58-0x3eecac), the
# dual strike (0x3ef1a8) and the skill activation (0x3f03d4: Lethality, Aether, Astra, Sol, Luna, Ignis, Vengeance, Luna+) read.
LONG_RANGE = [
    'Never makes a follow-up attack',
    "Neither its wielder nor the foe it's used against can counterattack",
    "Gives no dual strike when its wielder leads, and its wielder's attack skills (Lethality, Aether, Astra, Sol, Luna, Ignis, "
    'Vengeance, Luna+) never activate',
]


def staff_rank():
    """'C +1, B +2, A +3': the staff row of WeaponBonusData (6 weapon types, 5 ranks from A down, hit then healing), which the heal
    routine (0x2b3510) adds."""
    b = D.gamedata()
    o = b.at['WeaponBonusData'] + 12 * 5
    steps = [(letter, b.s8(o + 2 * i + 1)) for i, letter in enumerate('ABCDE')]
    return ', '.join(f'{letter} +{v}' for letter, v in reversed(steps) if v)


def heal_rule(it):
    """A healing staff's amount (0x2b3510): its Mt byte, plus half the healer's Mag (rounded down) with ISID_効果＋魔力／２, plus the staff
    rank bonus; 99 restores all HP. IAID_全体回復 (use 2) heals every ally in range."""
    everyone = ' to every ally in range' if it['use_kind'] == 2 else ''
    if it['mt'] >= 99:
        return 'Restores all HP' + everyone
    mag = " plus half the user's Mag (rounded down)" if D.has_isid(it, 'ISID_効果＋魔力／２') else ''
    return f"Heals {it['mt']} HP{mag}, plus the user's staff rank bonus ({staff_rank()}){everyone}"


def joined(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def plural(name):
    return name[:-1] + 'ies' if name.endswith('y') else name + 'es' if name.endswith('s') else name + 's'


def class_group(bit):
    """Every class whose +95 has this category bit, by name (the male and female entries share one)."""
    return list(dict.fromkeys(c['name'] for c in D.classes() if c['cat2'] & bit and c['name']))


def main():
    out, seen = [], {}
    for it in D.items():
        cat = CATEGORY.get(it['type'])
        name = D.item_name(it)
        if not cat or not name:
            continue
        f = it['flags']
        if name in seen:
            # IID_ラグネル（敵）: the enemy's Ragnell, which never breaks, beside the one you can carry.
            assert name == 'Ragnell' and it['iid'].endswith('（敵）'), it['iid']
            name = 'Ragnell (enemy)'
        seen[name] = it['index']
        rules = []
        who = []
        for bit, v in LOCK4.items():
            if f[4] & bit:
                who.append(PEOPLE[v] if isinstance(v, str) else joined(plural(c) for c in class_group(v)))
        for bit, v in LOCK5.items():
            if f[5] & bit:
                who.append(PEOPLE[v])
        if cat == 'Stone':
            who.append('Manaketes' if it['type'] == 'dragonstone' else 'Taguel')
        # The equip check (0x2e6cc8) ties claws (type 8) to the monster category (0x2e78a0: Revenants and Entombed) and breath (type 9)
        # to the boss category (0x2e78bc: Grima's class alone).
        if it['type'] == 'claw':
            who.append('Revenants and Entombed')
        if it['type'] == 'breath':
            who.append('Grima')
        if who:
            only = f'{joined(who)} only'
            if f[4] & 0x40:
                # 0x2e7860: a unit with Shadowgift (RSID_暗闇の加護: the DLC's Micaiah and Katarina) may use dark tomes whatever its class.
                only += ', or a unit with Shadowgift'
            rules.append(only)
        if f[0] & 0x02:
            # ISID_２回攻撃 sets the side's brave bit (0x3ef91c), which the strike order (0x2f36a4, 0x268184) reads for both sides.
            rules.append('Strikes twice in a row, attacking or defending')
        if f[0] & 0x04:
            rules.append("Deals magic damage: its attack uses the wielder's Mag and the foe's Res")
        if D.has_isid(it, 'ISID_遠距離'):
            rules += LONG_RANGE
        if cat == 'Staff' and D.has_isid(it, 'ISID_回復杖'):
            rules.append(heal_rule(it))
        for bit, text in EFFECT2.items():
            if f[2] & bit:
                rules.append(text)
        for bit, text in EFFECT3.items():
            if f[3] & bit and cat != 'Staff':
                rules.append(text)
        if f[1] & 0x80:
            rules.append(f"Restores {it['value']} HP to its wielder every turn")
        if f[0] & 0x01:
            # Usable from the item menu: +27 says how, +40 (or a stat byte) by how much (the Balmwood Staff heals its own wielder).
            if it['use_kind'] == 1:
                whom = ' to its wielder' if cat == 'Staff' else ''
                rules.append(f'Can be used to restore all HP{whom}' if it['value'] >= 99 else f"Can be used to restore {it['value']} HP{whom}")
            elif it['use_kind'] == 6:
                stat = next(k for k, v in it['bonus'].items() if v)
                rules.append(f"Can be used for {STAT_NAMES[stat]} +{it['bonus'][stat]}, which wears off by 1 each turn")
            else:
                raise ValueError((name, it['use_kind']))
        stats = {k: v for k, v in it['bonus'].items() if v} if f[1] & 0x40 else {}
        if it['uses'] == 0:
            rules.append('Never breaks')
        worth = it['cost'] * it['uses'] or None
        if worth and f[4] & 0x02:
            rules.append('Sells for a quarter of its worth, not half')
        letter = D.rank_letter(it['rank_exp']) if it['rank_exp'] else None
        rng = (it['min_range'], it['max_range'])
        w = {
            'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', '').replace('ö', 'o').replace('á', 'a'),
            'name': name, 'romId': it['index'], 'category': cat, 'rank': letter or '–',
            'range': f'{rng[0]}-Mag/2' if rng[1] == 0xFE else str(rng[0]) if rng[0] == rng[1] else f'{rng[0]}-{rng[1]}',
            'uses': it['uses'] or None, 'worth': worth,
            'effective': [TARGETS[b] for b in TARGETS if it['effective'] & b], 'rules': rules,
        }
        assert not it['effective'] & ~sum(TARGETS), name
        if stats:
            w['stats'] = stats
        if cat == 'Staff':
            w['effect'] = D.name_of(it['help_label'])
            w['exp'] = it['staff_exp']
        else:
            w.update({'mt': it['mt'], 'hit': it['hit'], 'crit': it['crit']})
        if f[0] & 0x04 and cat != 'Tome':
            # ISID_魔法武器 outside the tomes (the Levin Sword, Shockstick, Bolt Axe): the weapon page marks it as magic too.
            w['magic'] = True
        # Forging (any armory): anything but a staff the forge check (0x263cbc) doesn't refuse for ISID_錬成不可 (the stones, Mire, the
        # legendary weapons). Its cost is reckoned from the worth (0x26bce0), so each forgeable weapon has one.
        if cat != 'Staff' and not D.has_isid(it, 'ISID_錬成不可'):
            assert worth, name
            w['forge'] = True
        out.append(w)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe13-items.py from Awakening's own item table (data/GameData.bin), named from its English text.",
        ' * Do not edit by hand.',
        ' */',
        'export const FE13_WEAPONS: (ChapterWeapon & { forge?: true })[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in out]
    lines.append(']')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('wrote', len(out), 'weapons, staves and stones')
    write_items()


# What the item menu's use does, by IAID (item +27; GameData's IAID_ labels), in the use routine 0x2ec198, and what the use check
# (0x2d4d3c) asks first.
STATS8 = ['max HP', 'Str', 'Mag', 'Skill', 'Spd', 'Lck', 'Def', 'Res']


def stat_bytes(it):
    """The eight bytes from +0x28 (HP, then Str to Res), as the use routine reads them: [(stat name, amount)]."""
    d = it['raw']
    return [(STATS8[i], d[0x28 + i]) for i in range(8) if d[0x28 + i]]


def listing(parts):
    return joined([f'{n} by {v}' for n, v in parts])


def item_effect(it):
    """(category, effect, rules) for an item the Items tab lists, or None for one it leaves out."""
    use, name = it['use_kind'], D.item_name(it)
    rules = []
    if use == 1:
        # IAID_回復: HP plus +40, up to its user's max HP (0x2f3ac0).
        v = it['value']
        return 'Consumable', ("Restores all of its user's HP." if v >= 99 else f"Restores {v} HP, up to its user's max HP."), rules
    if use == 6:
        # IAID_一時強化: the Res bonus (unit +0x10) set to its +0x2f, 1 less each turn.
        (stat, v), = stat_bytes(it)
        assert stat == 'Res', name
        return 'Consumable', f"Raises its user's Res by {v}, 1 less each turn; used again, it sets the bonus back to {v}.", rules
    if use == 8:
        # IAID_章強化: a bit per stat in unit +0x1d (0x2ec6b4), which the stat getters read as +2 (max HP +5: 0x2f3bac); the unit's
        # reset (0x2cfd14) clears them after the battle. A bit already set adds nothing more, and the use check (0x2d5338) refuses an
        # item whose stats are all raised already.
        parts = [(s, 5 if s == 'max HP' else 2) for s, _ in stat_bytes(it)]
        everything = len(parts) == 8
        what = 'max HP by 5 and every other stat by 2' if everything else listing(parts)
        return 'Consumable', f"Raises its user's {what} until the end of the battle.", [
            "Doesn't stack: a stat a tonic or confection has already raised this battle isn't raised again, and it can't be used once all "
            'of its stats are']
    if use == 3:
        # IAID_強化: Mov from +0x25 (unit +0xfc, at most 2 in all), then each of the eight stats from +0x28 up to the user's maximum
        # for it (0x2c48f8).
        if it['raw'][0x25]:
            return 'Stat booster', f"Raises Mov by {it['raw'][0x25]} for good, at most +2 in all.", rules
        parts = stat_bytes(it)
        if len(parts) == 8:
            hp = parts[0][1]
            return 'Stat booster', f'Raises max HP by {hp} and every other stat by 2 for good, each up to its maximum.', rules
        return 'Stat booster', f"Raises {listing(parts)} for good, up to its user's maximum.", rules
    if use == 4:
        # IAID_武器レベル強化 (0x2ec5b0): each weapon type the class uses that isn't at A goes up to the next rank's weapon experience.
        return 'Stat booster', "Raises its user's rank by one in every weapon type its class uses, up to A.", rules
    if use == 5:
        # IAID_支援強化: 0x27bb64 adds a point to the pair's support (a family support's record, or the pair's own), where 0x27dba8 allows.
        return 'Consumable', ("Gives its user and the unit paired up with it 1 support point. It can't be used unless they're paired up "
                              "and can gain one (a pair that can support, not waiting on its next support conversation)."), rules
    if use == 9:
        # The use check (0x2d53b4): Lv 10 or more, and a class with a promotion.
        return 'Promotion item', ('Promotes a unit of Lv 10 or more whose class has a promotion, to Lv 1 of the advanced class it picks.'), rules
    if use == 10:
        return 'Promotion item', ('Changes the class of a unit of Lv 10 or more, or of any level in an advanced class, to another class '
                                  'it can take; it starts again at Lv 1.'), rules
    if use in (13, 14):
        # IAID_禁じられた箱 and IAID_時空の扉 (0x2ec704): a world map spawn at the location your army stands on (0x3ff640: 1 Risen, 3 a
        # merchant), which 0x27dd70 refuses until the current chapter's record allows spawns (ChapterData +66 0x04: Chapter 4's on).
        what = 'Risen' if use == 13 else 'a traveling merchant'
        wares = '' if use == 13 else ", with that location's wares"
        rules.append("Works only once Chapter 3 is cleared (the world map's spawns start with Chapter 4), at a location whose battle is "
                     'won')
        if D.has_isid(it, 'ISID_難易度価格'):
            # 0x26b2f4: the buying price times 48 / 5 on Hard and Lunatic (the game state's +0x3d).
            rules.append(f"Costs {it['cost'] * 48 // 5:,} gold to buy on Hard and Lunatic")
        return 'Consumable', f'Calls {what} to the location where your army stands on the world map{wares}.', rules
    if use == 0 and (D.has_isid(it, 'ISID_扉鍵') or D.has_isid(it, 'ISID_宝箱鍵')):
        door, chest = D.has_isid(it, 'ISID_扉鍵'), D.has_isid(it, 'ISID_宝箱鍵')
        return 'Key', 'Opens a door or a chest.' if door and chest else 'Opens a door.' if door else 'Opens a chest.', rules
    if use == 0 and it['iid'].startswith('IID_金塊'):
        return 'Treasure', f"An item to sell: it fetches {it['cost'] // 2:,} gold.", rules
    if D.has_isid(it, 'ISID_究極の紋章'):
        # The sale routine (0x26aeec) prices it at 99,999.
        return 'Treasure', 'An item to sell: it fetches 99,999 gold.', rules
    return None


def write_items():
    """The Items tab: every item (type 10) the menu can use or a shop takes, with its effect. Left out: the gold a foe drops
    (ISID_即換金: turned into gold at once), the DLC's skill scrolls and class seals (the Roster's), and the empty slots."""
    out = []
    for it in D.items():
        name = D.item_name(it)
        if it['type'] != 'item' or not name or D.has_isid(it, 'ISID_敵専用'):
            continue
        got = item_effect(it)
        if not got:
            continue
        cat, effect, rules = got
        worth = it['cost'] * it['uses'] if it['uses'] else it['cost']
        w = {'id': name.lower().replace("'", '').replace(' ', '-').replace('(', '').replace(')', '').replace(',', ''),
             'name': name, 'romId': it['index'], 'category': cat, 'rank': '', 'range': '', 'uses': it['uses'] or None,
             'worth': worth or None, 'effect': effect, 'rules': rules}
        if it['flags'][4] & 0x02:
            # An event-tile item sells for a quarter of its worth (0x26aeec), not half.
            w['rules'] = rules + ['Sells for a quarter of its worth, not half']
            w['sell'] = worth // 4
        out.append(w)
    lines = [
        "import type { ChapterWeapon } from '../../components/ChapterWeapons'",
        '',
        '/*',
        " * GENERATED by scripts/build-fe13-items.py from Awakening's own item table and the code that uses each item. Do not edit by hand.",
        ' */',
        'export const FE13_ITEMS: ChapterWeapon[] = [',
    ]
    lines += ['  ' + json.dumps(w, ensure_ascii=False) + ',' for w in out]
    lines.append(']')
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('wrote', len(out), 'items')


if __name__ == '__main__':
    main()
