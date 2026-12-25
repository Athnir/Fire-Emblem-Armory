# Raw Fates map data

Pre-processed source data for maps that haven't been built into `src/data/maps/` yet, so building
them later means reading these files instead of re-scraping. Nothing here is shipped in the app.

Sources: the [Fire Emblem Wiki](https://fireemblemwiki.org/) chapter pages and its
[Fates minimaps](https://fireemblemwiki.org/wiki/Category:Fates_maps) (6 px per tile). No images are
stored, only data derived from them.

## `<route>/wiki/<NN>-<Page>.json`

Condensed from each chapter page:

- `victory`, `defeat`, `dims` ([width, height]), `items` (where each item comes from), `vein` (the
  Dragon Vein section, coordinates as the wiki writes them: **rows counted from the top**, so convert
  with `y = height + 1 - row`), `joins` (characters joining or recruitable).
- `initial[difficulty]`: `total` starting enemies (pairs count as two), `faction` (the generic
  enemies' name), and `rows`: only the entries that matter for a map — named units, item droppers
  (`drops`) and pair / position notes ("Stands on a throne", "Paired up together"...). Generic
  enemies without any of those aren't listed individually.
- `reinforcements[difficulty]`: how many arrive. `other`: NPC / allied units.

## `<route>/minimap/<NN>.json`

Read off the minimaps in the browser with the helpers in `scripts/minimap-tools.js`:

- `difficulty[d].red`: `"x,y": pixels` for every tile with an enemy dot (bottom-left is 1,1).
  4 = one unit, 8 = a pair-up; other counts are usually the boss glow bleeding onto a tile.
  `blue` = player starting tiles, `green` = allied NPCs, `glow` = boss-glow centres.
  A difficulty missing from the file uses the next easier one's image (no separate image exists).
- `changes[variant].tiles`: tiles that differ between the normal image and an after-vein (`dv`),
  bridge or traps image.
- `guess`: a first-pass terrain letter per tile (top row first; legend in the file of chapter 13).
  It's a starting point only: every map is checked by eye against its minimap when it's built.

`python scripts/check-raw-maps.py` checks every file parses, sizes match, and each census adds up to
the wiki's enemy total.

## Status

- Conquest 13–27 and Endgame: wiki + minimap data done (2026-10-08); first-pass build in
  `src/data/maps/conquestLate.ts` (2026-10-09), still to be gone over map by map.
- Built into the app: shared chapters (Prologue–5) and all of Conquest (6–Endgame).

## `romfs/` (not in git)

Files dumped from your own copy of the game (cartridge romfs via GodMode9, plus the route and DLC
`.app` files from an emulator's SD folder). They're never committed; only data derived from them is.
Readers in `scripts/`:

- `fates_lz.py`: decompresses `.lz` files (0x13 header + LZ11).
- `ncch_romfs.py`: lists / extracts the romfs of a decrypted `.app`.
- `fates_terrain.py`, `fates_dispos.py`, `fates_text.py`, `fates_tricks.py`, `fates_movecost.py`:
  terrain grids, unit placements, English text, map gimmicks (Dragon Veins) and movement costs.
- `build-fates-terrain.py`: writes `src/data/maps/gameTerrain.ts` (grids, per-map terrain stats and
  each vein's tiles and patch). Prefixes: A = Birthright, B = Conquest, C = Revelation, 000-006 =
  shared chapters, X = paralogues, E = DLC (inside the DLC `.app` files).
- `build-fates-items.py`: writes `src/data/weapons/gameItems.ts` from the item table in
  `GameData.bin` (104-byte records) and each DLC item's own file. The weapon list is tested
  against it: Mt, Hit, Crit, Avoid, Dodge, range, rank, prices, uses, and what each weapon is
  effective against (a bitmask: 1 fliers, 2 dragons, 4 beasts, 8 armour, 16 monsters; weapon-type
  targets come from the item's description).

## The hit roll (`code.bin`)

- `0x3a35a0` takes the displayed hit: up to 50 it's hit x 100; above, the angle (hit - 50) x 180 x 0.02 x 256/360 in single precision,
  its sine from a 256-step table with a slope per step (`0x117cf8`, the table at `0x6452e0`), and hit x 100 + 40/3 x hit x sine,
  truncated. It hits when one draw of 0-9999 (`0x44ae10`) is below that. The strike routine calls it for hit (`0x363848`) and rolls
  crit with one draw of 0-99 (`0x3637f0`). Replayed step by step with the table, it gives what the app's `hybrid-fates` gives at every
  displayed hit 0-100.

## The weapon triangle and weapon rank bonuses (`scripts/build-triangles.py` -> `src/data/weapons/fatesTriangle.ts`)

Both tables are in `GameData.bin`, found from the program code. The code was read from a memory dump of the running game (Azahar), so
its addresses are noted here but not re-read by the script:
- The header's word at +0x3c points to the rank thresholds (251, 161, 96, 51, 21, 1: weapon experience for S down to E;
  `0x5090bc` turns experience into a rank index, 0 = S).
- +0x40 points to the rank bonuses: 8 weapon types (sword, lance, axe, dagger, bow, tome, staff, stone; each Hoshidan type counts as
  its pair) x 6 ranks from S down x 2 signed bytes. The attack routine (0x5341a0) adds the first byte and the hit routine
  (0x532ddc: weapon Hit + (3 x Skl + Lck) / 2) adds the second. For staves, the healing routine adds the first and the staff's hit
  the second. Both routines skip it when the unit is at a triangle disadvantage.
- +0x44 points to the triangle's worth by rank (S 2 Atk / 20 Hit, A 1/15, B 1/10, C 0/10, D 0/5, E 0/5), followed by an 8 x 8
  matrix of +1 / -1 / 0 (attacking type x 8 + defending type, read at 0x347abc). Swords and tomes beat axes and bows; axes and bows
  beat lances and daggers; lances and daggers beat swords and tomes. Staves and stones are outside it.
- 0x347a68 stores the matrix value per side. A weapon with the item skill `ISID_3すくみ反転` (the "Reverses the weapon triangle"
  weapons) makes it -1 for its side and flips the other's; a negative result is doubled, so one reaver gives -2 / +2 and two cancel.
- 0x3499e0 (attack) and 0x3490a4 (hit): the value x the table's attack or hit for the rank of the advantaged side's weapon (the unit's
  own when the value is positive, the foe's when negative).

## Weapon effects checked in the game

The weapon texts are Serenes Forest's, set against the game's own descriptions; where the two differ or the game says too little,
the user checked in the game (2026-10-31):
- The Bronze Axe can't crit: its record has the no-crit flag (ISID_必殺奥義禁止, flag bit 27: 0x347de8 sets the crit rate to 0), as
  the forecast shows. What this note once read as that flag (+0x40 bit 0) is the forge class, which table the Smithy's Mt, Hit and
  Crit getters read (0x53b4cc, 0x53b2bc, 0x53ad80): 0 the crit weapons', 1 the others'. The Bronze Axe alone has class 0 with no
  crits, so it forges on the crit table (+7: Hit 100, Crit +15 that never applies) (the second audit, 2026-12-13).
- The record's 64 flag bits are named in GameData.bin itself, by its ISID_ labels in order (`scripts/fates_items.py`): no follow-up
  (ISID_追撃禁止) and magic damage (ISID_魔法武器: Anankos's Mt 20 Dragon Breath, not the 1-3 one or the Dark Breath) are read for
  the foe-only weapons; Nosferatu's ISID_吸収半分 drains half the damage (0x364100); ISID_外せない (Ganglari, the Falchions,
  Ragnell, Thoron) can't be traded; Brynhildr works from any of the five item slots (0x3638f0); the Mushroom Staff's tonic flag
  (ISID_薬効果自分) gives its Res +2 to its user, the Bouquet Staff's (ISID_薬効果対象) to the target; the Dumpling Rod has no
  heal-the-user flag (ISID_回復効果自分, the Candy Cane's), so it heals its wielder only when used from the item menu.
- Dragonstone+ can't make follow-up attacks (a forecast against a much slower foe gives one attack), though its description,
  unlike the Dragonstone's, doesn't say so.
- After-combat penalties (the Silver weapons, the stones' "+" forms and the like) take 2 from each stat named every fight, stacking
  down to -99, and recover 1 a turn (a skill makes it 2). A stat pushed below 0 counts as 0.
- The Blessed weapons heal 10 HP at the start of each turn (up to full HP).
- The Yato's final forms: against Dragonskin their damage is cut by a quarter instead of halved (the Omega Yato's 37 came to 27
  against Anankos, a Parasol's 26 to 13). Their stat bonuses count from the inventory (the game's own breakdown says "Omega Yato
  (Inventory) +4").
- The Raider weapons' stripping is only a look: what they do is +3 effective Spd for follow-ups.
- The Cupid Bow heals the foe 20% of its HP after combat; the Hoe takes away terrain bonuses on both sides.
- The killer weapons' 4x critical damage is the wikis' figure, which the user trusts; it hasn't been read in the code.

The amounts the effects use are in the item record itself: eight signed bytes at +0x38, HP to Res in the game's stat order
(`amounts` in `gameItems.ts`). What they mean depends on the effect: a dagger's or shuriken's on-hit debuff (Iron Dagger: Mag 2,
Def 3, Res 3), a Blessed weapon's heal each turn (10; Mikoto's Yumi 5), the Cupid Bow's 20% for the foe, the Falchions' 10 HP when
used, a Yato form's bonuses (Omega all four, Blazing Str/Spd, Shadow Def/Res). Every on-hit debuff in the app matched Serenes'
except Setsuna's Yumi, which takes Skill/Def/Res as its record and its own description say (Serenes: Skill/Spd/Def); a test holds
the weapon texts to the records.

## My Castle shops and buildings (`scripts/build-fates-shops.py`)

- `castle/` in the cartridge romfs (copied next to the other files; its `.bch` models aren't needed) holds My Castle's data:
  `castle_building.bin.lz` (every building's levels, each level's unlock chapter per route at +0x34 Birthright, +0x38 Conquest and
  +0x3c Revelation of the level's record, plus model and sound names), `castle_join.bin.lz` (when the NPCs who aren't recruited
  join the castle: Felicia and Jakob from Chapter 15 on every route, Izana A18 / B22, Fuga C18, Yukimura A22, Flora B18 / C22),
  `CastlePerson.bin` (each person's food titles and accessory likes), `castle_food` and `castle_gemstone`.
- `src/data/weapons/fatesShops.ts`: the chapter each building level opens after is read from `castle_building.bin.lz`
  (Armouries and stores 6, 13, 20; Smithy 8, 14, 20). What each shop stocks at levels 1 to 3 is in the item records themselves
  (`scripts/fates_items.py`: +0x44 to +0x4f, the Dawn Armory, Dusk Armory, Rod Store and Staff Store, three levels each, 0xff
  unlimited, 0 not sold), with the buying and selling prices (+0x24, +0x28). The second audit (2026-12-13) found them there: every
  row of Serenes Forest's shop pages, which this came from before, matches, Serenes' "Strength Drop" being the game's Energy Drop.
- Random prizes: Museum Melee's five chests each give an item from one of its terrain script's prize tables (functions that only
  list IIDs: basic, joke and personal, silver and killer weapons, the seals, the brave weapons, the slayers, the Eternal Seal and two
  staves, the stat boosters), picked at random (`prizes` on the map); Ballistician Blitz's village calls ev::ItemGetRandom(0, 0,
  seed), the program's ally-gift picker (0x3a8b2c, 0x430e5c with kind 0: Hoshido's pool on Birthright, Nohr's on Conquest, either on
  Revelation, gated by progress). Both are DLC lines marked as chances: they never decide when a weapon or item first turns up.
- What the chapter scripts hand over outside their chests and villages (`gifts` in `gameChapters.ts`, read by
  `build-fates-chapters.py`): every ItemGain, ItemGainNoSound and ItemGainMessageOnlyNoSound (the Yato's forms, after
  ItemReplaceForYatonokami turns it), and an ItemGainSilent only to the player's unit (Chapter 2's Ganglari). Its handler's kind
  (the low byte) says when: 0x07, 0x08 and 0x0c the chapter's opening (yours from that chapter: the Chapter 27 Yatos), the rest
  during the battle or at its end (0x0d the win, 0x0f the closing scene, 0x17 a talk), so yours from the next chapter; a function
  runs when its caller does. Chapter 5's closing scene gives Corrin the Yato and a Dragonstone on every route (so Revelation's Yato
  is yours from Chapter 6, not the 13 its presets showed), Chapter 19 / Conquest 14 / Revelation 15's the Noble, Grim and Alpha
  Yato, each route's 27 opening the last forms. What a gift waits on is read from its handler (`SCRIPT_GIFTS`): Conquest 16's Boots
  if you answer Yes to 'Kill Shura?', Conquest 17's Speedwing if Saizo survives, Revelation 24's vault (Boots, Master Seal, 10,000
  gold) unless its 発見 flag is set ('the enemy knew we were coming'), Paralogues 4, 5 and 21 by the green units or villagers
  defeated or alive, Paralogue 20's Missiletainn to Ophelia (or the convoy), Royal Royale's stat booster the first time each team is
  beaten and its Dread Scroll or Ebon Wing every time, Before Awakening's brands the first win with no green unit defeated.
  When each paralogue opens is in the chapter records (below, "When characters join").

## Supports (`scripts/build-fates-supports.py` -> `src/data/supports/fatesSupports.ts`)

- A person record (0x98 bytes from its PID pointer) points to its Tag Team table at +0x14 (5 levels, No support to S, of Hit,
  Crit, Avoid and Dodge, each level what it adds) and its Pair Up table at +0x18 (5 levels of HP to Res; No support empty). The 47
  adults with tables of their own are the people whose Tag Team table isn't the default (PID_無し's, Hit +10 at No support only),
  which every child, the Avatar and the chapters' and bosses' records point to. A class record's +0x34 holds its pair-up stats
  (Mov, then Str to Res); the DLC's classes are in their packs' Job files. All of it matches what Serenes Forest's pages gave,
  but for its "Pegasus Knight" (a Fire Emblem Cipher class Serenes lists, no class record in the game: left out).
- The Avatar's 56 boon and bane tables aren't stored (the Avatar's record points to a default one, Hinata's too): the program
  builds them, not traced, so they still come from Serenes Forest (set aside for a check in the game: `data-raw/final-pass.md`).
- How Tag Team bonuses stack (added up, divided by 2.5, rounded down; a flat Dodge +5 when paired) and the children's split are
  Serenes Forest's, not traced in the code; the user remembers the Hit +8 two Hit +10 allies give (the second audit, 2026-12-13).

## The Items tab (`scripts/build-fates-items.py` -> `src/data/weapons/fatesItems.ts`, `src/logic/fatesItems.ts`)

- Every non-weapon record but the skill scrolls (the Roster's), the gold bags (ISID_即換金: gold the moment they're picked up) and
  the Obstacle. What each does is read from the item effect routine (0x3d7b94), which picks its branch by the item's use kind
  (+0x13), named in GameData.bin's IUID_ labels and looked up by name: 強化 adds each stat's amount (+0x38, HP to Res) to the
  unit's gains, held at its maximum (0x533808), which no booster raises (Dragon Herbs' HP amount is 0: every stat but HP, whatever
  its text says); Boots add +0x2e (1) to the unit's Mov bonus (unit +0x12c), held at 2; 武器レベル強化 (the Arms Scroll) raises each
  weapon type the unit has experience in to the next rank's threshold, up to its class's limit; 章強化 (the tonics) and 回復+章強化
  (Asugi's Confect) set one flag a marked stat for the chapter (unit +0x28, bits 8-15), so a second of the same adds nothing (the
  amounts, HP +5, Lck +4, the rest +2, are the game's text: the flags' reader isn't traced); 支援強化 (the Seed of Trust) gives the
  pair 1 support point (0x3d3de0); 竜脈習得 (First Blood) sets the unit's Dragon Vein flag. Heals are the record's HP amount.
- Its sources: the shops' stock by building level on each route, the ally-gift pools and the Lottery (both chances), the rank
  rewards (behind their switch), and the maps' lines (chests, villages, drops, the scripts' gifts; the DLC's behind its switch).

## My Castle's ally gifts and Lottery Shop (`scripts/build-fates-items.py`, `scripts/build-fates-castle.py`)

Read in the program (the code dump, base 0x100000) and checked live with Citra's GDB stub: predicted items for Kaze (Conquest),
Takumi (Revelation) and Keaton's birthday, stat boosts for Nina, Odin and Keaton, and a Lottery draw all came out as predicted.

- The item table (GameData.bin, 104-byte records counted from the IID pointer; the program's item objects start 8 bytes earlier,
  so its offsets are 8 more): +0x50 and +0x51 are the item's gate in Hoshido's and Nohr's ally-gift pools (signed, -1 = not in
  it); +0x52..+0x55 are four more pools of the same picker (gates 0, 15 and 27): a Hoshidan and a Nohrian pool of basic weapons
  and consumables, and one of each of A-rank weapons, stat boosters and seals. The script command ev::ItemGetRandom (0x3a8b2c)
  reaches the picker with its kind (Ballistician Blitz's village passes 0, the ally pools), and so does a reward roll after combat
  (0x34ccdc, from 0x356594, a virtual function): out of 10000, food 10%, ore 10%, gold 15%, Dragon Vein points 15%, an ally-pool
  item 2%, the extra pools' 1% and 0.3%. The roll runs only where the chapter state has bit 0x8 (set by 0x408cfc, from 0x40907c and
  0x40d920, not named), My Castle's features are open (the current chapter's record +0x18 bit 0x10, every chapter from 7: gamestate
  +0x28 0x8000) and fixed gains aren't off (ChapterSetInvalidFixedGain, which every castle battle sets). What sets bit 0x8 wasn't
  found (the second audit, 2026-12-13; the user's guess: online battles or visits), so nothing is listed from these pools;
  +0x56 and +0x57 are its rank (1-5, 0 = not a prize) in the Dawn and Dusk lotteries. `gameItems.ts` carries the gift gates and
  lottery ranks (`allyGift`, `lottery`).
- A "!" event (castle event records, class 0x6a0e70) holds a type byte (+4), the person (+8), a partner (+0xc) and a random seed
  (+0x10), not an item. Types: 1 stat boost, 2 weapon exp, 3 item, 4 gold, 5 food, 6 ore, 7 support boost, 8 birthday (dispatch
  0x431f8c). Saved events are rolled 20/30/30/20% as stat boost / food / item / support (0x43110c). A birthday runs the stat
  boost, weapon exp and item steps in turn on its seed (Keaton's was 0). Gift requests ("give a gift") aren't these events.
- An item event (0x431d7c) seeds the generator with the record's seed (0x44abdc: an MT-style fill of a xorshift128 state, then
  20 draws) and calls the picker 0x430e5c: the route byte (game state +0x2e) gives Hoshido's pool on Birthright, Nohr's on
  Conquest and a 50/50 draw on Revelation; every item whose gate is from 0 to the game state's +0x30 is eligible (0x4319f0), and
  one is drawn uniformly. Reloading gives the same item; a later chapter can give another.
- The game state's +0x30 is the highest progress number of any story chapter cleared (the chapter record's signed byte +0x12;
  0x1b7300 only raises it, for records whose +9 is 0). Paralogues (-1, Mozu's 7) and DLC maps (0) never lower it. The numbers
  run 1-9 through Chapter 10, then 11, 12, 14, 15, 17, 18, 20, 22 ... 38 (Chapter 26), 40 (27, 28), the same on every route;
  `scripts/build-fates-castle.py` writes them to `fatesCastle.ts`. So gate 13 opens in the castle before Chapter 14 and gate 21
  before Chapter 19. Read live: 12 before Conquest 13, 38 before Revelation 27.
- Stat boost (0x431140): two different stats, the first of Str..Res uniformly, the second of the six others. Weapon exp
  (0x431780): +2 in every weapon type the unit has a rank in. A scouting map's glinting spots (map::MapSequenceInformal,
  0x369580) roll gold / ore / item / weapon exp at 20/30/30/20% (0x4310d4) and run the same event steps, so their items come from
  the same pools and gates.
- The Lottery Shop (0x3c62a4, prize roll 0x4dc220) draws from a seed it keeps in the castle data and saves the next one each
  play. Its level (opens after Chapters 7, 13 and 19: `castle_building.bin`'s `KID_クジ引き屋_1..3`) gives an item 30 / 50 / 70%
  of the time, else food or ore (50/50, uniformly among those whose byte +1 is 0 or the lottery's: 1 Dawn, 2 Dusk) in amounts 1-2,
  1-3 or 2-3. An item draws a rank by the level's weights (0x4dc040: 60/30/10/0/0, 35/40/20/5/0, 0/35/40/20/5), then an item of
  that rank uniformly. The ball is wood for food or ore, silver for an item under 4000 gold, gold from 4000. There's no chapter
  gate. A route's Lottery Shop offers its own lottery: Dawn on Birthright, Dusk on Conquest, both on Revelation (seen in the
  game; the menu code isn't read).

## Challenge battles (`scripts/build-fates-challenges.py` -> `src/data/maps/fatesChallenges.ts`)

- A scouted challenge is fought on a chapter's or paralogue's map. `Scripts/Encount.cmb` loads the chapter's terrain and its
  terrain script, then its encounter placement file `<code>E` and places `Player` (flags 4), `Mob00` (0x44) and `Mob01`
  (0x84). The files: `Dispos/A002E`-`A006E`, `Dispos/A/A007E`-`A026E`, `C006E` and the Revelation pack's `C007E`-`C022E`,
  `C024E`, `C026E`, `Dispos/X001E`-`X022E`; Conquest has none. Every slot is blank (`PID_無し`): the game picks the units.
- Which maps can be scouted is the chapter record's (GameData.bin `CID_*`, 28 bytes): byte +0x14 is its route mask (1
  Birthright, 2 Conquest, 4 Revelation; the encounter list takes a chapter whose bit the route has, 0x3d3164), and +0x18's
  0x100 bit (byte +0x19) is set on exactly the chapters with challenges, but for Chapter 2 (Castle: Reception Room): it has
  `A002E` without the bit. The game's list on a cleared Revelation file matched the app's 44 exactly (the user's check). Conquest
  has no scouting. A challenge
  goes by its scout name, the chapter's location.
- It isn't a rerun of the chapter but a map of its own on the chapter's: everything in it spent (the user's check in-game:
  every breakable broken, every chest, door and village used up, every Dragon Vein gone, Revelation 10's snow cleared). Read
  live in Revelation 20's (the trick list at `[0x6d7fec]`, each node's kind at +0xc and state at +0x16): every vein, area
  and village trick was in state 2 at once, the shiny spots in state 1; and on the map object `[0x6d73e8]` (terrain grid at
  +0x408, one byte a tile, 32 a row, an index into the terrain file's type list) all 68 `空／橋` tiles were `橋`, every
  bridge down at once where the chapter swaps them every few turns. Chapter 3's 13 were too. So the app gives each tile its
  second state (`spent` in `gameTerrain.ts`: the `／` part, else the `｜` part, read as the map's own terrain type of that
  name), and every foe tile and shiny spot is then on open ground, where the chapter's own map has walls on Paralogue 20's
  and most of Revelation 10's. Revelation 11's too: all 62 `平地／竹槍` tiles were `竹槍` (the
  game's "Spikes": a plain's costs, -10% HP a turn; the app's `de`), out for good, and its door open. Paralogue 14's
  (Rhajat's) matched the app's map to the tile: all 167 `毒沼配置／平地` tiles plain, and its `村` a `閉じ村` (a closed village:
  every village closes). And Birthright 18's, 21's and 24's, loaded on the Revelation file by pointing Chapter 3's record
  name (its chapter record's +0, the `CID_` string the battle loads by: ev::ChapterGetName, and 0x54424c for the encounter
  file) at theirs and scouting Bottomless Canyon N.: all 33 of 18's tiles acid bog, all 271 of 21's lava and its 20 bridges
  down, all 438 of 24's sky tornadoes, each to the tile the app's.
- Each map's two foe groups are encounters of their own, kept on the chapter's record in the encounter list `[0x6d92f8]`
  (records of 0x44 bytes: +4 the chapter, groups at +0xc and +0x28, 0x1c bytes each: +0/+1 set while it's there, +4 its
  make-up, +8 its level, +0x14 its seed). A new encounter (0x4187cc) goes to a free group, either one when both are free (a
  coin flip), the other when one is taken: a battle with one boss has either group, a dual-boss battle both. Seen live in
  Chapter 3's: one dual boss, two battles on Mob01 alone, one on Mob00 alone.
- How many foes a group fields, its boss included (0x417b98, from the group's seed, `+0x2d` the difficulty): n = its slots on
  Lunatic, n - 2 on Normal and Hard (n - 3 from 16 slots), then rand(n / 3 + 1) fewer, at least 1.
- Placing them (0x39ef4c, an RNG seeded with the same seed): the boss on the group's first slot; slots 1 to n - 1 shuffled (slot
  i swaps with 1 + rand(n - 1), i from 1 up); then each foe in turn on the next slot (0x39e8f4: a taken tile sends it to the
  nearest open one; a slot no unit can enter is skipped). A foe placed while two or more are left is paired with the next one
  on rand(100) < 50 (the boss) or 25 (the others), and the pair skips a slot. Replayed with the seeds read live, this gave all
  four Chapter 3 battles (unit records 0x140 bytes, tile at +0xf4/+0xf5 counted from the top) to the tile: 8 and 7 foes (both
  bosses paired), 10, 7 and 8. Revelation 22's Mob01 has two slots on one tile, (16, 6).
- The shiny spots are the terrain script's trick kind 14 (`args x, y, 1, 1, 14`, no handler code), two per map; the tile check
  (0x3822e4 -> 0x369518) looks for a trick of kind 13 or 14 on the unit's tile. They're fixed: both were live on exactly their
  script tiles in Paralogue 16's and Chapter 3's. A spot rolls gold / ore / item / weapon exp (20/30/30/20%, 0x4310d4) and runs
  the same event steps as an ally's "!", so its item comes from the ally-gift pools and gates.

## Revelation 10's snow

- Most of Izumo is `TID_氷／平地`, `氷／建物` and `氷／壁` (the game's "Ice"), which no unit can enter. In the chapter it's snow
  that hides what's under it: a unit of yours that attacks it clears that tile and the four beside it, and foes can't (the
  user's account; the script's loops of `ev::TrickTryTst` / `ev::TrickSet` over every tile aren't decoded). The map previews
  all of it cleared, its second state.

## Terrain names

Each tile's name is the game's (`MTID_` text for its terrain). Terrains that work the same share a code, whose name joins
theirs for the legend ("Plain / Floor", "Fort / Dragon Vein"); the tile panel shows each tile's own (`tileNames`): V: Endless
Dawn's vein tile at (10, 26) is terrain of its own, "Dragon Vein", with a fort's stats, and Revelation 18's and Boo Camp's
magic circles (`魔方陣`, "Sigil") work as plain. Birthright's Endgame "Sigil" is another terrain (`召喚床`, costs 2). A closed
village (`閉じ村`) is "(Village)", brackets and all, as the game shows it (checked in the game). Ballistician Blitz's
"Stone Wall" (`石垣`) moves as a mountain, so it keeps the mountain code and icon under its own name.

## Revelation's darkness (`dark_lifts` in `scripts/build-fates-terrain.py`)

Darkness (`闇`, its second state the terrain under it) is lifted piece by piece: a handler sets an area trick (kind 12) over it to its
second state, `TrickSet(x, y, 12, 2, 0)`, and places that section's groups with `Dispos`. Revelation 24's are its terrain script's door
handlers (kind 0x15, the door's trick 9; a door's own handler opens it, `TrickSet(x, y, 9, 2, 0)`, and sets the next pair's door tricks
from the opening's state 4 to 1, read as unlocking them, not traced in the code): door 1 at (18, 8) or (21, 8) lifts the middle and brings Reinforce01, door 2 at (3, 17) or (6, 17) the upper
halls and Reinforce02, and the top doors (13, 27) and (16, 27) each their half of the top hall with Reinforce03_2 or 03_1. Revelation 7's
are its chapter script's area handlers (your side), each pair calling the section's function (`部屋N`): eight sections, one of them lifted
from (3, 21), (7, 19) or the boss's area, bringing Gunter. Every darkness tile is lifted by one of them (tested). The map shows only the
section you're in; each trigger previews its section and its groups (the user, 2026-12-24).

## What each Dragon Vein changes (`scripts/build-fates-terrain.py`)

A vein is a terrain-script handler with trick kind 11; its 8th argument is a string naming the corners of the areas (kind 12
tricks) it changes, in the script's own top-down coordinates ('3, 3, 5, 3, 6, 3'). The vein's preview is every tile in those
areas with a '／' second state, each looked up as the map's own terrain of that name where it has one (Revelation 16's flame walls
die down to Canyon, Paralogue 2's moat dries to Moat Bed, Conquest 25's Chamber turns into its Avo -20 form, Revelation 25's
locks to Darkness). Revelation 12's last vein names all four areas. Conquest 17's nine veins all call one helper (terrain handler
1) that tests whether the area covering the whole map is in its second state and sets the other, so every vein flips the whole
cavern: the raised blocks sink and the sunken ones rise, and a vein used again flips it back. Revelation 21's veins only flip a flag
and play the map model's colour animation (`Mcl_colorA`): its rooms are in the chapter script (below).

What a vein does to its areas is `TrickSetForDragon`'s fourth argument: 2 puts them in their second state (Birthright 10 raises
its spikes), 1 flips them (most veins); a vein that calls a helper flips them too (Revelation 20's bridges, Conquest 17). Areas the
chapter script sets as the map loads (its kind 7 handler) start in that state, so a vein that flips them shows them going back:
Revelation 20 lays the first bridge of each pair (34 tiles down on turn 1, read live; its opening cutscene's change to bridge 7
doesn't last), and the Heirs of Fate's The Changing Tide spreads three of its four bogs. Revelation 20's vein moves its bridge to
the other spot (read live: bridge 8's first span went back to sky, its second came down, and the vein stayed usable). Its bridges
swap by themselves (1, 4 and 7 every 3rd turn, 2, 5 and 8 every 4th, 3 and 6 every 5th) only once no unit of yours can use a vein:
with Corrin alive none moved by turn 6, a vein used or not.

Revelation 9's whirlwinds (read live on Normal and Lunatic): the battle-start handler turns the 50 edge tiles to sky and raises
two whirlwinds, x 8-12 on the top row (blowing down) and x 17-21 on the bottom (blowing up). Each player phase from turn 2 every
whirlwind blows (your units in its five columns move five tiles along it, to the nearest tile they can stand on: Camilla, a
flier, from (11, 7) to (11, 2) over the void) and clears, then that turn's whirlwinds rise: turns 1, 7, 13... top 8-12 and
bottom 17-21; turns 4, 10... bottom 1-5, 12-16 and 21-25; on Hard and Lunatic also turns 2, 8... bottom 3-7 and top 16-20, and
turns 5, 11... top 7-11 and 17-21; on Lunatic also turns 3, 9... top 4-8 and 14-18, bottom 9-13 and 19-23, and turns 6, 12...
the whole bottom row. A vein blows every whirlwind at once, as the game's text says: on Normal only the enemies (read live), on
Hard and Lunatic every unit (read live on Lunatic: Shigure, a flier on the void at (12, 6), went to (12, 1) with the foes; Corrin,
on the vein at (9, 7) with only void below, stayed). In the script, handler 7 hands each blow (`GimmickWindBlow`) a side: 1, the
enemy's, on Normal and -1, every side, on Hard and Lunatic; the turn's own winds pass 0, yours.

Revelation 16's flame walls (`switchWalls` in `gameTerrain.ts`): the chapter script has twenty walls, each a function (handlers 4
to 23) that hands a helper the corners of its areas and its flag (`炎壁０１` to `炎壁２０`), then the flags of the walls it shares an
area with; the helper keeps a shared area lit while the other wall is up. The battle-start handler (34, kind 8) sets every flag,
then calls one of five functions (24 to 28), picked by `RandomGetGame() % 5`, each lowering six or eight walls. Handler 36 (every
player phase from turn 3) flips walls 4, 7, 9, 11, 14, 16, 18, 19 and 20 on turns that divide by 3 and the other eleven on turns
that divide by 4. Each vein (terrain script) flips the wall whose flag it tests and stays usable. Read live on Lunatic: the battle
started with the fifth set down (67 flame tiles out); the veins at (2, 18) and (4, 4) raised wall 1 and lowered wall 8 (74 out)
and were usable again on turn 2; turn 3 left 101 out and turn 4 100, every area's state as the script has it.

Revelation 21's rooms (chapter script handlers 19 to 35, areas for enemies): an enemy that acts in one of nine rooms is promoted
(handler 2: Archer to Sniper, Knight to General...) while the vein flag is clear and demoted once it's set (handler 3); the other
eight rooms the other way round. The user's screenshots of its scouting battle put the first nine in blue, the other eight in
red; a vein flips the flag and the colours.

Birthright 10's and Revelation 11's bamboo spikes start down (read live on Birthright 10: the terrain matched the file on turn 1).
A handler for one of your units stopping in an area springs each group: on Birthright 10 a smaller area inside it (a unit on a
spike tile outside it sprang nothing; Corrin one tile in raised all 13), which also uses up that group's vein; on Revelation 11
the whole group's 5 by 5 area (read live on Lunatic: Shigure waiting on a plain corner tile raised all 14 of the middle group's
spikes, and a non-flier did the same), which makes its vein usable (all four start in the used state, read live): it clears the
spikes again. Each trap handler only runs while its flag (`竹槍発動N`) is clear; on Revelation 11, handler 8 calls handler 2 at
the start of every player phase from turn 2, which clears it once the group's vein has been used (`竜脈使用N`), so the trap
can spring again (read from the script, not seen live). Birthright 21's Holes are what the
files say, Def 2, Avo 20, heal 20 (the game's own window), and the lava its veins spread doesn't reach them.

## Who the map's units are (`scripts/build-fates-units.py`)

- A chapter's Person file has 152-byte records: PID, FID (a portrait of its own), AID, MPID (the name), and at +0x24 the class
  number. GameData.bin's class table has 128-byte records (JID, FID, MJID pointers) with the class's number at +0x10. A unit whose
  name is only its army's (`MPID_暗夜兵` "Nohrian", `MPID_透魔兵` "Vallite", `MPID_謎の兵` "Invader"...) goes by its class, as the
  game shows it.
- Talks are script handlers of kind 0x617 (the low 12 bits): the speaker's PID ('' for anyone in your army, as Conquest 16's
  suspects), then the listener's. What the talk does is its `UnitTransferByIndex(unit, force)`: force 0 recruits (Takumi to
  Azura in Birthright 10, Benny and Charlotte to Elise in Revelation 14), force 2 makes the unit green (Arthur and Effie to
  Corrin in Birthright 23).
- Your units' gear: Corrin's from every chapter's Player group; a unit's from the Player group it first turns up in on the route
  without having joined before (the prologue's line-ups, Kaden in Birthright 12); and what a recruit brings in the chapter they
  join (a Support group's unit, a green unit the script hands to force 0, a foe a talk recruits). The later Player groups list
  units with preset gear (Azura with a Bronze Lance from Birthright 6, though she has the Brass Naginata she joined with: the
  user's screenshot in Birthright 10) that the game only gives a unit it has to create.
- Capture: a boss you can capture has a record of its own in GameData.bin's character table whose PID is `PID_捕獲_<name>`
  ("capture"), the unit that joins from the prison; its MPID (+0xC) is the boss's. There are thirteen: Daniela, Haitaka,
  Kumagera, Lloyd, Llewelyn, Nichol, Candace, Tarba, Funke, Daichi, Gazak, Senno and Zhara, the same thirteen as the Fire Emblem
  Wiki's Prisoner page. Story bosses (Kotaro, Kilma, Iago, Hans, Zola) have no such record. They're marked outside the DLC (the
  xenologues turn capture off) and the shared prologue (no one can capture yet).
- Where a unit heads: a placement record holds four AI routines with a parameter each (+0x54, 8 bytes apart: action, mission,
  attack, move). `AI_MV_TrasureToEscape` takes a chest, then leaves the map: its parameter is the chest, something, the exit and
  something (`pos(14,1),0,pos(1,10),100`: Paralogue 22's Nina; `V_Default,V_Default,pos(22,29)`: Museum Melee's thieves, any
  chest). The story chapters' thieves (Birthright 7, 9, 12, 16 and 20, Revelation 8 and 21) name only the chest (`pos(11,12)`),
  each one a chest on the map, so where they then escape is the game's choice and isn't said. `AI_MI_Escape` / `AI_MV_Escape`
  with a tile leave there (Candace, Paralogue 6); with none the game picks it: Paralogue 9's Asugi ran up the top hallway and out
  at (12, 20), seen in the game (`EXITS`).
- A placement record's item slot is an item and a flag word: bit 0 marks a drop, and bytes 1, 2 and 3 are 0xFF on Normal, Hard
  and Lunatic where the slot is left off (0xFF00: not on Normal; 0xFFFF0000: not on Hard or Lunatic; 0xFFFFFF00: never). So
  one record often holds a weaker weapon for Normal and a stronger one for the harder modes: Chapter 3's Omozu has a Brass
  Shuriken (0xFFFF0000) and an Iron one (0xFF00). Read live on Lunatic in Realms Collide: every foe's first item slot (unit record
  +0x108, the item's number from its record's +0xC) held only its steel weapon (0xFF00), none its iron one (0xFFFF0000), and the
  user's screenshot of the Vallite Ninja there showed no Saizo's Star (0xFFFFFF00). The map gives each foe its gear per difficulty.
- Heirs of Fate's Vallites: the game names them only by the army (`MPID_透魔兵`, so the app shows their class), but each wears a
  character's shadow portrait (`FID_影ジークベルト`): I the Nohrian children's, II the Hoshidan children's, III Forrest's,
  Ophelia's, Nina's, Kana's, Dwyer's and Sophie's, IV the other ten children's, and the last map the parents'. Each says whose
  shadow it is (the user: III's are the children's, with shadow portraits).
- A boss can ride as the backup of a pair: its record has the boss flag (+0x11 bit 0x20), the partner flag (+0x12 bit 2) and no
  tile, and the record before it leads (+0x12 bit 1). The amiibo heroes Marth, Lucina and Robin ride behind a companion (Ike leads
  his own map), and Paralogue 18's boss behind a Dark Mage. Checked in the game on Marth's map: the Illusion Paladin (Jagen's
  record, `MPID_幻影兵`) stands in front with Marth behind, and in memory each unit record points at the other (+0xA8). Such a pair is the boss's on the map, with a note that the other
  unit leads it.
- The amiibo Hero Battles (M001 to M004) are full maps. Each opens through its hero's amiibo script (`Scripts/amiibo/AMB_Marth.cmb`,
  `AMB_Ike`, `AMB_Lucina`, `AMB_Reflet`): scanned in My Castle, the hero visits; the script's first two talks offer an accessory,
  the third calls `ChapterAppear` with the battle, and the fourth recruits the hero (`CardEntry`) once it's cleared. Only the
  heroes whose amiibo were scanned show up in the game: checked in the game, each hero's battle was on the world map as a Hero
  Battle after their third visit.
- Anankos's two breaths are both "Dragon Breath": `IID_透魔竜のブレス１` (Mt 30, range 1-3, A) is "Dragon Breath (1-3)" in the
  app; `２` (Mt 20, range 1-5, S) is the one the head uses (checked in-game on Normal). The Heirs of Fate maps' copies of the
  royals' weapons (`IID_E035_ジークフリート`...) read as the weapon they copy, stat for stat the same, except `IID_E040_スカディ`,
  which has the Fujin Yumi's stats: "Skadi (Heirs of Fate)".

## When reinforcements arrive (`scripts/fates_arrivals.py`, `scripts/fates_schedule.py`)

- Each turn handler (kinds 0x10 and 0x13: first turn, last turn, phase) is run in a small interpreter for every difficulty and
  every turn up to 99. `ev::DifficultyGet` and `ev::TurnGet` are answered; anything else unknown forks both ways and makes the
  arrival conditional. A conditional arrival's guard is the flags read before its `ev::Dispos`, put down to what sets them: an
  area handler, a turn handler (or the group that handler placed: "once Group 1-1 has arrived"), and the terrain script's
  villages, doors and Dragon Veins (Revelation 13's two veins bring its reinforcements). Groups placed one after another with
  nothing read between them share one guard.
- Every handler that places a group adds to what's said of it (Birthright 10's Group 2 comes on Lunatic's turns 6 and 9, from
  two handlers). A group the script places on some difficulties only has its units on those alone (Revelation 24's extra
  groups, and the Birthright groups its scripts bring on Hard and Lunatic only).
- A turn step that would carry on past turn 99 is a cycle: "every 48th turn from turn 11 (11, 59…)".
- Opcode 0x4e has no operand: it stands alone between statements. Read as taking two bytes it ran on into the next
  instruction, which hid the groups Revelation 24's doors place just after one.
- A function handler has a name (the header's fifth word points at it: `ev::IsBoss2Appear`). An area handler covering the whole
  map (-1, -1, -1, -1) whose last argument names one runs after every action and acts when the function says so; what those
  check varies too much to put in words, so the ones that place groups are worded by hand (below).
- What a group waits on, read from the handler around its `ev::Dispos`:
  - a tile's terrain, `TerrainAttributeIsTID(x, y, 'TID_毒沼配置／床')`: the group comes on its turns while that tile is still
    that terrain (Birthright 20's foes rise out of acid bogs a Dragon Vein can dry into floor);
  - an AI band moving: a condition function walks the enemy army for units of band N (`AiGetBand`; a placement record's band
    is its byte +0x76) and returns at once when one is moving (`AiGetActive`, then opcode 0x55, read as "return true": a
    no-op would leave the count meaningless; not yet seen live), else true when none of the band is left (read live on
    Chapter 5, Lunatic: the middle group never woke, its records' byte +0x5b, set on every foe that has acted, stayed 0, and
    defeating all five brought the four Dark Mages to the corners that enemy phase). The band is fixed in
    the function or handed to it by the caller (`int 1; gvar 05`). Worded from the band's foes at the start: "one of the foes
    around (6, 5)–(9, 6) starts moving" (Chapter 5's waiting Mercenaries and Dark Mages);
  - a flag the handler sets itself after its own checks (Conquest 24: band 1 moving, from turn 3, sets `増援条件1`): the
    group waits on that block's checks, and a difficulty test there limits it to those difficulties (Conquest 24's third
    set, Lunatic). A block that places a group is its "placed once" flag instead (Conquest 26's `増援3`);
  - a flag read with a `not` (`FlagGet; ?32; jz`) whose jump goes past the group: the group comes only before what sets it
    (Revelation 18's forts send foes until the vein beside each is used; Birthright 18's turn 2 to 10 groups only until one of
    your units fights Leo, Odin or Niles). One whose jump stays in another branch says nothing of the group (Birthright 21's
    island time limits decide whether an island resets);
  - a battle talk (handler kind 0x18: a PID of one side fighting a PID of the other, '' for anyone) that sets a flag: "one of
    your units fights Leo, Odin or Niles" (Birthright 18's `主要敵戦闘`);
  - an army's headcount, `ForceUnitGetCount(1)` against a number: "fewer than 10 foes are left" (Birthright 14);
  - a group handed by name to a helper that places it (Hidden Truths 2's `gvar 0f`): its name marks where its own checks end;
  - a counter picking one case an enemy phase (`gvar 11` adding 1 to `増援カウンタ1`, then `dup; int 2; eq; jnz`): the
    case's groups come on that enemy phase after the trigger (Conquest 24's 11, 12 and 13: the first, second and third).
  - a counter the handler reads before the group (`VariableGet`, against a limit in `var 00`: `load 00; int 2; assign`, 5
    after a `DifficultyGet() == 2` test) and counts up after it (`VariableInc`): the group comes on each of the handler's phases
    while the counter is running, limit − 1 times, from what first counts it up in another handler. Paralogue 9: each vein
    starts its own (`鍵開け１カウンタ`), once on Normal and Hard and four times on Lunatic (read live on Lunatic: the vein at
    (9, 10) used on turn 4 brought Groups 1 and 11 on the enemy phases of turns 4 to 7, none after). Birthright 21: each island's
    (`四番目の島`...) starts on its deadline turn (10, 20, 30), unless the island's bridge is down by then: the turn handler skips
    the count when the area its bridge vein opens (`TrickSetAnyForDragon`'s last argument names it) is in its second state; the
    boss's island's starts once the boss has had its battle talk (the whole-map handler's condition function, `IsBurn`, reads
    only the talk's flag). Birthright 21's are read from the script, not seen live.
- A group's name is matched whole ('Reinforce_01' isn't 'Reinforce_01_1': Revelation's Endgame keeps Reinforce_01 to _03, which
  nothing places). A group only turn handlers name that no turn and difficulty places is left out too: Conquest's Endgame picks
  its second set (Reinforce31 to 66) from turn 8 by `(turn - 4) / 4 % 4` (which six) and `% 6` (which one of them), and the two
  always have the same parity, so 32, 34, 36, 41, 43, 45, 52, 54, 56, 61, 63 and 65 never arrive; the other twelve come once
  every 48 turns.

## Anankos's summons

- Revelation's Endgame (C028): handler 17 places Reinforce_01_1 to _8 on turn 1, player phase. Handler 18 runs every enemy
  phase: it counts the enemy army (`ev::ForceUnitGetCount`) less the bosses still standing (both claws, then the head, then the
  core) and calls the summon function (handler 7) twice while fewer than 7 stand, once at 7. Handler 7 walks the summon cursor
  (`増援番号`, 1 to 8), calling handler 6 with that point's group and PID for the stage; handler 6 places it only if the PID's unit
  is nowhere on the map, so each point holds one unit at a time. The stage (`ステージ`) starts at 1: handler 10 (both claws
  defeated: `ボス１−１撃破` and `ボス１−２撃破`, set when `PID_C028_ボス１_１` and `１_２` die) places Reinforce_Boss_Second, the
  head, and adds 1; handler 11 (the head, `PID_C028_ボス２`, defeated) places Reinforce_Boss_Final, the core, and adds 1.
- The Heirs of Fate finale (DLC 8e, E000) works the same way with seven points, from turn 3, two summons while fewer than 8
  stand and one while fewer than 12. Points 1, 4 and 5 keep their stage-1 group, 2 and 3 have one per stage, and 6 and 7 change
  at stage 3. When the second claw falls, `竜脈オープン` is set; the next check (handler 62, its condition `竜脈演出判定`) opens
  the Dragon Veins at (4, 7) and (16, 7) and asks for the brothers, whom the next enemy phase places (Reinforce_Ryoma and
  Reinforce_Marx).
- `fates_arrivals.summons` runs the summon function once per stage (its first argument set to the stage) for each group's
  stages; the map notes say the rest.

## Arrivals read by hand (`WHEN` in `scripts/build-fates-units.py`)

- DLC 8c (E039): ReinforceShen / ReinforceSume come from whole-map handlers 18 / 20, whose conditions (17 / 19) wait for `シェンメイ死亡`
  / `スメラギ死亡`, set by death handlers 32 / 33: the defeated Arete or Sumeragi is replaced by a green copy. The Faceless: each
  enemy phase, handler 14 calls handler 13 for each side whose flag is set (Arete's death the right, Sumeragi's the left,
  `PID_E039_パラディン`'s, of the turn-3 group, the centre); on every other call it sets aside ReinforceNos (`ev::Dispos` flag 256:
  one Faceless) and places it on that side's marker group (ReinforcePosL / C / R, flag 520, whose units are `PID_無し`), so the
  markers show the Faceless. The Stoneborn: from the first enemy phase after either death, a counter places both golem groups
  when it's 2 modulo 3.
- Paralogue 22 (X022): handlers 7 and 8 (turns 5 and 7, enemy phase) place the groups unless `思考変化離脱` is set. Whole-map
  handler 10 sets it (and turns every foe to fleeing) once its condition, handler 9 (`IsEscaped`), holds: Nina is no longer in
  the enemy army and no `PID_X022_シーフ離脱` Outlaw is left.
- Revelation 24 (C024): the flag `発見` (discovered) is set by handler 10 (a patrol, `PID_C024_巡回１`, `４`, `５`, `８` or `９`, able
  to attack), handlers 49 to 53 (a fight with one), whole-map handler 15 on Hard and Lunatic (any foe acting while able to attack:
  `IsFind`), and the terrain script's doors at (21, 8), (6, 17) and (13, 27) opened before the other half of their pair; nothing
  sets it once the door at (16, 27) is open (`扉３−右`). Handler 11, each enemy phase, places Reinforce04_1 on discovery,
  05_1 / 06_1 once discovered with door 1 / 2 open, the 0N_2 groups once an area handler (12 to 14: Hard and Lunatic, while
  discovered) has set its trigger, and 07_1 / 07_2 once door 3's right / left half was opened first.
- Revelation's Endgame and DLC 8e: the boss forms (above), and DLC 8e's brothers.

## When characters join (`scripts/build-fates-joins.py`)

- `src/data/maps/fatesJoins.ts` is built from the chapter files for the fixed parents of the children's paralogues: the chapter
  each joins your army for good (a temporary guest isn't counted). Order of evidence: a script that hands the unit to the
  player (`UnitTransferByIndex(unit, 0)`) or a Support (recruit) group, from Chapter 6 on; else the chapter their run of Player /
  Event groups begins in (one missing chapter allowed; a run of only one or two chapters at the end counts as the run before it);
  a recruitable green unit (Ally) just before that run is the chapter. Jakob is left out: he joins in 6 or much later depending
  on Corrin's gender. A test checks every value against Serenes Forest's recruitment pages, and they all agree.
- When a paralogue opens is the program's (0x3d2e6c, run as a chapter ends), from its chapter record (GameData.bin's CID_X001-X022,
  28 bytes): +0x0d, +0x0e and +0x0f name the chapter to clear first on Birthright, Conquest and Revelation (that chapter's index,
  its record's +0x08): Chapter 7 for every paralogue on every route, but Birthright 15 for Paralogue 6 (Midori's). +0x10 is the
  fixed parent (a person's index, the person record's +0x1c; Mozu's names none), who must be in your army and married to someone
  of the other gender (0x534648, 0x53eda8); the other parent is whoever they marry. Kinds 2 and 7 (+9; the amiibo maps are 7)
  never open this way. `fatesJoins.ts` carries both (`PARALOGUE_AFTER`, `PARALOGUE_PARENT`), and `src/data/maps/fatesStory.ts`
  opens a paralogue after the later of the record's chapter and its parent's join, at the next My Castle visit.
- The chapters a route goes on from with no My Castle visit: their script calls `ev::ChapterSetSkipChapterSaveCastle(1)` (A027,
  B027 and C027 before the Endgame; C016's ending, handler 45, runs Chapter 17's opening at once). So what would open after
  Revelation 16 opens after 17: Shiro's and Mitama's paralogues (Ryoma and Azama join in 16) and Revelation 16's challenge
  (`NO_CASTLE_AFTER`).
- My Castle first comes before Chapter 7 (`CASTLE_FROM`). Entering a chapter ORs its record's +0x18 bits into the game state's
  feature word (+0x28, `0x1b68d8`: bit 0 → 0x1000, 1 → 0x2000, 3-6 → 0x4000-0x20000), and only once 0x1000 is in it does the game
  go to My Castle's sequence before the chapter (`0x1b6ae0` → `0x49146c`, castle::CastleSeq). The first story chapter whose record has
  bit 0 is Chapter 7 on every route (0x7f from there; the shared Chapters 1-5 have 0x80, the shared look of their title card,
  `0x2175dc`; the routes' Chapter 6 none). The other bits unlock the battle preparations' menus as the early chapters hide them
  (bit 3: the Property item, `0x4b3720`) and the offer to buy another path (bit 0 also, `0x1b6834`). Scouting a challenge is a menu of
  the castle's world map (CastleSpotSelectMenu's MI_Encount, beside MI_SpotDLC and MI_NextChapterYes), so the shared chapters'
  challenges open at that first visit, with Chapter 6's.
- A recruit counts as joined even with nothing in their slots (Kagero, at the end of Revelation 11: C011's end handler places
  Support01, her slot empty), so a later Player group's preset (her Steel Shuriken in Revelation 13) isn't hers to list.
- Each story chapter's `kit` (`gameUnits.ts`) is what your own units start it holding: the items of the units in the Player /
  PlayerM / PlayerF groups of the chapter's placement file (Corrin's Bronze Sword in Chapter 1, Gunter's lance and Felicia's /
  Jakob's dagger and Heal from Chapter 2, Corrin's Yato from 6 on Birthright and Conquest and from 13 on Revelation). Paralogue and
  DLC maps aren't kept: they list whichever form of Yato that point of the game has. The spoiler block lists a weapon from the
  chapter it first appears in a kit.
- Foe-only Fates items (Kukris, Bölverk, Skadi, breaths, rocks, saws) come from the item table (`gameItems.ts`, whose
  `category` is the record's type byte at +0x10) minus every weapon on the player's lists (`src/data/weapons/foeOnly.ts`). Each
  map unit's `carries` (`gameUnits.ts`) is the placement files' non-drop item slots (five per unit, a pair's both); the weapon page
  places a foe-only weapon by the foes who carry it, and under the spoiler block from the first chapter whose map shows one at
  the start.

## Map art (`scripts/fates_art.py`, `fates_art_scene.py`, `fates_art_bch.py`, `fates_art_material.py`, `fates_ground.py`)

The battle fields' art isn't among the files in `romfs/`: `scripts/fates_art_extract.py` copies it out of the user's own cartridge dump
and DLC `.app` files into `romfs/art` (git-ignored, never committed). Each terrain file names its field (`fates_terrain.read()['field']`):
`field/<name>.bch.lz` holds its models (Echoes' BCH format, `scripts/fe15_bch.py`), `<name>_t.bch.lz` its textures and `<name>.bin.lz`
places them and the shared Obj_* / Mcl_* files (0x2c-byte records, `fates_art_scene.py`). Only each model's battle-map version (`_map`)
is drawn: ceilings and roofs exist only in the combat scenes' (`_low`). Map pieces (Mcl_*) hang each mesh on a bone, placed by the
skeleton (`fates_art_bch.py`), and a mesh the model hides at the start is left out (the placeholders on chests and doors). Materials run
through the texture combiner as Echoes' do (`fates_art_material.py`). A battle tile is 50 world units; the app's grid is the file's
without its one-tile border.

Left out: clouds, fog and light shafts, Revelation's darkness overlay (its ground is painted dark anyway), Hidden Truths 1's kingfisher,
additive glows but the water's wave layers, Revelation 24's lids over closed rooms. Animations aren't played, so what moves in the game
is drawn as the model leaves it (Revelation 16's fire walls, Revelation 20's bridges, Conquest 17's blocks).

`fates_ground.py` renders every map (a few seconds each) and writes `data-raw/fates-ground.json`: each map's colour per code (the median
of its tiles, softened as the Tellius minimaps' are) and the plain tiles its art draws as dirt, sorted by hue rather than lightness (the
fields carry their shadows and sunlit patches in their art, so sunlit grass is as pale as a path: a pixel's warmth and yellowness over
its brightest channel hold under shade, and a tile is dirt where 55% of its pixels take the warmer, greyer look). Renders are kept in
`romfs/art-cache`. Its water keeps the app's blue unless the render's is blue
(the game draws it as a dark tint of a land reflection map with a sky reflection the render leaves out, so it often comes out olive or
teal). `build-fates-terrain.py` applies it: a dirt tile is `ga` (the plain's numbers, the plain `ta` keeping its code, as the hand-built
Conquest chapters patch tiles to it), and each map's `fills`; a floor (床, 暗夜床) is its own code, `t1`, apart from the plain. Walls are kept a step darker than the
ground units walk (`tellius_minimaps.contrast`, given this game's ground and wall codes).

