"""
Echoes: Shadows of Valentia's weapons and equipment, from the game's item table (Data/Item.bin), its skill table (Data/Skill.bin)
and its English text: writes src/data/fe15/fe15Weapons.ts, and src/data/fe15/fe15Items.ts (the Items tab: the Boots, the provisions that
raise a stat for good or give EXP, the keepsakes held for their stats, and the DLC's Star Shards; what each does read from the code).

Listed: the swords, lances, axes, bows, shields and rings, and the monsters' weapons (foe-only: their classes' own). Not listed: the classes' unarmed
defaults ("Sword", "Lance", "Axe", "Bow": what a unit fights with when nothing is equipped), the illusory heroes' weapons (Exalted
Falchion and the other amiibo summons'), and spells (learned by units, not items). Which of these the player can get is decided by
their sources (scripts/build-fe15-maps.py); src/data/fe15/fe15Listed.ts leaves out the ones nothing gives. The DLC's weapons, which
the user's files don't have, are Fire Emblem Wiki's (scripts/fe15_dlc.py), marked `dlc`.

    python scripts/build-fe15-items.py
"""
import json
import os
import re
import struct

import fe15_dlc as DLC
from fe15_bin import load
from fe15_data import EFFECTIVE, KINDS, STAT_FIELDS, evolve, forge, item_label, item_name, items, on_items_tab, say, skills

OUT = os.path.join(os.path.dirname(__file__), '..', 'src', 'data', 'fe15', 'fe15Weapons.ts')
ITEMS_OUT = os.path.join(os.path.dirname(OUT), 'fe15Items.ts')
LISTED = {'Sword', 'Lance', 'Axe', 'Bow', 'Shield', 'Ring', 'Monster'}
# Item.bin's フラグ: 0x02 a class's unarmed default or an illusory hero's weapon (never an item); as the equip check reads them
# (0x44fe64), 0x80 only for royal blood (SID_リゲル王家, Alm's, or SID_ソフィア王家, Celica's), 0x20 not for women and 0x40 for women
# only (Person.bin's 性別): the Royal Sword and Falchion (0xa1) are Alm's alone, Beloved Zofia (0xc1) Celica's.
NOT_AN_ITEM, ROYAL, NO_WOMEN, WOMEN = 0x02, 0x80, 0x20, 0x40
# What an item's skill does, read in the program; a skill not here says what its help text does, or what its own numbers do.
SKILL_RULES = {
    # 0x2f0698 sets the battle's magic flag, which makes the damage step take the foe's Resistance (0x2eef58); the attack is still
    # the weapon's Mt and the wielder's Strength (0x452b70, its only caller 0x2f0aa0).
    'SID_魔法武器': "its attacks are against the foe's Resistance instead of Defense",
    # 0x452b70: the wielder's Strength (stat 1) isn't added to its Mt.
    'SID_威力固定': "its attack is its Mt alone, without the wielder's Strength",
    # 0x452b70: its Mt is added twice when the wielder's person is a woman (Person.bin's 性別, 0x458f08).
    'SID_女武器威力２倍': 'its Mt counts twice when a woman wields it',
    # 0x335f84, on each hit that lands (0x30cfb8): (41 - Luck) / 2 percent (stat 4), halved by SID_呪い低減 and none with SID_呪い無効;
    # the hit then deals the wielder's own attack against its own Defense (Resistance for a magic attack), 1 to 120, to the wielder,
    # and nothing to the foe.
    'SID_呪い': ("each hit that lands has a (41 - Luck) ÷ 2 % chance to strike the wielder instead: its own attack against its "
                "own Defense (Resistance for a magic attack), 1 to 120 damage"),
    # 0x30d48c: a hit that defeats the foe adds the HP it had left to what the wielder recovers.
    'SID_とどめHP吸収': 'a hit that defeats the foe restores as much HP to the wielder as the foe had left',
    # 0x30d330: against Duma (SID_邪神, his alone): from above 52 HP no hit takes him below 1; at 52 or less only a weapon with
    # Deicide (or the hidden one the Divine Falchion, the Binding Blade and Nosferatu carry) damages him.
    'SID_神殺し': ("once Duma's HP is 52 or less, only a weapon with Deicide (or Nosferatu) damages him; above 52, no hit can take "
                 'him below 1 HP'),
    # 0x320814: 5 more HP restored at the start of its army's turn, beside the tile's.
    'SID_自動回復': "restores 5 HP at the start of its army's turn, beside a tile's healing",
    # 0x356c0c: before a level-up's rolls, eight random swaps among the growths of HP, Strength, Skill, Speed, Luck and Defense
    # (random(6) for each side of a swap); Resistance keeps its own.
    'SID_きまぐれ成長': ("at each level-up, the growths of HP, Strength, Skill, Speed, Luck and Defense are shuffled among themselves "
                    '(eight random swaps); Resistance keeps its own'),
    # A skill with no name, the Falchion's (Item.bin スキル2): 0x451ac0, from the strike routine (0x30cdfc), nullifies a strike (type 4)
    # when its target has SID_ドーマの眼光 (Duma's Eyeball spell) and its attacker doesn't have this.
    'SID_眼光封じ': "while Duma fights with Eyeball, everyone else's strikes against him are nullified; its wielder's land",
}
# Item.bin's フラグ 0x01: the shop's trade-in check (ReturnItemSelectMenuItem, 0x393b30) won't take it (the Royal Sword, the Falchion,
# the Golden Dagger, Beloved Zofia).
NO_TRADE_IN = 0x01
# Item.bin's フラグ 0x10000, the Grimoire Ring's alone: the enhanced Illusion summon (IID_強化イリュージョン, flag 0x8000: the Guru's
# Lemegeton, DLC) picks illusions with person flag 0x10 instead of 0x08 when the caster's equipped item has it (0x304314).
LEMEGETON = 0x10000
LEMEGETON_RULE = ("Its holder's Lemegeton (the Guru's spell, DLC) summons stronger illusions: Entombed, a Lich, a Deathgoyle, a Witch, a "
                  'Fiend and a White Dragon in place of the Revenants, Bonewalker, Gargoyle, Witch and Necrodragon')
