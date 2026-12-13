"""
Builds src/data/maps/gameChapters.ts from the game's text and terrain scripts: each chapter's title,
location and victory rule, its objective tiles (seize / defend / escape), what every chest and village
gives, and the in-game description of its Dragon Veins.

Needs the dumped game files in data-raw/fates/romfs/ (git-ignored). Run:
    python scripts/build-fates-chapters.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fates_cmb import Script  # noqa: E402
from fates_maps import GRIND, MAPS, PACK, PARALOGUE_ROUTES, ROOT, find_script, terrain, terrain_script, text_for  # noqa: E402
from fates_terrain import read as read_terrain  # noqa: E402

OUT = os.path.join(ROOT, 'src', 'data', 'maps', 'gameChapters.ts')
VILLAGE, SEIZE, DEFEND, CHEST = 1, 3, 4, 10
ESCAPE = (5, 7, 8)


def clean(s):
    """Game text -> plain English: Corrin's name for $Nu, no layout codes or line breaks."""
    return ' '.join(s.replace('$Nu', 'Corrin').replace('$a', '').split())


# A village whose item is ev::ItemGetRandom(0, 0, seed): the program's ally-gift picker (0x3a8b2c, then 0x430e5c with kind 0), the
# same draw as My Castle's allies make (Ballistician Blitz's village).
RANDOM_GIFT = "A random item from My Castle's ally gifts"
# A chest whose item comes from one of the script's prize tables (functions that list IIDs and nothing else), picked at random
# (Museum Melee's five chests).
RANDOM_PRIZE = 'A random prize'


def gains(s, h, item):
    """What a chest or village handler hands over: item names and gold, in script order."""
    ins = s.disasm(h)
    out = []
    for k, (_, n, a) in enumerate(ins):
        if n != 'call':
            continue
        if a.startswith('ev::ItemGetRandom/'):
            out.append(RANDOM_GIFT)
        elif a.startswith('ev::ItemGain') and k and ins[k - 1][1] == 'gvar':
            out.append(RANDOM_PRIZE)
        elif a.startswith('ev::ItemGain') and k and ins[k - 1][1] == 'str':
            out.append(item(ins[k - 1][2].strip("'")))
        elif a.startswith('ev::GoldGain') and k and ins[k - 1][1] == 'int':
            out.append(f'{ins[k - 1][2]:,} Gold')
    calls = {a.split('/')[0] for _, n, a in ins if n == 'call'}
    return list(dict.fromkeys(out)), calls


