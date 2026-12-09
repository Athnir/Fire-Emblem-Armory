# Radiant Dawn (FE10) game files

Extracted from the user's own disc with Dolphin (Properties > Filesystem > Extract Entire Disc). It's a
Wii disc, so the dump has a `DATA` partition (the game) and an `UPDATE` one (system update, unused).
The files stay on the user's PC and are never committed; only data built from them is.

Wii files are big-endian, like the GameCube's.

- `DATA/files/FE10Data.cms` is the main data, LZ10-compressed (`scripts/fe9_files.lz10` reads it) into
  the same pointer-relocated layout as Path of Radiance's `FE8Data.bin`: header `size, data size,
  pointer count, name count`, data at 0x20, then the pointer offsets, then `(data offset, name offset)`
  pairs naming the tables. Tables include `ItemData`, `JobData`, `PersonData`, `SkillData`,
  `TerrainData`, `ChapterData`, `3SukumiData` (weapon triangle), `RelianceData` (who can support whom),
  `RelianceParam`, `KiznaData` (bonds), `BioData` and `DivineData`.
- `RelianceParam` (16 bytes): `32 64 96 97` the support points each level needs in total (C 50, B 100,
  A 150); `0f 1e 03 05 04 01 02` points per action for a middling pair (15 for being deployed together, 30
  in Part 4: the chapter's start, 0x8011996c, reads byte 5 when 0x800607e4 finds the chapter id starting 'C04';
  3 for starting a turn adjacent, 5 for carrying, 4 for a staff or Sacrifice, 1 and 2 after a push: code 0x13
  gives byte 9 and 0x14 byte 10, 0x80047278, which of Shove and Smite writes which not traced, an in-game check);
  `02 01 00 ff fe` how much more or less each of the five kinds of pair gets.
- `DivineData` holds the affinity bonuses in Path of Radiance's layout (9 rows of 12 bytes: a name pointer, then Atk, Def,
  Hit, Avoid, Crit and Crit avoid, stored doubled; read through main.dol 0x8010b250). `scripts/build-fe10-supports.py` writes
  `src/data/supports/fe10Supports.ts` from it and `RelianceParam`. In battle (0x800282a0 -> 0x8002fab0 -> 0x8002fc64) a unit
  has one partner (0x8012e3a4 reads a single field), counted within 3 tiles and in the same army while both are alive: both
  rows x the pair's level are added and halved once, a half rounded up (0x80119760: (doubled sum + 1) >> 1).

## The hit roll (`DATA/sys/main.dol`)

- The random numbers are the GBA games' generator: three 16-bit words at r13-0x6a70. `0x80089c88`
  returns `(n x next) >> 16`; `0x80089d68` draws one number 0-99 and checks it against a chance;
  `0x80089de8` draws two and checks their average, rounded down.
- The attack routine `0x8002ff14` returns 0x6e (hit), 0x6f (critical) or 0x70 (miss). Past a few forced
  outcomes, it rolls hit (unit +0x452) with the two-number check and crit (+0x458) with the one-number
  one: 2RN hit, 1RN crit. Path of Radiance's is the same (`0x801a8a28`, helpers `0x8000cd88` and
  `0x8000ce68`).

## The weapon triangle and leadership (`scripts/build-triangles.py` -> `src/data/fe10/fe10Triangle.ts`)

- `3SukumiData`: a count (27), then 12-byte rows `(attacking type string, defending type string, Mt, Hit, 0, 0)`. `main.dol`
  0x80112980 loads it; 0x80112a3c looks a pair up, first turning flame, thunder and wind into `elemental` when the other side has
  light or dark. Every row is worth 1 Mt and 10 Hit either way: sword > axe > lance > sword, fire > wind > thunder > fire, and
  light > dark > elemental > light.
- 0x8002a8a4 sets both sides' values. It skips the triangle when the difficulty byte (`lbz 0x11` of the settings at 0x80060728) is 2,
  which is Hard (see Difficulties below): the North American Hard mode is the Japanese Maniac, so the triangle is off on Hard.
- The attack routine (0x8002f220) adds the Mt (+0x474) before an effective weapon's Mt is tripled. Hit adds +0x476.
- A weapon flagged `revatr` (bit 0x400 of the item's second runtime flag word, 0x80110000) reverses both sides; no item has it.
- It's also skipped when either side's item is a card: bit 0x80 of that word is the card flag, set by the type loader
  (0x8010feac) rather than the attribute list (0x8002a958, 0x8002a970). Unconfirmed: it's skipped too when the battle bytes
  +0x47b / +0x47d are set.
- Leadership (0x8002f9d0): the unit's army's commander is found by 0x80127b68 (same army, flag 0x100 at +0x10c, not 0x08). Their
  stars (`PersonData`'s byte after the skill pointers, runtime +0x21: Caineghis, Dheginsea and Ashera 5, Ike and Elincia 3) are
  multiplied by 5 and added to hit and avoid. There's no distance check, and the other army's stars aren't subtracted. Armies 5
  and 6 get none (which those are hasn't been identified). Daunt (0x80124bc0) is separate: -5 hit and crit for each foe with it
  within 1-3 tiles. Weapon rank isn't used in hit, attack or crit.

## Weapons (`ItemData`, `scripts/build-fe10-items.py`)

- Records are variable-length: 0 `IID_`, 4 `MIID_` (name), 8 `MH_I_` (description), 12 and 16 weapon
  type (`sword`, `lance`, `axe`, `bow`, `ballista` = crossbow, `knife`, `flame`, `thunder`, `wind`,
  `light`, `dark`, `rod`, `blow` = laguz strike, `item`), 20 rank (`E`-`S`, `*` = SS, `N` = none needed),
  24-32 effect IDs; 0x24 u16 index, 0x26 u16 price per use, 0x28 Mt, Hit, Crit, Wt, uses, weapon EXP, range
  min, range max (255 = Mag/2); 0x35 the number of attribute strings, 0x36 the number of effectiveness
  targets (`SFXC_`), 0x37 a bit field: bit 0 a 10-byte stat block follows (HP, Str, Mag, Skl, Spd, Lck, Def, Res, Mov, Con), bit
  1 an 8-byte growth block (no item has one). The lists start at 0x38.
- **The audit's marks (2026-12-05)**: a staff's stat block counts while it's equipped (the stat routines take the equipped slot of
  type mask 0x11: 0x801243f4 and on): Rescue Spd +5 Def +4, Hammerne Spd +1 Def +3, Unlock Spd +3 Def +1, Ward Spd +2 Def +2, Matrona
  and the Ashera Staff Def +5; `healing` heals the holder each turn (0x800546dc) by the table at 0x801c875c (Heal 5, Mend 15, Recover
  25, Physic 20, Fortify 30, Rewarp 20, Matrona 20, the Ashera Staff 30), `rest`, `curesilence` and `curesleep` cure (0x80055590),
  the Torch staff adds 2 vision (0x801243ac). `longfar` can't be countered and can't counter (0x8002e910). The wielder's 18 mastery
  skills are taken off before each battle (0x8003065c) with a crossbow, a staff or a siege tome, always, and at 2 tiles with any
  weapon that isn't a bow or a tome (0x800276d4-0x80027a40). Effectiveness by class attributes (0x8012bf70): SFXC_DRAGON is on the
  Dracoknight, Dragonmaster and Dragonlord too, SFXC_BEAST only on the transformed beasts, SFXC_FLY on no wyvern class. The Torch
  staff is "Torch (staff)", apart from the item (IID_JACKLIGHT). The spirits' Fire, Thunder and Wind Tails, in their slots in
  Endgame (4) and (5), are listed foe-only (the user's call).
- Personal weapons are `eqA`-`eqI`; who wields each is whoever has the matching `SID_EQ_` skill in
  `PersonData` (A Ike, B Mist, C Elincia and Renning, D Micaiah, E Sanaki, F Sephiran/Lehran, G Edward,
  H Leonardo, I Nolan). `SID_EQBALLISTA` (Warrior, Reaver, Sniper, Marksman) is what lets a class use
  crossbows, and `SID_EXPANDRANGEO_1` (Marksman only) the +1 range on `expandrange` bows.
- In `main.dol`, the attack routine `0x8002f220` builds attack as the weapon's Mt plus a modifier,
  tripled when the unit's effective flag is set (`0x8002f37c`: x << 2, minus x), then adds Str or Mag,
  except for a `stone` weapon (the Onager) or a crossbow (type 13). An item's rule flags are bits in two
  words at its +0x38 at runtime; `sealcrit` (bit 16) is tested against the attacker's crit.
- Magic damage: the weapon's second type (record +16, the runtime item's +0x13) decides it. 0x80110758 calls types 6-10
  (`flame`, `thunder`, `wind`, `light`, `dark`), 16 (`card`), 17 (`elemental`) and 18 (`neutral`) magic (the type numbers:
  0x8010f73c); with one, the attack adds Mag (0x80123998) rather than Str (0x8002f474), and the target defends with Res rather
  than Def (0x8002f2d8 sets the flag 0x8002f554 reads). The only weapons whose own type isn't magic but whose second is: the
  white dragons' Breath (`neutral`, outside the triangle) and Ashera's Judge and its forms (`light`, `dark`). The swords that
  reach 1-2 (Wind Edge, Storm Sword, Tempest Blade, Florete, Ragnell, Alondite) have `sword` as their second type: physical.
- Brave weapons strike twice on both phases (the Fire Emblem Wiki: attack-only came with Fates). Sell price
  is half the price of the uses left, as in Path of Radiance.
- Laguz strikes (`blow`): each laguz class's `JobData` record names its own at +0x1c (the loader, main.dol 0x8010a2fc, keeps it
  at the runtime class's +0x1c); herons have none, and no placement file puts one in a unit's slots. Each comes in forms that
  share its name and differ by the rank they need, A, S and SS (`IID_NAIL1`, `2`, `3`); a class names the one it starts with
  (the Lion's is its S form, the Lion King's its SS form). The page lists each family once (`Game.strikes` in
  `build-fe10-maps.py`), from the lowest form a class starts with and the forms above it in its rules, named by race
  (`STRIKE_RACE`) with the game's own name, so the royals' families read 'Great Fang (Lion)', 'Great Fang (Wolf)', 'Great
  Talon (Hawk)', 'Great Beak (Raven)' (Caineghis and Giffca share the first). The black dragons' two families, both plain
  'Breath', go by their classes: 'Breath (Dragon King)' (Dheginsea's, foe-only) and 'Breath (Dragon Prince)' (Kurthnaga's).
  A family is yours from the chapter its first holder joins (`kit()`); each is marked `ofClass`. Left out: the forms
  below a class's own and Vortex (`IID_FLUTTER`, no class or unit has it). A laguz moves up a form as its Strike rank reaches
  the form's rank, and the rank grows from attacking, slower than any other weapon rank (the user, in the game; every strike
  gives 1 weapon experience a use). A regular family never becomes its Great one (the user).
- Ashera's Judge (`IID_JUDGE`) is the one strike-type weapon a unit carries: it's in her item slots in Endgame (5)
  (`bmap0407e_teki_n` / `_h`), and her class (`JID_GODDESS`) has no strike of its own. Her ranks (`-----******-`) are SS in
  strike and every magic, and a strike needs the strike rank (0x8012b07c checks the first type's rank). Its `finalonly` flag
  (bit 0x200000 of the runtime item's second flag word, set at 0x80110644) lets only a unit with `SID_FINALBOSS` use it
  (0x8012b028), and only Ashera's `PersonData` has that skill, so it reads "Ashera only". Its second type, `light`, makes it light
  magic in its damage and in the triangle (0x8002a994 reads the second type too). It's listed under Strike, foe-only, with no
  price (its 10 and 46 uses are the strikes' placeholders). Its `magblow` flag (bit 0x8 of that word, 0x801101c8) only picks the
  battle animation's kind: the strike is shown like a spell (0x801cf1c8 gives it the tomes' kind, 2). It isn't what makes the
  damage magic: the white dragons' Breath is magic without it.
- The other items the game names Judge are never in a unit's slots: the endgame bosses' AI makes each on the spot from its IID
  for an attack (main.dol 0x80049fb0-0x8004a380, through 0x80110bb4; the attack routines are `Cp/cp_data.cms`'s `CP_`
  entries, `CP_ASTARTEWHLATK` and the rest): Ashera's map-wide and single long-range attacks (`IID_JOG_AP`, `_AL`, `_AD`,
  `_SP`, `_SL`, `_SD`), her silence and paralysis waves (`IID_JOG_SLNC`, `IID_JOG_PRLYS`: actions 0x5b and 0x5c), Lekain's
  silence wave (`IID_LEKAIN_SLNC`, a staff: action 0x5d), Sephiran's light attacks (`IID_CEPHERAN_AL`, `_SL`) and
  Dheginsea's map-wide attack (`IID_DHEGINHANSEA_AP`). None is listed.
- Cards (`card`, the game's "Card", `MIK_GOHU`): the Spectre, Reaper and Daemon Cards, items that attack. The type loader flags
  a card as an item and a card (0x20 | 0x80 of the second flag word, 0x8010feac), so it's never equipped (the wield check,
  0x8012b0a4, refuses the type), and the type counts as magic (0x80110758): Mag plus its Mt, against Res. Mt 5, 8 and 12 in the
  item table (the user remembered 5, 10 and 15 in the game; the Fire Emblem Wiki gives the Reaper Card's as 8), Hit 100, 1-2,
  15, 10 and 5 uses, `crit0`, no rank and no weapon experience (0x80030030 skips the gain for cards). The card command is
  refused to a unit with `SID_MAGE` (0x801c8380), which only the magic classes' `JobData` has (the mage, sage, priest and
  cleric lines, Valkyries, Druids, Summoners, the Empress and the Chancellor), so herons can use one. Its target's weapon is
  cleared for the fight (0x8002ea20, from both battle setups), so it can't counter, and neither side gets the triangle (above).
  Sold at the item shops (`ISHOP_ITEMS_*`: Part 3 and Part 4) and as Part 3 bargains; on the maps, Part 1 Endgame's chest,
  Part 2 Ch.1's village, Part 4 Ch.3's buried spot, and the Reaper Cards a Thunder Sage (Part 2 Endgame) and an Axe Paladin
  (Part 3 Ch.2) carry. The Silver Card (`IID_SILVERCARD`, half prices) is an ordinary item, not a card.
- Shops: `WSHOP_ITEMS_Cppnn` and `ISHOP_ITEMS_Cppnn` list `(IID, flag)` pairs for the base before
  chapter `MCTppnn`; a non-zero flag is a one-off bargain (Serenes Forest's Bargains lists match). The
  forge (`FSHOP_ITEMS_Cppnn`) lists weapon types and materials (`MIK_SW`, `MDV_IRN`) rather than items.
  `Shop/shopitem_n.bin`, `_h` and `_m` are the same file but for a build timestamp (`2007/01/11 19:19:34`, `19:18:46` and
  `19:20:16`), so the bases sell the same on every difficulty; the generator reads `_n` and `_h`, which match.
- Only what you can get is listed: sold or a bargain, offered at the forge, handed over by a chapter
  script (`MindGetItem`, `UnitGetItemShowing(Sub)`, `UnitAddItem`, `GetRndTreasure`, `NetuzoWeapon` in
  `Scripts/C0[1-4]*.cmb`), carried by someone who joins (a PID in any `mikata` group of the story maps,
  `zmap/bmap0[1-4]*` and `emap0[1-4]*`), dropped, or stolen. A placement file (`dispos`, 104-byte units:
  0 PID, 4 JID, 8 item slots from +0x20) marks a slot `IID_X/D` when it drops and `IID_X/L` when it's
  locked to its holder; a locked item, an item flagged `sealsteal`, and anything Ashera carries can't be
  stolen. So the maps' ballistae and the Onager are left out, and Judge, Creiddylad and the bosses' Rewarp,
  Elsilence and Elsleep are foe-only.

## Items (the Items tab: `build-fe10-items.py`'s `items` -> `src/data/fe10/fe10Items.ts`, `src/data/fe10/fe10ItemList.ts`)

Every item that isn't a weapon (record +12 `item`), by its record and the code where it was traced, else its help text (marked so).
The stat boosters' stat block (after the flags and targets: HP, Str, Mag, Skl, Spd, Lck, Def, Res, Mov, Con; +0x22 in the loaded
item, 0x8010a958): HP to Res are added for good (0x801282f0) and held at the class's caps (0x80127dec), and a booster that would
raise none of them can't be used (0x801c7110); Mov and Con go to the unit's own bonuses (+0x116 and +0x115: 0x80128374), Mov held
at 20 in all (0x80123780, checked at 0x801c7404). What the consumables heal (0x801c8858): Herb 10, Vulnerary 20, Concoction 40,
Elixir 120 (more than any unit's HP). The rest by their help text: the promotion items, keys, Olivi Grass, Pure Water, Antitoxin,
Panacea, Torch, Shine Barrier, the laguz stones and Laguz Gem, the Arms Scroll and the Silver Card; the Rudol Gem's Def +10 by its
stat block. Left out: the skill scrolls and the Satori Sign, which teaches the mastery skill (the Roster's skills), and the
leftovers whose help text is the game's placeholder ("IF THIS APPEARS IT'S A BUG": the guards, the Knight Ward, the Troop Scroll,
the Frey Bomb, `dummy`), which nothing gives (asserted). Sources: the base shops and bargains (one to buy, `limited`) by difficulty,
base conversations' and the story's gifts and recruits' gear (generated: each recruit once, `KIT_WHO`), and the maps' chests,
villages, dig spots, drops and what a thief can take (the gem badge), in the app, each row saying its part. Two gifts say more
(`GIFT_TEXT`): Endgame (4)'s ending gives Sanaki the Rudol Gem only if she's alive (`UnitCheckLiveByPID`, `C0407d.cmb`), and Part 3
Endgame's Opening2 gives Skrimir a Laguz Stone while his army isn't yours, so it's no line.

## The forge

- `FSHOP_ITEMS_Cppnn` is a grid of `(weapon type, material, IID or 0)` triples (`MIK_SW`, `MDV_IRN`,
  `IID_IRONSWORD`): the base weapons that base's forge offers.
- Limits (the forge screen, `main.dol` 0x80219d48 onward): Mt and Wt change by 1 a step, Hit by 5, Crit by
  3, at most 5 steps up or down. A stat can only be lowered while it's above 1, and the forged stat
  getters (0x80110da8-0x80110eb0) keep Mt, Hit and Wt at 1 or more and Crit at 0 or more.
- Cost (0x80112364, called from 0x8022fe80): the base price plus, for each stat,
  `trunc(float(steps²) × (0.1f × price))` in single precision (Hit's steps are its change ÷ 5, Crit's ÷ 3).
  Serenes Forest's example comes out the same: a Silver Sword at +5 Mt, +15 Crit, −2 Wt is 11,520G.
- `FSHOP_CARD_DATA`: a count, then `(name label, bonus, odds)` for each card a Coin can draw. The bonus
  bytes are Mt, Hit, Crit and extra Coins; the odds word's top byte is the chance in %.

## Difficulties (`main.dol`)

- The difficulty byte (0x80429455, `lbz 0x11` of the settings 0x80060728 returns): the new-game menu sets 0 for Easy, 1 for
  Normal and 2 for Hard; 3 is never set. The app names them Easy, Normal and Hard, as the game does.
- The scripts' tests (0x8009940c-0x800994b0, registered by name at 0x8009bcd4): `Normal()` is true on 0 only, so on Easy (the
  Japanese release's Normal), `Hard()` on 1 only (Normal), `Maniac()` on 2 only (Hard), and `Easy()` on 3, so never. The chapter
  scripts call only `Normal()` (143 times); `Hard()` and `Maniac()` appear only in `startup.cmb`'s *SetMode helpers. An
  `if (Normal()) {...} else {...}` gives the else-branch to Normal and Hard (Part 1 Ch.8's turn 2: `z06_n` on Easy, else `z03_h`).
- Placement records: `DisposRank`, `InstantDisposRank`, `JoinRank` and the other *Rank helpers complete a group's name with `_n`
  on 0 (and 3), `_h` on 1 and 2, and `_c` on 4 (0x8010de10). There's no `_m` and no `dispos_m.bin`: Easy reads `dispos_n`, and
  Normal and Hard both read `dispos_h`.
- The *SetMode helpers (`startup.cmb` handlers 523-528: `DisposSetMode`, `InstantDisposSetMode`, `DisposFirstSetMode` and the
  rest) take a group and a flag for each difficulty, `DisposSetMode(group, Easy, Normal, Hard)`: each returns early when
  `Normal()` holds and the first flag is 0, `Hard()` and the second, or `Maniac()` and the third, and otherwise places the group
  with the matching *Rank helper. All 64 calls in the chapter scripts are `DisposSetMode` with flags 0, 1, 1 (Normal and Hard)
  or 1, 0, 0 (Easy): Part 1 Ch.2's `z02`/`z03`, Ch.4's `z01`/`z02` and Ch.8's `z01` never come on Easy; Ch.6's `z02a` comes on
  turn 3 on Normal and Hard and turn 5 on Easy; Endgame (2)'s waves have Easy calls of their own (`z02` on turns 4 and 6 rather
  than 3 and 6, `z07` on 11 and 12 rather than 11, 13 and 15, `z08`/`z09` only on 12), and Endgame (3)'s dragons come on Easy
  only from its turn-3 `DisposRank`.
- Hard's levels: 0x80092c84 reads a chapter record's +0x85, +0x86, +0x87 or +0x88 for difficulty byte 3, 0, 1 or 2 (the record
  starts with the chapter's id, `C0101`, 4 bytes before its `MCTppnn` label). Every story chapter has 0, 0, 0 and 2, so Hard alone
  adds 2 levels (the test map `MCT0000` has 4, 5, 0 and 6). The placement code (0x8011d880) calls 0x8011f70c for a unit whose
  record has bit 0 of its flags (the u16 at +2) set, its stats rolled from growths; that adds the bonus only in army 1 (the
  foes) and holds the level at the class's highest: `min(level + bonus, cap)`. The cap is the runtime class's +0xfb, set as
  `JobData` loads (0x8010a7d4): 40 when the class's skill list (its count at +0x35, the list from +0x40) holds `SID_ANIMALIZE`,
  the laguz, and 20 for the other classes. No record starts above its cap. 1,986 foe records in the story's `dispos_h` have the
  flag; most bosses don't (Pugo doesn't), and the cap holds 42 of them under +2 (Lv 19 and 20 in 20-level classes: in Part 2
  Ch.1, Ch.3 and Endgame, Part 3 Ch.9, Ch.12 and Endgame, Ike, Titania and Shinon in Part 3 Ch.13, and Ashera and her auras).
  The map gives one entry with Normal's level first, `Lv 3 (Hard 5)`, and shows the picked difficulty's.
- Goals: each chapter record has a goal block per difficulty, read at +0x24 on Easy (and byte 3), +0x44 on Normal and +0x64 on
  Hard (0x80092d04). Normal's and Hard's are the same in every record; Easy's differs in Part 1 Ch.1, Ch.2, Ch.3 and Ch.5,
  Part 2 Ch.2 and Part 3 Ch.3, which the map's goals note.
- A unit's entries merge where every difficulty places it alike but for its level; what it can't be disarmed of keeps them apart
  (Ike's Ragnell in Part 3 Ch.13 is `/L` in `dispos_n` only), and so does where an arriving unit comes in from.

## Maps (`scripts/build-fe10-maps.py`)

- **Each kind drawn as itself** (the user's call; the 3D maps give no colours to read yet): the game's terrain
  names (without their variant digits) pick the app's codes. Plain (平地, and 訪問 where a village is visited) `t0`,
  floor (床, 台座, スイッチ) `t1`, sand over a floor where treasure is buried (財宝) `t5`, paving (石畳) `t4`, snowfield (雪原) `t2`,
  deck (船) `t3`, cave floor (洞窟) `t7`; castle walls (室内壁, 室内射壁, 城, 砦, 館, 柱) `w0`, ruins (廃墟, 遺跡) `w1`, a temple's
  (神殿) `w3`, a church (教会) `ka`-`ki`, a prison camp's barracks (収容所) `pa`-`pi`, a watchtower (監視塔) `o9`; roofs (屋根) `w7`, props
  (小物, 樽, 荷物, 馬車) `o1`, houses (民家, 酒場, 厩, 倉庫, 武器屋, 道具屋, 市場, 拠点) `w8`, drawn as their village's pieces
  (`scripts/map_pieces.py`, on the built codes); lava (溶岩) `wp`. Kinds sharing a code share their stats (checked
  as the table is built); the rest keep their plain wall, building or object.
- **Town houses and props**: houses (民家, 酒場, 厩, 倉庫, 武器屋, 道具屋, 拠点) are town houses, one house over each building's tiles (`ra`-`ri`, by place as a
  village's pieces; a wide front's door in its first middle tile, a 2-wide house's in its left, each wall tile one window or
  none), not a village; churches and prison camps the same way; 樽 barrels `o1`, 荷物 crates `o3`, 小物 and 馬車 odds and ends `o4`, 市場 market stalls
  (`o5`-`o8`: its row's left end, between, right end, or one alone).
- **Ground from the minimaps** (`scripts/tellius_minimaps.py` -> `data-raw/tellius-ground.json`, read by both Tellius builders):
  the game calls nearly every walkable tile plain, so a grassy town's dirt paths and yards (`ga`) and its grass's and dirt's
  colours (`fills`) come from its minimap on Fire Emblem Wiki (a capture of the game's map screen; cached in `data-raw/minimaps/`,
  never committed). The script fits the image onto the grid as the crop whose tiles' colours best tell the map's own houses, plain,
  floors, snow, sand, walls, cliffs, trees and water apart (spread between the kinds over spread within them), searched two ways: the
  grid filling the capture but for its edges (Path of Radiance's), and anywhere in it, filling at least 60% of it one way with tiles
  near square (this game's captures show more than the playable grid: Part 2 Ch.3 is a strip between cliffs, Part 1's Endgame one
  between black bars; the 60% keeps a small crop from fitting the noise), then finely round the best; takes each plain tile's median colour (leaving
  out the capture's unit markers), and calls it dirt where its green share is 0.025 under the map's upper quartile. Where the user
  agreed a map's colours aren't the game's (the review of every Tellius map, 2026-11-12), every kind of tile on it with 4 or more
  tiles takes the median colour of its tiles there: floors, walls, cliffs, snow, sand and water (`colours`). The list (`MAPS`) says
  which maps are read for which; Day Breaks' sections take the first's colours (`ALIKE`: each capture is the whole night map).
  `thaw` splits a map's snowfield into snow and bare ground (`gd`, snowfield's stats) at the lightness that best parts its tiles
  (Otsu's), when the parts are at least 0.12 apart; a map whose trees are pale and grey there (saturation under 0.3, value over
  0.42) has snowy trees (`snowyTrees`). A tile's colour leaves out the capture's markers and their pink glow. Walls and cliffs are
  kept 0.12 in value from the map's main ground (`contrast`: Part 2 Ch.2's cave came out one dark green). Where no fit finds the
  grid (Part 3 Ch.2, Ch.3 and Ch.10, whose captures show more than it, the first two cutting off its top rows), the crop is measured
  from the units' markers and the rocks against our map (`BOXES`; tiles off the capture aren't read). Path of Radiance's night
  chapters (`NIGHT`: Flight!, Day Breaks) draw what their colours don't cover, trees and props, in shade.
- **Props, doors and floor levels**: each prop tile (小物) is drawn as the model on it (`models_on`: cndl03 and indr0405cd01 candles,
  boxx01 crates, brrl01 barrels, cart01 carts, snbd01 sandbags, trsr_sand gold, indr0407a_pillar the Tower's small pillars). A door tile
  with no door event and no HP is its frame: a wall (Part 2 Ch.3). Floors by their level (the corners' height, to 1000:
  `FLOOR_LEVELS`): Part 4 Ch.4's lowest and middle floors carpet and its top floor's strip (`FLOOR_RECTS`), Part 1 Ch.7's lighter
  level a floor of its own (`ge`), each coloured from the minimap. A prop under a house's or roof's model (house_day07, roof_day02) is
  roof. Part 1's Prologue, Ch.1 and Ch.3 are drawn as rooftops (`map_pieces.ROOFTOPS`, with the user's chimneys), parted into houses
  by the house, roof, prison and church models over them (`house_models`: mapinst, the smallest over each tile) unless the user's marks
  say otherwise; a wall (`wa`) a house's model stands on is that house, and one a market's (`mrkt`) stands on its stalls
  (`rooftops.stalls`), the viewer railing them round where they meet open ground (the Prologue's, whose bare walls are drawn as its cobbles, railed off
  too: `map_pieces.GROUND_WALLS`, `rooftops.ground`), and Ch.3's less green ground
  is its cobbles (`tellius_minimaps.DIRT_AS`). Hand marks, the user's, from pages made for them: `data-raw/tellius-dirt-marks.json`
  ({map id: [[x, y], ...]}, a map's dirt, in place of the sorting) and `data-raw/tellius-house-marks.json` ({map id: {"x,y": house}},
  which roof tiles make each house on a rooftop map: the game's models don't part Part 1 Ch.3's barracks; 0 is no house but odds
  and ends, drawn as such, its terrain kept).
- **Looks the 3D map has that the terrain names don't** (`scripts/map_pieces.py`): the game's treasure (財宝, Part 1 Ch.4) is gold
  heaped on the floor (`t5`, the user's call); Part 3 Ch.11's bridge is stone and its ground at both ends paving (`STONE_BRIDGES`:
  `t8`, `gb`, the bridge's and plain's stats); the row of interior wall (室内壁) across Part 4 Endgame (2) is the barrier of light
  the user saw in the game (`BARRIERS`: `wu`, the wall's stats). The Tower's Defense and Resistance floors are drawn as its floor
  with an emblem inlaid (the app).
- **Sandy maps**: a map with more sand (砂地, 砂漠, 財宝) than plain and snowfield (Part 1 Ch.4, Part 1 Ch.5, Part 4 Ch.3) has its castle
  walls as sandstone (`w5`, the same stats) and its floors and paving tan (`fills`; `sandy_map`).
- `zmap/bmapPPNN/map.cmp` (LZ10, then a `pack` archive like Path of Radiance's) holds `map.bin`, a pointer-relocated
  file whose tables are named after the folder (`bmap0101:mapdata`, `:panelindex`, `:uniquepanel`, ...). `mapdata`
  bytes 2 and 3 are the width and height, and byte 17 the border (see the playable grid below); `panelindex` is a u16 per
  tile (rows from the top) into `uniquepanel`'s
  12-byte records, whose +8 names the terrain (`平地２`). Where a roof covers the ground, `roofindex` into `roofpanel` gives the
  terrain on top (`民家` a house, `教会` a church), which is what counts. A plain roof (`屋根`) over a floor is a closed
  room (`ws`, `closed_rooms`) where a roof model covers it: as Path of Radiance's `mapbuilddesc`, `mapdesc` describes each model
  (36-byte records: +0x18 flags, +0x1c name, +0x20 size) and `mapinst` places them (20-byte records: +1 x, +2 y, +7 the model,
  +8 the signed cells it covers); a model flagged 0x800 or 0x1000 but not 0x10 lies over the map while closed (doors, lattices,
  the `rf` roofs). Part 1 Ch.7's four cells (the prisoners) and Part 4 Ch.4's three treasure rooms are closed to everyone, and
  what's in them unseen, until the door beside them opens or is attacked down (each is `SetFragile`), which opens the room. A
  roof with 屋根 in the floor layer too (Part 3's Prologue and Ch.5) is a building's own and never lifts: a roof (`w7`).
- Healing jars (`回復壷`, flag byte 0x40): at the start of the turn the game checks the 4 tiles beside the unit (not
  the diagonals) for that flag and heals by the jar's % (20) instead of the unit's own tile (`main.dol` 0x800544e4).
- Part 2's Prologue has only sky (`空`) and cloud (`雲`) panels; the 32x32 cloud pattern repeats and drifts one tile
  left each phase (fireemblemwod.com), wrapping round, so the map keeps the whole pattern for its turn selector.
- Fog of war: the scripts turn it on with `SetSight(1)` (Part 1 Ch.9, Part 3's Prologue); every fog map has the army's sight
  `vision` 3 (fireemblemwod.com: `SetSight` takes no range here). Part 2 Ch.2's torches are all lit by a unit beside them (kind-5
  events, command 55; the four torch models are alike), none at the start. Part 2 Ch.2 and Part 3
  Ch.1 have it too (fireemblemwod.com) but set it some other way, not yet found; `mapfog` and the map header don't
  mark it. Torches the setup lights as the map loads (`BuildInstTorch(x, y, radius, 0)`) start lit. Part 3 Ch.3's
  torch events are its supplies: the chapter is won when all their flags are set. Each set of supplies is the
  tiles whose events set the same flag (`FlameA` to `FlameF`), and the map shows each set as an objective.
- The AI sequences named in a unit's AI (+84 in the placement file) are named 280-byte tables in
  `Cp/cp_data.cms`; one that moves its unit to a tile holds it at +92 (x, y as two halves). Part 3 Ch.3's horses
  (`SEQ_0304_HORSEMOVE_1` to `_4`) each run for their own exit this way, not the nearest one.
- Tile event 45 is an exit for units whose AI escapes: `SEQ_..._ESCAPE` in the placement file (Part 1's looting
  Thieves) or `UnitSetCpMoveSeq(..., 'SEQ_ESCAPEMOVE')` in the script (Ch.7's prisoners, Heather).
- Looters (the torch badge): `SEQ_LOOTERMOVE` goes for the villages and chests, as in Path of Radiance: Part 2 Ch.1's turn-8
  Bandits (the villages; the only ones a foe can destroy, tile event 38) and Part 1's Endgame Thieves
  (`SEQ_LOOTERMOVE_ESCAPE_NODOOR`, with `SID_KEYFREE`: the chests, then the exits). The arsonists of Part 3 Ch.9
  (`SEQ_NEARESTTORCHMOVE_ARSON`) carry it as `'fire'`. Not looters: thieves who steal from units (`SEQ_ATK50_STEAL`,
  `SEQ_NEARESTUNITSTEALMOVE`: Heather) and Part 3 Ch.1's soldiers who make for a torch (`SEQ_NEARESTTORCHMOVE_ONE`).
- The terrain table in `FE10Data.cms`: 16-byte records (name, `MT_` label, pointer, index); each points at 44 bytes:
  Avoid, Def and Res for ground units, then the same for fliers (0 but on clouds: fliers get no terrain bonus),
  healing %, a flag byte, three pointers (effect and sounds), and the cost for each of 23 movement types (255:
  can't enter; the 24th byte is 0 in every record). A class's movement type is `JobData` +52 (its Mov is +53).
  The flag byte (+7) is a bit field. Bit 0x01: no unit may end its move there (main.dol 0x80113428 copies it into a per-tile
  table; 0x80067d74 refuses such a tile before it looks at who's on it, and placement, dropping a carried unit, the range
  overlay and the AI check it too), though a unit whose cost allows can cross. It's set on buildings and objects, trees,
  fences and outer walls, cliffs, lava and falling rock, the abyss and waterfalls, chests, the ballista and onager tiles and
  healing jars (fliers only), and on ledges and low cliffs (everyone); a flier can land on a rock, a hole, a pond or the sea.
  0x08 costs 1 with SID_CLIMBER, 0x40 marks a healing jar's source, 0x02 and 0x04 go with the edge masks.
- The chapter table (`ChapterData`: a count, then 180-byte records): the chapter's id (`C0101`), the `MCTppnn` label, map folder
  and script, then three 32-byte blocks at +0x24, +0x44 and +0x64 for Easy, Normal and Hard, each with the win condition at +0
  and the lose conditions at +12 to +24. +0x85 to +0x88 are the levels each difficulty adds to the auto-levelled foes (see
  Difficulties: Hard's, +0x88, is 2 in every story chapter). The generator counts from the label, 4 bytes in, so these are its
  +129 to +132, and its +136 (the record's +0x8c) is 0 on the maps with no preparations screen (Part 1's Prologue to Ch.2,
  Part 2's Prologue to Ch.2).
- `dispos_n.bin` (Easy), `dispos_h.bin` (Normal and Hard: the Japanese Hard and Maniac) and `dispos_c.bin`
  (every difficulty): named groups of a count byte, 3 more bytes, then 104-byte units: +0 an id (u16), +2 flags (u16; bit 0:
  auto-levelled, see Difficulties), +4 PID, +8 JID, +12 where the unit comes from (x, y), +14 where it stands (x, y), +16 level,
  +17 side (0 yours, 1 enemy, 2 other armies), +32 affinity, +36 seven item slots (`/D` drops, `/L` can't be taken), +64 five
  skills, +84 its AI.
- The scripts (`Scripts/CPPNN.cmb`) are Path of Radiance's format, with two differences: op 0x37 calls another
  handler by number, and `?47` stores into a variable (`load` pushes its address, `var` its value). They test only
  `Normal()`, which is true on Easy alone. A group named without a suffix (`DisposRank('bmap0102_teki')`) gets the
  difficulty's (`_n` or `_h`).
- Handler kinds: 3 a turn (first, last, phase), 4 an area (x0, y0, x1, y1, who), 5 a tile (x, y, event: 9 village,
  38 a bandit destroying that village, 11 door, 12 chest, 13 seize, 14 escape, 42 arrive, 45 where units leave the
  map, 55 and 59 lighting and putting out a torch (`BuildInstTorch(x, y, radius, time)`), 58 a breakable wall),
  7 after every action, 8 a talk, 9 a battle conversation, 11 a death, 14 a base conversation.
- The chapter's commander is whoever has `SID_HERO`: Micaiah has it, and Part 2's setups give it to that chapter's
  lead (`UnitAddSkill`). `SetTerrName(x, y, '防衛')` marks a defend tile.
- The battle starts where an opening (`Opening0`, `1`, `2`) calls `MapLoad(map)` or `REventStart(map, 0)`;
  `REventStart(map, 1)` is a cutscene. `SallySetByGroupRank` gives the deployment slots and `UnitForcedSallyByPID`
  who must go. Part 1 Ch.6 is two maps on one: its second section's opening sets `セクションＢ`.
- Buried treasure: `GetRndTreasure(item, flag)` (in `startup.cmb`) rolls 0-100 against a stat of the unit that
  stops there, for your units only. fireemblemwod.com gives that chance as Skill, +60 for the Thief line,
  adjusted by biorhythm (not yet checked against main.dol).
- The playable grid is the map file's own (`border()`): `mapdata` byte 17 is a border width, in from every edge. The loader
  (main.dol 0x8013625c) keeps it at the map's +0xb0; 0x8011337c sets the grid's limits from it, x and y from the width up to
  the size less the width; 0x801135c0 bars the outer side of every tile along those limits, and the move search (0x801166b8)
  never steps past them, so no unit enters or leaves the grid. Each map is cut to it, and units placed outside it only watch
  (Part 3 Ch.10's Valtome and his guard). Part 1 Ch.6's two maps share one file, so each keeps the part fireemblemwod.com's
  overviews give (`SECTIONS`).
- The file disagrees with the grids fitted before: Part 3 Ch.4 is 2 rows shorter and Ch.6 a column wider than the user's
  in-game counts (both rows are plains and cliffs past the border; the column is river, reeds and cliff), and Part 1 Ch.3,
  Part 1's Endgame and Part 2's Endgame are a column or a row less than fireemblemwod.com's overviews. The file is used. Every
  other grid fitted before agrees with it.
- The edge tables (`maplink`, `maplinkAt`, `maplinkAbs`, loaded at main.dol 0x80136c34): 2 bytes, a u16 count, then
  (x, y, sides) triples. Each tile keeps a u16 of side flags (the grid's +0x508e, 64 tiles to a row). As the map loads every
  side is open to ground units (0x1 left, 0x2 right, 0x4 down, 0x8 up) and the map's outer edges are shut to everyone (0x10,
  0x20, 0x40, 0x80; 0x80113bb4), as are the playable grid's (0x801135c0). `maplink`'s byte replaces a named tile's flags: its
  low nibble the sides a ground unit may cross, its high nibble the sides no unit may cross (never set on the disc).
  `maplinkAbs`, on no map, opens or shuts sides to everyone; `maplinkAt` sets a third set (0x100 to 0x800). Movement
  (0x80115848) checks the side a unit leaves by: a ground unit needs it open, a unit with SID_FLY (0x801153dc) only needs it
  not shut. The third set is read only by two searches ordinary movement doesn't use: one over the whole grid through a
  neighbour visitor (0x80171a30, 0x800395f4) and one that first opens it on the tiles of type-4 entries in a list of its own
  (0x80116098, 0x80066130). What they're for isn't traced (unconfirmed: the AI's), so the map doesn't draw the set.
- Steps: before the edge tables, the load (0x80137bc8 the corner heights, each `uniquepanel` record's first four words, and
  0x80138000 the roof layer's over them; then 0x80113428) opens every side to ground units and 0x80113c74 closes those between
  two tiles whose shared corners differ by a fifth of the map's unit (`mapdata`'s float at +8), as Path of Radiance's does. A
  roof layer's heights count only where a unit walks on it (a door's opening loads the map again). They close the sides of
  three bridges over a river (Part 1 Ch.6's second map, Part 2 Ch.3, Part 4's Prologue: no stepping off into the water), drawn as
  railings (`step`); Radiant Dawn's ships have no stairs that climb a step.
- Fences: each side a ground unit can't cross between two tiles it could walk (now, or once a door opens or a wall breaks):
  46 on 11 maps, every one shut from both sides. All but Part 2 Ch.1's (two tiles fenced in beside the stable) lie between two
  ledge tiles, so a unit crosses a ledge but can't run along it. Fliers cross them all.
- `UnitCheckLiveByPID(PID) ; jz ; InstantDisposRank(A) ; jmp ; InstantDisposRank(B)` places group A while the
  character lives and B if they died earlier (Part 3 Ch.6: Lethe or Kezhda, Mordecai or a Tiger). Group B
  stays off the map; the unit in group A says who would stand there instead. Reinforcements work the same way
  (Part 3 Ch.13: Ike's companions, each with a Tiger or Cat in their place).
- An army's soldiers can be named for their country, with a portrait of their own (`PID_PHOENICIS`, Tibarn's
  hawks; `PID_KILVAS`, the ravens). A PID placed 3 or more times in one group is a soldier, never a character.
- The Endgame is five chapter records, `MCT0407a` to `MCT0407e` (maps `bmap0407a`-`e`), each with the game's own label and
  title (e_common.m `_3` and `_2`): 'Endgame (1)', 'Rebirth (1)' to 'Endgame (5)', 'Rebirth (5)', which the maps keep (one
  naming in both apps: the user's call, 2026-11-26). The `lmap01`-`12` records are titled 'dummy' and their scripts aren't
  on the disc: terrain only, not battles. Radiant Dawn has no trial maps.
- A talk recruits whoever it hands over, by PID (`UnitTransferToForceByPID(pid, 0)`) or as the unit `UnitGetByPID` looked
  up (`UnitTransferToForce(unit, 0)`), in its own code or a handler it calls. Part 4 Ch.5's talks with Volke (39, Elincia;
  40, Bastian) call handler 38, which sets a variable to 3000 and, if `BMGetMoney()` is less (op 0x31, `<`; 0x34 is `>=`,
  the kill counts' test), plays the NOMONEY talk and sends him off the map (`UnitRunAway`, `UnitEscape`), else takes the
  gold (`BMSetMoney`) and hands him over: "Recruit: talk with Elincia or Bastian for 3,000 gold" (`recruit_fee`).
- An area that asks who stopped on it answers only them (`area_finders`): Part 4 Ch.3's Stefan tile (handler 3, one
  tile) stores `MindGetMe()` and compares it (op 0x2f) with Micaiah, Lethe and Mordecai, each a case calling a handler
  that places and hands him over; Lethe's and Mordecai's need `IsInheritFE8Data()` and
  `FE8UnitCheckExistsByPID('PID_SOANEVALCKE')`, a Path of Radiance save in which he joined; anyone else gets nothing.
- The Tower's floors: 回復床 heals 10% with Avo +15, 防御床 Def +10, 防御床２倍 Def +15 Avo +5, 魔防床 Res +10, and
  防御床３ Def +10 Avo +15 (its number is kept: other numbered floors are the same terrain). Fliers get these too.
- A handler called with values on the stack (op 0x37) gets them as its variables 00, 01, ...: Endgame (4) and
  (5) pass each turn's spirits to the handler that warps them in (`DisposWarp(var 00)`), while the enemy has
  fewer than 30 units (`UnitGetBelongCount`).
- `GameGetRound()` gates arrivals to a second or later playthrough (Endgame (5)'s Lehran, who also needs the
  flag Endgame (2) sets from 1-11 and 3-7).
- Placement calls: `DisposWarp` (enemies warping in) and `DisposContinue`, `DisposFirst` and their variants
  place groups too.
- Fog the files don't flag: a map whose torches are lit as it loads (Part 4 Ch.1) is treated as fog, and says
  that's inferred.
- `UnitCheckLiveByPID(PID) ; jz ; Dispos(group)` (or `PelleasIsAlive()`) right before a placement, in the
  handler's own code, places the group only while that character lives. A check inside a handler it calls
  doesn't count (Part 3 Ch.6's waves call a dialogue handler that checks Lyre).
- A named unit a turn or death event warps or escapes off the map leaves mid-chapter (Part 4 Ch.3's Lekain on
  turn 6); a death event for the unit itself means it can't be killed, only driven off.
- Part 3 Ch.9's houses: tile event 55 calling `BuildEventFlame` (`BuildInstTorch`, then `SetBomber(5)`) is a
  house an arsonist (AI `SEQ_NEARESTTORCHMOVE_ARSON`) sets alight; event 59 (`BuildEventExtinction`) puts it
  out. The tiles of one house share a flag. A turn event switching green units to `..._TORCHMOVE` sends them to
  put fires out.
- An every-action event that walks units off once `ForceGetCount(enemy)` drops to the number it stores first
  (Part 3 Ch.10's Valtome, at 7) marks them as leaving; the rout doesn't need them.
- A `_child` group placed onto another group's unit is carried (Leanne on Tibarn, Part 3 Ch.11).
  `BMSetLoseTerm` in a mid-chapter event adds a lose condition (Tibarn dies, once he's arrived).
- A PID made of an army's name plus a class (`PID_GALIA_TIGER` for `MPID_GALIA`) is a generic soldier, as a foe
  or a green unit. Such a soldier goes by its class on the map, as a foe does: so do those under an army's shared portrait
  (Crimea's, Daein's) and an army's soldiers placed three or more to a group (Phoenicis' hawks). The one-chapter units
  (`PID_MAPn_…`: Part 1 Ch.7's 'Ex-Daein', Ch.8's 'Prisoner', Part 3 Ch.3's horses) keep the game's name.
- Army 3 is the Partner army (`MG_友軍`, "Partner"; the results screen's "Yellow army"), drawn in yellow. The lord's Direct
  command (`MMM_DEMAND`, one of the unit commands with Attack and Wait: "Give general orders to Partner units") opens its order
  screen on army 3 (main.dol 0x80052088; the Order command opens it on army 0), and the chapter's lord gives every yellow unit
  its orders that way (the user, in the game). It's offered unless the flag `要請隠す` is set (0x8004d440), and no script sets
  it. Path of Radiance has the same command and help text. Partner units: Part 1 Ch.3's Aimee and Kurth, Part 2 Ch.3's and Endgame's Crimean knights, Part 3 Ch.1's
  Lethe and Lyre, Ch.6's, Ch.12's and Ch.13's Daein army, Ch.9's fire-fighting knights and Ch.11's Tibarn and his hawks (who
  arrive). No script hands one over to your army (`UnitTransferToForceByPID(pid, 0)`; the generator stops if one does), so
  each map says none of them joins.
- A chapter record's second win label (+4 in each difficulty's block) is another way to win: 'Defeat boss' on
  Part 2's Endgame and Part 3 Ch.5 and Ch.13.
- 'Defeat enemies' maps end on an every-action check of `GetNumDiedEnemies()`, with Easy's count behind
  `Normal()` (the Japanese Normal is the English Easy): Part 3 Ch.6, 46 (36), and Ch.12, 40 (30). Part 3's
  Endgame also ends once deaths on every side add up to 80.
- `SID_HERO` given in the setup can be the enemy's commander (Sigrun, Part 3 Ch.12): only your own units count.
- Summoners (Part 4 Ch.5's Izuka) call up laguz with their class's skill; the script has no trace of it.

Checked against fireemblemwod.com's walkthrough (the tests hold the turns): reinforcement turns, win and lose
conditions, mandatory units and items agree, except these, still to check in-game:
- Part 1 Ch.9: WoD has the last waves on turns 5, 6, 8 and 10; the script places them on turns 5, 7 and 9
  (`DisposSetMode`, which matches WoD on every other chapter).
- Part 3 Ch.12: WoD has the two Falcon Knights on turn 4; the script, on turn 5 and not on Easy.
- Endgame (1): the script adds a turn-10 wave of Generals. (Part 1 Ch.6's first map repeats a Pegasus wave on turn 5, which
  WoD doesn't list: that call is Easy's alone, its `DisposSetMode` flags 1, 0, 0, so WoD's Normal agrees.)
- Boss levels: WoD's often differ from the files' by a level or two either way, with no pattern.
- Starting enemy counts: WoD's minimaps can't be counted reliably without looking at each image, so only the
  first eight maps' are in the tests.
- Burning floor: `SetLava(x, y, shown, 100, damage)`, registered as the map loads, sets a tile burning. Part 3
  Ch.8 has 62 that do 10 damage to a unit starting its turn there (code `dd`); three more do none and are
  scenery.
- Pits: `SetPit(x, y)` sets a trap on one of the holes (`穴`) under a bridge's lid (`橋蓋`, the roof layer), as Path of
  Radiance's Ch.23: Part 3 Ch.11's nine, on the same bridge. What one does is the Fire Emblem Wiki's ("Just Cause": a ground unit
  that steps on one, even passing over, is paralysed for a turn, and the pit stays open once it climbs out; foes and partner units
  never step on one), not yet read from the program.
- Rocks: `SetRock(x, y, direction, path)`: the tile behind the rock, the side it rolls off to (1 left, 2 right, 4 down, 8 up, as
  Path of Radiance's), and its path as numpad steps, spelled out in the call itself (Path of Radiance names a `TTPMEntry` path by
  number instead). Part 3 Ch.12 sets six, each a falling rock (`落石`) on a pedestal at the cliff's edge, reached through two
  handlers each. Pushed, a rock rolls its path and hits every unit in it for 10 damage (the Fire Emblem Wiki, "The Price"); who
  can push one, and from where, isn't read yet.
- Terrain names the app draws apart though they share a letter (`wallLooks` on a map): `土嚢`/`壊れる土嚢` sandbags, `外壁`,
  `外射壁`, their breakable kinds and `外柱` an outer wall, `柱` among the castle walls a pillar; `テント` (a building) a tent, its
  pieces placed by `tents()` once the map is encoded.

## Chapter fields for the spoiler block (`scripts/build-fe10-items.py`)

- Each weapon carries `shopAt` / `forgeAt` (and, in Radiant Dawn, `bargainAt`): the map ids behind the `shop` / `forge` /
  `bargain` text, by difficulty; `baseAt`, the chapters whose base conversation gives it (script handler kind 14: Jill's
  Brave Axe and Tarvos in Radiant Dawn); and `giftAt`, the chapters whose own script hands it over outside a chest or
  village (`UnitGetItemShowing(Sub)`, `MindGetItem`, or a quiet `UnitAddItem` in an `Opening` handler: Ike's Ragnell).
  Handler kinds 4 and 5 are chests, villages and buried or random treasure, which the map data lists.
  A gift before the battle (a base conversation, an opening) is that chapter's; one at its end or from an event during it is
  the next chapter's; a handler another calls (opcode 0x37) is read through its caller (Part 4 Ch.4's opening calls the one
  that sends Tormod's items to the convoy and hands him Arcfire, Bolganone and Meteor).
  `kitAt` is the chapter each unit's gear is yours from, counted once, where the unit first joins your army in story order:
  its first roster (`bmapPPCC_mikata_n`/`_h`/`_c` and the lettered or numbered variants), a group a join call adds to your army
  (`JoinRank` and `Join` to team 5, whatever the records' sides: a base conversation's recruits; with -1, which keeps each
  record's own side, only its units of side 0, so Part 3 Endgame's `JoinRank('bmap0315_other', -1)` brings in neither
  Skrimir, side 10, nor Tibarn, side 9, who count from their first rosters in Part 4; `SallyAddByGroupRank`'s units of side 0:
  Tormod's group), a group the battle places on your side outside the rosters (Lehran in Endgame (5), with the Ashera Staff),
  a hand-over (`UnitTransferToForceByPID(pid, 0)`, or `UnitTransferToForce` on the unit `UnitGetByPID` looked up: Volke's
  talks in Part 4 Ch.5 call the handler that does it; Gareth and Nasir at Endgame (3)'s end), or the startup script's team
  moves into team 5 (the `TEAM_` functions the chapter scripts call by name, read by `fe10_cmb.team_moves`, and
  `TeamTransferPID`: `TEAM_0305_OP` brings Mordecai, Lethe and Lyre over from team 9 in Part 3 Ch.4's opening,
  `TEAM_0106_ED_00` Tauroneo, Zihark and Jill at Part 1 Ch.5's end, `TEAM_0107_ED_00` Fiona at Part 1 Ch.6's). A move in an
  opening or a base conversation counts for that chapter; one during the battle (a talk, the end, a turn: Pelleas, placed on
  Part 4 Ch.2's turn 2 when `PelleasIsAlive()`) is yours from the next chapter, with what the unit carries in that chapter's
  battle (its placement there, before a scene's cast: Tauroneo, Zihark and Jill bring their Part 1 Ch.5 green placements'
  gear, not Ch.6's roster). A join call to another team isn't one (Pelleas's `JoinRank('bmap0314_pelleas', 7)` at Part 3
  Ch.13's end, team 7 being units away from every army). The rosters are developer-start templates: every chapter's battle setup
  first calls `EvDevStart(map, roster)`, and they list the gear a unit should have by then, not what you carry (Micaiah's list
  a Thani from Part 1 Ch.3, a base conversation's gift before Part 1's Endgame; the endgame's give Micaiah a Rexaura, which
  Lekain drops). Later rosters only place a unit you already have. The opening's and ending's casts (`_op01_mikata_c`,
  `_ed01_mikata_c`) and anything placed inside a cutscene (`REventStart` to `REventEnd`) are no one's.
- What can be had (`obtainable()`): sold, bargained, forged, handed over, brought by a unit when it joins (`kit()`), dropped,
  or disarmed from a foe the battle places. A foe-only weapon no unit the battle places carries is left out: one only scenes'
  casts, rosters or test maps carry is codes-only (the Slim Lance), and one no placement file holds at all is an attack the
  endgame bosses' AI makes on the spot (the Judges above).
- Steal lines: any foe can be disarmed of a weapon except a `sealsteal` one, Ashera's, and one in a `/L` slot, which the maps
  write as the unit's `locked` list (the Black Knight's Alondite; Ike's Ragnell in Part 3 Ch.13 is `/L` in `dispos_n` only, but its
  `sealsteal` flag locks it on every difficulty: `fe10ItemSources` lists no sealsteal weapon).
- **The gem badge** (`steal_rules()` in `build-fe10-maps.py`): a foe holding something rare a thief can take, by the same rule, and
  that it doesn't drop gets the badge and a "Steal:" line. Rare: an item that lasts (a stat booster, a crown or seal, a skill
  scroll, a gem or Coin, the Laguz Gem) no shop keeps in stock (one a bargain offers once is still rare: Maraj's Secret Book), or a
  weapon no shop, bargain or forge offers (the weapon page's "Steal from" weapons). The item table has no effect field, so the items
  used up at once are listed by id (`MOMENTARY_ITEMS`: keys, healing and curing, the Torch, the Laguz and Wild Stones, the Frey Bomb,
  the Shine Barrier). A recruit brings its items along: not marked.
- Drops are not here: the app reads them from the map data, which holds only units you can see. The placement files also
  list cutscene units (Petrine carries her Flame Lance in the chapter 7 files), so they can't say when a drop is available.

## Checking things in the game: a chapter jump (Dolphin, `scripts/fe10_jump.py`)

For a map the user checks in the game without a save there (the final pass, `data-raw/final-pass.md`): `python
scripts/fe10_jump.py C0302` makes `Extracted Games Dolphin\FE 10 jump to C0302`, a copy of the extracted disc whose New Game
opens on that chapter with its developer roster as your army. Boot its `DATA\sys\main.dol` in Dolphin and start a New Game (any
difficulty); the story scenes play, then the battle. Every file of the copy is a hard link to the extracted disc's but the two
patched, so it takes no room and the disc stays as it is. It shares the game's save file (`Wii/title/00010000/52464545/data`), so
nothing is saved in it, and RetroAchievements doesn't know it. The script ids are `Cppnn`, part `pp`, `nn` 01 the part's Prologue
(Part 3 Ch.1 is `C0302`, Ch.7 `C0308`); the user checked those two this way (2026-11-26). Unlike Path of Radiance
(`data-raw/fe9/README.md`), Radiant Dawn's program has no debug title left to restore: its boot script ("GameController",
0x803832e0) goes from the title to the file menu and the extras alone.

- **The New Game's chapter** (`main.dol`): the file menu's three New Game calls (0x8019b938, 0x8019cb78, 0x8019d3dc: a new
  file, one from a slot, one from a cleared game's) pass chapter record 1, Part 1's Prologue, as `li r4, 1` into 0x800609d8, which
  writes it to the game state's chapter byte (0x803cab38 + 0x10, as 0x80061584 does for each next chapter) with the difficulty;
  the copy's `li r4` is the chapter's record number. The chapter table is FE10Data's (0xB4 bytes a record, its `C0302` id first,
  `MCT0302` +4, map folder +8, script +12, its number +0x84; GetChapterByIndex 0x8010b0cc, by id 0x8010b100).
- **The army**: a chapter's battle setup calls `EvDevStart(map, roster)` before `MapLoad(map)`, and the retail startup.cmb's
  EvDevStart (handler 257) is an empty function, so a chapter opened on a new game places no one (`InstantDisposRank` on the
  roster places only units you have). The copy's script does `MapLoad(map)` and then `JoinRank(roster, 5)` with the same bytes
  (`int 5` in its two-byte form keeps the length), as Part 3's Prologue joins Ike's team in its opening (`DisposLoad`, `JoinRank`
  to team 5, your army; `DisposFree`). A script whose string table has no `JoinRank` (C0308's) gets it at the table's end, over
  its padding, and the file's absolute offsets past it (the handler table's, each handler's name and code) move on by the bytes
  added, a multiple of 4. The other armies are as a new game has them: on Part 3 Ch.7 the stand-ins take the Dawn Brigade's places.