# Job.bin's 武器 bit 0x08 (axes) is on three classes only, all foes': the Brigand, the Titan and Deimos.
AXE_CLASSES = {'JID_盗賊男', 'JID_タイタン', 'JID_デイモス'}
AXE_RULE = 'No class of yours can use axes: only Brigands, Titans and Deimos have them'

# A passive skill's bonuses count for the weapon kinds its 効果武器 marks (0x43021c: the skill's +0x1c row, for kind bit 1 << 種類).
KIND_BITS = {2: 'swords', 4: 'lances', 8: 'axes', 16: 'bows', 32: 'black magic', 64: 'white magic'}
BONUS = [('威力増減', 'Mt'), ('命中増減', 'Hit'), ('回避増減', 'Avo'), ('必殺増減', 'Crit'), ('射程増減', 'range')]


def bonus_text(s):
    """'Mt +5 for black magic' from a passive skill's own numbers, or None."""
    kinds = [w for bit, w in KIND_BITS.items() if s['効果武器'] & bit]
    parts = ['%s %+d' % (name, s[f]) for f, name in BONUS if s[f]]
    return f"{', '.join(parts)} for {' and '.join(kinds)}" if kinds and parts else None
STATS = [('HP+', 'hp'), ('力+', 'str'), ('技+', 'skl'), ('速さ+', 'spd'), ('運+', 'lck'), ('守備+', 'def'), ('魔防+', 'res'),
         ('移動+', 'mov')]


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower().replace("'", '').replace('ä', 'a')).strip('-')


def skill(sid):
    """A skill or combat art by id. Two shields name 'SID_G.物理半減' / 'SID_G.魔法半減', which no skill has (the table's are
    'SID_G物理半減' and 'SID_G魔法半減'): kept as the game has them, so those arts read as missing."""
    return skills().by_id.get(sid)