# A handler's kind (its low byte) says when it runs: the chapter's opening (0x07 its load, 0x08 before the battle, 0x0c its opening
# scene), the battle (0x10 / 0x13 a turn, 0x14 an area, 0x17 a talk), or its end (0x0d the win, 0x0f the closing scene). A function
# (0x00) runs when the handler that calls it (gvar) does.
OPENING_KINDS = (0x07, 0x08, 0x0c)
TALK_KIND = 0x17
# Calls that hand an item to the player: into a unit's items or the convoy, with the item-got message (ItemGain), without its sound, or
# the message alone after ItemReplaceForYatonokami turns Corrin's Yato into its next form. ItemGainSilent and UnitItemAddDirect only set
# a unit's gear (a foe's keys in Paralogue 22's opening), so they count only for the player's own unit (UnitGetPlayer: Corrin's Ganglari
# in Chapter 2's opening) or a unit SCRIPT_GIFTS names.
GIFT_CALLS = ('ev::ItemGain/', 'ev::ItemGainNoSound/', 'ev::ItemGainMessageOnlyNoSound/')
SILENT_CALLS = ('ev::ItemGainSilent/', 'ev::UnitItemAddDirect/')
# What a gift waits on, read from its handler's own checks: (chapter code, handler) -> {iid: condition} ('' for none), or a text for
# the line in place of the default. Keyed by the app's map id (the DLC maps' scripts are all E000.cmb). Each checked by hand in the disassembly (the second audit, 2026-12-13).
SCRIPT_GIFTS = {
    # Conquest 16's closing scene asks 'Kill Shura?' (MID_B016_ED1_YN): Yes runs handler 19's Boots, No hands Shura over.
    ('fe14c-16', 19): {'IID_ブーツ': 'if you choose to kill Shura'},
    # Conquest 17's win sets サイゾウ生存 if Saizo (green) is alive, and the closing scene gives the Speedwing on it.
    ('fe14c-17', 22): {'IID_はやての羽': 'if Saizo survives'},
    # Revelation 24's win: the vault's Boots, Master Seal and 10,000 gold unless 発見 is set (an area, a foe able to attack, the doors'
    # battles): 'Since the enemy didn't know we were coming, they didn't secure the items' (MID_C024_EV_SUCCESS).
    ('fe14r-24', 55): {'IID_ブーツ': "if the enemy never discovers your army", 'IID_マスタープルフ': "if the enemy never discovers your army"},
    # Paralogue 4's closing scene, by the green units defeated (緑軍死亡数): under 2 a Friendship Seal and a Talisman, under 4 the Talisman.
    ('fe14-x4', 14): {'IID_バディプルフ': 'if no more than one green unit is defeated', 'IID_魔よけ': 'if no more than three green units are defeated'},
    # Paralogue 5's, by the villagers defeated (市民死亡数): under 2 a Partner Seal and an Energy Drop, under 4 the Energy Drop.
    ('fe14-x5', 17): {'IID_マリッジプルフ': 'if no more than one villager is defeated', 'IID_力のしずく': 'if no more than three villagers are defeated'},
    # Paralogue 20's: Missiletainn to Ophelia, or to the convoy if she isn't alive.
    ('fe14-x20', 11): "Given to Ophelia at the end of the chapter (or to the convoy, if she isn't alive)",
    # Paralogue 21's, by the green units alive (緑軍生存人数): 4 or more a Dracoshield, Physic and Friendship Seal, 3 the last two, 2 the
    # Seal, 1 a Mend, none a Vulnerary.
    ('fe14-x21', 17): {'IID_竜の盾': 'if 4 or more green units survive', 'IID_リブロー': 'if 3 or more green units survive',
                   'IID_バディプルフ': 'if 2 or more green units survive', 'IID_リライブ': 'if exactly one green unit survives',
                   'IID_傷薬': 'if no green unit survives'},
    # Royal Royale's win, by the team fought (チーム): a stat booster the first time each team is beaten (ContentsGetFlag 256 + team),
    # and a Dread Scroll for each Hoshidan team or an Ebon Wing for each Nohrian one every time.
    ('fe14-dlc-6d', 7): {'IID_力のしずく': "the first time Ryoma's team is beaten", 'IID_はやての羽': "the first time Hinoka's team is beaten",
                  'IID_秘伝の書': "the first time Takumi's team is beaten", 'IID_天使の衣': "the first time Sakura's team is beaten",
                  'IID_竜の盾': "the first time Xander's team is beaten", 'IID_魔よけ': "the first time Camilla's team is beaten",
                  'IID_精霊の粉': "the first time Leo's team is beaten", 'IID_女神の像': "the first time Elise's team is beaten",
                  'IID_魔戦士の巻物': "each time a Hoshidan team (Ryoma's, Hinoka's, Takumi's or Sakura's) is beaten",
                  'IID_黒天馬の翼': "each time a Nohrian team (Xander's, Camilla's, Leo's or Elise's) is beaten"},
    # Before Awakening's closing scene: the brands the first time it's won with no green unit defeated (緑軍死亡, ContentsGetFlag 264),
    # the Pebble every time.
    ('fe14-dlc-40', 32): {'IID_聖痕の紋章': 'the first time it is won with no green unit defeated',
                   'IID_英雄王の紋章': 'the first time it is won with no green unit defeated', 'IID_小石': ''},
    ('fe14-dlc-40', 33): {'IID_小石': ''},
    # Anna on the Run's opening gives Anna an Arms Scroll: she brings it when she joins at the end.
    ('fe14-dlc-74', 78): ('Carried by Anna when she joins', True),
}