def art(sid):
    """A combat art: what it costs and changes (Skill.bin's 戦技 rows). Its 経験値 is the weapon mastery needed to learn it."""
    r = skill(sid)
    if r is None:
        return {'name': None, 'id': sid}
    out = {'name': say(r['名前'], 'Skill'), 'mastery': r['経験値'], 'hp': r['消費HP']}
    for key, field in (('mt', '威力増減'), ('hit', '命中増減'), ('avo', '回避増減'), ('crit', '必殺増減'), ('range', '射程増減')):
        if r[field]:
            out[key] = r[field]
    if r['回数'] > 1:
        out['strikes'] = r['回数']
    if r['攻撃率'] not in (0, 100):
        out['attack'] = r['攻撃率']
    # The battle's stats (0x2f0ca0, from the art in use, the battle unit's +0x18) add its 物理ダメージ減衰 to the user's Def and its
    # 魔法ダメージ減衰 to its Res (Mistdancer's 10). Its 物理ダメージ率 isn't read for an art: the program reads a damage rate only
    # from statuses (the shield arts' SID_G skills, 0x30bae8 and 0x2ef900) and from passive skills of flag 0x10000 (0x30d908), so the
    # Duelist Sword's 104 does nothing. A shield art (flag 0x10000) is a status of its own, read in the statuses' routine
    # (0x30bae8): its help text says it.
    if not r['スキルフラグ'] & 0x10000:
        if r['物理ダメージ減衰']:
            out['def'] = r['物理ダメージ減衰']
        if r['魔法ダメージ減衰']:
            out['res'] = r['魔法ダメージ減衰']
    eff = [t for bit, t in EFFECTIVE.items() if r['特効'] & bit]
    if eff:
        out['effective'] = eff
    # Its nearest reach where it's past a weapon's own (Skill.bin's 内射程: Thunderclap and Longearche only from 2 tiles), and its
    # magic flag (スキルフラグ 0x200, which sets the battle's: 0x2f071c), which puts the attack against the foe's Resistance.
    if r['内射程'] >= 2:
        out['minRange'] = r['内射程']
    if r['スキルフラグ'] & 0x200:
        out['magic'] = True
    out['effect'] = help_text(r)
    return out


def help_text(r):
    """A skill's help text on one line: a word broken at a line end ('cross-' / 'strike') is joined again."""
    return (say(r['ヘルプ'], 'Skill') or '').replace('-\n', '-').replace('- ', '').replace('\n', ' ')


def weapon(i, r):
    name = item_label(r['アイテム'])
    kind = KINDS.get(r['種類'])
    w = {'id': slug(name), 'name': name, 'romId': i, 'category': kind, 'rank': '', 'range': ''}
    lo, hi = r['内射程'], r['外射程']
    w['range'] = '' if not hi else str(lo) if lo == hi else '%d–%d' % (lo, hi)
    if kind not in ('Shield', 'Ring'):
        w.update(mt=r['威力'], hit=r['命中'], crit=r['必殺'])
    w['wt'] = r['重さ']
    lock = None
    if r['フラグ'] & ROYAL:
        lock = 'Alm only' if r['フラグ'] & NO_WOMEN else 'Celica only' if r['フラグ'] & WOMEN else 'Alm and Celica only'
    elif r['フラグ'] & (NO_WOMEN | WOMEN):
        lock = 'Not for women' if r['フラグ'] & NO_WOMEN else 'Women only'
    stats = {key: r[f] for f, key in STATS if r[f]}
    if r['回避']:
        stats['avo'] = r['回避']
    if r['必殺回避']:
        stats['ddg'] = r['必殺回避']
    if stats:
        w['stats'] = stats
    passive = [r[k] for k in ('スキル1', 'スキル2', 'スキル3', 'スキル4', 'スキル1#2', 'スキル2#2', 'スキル3#2', 'スキル4#2') if r[k]]
    effective, rules, named = [], [], []
    for sid in passive:
        s = skill(sid)
        if s is None:
            continue
        for bit, t in EFFECTIVE.items():
            if s['特効'] & bit and t not in effective:
                effective.append(t)
        label, help_ = say(s['名前'], 'Skill'), help_text(s)
        if not label and sid in SKILL_RULES:
            rules.append(SKILL_RULES[sid][0].upper() + SKILL_RULES[sid][1:] + '.')
        if label and not s['特効']:
            named.append(label)
            does = SKILL_RULES.get(sid) or bonus_text(s) or (help_ if help_ != label else None)
            rules.append(f'{label}: {does[0].upper()}{does[1:]}.' if does and not does.endswith('.') and sid in SKILL_RULES or bonus_text(s)
                         else f'{label}: {does}' if does else label)
    w['effective'] = effective
    if r['フラグ'] & LEMEGETON:
        rules.append(LEMEGETON_RULE + '.')
    if kind == 'Axe':
        rules.append(AXE_RULE + '.')
    w['rules'] = ([lock] if lock else []) + rules
    if r['フラグ'] & NO_TRADE_IN:
        w['noTradeIn'] = True
    arts = [art(r[k]) for k in ('戦技1', '戦技2', '戦技3', '戦技4') if r[k]]
    if arts:
        w['arts'] = arts
    if r['練成']:
        rows = forge(r['練成'])
        w['markValue'] = {'silver': rows[0]['silver'], 'gold': rows[0]['gold']}
        if len(rows) > 1:
            w['forge'] = rows[1:]
    if r['進化']:
        w['evolve'] = [dict(e, into=item_name(e['into'])) for e in evolve(r['進化'])]
    return w


def dlc_weapon(name, d):
    """A DLC weapon (scripts/fe15_dlc.py, Fire Emblem Wiki's): its stars' costs are the differences between the wiki's worths, their
    bonuses the differences from the base; its arts' numbers are the cartridge's own (Skill.bin, by English name), each checked
    against the SP the wiki gives."""
    w = {'id': slug(name), 'name': name, 'category': d['category'], 'rank': '', 'range': d['range']}
    if 'base' in d:
        mt, wt, hit, crit = d['base']
        w.update(mt=mt, hit=hit, crit=crit, wt=wt)
    else:
        w['wt'] = d['wt']
    if d.get('stats'):
        w['stats'] = d['stats']
    by_name = {say(r['名前'], 'Skill'): r['_id'] for r in skills().rows}
    effective, rules = [], []
    for label in d.get('passive', []):
        s = skill(by_name[label])
        effective += [t for bit, t in EFFECTIVE.items() if s['特効'] & bit and t not in effective]
        if not s['特効']:
            rules.append(label)
    w['effective'], w['rules'] = effective, rules
    arts = []
    for label, sp in d['arts']:
        a = DLC.NEW_ARTS.get(label) or art(by_name[label])
        assert a['mastery'] == sp, (name, label, a['mastery'], sp)
        arts.append(a)
    w['arts'] = arts
    w['markValue'] = {'silver': d['worth'][0], 'gold': d['worth'][1]}
    stars, before = [], d['worth']
    for smt, swt, shit, scrit, worth in d.get('stars', []):
        stars.append({'silver': worth[0] - before[0], 'gold': worth[1] - before[1], 'mt': smt - mt, 'wt': swt - wt, 'hit': shit - hit,
                      'crit': scrit - crit})
        before = worth
    if stars:
        w['forge'] = stars
    w['dlc'] = True
    return w


STAT_KEYS = ['hp', 'str', 'skl', 'spd', 'lck', 'def', 'res', 'mov']
STAT_LABEL = {'hp': 'HP', 'str': 'Atk', 'skl': 'Skill', 'spd': 'Spd', 'lck': 'Lck', 'def': 'Def', 'res': 'Res', 'mov': 'Mov'}


def tuning():
    """params.bin's float tuning values (kind 'F'), by name."""
    b = load('params.bin.lz')
    return {name: struct.unpack_from('<f', b.d, 0x20 + o + 8)[0] for o, name in b.labels if b.u32(o + 4) == ord('F')}


def fatigue_text(n):
    """A provision's fatigue recovery: its 疲労回復 times the eater's liking for its 好み属性 (0x44d9dc, by Person.bin's likes, 0x4589b0):
    params.bin's 疲労回復率 for a dislike, the usual, a like and a love. Its EXP (経験取得率) and HP (ＨＰ回復率) rates are 1.0 for all four."""
    p = tuning()
    assert all(p[f'{k}({x})'] == 1.0 for k in ('経験取得率', 'ＨＰ回復率') for x in ('苦手', '普通', '好き', '大好'))
    rate = [p[f'疲労回復率({x})'] for x in ('苦手', '普通', '好き', '大好')]
    assert rate[1] == 1.0, rate
    amounts = [f'{n * r:g}' for r in rate]
    return (f'recovers {n} fatigue ({amounts[0]} for a unit who dislikes it, {amounts[2]} for one who likes it, {amounts[3]} for one '
            'who loves it)')


def signed(n):
    return f'+{n}' if n > 0 else f'−{-n}'