def script_gifts(map_id, path, text, item):
    """What a chapter's script hands to the player outside its chests and villages: [{item, how, later}], later when it comes during
    the battle or at its end (then it's yours from the next chapter)."""
    s = Script(path)
    handlers = {h['index']: h for h in s.handlers()}
    ins_of = {}
    for i, h in handlers.items():
        try:
            ins_of[i] = s.disasm(h)
        except (ValueError, IndexError):
            ins_of[i] = []  # a handler whose code runs past the string table (Conquest 25's first): no calls read

    def kind_of(i, seen=()):
        """The kind a handler runs as: its own, or a function's first caller's."""
        k = handlers[i]['kind'] & 0xff
        if k or i in seen:
            return k
        for j, ins in ins_of.items():
            if any(n == 'gvar' and int(a, 16) == i for _, n, a in ins):
                return kind_of(j, (*seen, i))
        return k

    def name(pid):
        # A chapter's own record of a person ('PID_A004_ヒノカ') goes by the person's name (MPID_ヒノカ).
        return 'Corrin' if pid.startswith('PID_プレイヤー') else text.get('M' + pid) or text.get('MPID_' + pid.split('_')[-1], pid)

    def item_arg(ins, k):
        """The item a call at k hands over: the IID pushed for it, else the one the handler set into a local before (Vanguard Dawn's)."""
        near = next((x[2] for x in reversed(ins[max(0, k - 3):k]) if x[1] == 'str'), None)
        if near and near.strip("'").startswith('IID_'):
            return near.strip("'")
        if any(x[1] == 'var' for x in ins[max(0, k - 3):k]):
            return next((x[2].strip("'") for x in reversed(ins[:k]) if x[1] == 'str' and x[2].strip("'").startswith('IID_')), None)
        return None

    # A function that hands over the item its caller passes (Before Awakening's E006_アイテム入手): each call's IID, as the caller's.
    passed = {i for i, ins in ins_of.items() if not handlers[i]['kind'] & 0xff
              and any(n == 'call' and a.startswith(GIFT_CALLS) and not item_arg(ins, k) for k, (_, n, a) in enumerate(ins))}
    out = []
    for i, ins in ins_of.items():
        units = {}  # local -> how the script got the unit ('player', or a PID)
        for k, (_, n, a) in enumerate(ins):
            if n == 'gvar' and int(a, 16) in passed and k and ins[k - 1][1] == 'str':
                ins = [*ins[:k], (0, 'call', 'ev::ItemGain/2'), *ins[k + 1:]]
                n, a = 'call', 'ev::ItemGain/2'
            if n == 'call' and a in ('ev::UnitGetPlayer/0',) and k + 1 < len(ins) and ins[k + 1][1] == 'assign' and k and ins[k - 1][1] == 'load':
                units[ins[k - 1][2]] = 'player'
            if n != 'call' or not (a.startswith(GIFT_CALLS) or a.startswith(SILENT_CALLS)):
                continue
            iid = item_arg(ins, k)
            if not iid:
                continue
            rule = SCRIPT_GIFTS.get((map_id, i))
            if a.startswith(SILENT_CALLS):
                target = next((x[2] for x in reversed(ins[max(0, k - 4):k]) if x[1] == 'var'), None)
                if units.get(target) != 'player' and not isinstance(rule, (str, tuple)):
                    continue
            kind = kind_of(i)
            later = kind not in OPENING_KINDS
            if isinstance(rule, tuple):
                how, later = rule
            elif isinstance(rule, str):
                how = rule
            elif any(x[1] == 'call' and x[2].startswith('ev::ItemReplaceForYatonokami/') for x in ins):
                how = "Corrin's Yato becomes it " + ('at the end of the chapter' if later else "in the chapter's opening")
            else:
                cond = (rule or {}).get(iid, '')
                if kind == TALK_KIND:
                    h = handlers[i]
                    how = f"Given when {name(s.string(h['args'][0]))} talks to {name(s.string(h['args'][2]))}"
                elif not later:
                    how = "Given in the chapter's opening"
                else:
                    how = 'Given at the end of the chapter'
                how += f', {cond}' if cond else ''
            g = {'item': item(iid), 'how': how, 'later': later}
            if g not in out:
                out.append(g)
    return out