def tab_item(i, r):
    """An item of the Items tab (fe15_data.on_items_tab), what it does read from the code:
    - used (the provisions, kind 11, and the Boots): its second stat set is added to the unit's gained points for good, held between 0
      and 255 and Mov at 2 (0x356968), and a stat never shows past its maximum (0x45195c); its 経験成長 is EXP, its 疲労回復 fatigue
      (both times the eater's liking, 0x44d77c and 0x44d9dc). The use check (0x44e9c4) lets a provision always be eaten, and anything
      else only while it would do something: the Boots while the unit's Mov bonus is under 2.
    - held (a keepsake: kind 8 with a first-set stat): that set counts while it's the unit's equipped item, as a ring's does."""
    name = item_label(r['アイテム'])
    first = {k: r[f] for f, k in zip(STAT_FIELDS, STAT_KEYS) if r[f]}
    gain = {k: r[f + '#2'] for f, k in zip(STAT_FIELDS, STAT_KEYS) if r[f + '#2']}
    w = {'id': slug(name), 'name': name, 'romId': i, 'rank': '', 'range': '', 'rules': []}
    if gain or r['経験成長']:
        w.update(category='Stat booster', uses=1)
        does = [f"raises its user's {STAT_LABEL[k]} by {n} for good" for k, n in gain.items()]
        if r['経験成長']:
            does.append(f"gives its user {r['経験成長']} EXP")
        if r['種類'] == 11:
            does.append(fatigue_text(r['疲労回復']))
            if gain:
                w['rules'].append('Usable with the stat already at its maximum too (a provision can always be eaten), though the '
                                  'stat never shows past it')
        effect = ', and '.join(does)
        if gain.get('mov'):
            effect += '; a unit can use two at most (its Mov bonus is held at 2)'
        w['effect'] = effect[0].upper() + effect[1:] + '.'
    else:
        w.update(category='Held item', uses=None, stats=first)
    if name in DLC.SPOTPASS:
        w['rules'].append(f"Mila's Bounty {DLC.SPOTPASS[name]}, a free chapter sent by SpotPass, gave one; SpotPass closed on April 8, "
                          "2024, so it can't be had that way now")
    return w


def dlc_item(name, growths):
    """A DLC item (scripts/fe15_dlc.py, Fire Emblem Wiki's): the growths it adds while equipped."""
    w = {'id': slug(name), 'name': name, 'category': 'Held item', 'rank': '', 'range': '', 'uses': None,
         'effect': 'Growths while equipped: ' + ', '.join(f'{STAT_LABEL[k]} {signed(n)}%' for k, n in growths.items()) + '.',
         'rules': []}
    if name in DLC.SPOTPASS:
        w['rules'].append(f"Mila's Bounty {DLC.SPOTPASS[name]}, a free chapter sent by SpotPass, gave one; SpotPass closed on April 8, "
                          "2024, so it can't be had that way now")
    return w


def write_items():
    out = [tab_item(i, r) for i, r in enumerate(items().rows) if on_items_tab(r)]
    out += [dlc_item(name, g) for name, g in DLC.DLC_ITEMS.items()]
    assert len({w['name'] for w in out}) == len(out)
    body = ',\n'.join('  ' + json.dumps(w, ensure_ascii=False) for w in out)
    with open(ITEMS_OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write("import type { ChapterWeapon } from '../../components/ChapterWeapons'\n\n/*\n * GENERATED by scripts/build-fe15-items.py"
                " from Echoes' own item table (Data/Item.bin) and the code that uses each item, and the DLC's\n * items from Fire Emblem"
                " Wiki (scripts/fe15_dlc.py). Do not edit by hand.\n */\nexport const FE15_ITEMS: ChapterWeapon[] = [\n" + body + ',\n]\n')
    print(len(out), 'items')


def main():
    from fe15_data import jobs
    assert {r['兵種'] for r in jobs().rows if r['武器'] & 0x08} == AXE_CLASSES
    out, seen = [], {}
    for i, r in enumerate(items().rows):
        kind = KINDS.get(r['種類'])
        # The monsters' claws, fangs and breath are their classes' own weapons too (flag 0x02), but they're what foes fight with.
        if kind not in LISTED or (r['フラグ'] & NOT_AN_ITEM and kind != 'Monster') or not r['名前']:
            continue
        w = weapon(i, r)
        if w['category'] == 'Monster':
            w['foeOnly'] = True
        # Each Rusted copy is its own entry (fe15_data.item_label names it by what it becomes).
        assert w['name'] not in seen, w['name']
        seen[w['name']] = w
        out.append(w)
    # The DLC's weapons, which the user's files don't have (Fire Emblem Wiki's).
    for name, d in DLC.WEAPONS.items():
        assert name not in seen, name
        out.append(dlc_weapon(name, d))
    body = ',\n'.join('  ' + json.dumps(w, ensure_ascii=False) for w in out)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write("import type { Fe15Weapon } from './fe15Types'\n\n/*\n * GENERATED by scripts/build-fe15-items.py from Echoes' own item"
                " and skill tables (Data/Item.bin, Data/Skill.bin), named from\n * its English text, and the DLC's weapons from Fire"
                " Emblem Wiki (scripts/fe15_dlc.py). Do not edit by hand.\n */\n"
                'export const FE15_WEAPONS: Fe15Weapon[] = [\n' + body + ',\n]\n')
    print(len(out), 'weapons')
    write_items()


if __name__ == '__main__':
    main()