def main():
    def item(iid):
        name = text.get('M' + iid, iid)
        # Two items the game gives one name get a suffix (see build-fates-items.py): the true Ganglari, Kiragi's bronze Fujin Yumi.
        name += ' (reward)' if '真ガングレリ' in iid else ' (Bronze form)' if '（青銅）' in iid else ''
        # Gold-bag items ('5000G') read the way the rest of the app writes gold.
        return f'{int(name[:-1]):,} Gold' if name[:-1].isdigit() and name.endswith('G') else name

    result = {}
    for map_id, (code, route, chapter) in MAPS.items():
        pack = PACK.get(map_id)
        text = text_for(pack)
        t = read_terrain(terrain(code, pack))
        H = t['h'] - 2
        objectives, objects = {}, []
        path = terrain_script(code, pack)
        s = Script(path) if path else None
        # The prize tables a random chest draws from: every IID of the terrain script's functions that only list items.
        prizes = []
        for h in (s.handlers() if s else []):
            if h['kind'] & 0xff:
                continue
            ins = s.disasm(h)
            if ins and not any(n == 'call' for _, n, _ in ins):
                prizes += [item(a.strip("'")) for _, n, a in ins if n == 'str' and a.strip("'").startswith('IID_')]
        for h in (s.handlers() if s else []):
            a = h['args']
            if len(a) < 5 or max(a[:4]) > 60:
                continue
            x, y, w, hh, kind = a[:5]
            tiles = [(x + i, H + 1 - (y + j)) for j in range(hh) for i in range(w)]
            if kind == SEIZE:
                objectives.setdefault('seize', []).extend(tiles)
            elif kind == DEFEND:
                objectives.setdefault('defend', []).extend(tiles)
            elif kind in ESCAPE:
                objectives.setdefault('escape', []).extend(tiles)
            elif kind in (CHEST, VILLAGE):
                got, calls = gains(s, h, item)
                if kind == CHEST:
                    objects.append({'type': 'chest', 'tile': tiles[0], 'contents': ' or '.join(got) or 'Nothing'})
                else:
                    extra = 'Visiting it brings enemy reinforcements.' if 'ev::Dispos' in calls else ''
                    objects.append({'type': 'village', 'tile': tiles[0], 'reward': ' or '.join(got), **({'note': extra} if extra else {})})
        main_script = find_script(code, pack)
        gifts = script_gifts(map_id, main_script, text, item) if main_script else []
        title = text.get(f'MCID_{code}', code)
        rule = clean(text.get(f'MCID_RULE_{code}_TELOP') or text.get(f'MCID_RULE_{code}', ''))
        vein = text.get(f'MCID_DRAGONLINE_H_{code}')
        vein_normal = text.get(f'MCID_DRAGONLINE_H_{code}_NORMAL')
        result[map_id] = {
            **({'availableIn': PARALOGUE_ROUTES[chapter]} if route == 'Paralogue' else {}),
            **({'grind': True} if map_id in GRIND else {}),
            'code': code, 'route': route, 'chapter': chapter, 'prefix': text.get(f'MCID_{code}_PREFIX', ''), 'title': title, 'location': text.get(f'MCID_T_{code}', ''), 'rule': rule,
            'objectives': objectives, 'objects': objects, 'gifts': gifts,
            **({'prizes': list(dict.fromkeys(prizes))} if any(RANDOM_PRIZE in o.get('contents', '') for o in objects) else {}),
            **({'veinEffect': clean(vein)} if vein else {}),
            **({'veinEffectNormal': clean(vein_normal)} if vein_normal else {}),
        }

    # The amiibo Hero Battles open through their hero's amiibo (Scripts/amiibo/AMB_Marth.cmb...): the script's talks run in
    # order, one of them calls ChapterAppear with the battle's chapter, and the next recruits the hero once it's cleared
    # (CardEntry with the hero's PID).
    amiibo = os.path.join(ROOT, 'data-raw', 'fates', 'romfs', 'Scripts', 'amiibo')
    text = text_for(None)
    for fn in sorted(os.listdir(amiibo)) if os.path.isdir(amiibo) else []:
        sc = Script(os.path.join(amiibo, fn))
        talks = [sc.disasm(h) for h in sc.handlers()]
        hero = next((ins[k - 1][2].strip("'") for ins in talks for k, (_, op, a) in enumerate(ins)
                     if op == 'call' and a.startswith('ev::CardEntry') and ins[k - 1][1] == 'str'), None)
        for n, ins in enumerate(talks):
            for k, (_, op, a) in enumerate(ins):
                if op == 'call' and a.startswith('ev::ChapterAppear') and ins[k - 1][1] == 'str':
                    code = ins[k - 1][2].strip("'").removeprefix('CID_')
                    map_id = next((m for m, (c, _, _) in MAPS.items() if c == code), None)
                    if map_id and hero:
                        result[map_id]['amiibo'] = {'hero': text.get('M' + hero, hero), 'talk': n + 1}
    assert all('amiibo' in c for m, c in result.items() if c['prefix'] == 'Hero Battle'), 'a Hero Battle without its amiibo'

    def tiles(ts):
        return '[' + ', '.join(f'[{x}, {y}]' for x, y in ts) + ']'

    lines = [
        "import type { ChapterMap, Tile } from './types'",
        '',
        '/*',
        " * GENERATED by scripts/build-fates-chapters.py from the game's text and terrain scripts.",
        ' * Do not edit by hand: fix the generator, or put notes on the map itself.',
        ' */',
        'export interface GameChapter {',
        '  code: string',
        "  route: ChapterMap['route']",
        '  /** 28 for the Endgame. */',
        '  chapter: number',
        "  /** The game's heading for it: 'Chapter 7', 'Paralogue 3', 'Xenologue', 'Heirs of Fate', 'Hero Battle'. */",
        '  prefix: string',
        "  /** A DLC grind map: spawns grow with how many enemies you defeat, so there's no set timing. */",
        '  grind?: true',
        '  /** Paralogues only: the routes that can reach it. */',
        "  availableIn?: ('Birthright' | 'Conquest' | 'Revelation')[]",
        '  title: string',
        '  location: string',
        "  /** The victory rule as the game words it (e.g. 'Defeat the boss'). */",
        '  rule: string',
        '  objectives: Partial<Record<"seize" | "defend" | "escape", Tile[]>>',
        '  objects: (',
        "    | { type: 'chest'; tile: Tile; contents: string }",
        "    | { type: 'village'; tile: Tile; reward: string; note?: string }",
        '  )[]',
        "  /** What the chapter's script hands over outside its chests and villages (a closing scene's reward, a talk's gift, the Yato's",
        "   * forms), in words; `later` when it comes during the battle or at its end, so it's yours from the next chapter. */",
        '  gifts: { item: string; how: string; later: boolean }[]',
        "  /** What a chest holding 'A random prize' can give: its script's prize tables (Museum Melee's). */",
        '  prizes?: string[]',
        "  /** The game's own description of the chapter's Dragon Veins. */",
        '  veinEffect?: string',
        '  /** The same on Normal (Phoenix / Casual), where it differs. */',
        '  veinEffectNormal?: string',
        "  /** An amiibo Hero Battle: the hero whose amiibo opens it, and which talk with them in My Castle offers it. */",
        '  amiibo?: { hero: string; talk: number }',
        '}',
        '',
        'export const GAME_CHAPTERS: Record<string, GameChapter> = {',
    ]
    for map_id, c in result.items():
        lines.append(f"  '{map_id}': {{")
        lines.append(f"    code: '{c['code']}',")
        lines.append(f"    route: '{c['route']}',")
        lines.append(f"    chapter: {c['chapter']},")
        lines.append(f"    prefix: {json.dumps(c['prefix'])},")
        if c.get('grind'):
            lines.append('    grind: true,')
        if 'availableIn' in c:
            lines.append(f"    availableIn: {json.dumps(c['availableIn'])},")
        lines.append(f"    title: {json.dumps(c['title'])},")
        lines.append(f"    location: {json.dumps(c['location'])},")
        lines.append(f"    rule: {json.dumps(c['rule'])},")
        lines.append('    objectives: { ' + ', '.join(f'{k}: {tiles(v)}' for k, v in c['objectives'].items()) + ' },')
        lines.append('    objects: [')
        for o in c['objects']:
            tile = f"[{o['tile'][0]}, {o['tile'][1]}]"
            if o['type'] == 'chest':
                lines.append(f"      {{ type: 'chest', tile: {tile}, contents: {json.dumps(o['contents'])} }},")
            else:
                note = f", note: {json.dumps(o['note'])}" if 'note' in o else ''
                lines.append(f"      {{ type: 'village', tile: {tile}, reward: {json.dumps(o['reward'])}{note} }},")
        lines.append('    ],')
        lines.append('    gifts: [' + ', '.join(f"{{ item: {json.dumps(g['item'], ensure_ascii=False)}, how: {json.dumps(g['how'], ensure_ascii=False)}, "
                                              f"later: {'true' if g['later'] else 'false'} }}" for g in c['gifts']) + '],')
        if 'prizes' in c:
            lines.append(f"    prizes: {json.dumps(c['prizes'], ensure_ascii=False)},")
        if 'amiibo' in c:
            lines.append(f"    amiibo: {{ hero: {json.dumps(c['amiibo']['hero'])}, talk: {c['amiibo']['talk']} }},")
        for k in ('veinEffect', 'veinEffectNormal'):
            if k in c:
                lines.append(f'    {k}: {json.dumps(c[k])},')
        lines.append('  },')
    lines.append('}')
    open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
