# Fire Emblem: Shadow Dragon and the Blade of Light (FE1) game files

Read from the user's own dump of the Switch release (2020), the Famicom original of 1990 with Nintendo's English translation:
`Fire Emblem_ Shadow Dragon and the Blade of Light [0100A12011CC8000][v0][BASE].nsp` in `Documents\FE Games\Switch dumps\NSP`, dumped
from the console with nxdumptool. The game has no update or DLC. `scripts/fe1_extract.py` writes what the Armory reads into
`data-raw/fe1/rom/` (git-ignored, never committed); only data built from it is in the repo.

## The package (`scripts/switch_nsp.py`)

- **NSP**: a PFS0 (the package) holding the game's NCAs (Program, Control, Manual, Meta), its ticket and certificate.
- **NCA**: the first 0xC00 bytes are AES-XTS with the console's `header_key` (Nintendo's tweak: the 0x200-byte sector number,
  big-endian). The content key is the title key (`~/.switch/title.keys`, by the header's rights id, decrypted with `titlekek_<master
  key revision>`) for a digital game, else the NCA's own key area (decrypted with `key_area_key_<application|ocean|system>_<revision>`,
  the third key). Sections (start/end in 0x200 units at +0x240) are AES-CTR: the counter's upper 8 bytes are the section header's
  +0x140 reversed, the lower 8 the offset / 16, big-endian. A PFS0 section's data starts past its hash table (header +0x40); a
  RomFS's files are its last IVFC level.
- **NSO** (the ExeFS's `main`, `sdk`, `subsdk0`): text, rodata and data segments, each LZ4 when its flag says so, placed at their memory
  offsets, and its relative relocations (R_AARCH64_RELATIVE, from the MOD0 header's dynamic section) applied as if loaded at 0, so a
  pointer in its data is the offset of what it points at (`nso_image()`). The keys and the reader were checked against hactool: the
  same bytes, file for file.
- The keys are the user's own, from Lockpick_RCM on their console (`~/.switch/prod.keys`, `title.keys`): never in the repo.

## What's in the program

The Program NCA has no RomFS: everything is in `main` (`data-raw/fe1/rom/main.bin`, as it sits in memory: text 0x0, rodata 0x55000,
data 0xCA000; `subsdk0` is the graphics driver).

- **The cartridge** (in the data segment): a record `FA5J` (the game's code; it also names the save file, `FA5J_FA5J.sram`), the
  Japanese title in Shift-JIS (ファイアーエムブレム　暗黒竜と光の剣), the emulator's settings at +0x3C (16 bytes: +3 the mapper, 0x0A =
  MMC4; +5 PRG banks of 16 KB; +6 CHR banks of 8 KB), then the cartridge whole: 256 KB of program (PRG, 16 banks, the last fixed at
  $C000, its reset vector $C075) and 128 KB of graphics (CHR), and `FA5J` again. `fe1_extract.py` writes it out as `fe1.nes` with an
  iNES header (mapper 10, battery-backed RAM) for reading and for Mesen. PRG CRC32 2078DCE4, CHR CRC32 8118B30B. It runs as it is in
  Mesen 2, in Japanese.
- **The English text** (`scripts/fe1_names.py`): the cartridge still draws its Japanese; the Switch side recognises each string as the
  NES draws it and draws its English over it. Two tables do that:
  - the dictionary (252 entries of 32 bytes: {length, pointer to the key in the NES's encoding, the Japanese in UTF-8, text number});
    a key is the string's first `length` codes as drawn on the line, without the voicing marks (0x0F ゛, 0x1F ゜) that go on the line
    above. Item names are keyed whole (てつのつるぎ), class names by their first three codes (ソシアル ナイト);
  - the English (294 entries of 16 bytes: {u32 text number, u64 pointer to the UTF-8}): people, armies, classes, items, terrain,
    places, menu words. Lines are templates ("<$DATA_NAME2> was promoted and became a <$DATA_OCCUPATION>.", `@` a line break), their
    values taken from the NES's memory as it runs.
  A name is looked up by the longest key it starts with. The NES's text codes: hiragana 0x00-0x2F and katakana 0x30-0x5F in 五十音
  order (0x0F ゛, 0x1F ゜, 0x3F ー), small kana and kanji tiles above that, 0xEF ends a string.

## The cartridge (`scripts/fe1_rom.py`)

MMC4: bank n at $8000-$BFFF, bank 15 fixed at $C000-$FFFF. Addresses below are bank:$addr.

- **Names** (u16 pointers to strings, bank 15): items at $DAD5 (by item number), classes at $DA1F (class − 1), your characters at
  $DE2B (character − 1), foes at $DFA4 (character & 0x7F − 1: a boss's name, or a generic foe's army), terrain at $E5F1 (16 types:
  Grassland, Pillar, Forest, Desert, Mountain, Bridge, Village, Fortress, Castle, River, Sky, Sea, Floor, Stairs, Arena, Wall).
  82 of the 92 items have English; the others are the dragons' forms (no stats), two orbs, a telescope and the Fire Emblem itself.
- **Items** (bank 15, an array of 92 per field, by item number): Mt $D657, weapon level $D6B3 (bit 7: a lock), Wt $D70F, Hit $D76B,
  Crit $D7C7, price in tens $D823, uses $D87F (255: never breaks), effectiveness $D8DB (an index into the u16 pointers at $D937 to
  lists of class numbers ended by FF; 0 none).
- **Units in memory** (27 bytes; your army in battery RAM from $6A90, the foes from $7078): +0 character (foes: 0x80 + the foe name
  number), +1 class, +2 level, +3 HP, +4 max HP, +5 EXP (a foe: what it's worth), +6 status, +7 Str, +8 Skill, +9 weapon level,
  +10 Spd, +11 Luck, +12 Def, +13 Move, +15 Res, +16 row, +17 column (from the top left), +19..+22 items (item number + 1, 0 none),
  +23..+26 their uses (a foe's +22..+26: its AI). +15 is Res (its bit 7 a flag).
- **Your units each chapter brings** (bank 8, u16 pointers at $8490 by chapter − 1): lists of whole 27-byte records ended by a 0
  character. Chapter 1's is the starting army.
- **Foes** (bank 8, u16 pointers at $8AA3 by chapter − 1; the chapter number is $7674): 11-byte records ended by a 0 character:
  [character][class][level][item][item][row][column][AI ×4]. The loader ($BB85) builds each record from its class's base stats
  (u16 pointers at $EC04 by class − 1: Str, Skill, weapon level, Spd, Luck, Def, Move, HP, EXP): every stat but Luck and Move gains
  (level − 1) / 2, HP three times that, EXP the level − 1; the chapter's first foe (its boss) is worth 10 more.
- **Maps** (15:$D385): chapters 1-13 in bank 2, 14-25 in bank 9 (chapter − 13), each by the u16 pointers at that bank's $8000.
  Uncompressed: [last row][last column][2 bytes] then each row's graphic tiles. Loaded into battery RAM from $72AF, 32 to a row (row
  pointers at 15:$ED3D); a unit stands on its tile as a marker (class × 2, | 1 for a foe) and keeps the tile under it in its +6.
- **Terrain** (bank 15): a graphic tile's terrain code is the table at $E828 (codes 0-21; 14 and 31 mark units). By code: the avoid
  bonus $EBD8 (22 bytes), the battle's terrain name $EBEE (22 bytes, into the 16 names), the movement costs per class (u16 pointers
  at $E9C8 by class − 1, 22 bytes each, 255 can't enter; the dragons, classes 23 and 24, have none). The battle (6:$ADAF) takes the
  defender's tile under it (+6) through $E828, then $EBD8 and $EBEE; a Pegasus Knight or Dracoknight (classes 3, 5) always counts as
  code 13 (Sky: no bonus). No terrain gives Def.
- **Map art** (`scripts/fe1_art.py`; checked against Mesen's name tables for every terrain tile of all 25 chapters): a graphic tile's
  four 8x8 quarters are 4 bytes at 6:$8000 + tile × 4 (the row drawer 15:$D419 -> $D469 -> $D484), its palette the low 2 bits of
  15:$F1BF + tile (the attribute builder 15:$D648). Every chapter draws with one set: the background palettes of the PPU write list
  `3F 00 20` at 6:$BA2F and CHR page 0x18 (MMC4's $D000/$E000, both alike; the NMI cycles 0x18, 0x19, 0x15, 0x19 for the water,
  15:$C1C4). Graphic tiles 0x02-0x2D are the units' markers (FE1 draws its units into the background). So each map's colours for its
  grass, sand, river, sea and bridges (`fills`) are its tiles' commonest five colours blended (water its blue pixels'),
  toned as the GBA games' (`gba_ground`). Every wall (code 13) is a castle's, its stone and its round towers' tops (`w0`); a
  village's roof (20) is a village building (`w2`); floors (1, 12, 18) are a castle's (`t1`), drawn grey stone though the game
  draws them green with white joints (the user's call: they read as grass); a house with no shop (15) is a house units stand on (`ot`).
- **The battle block** (6:$AD8B; $0304 + 2 × field + side): the unit's +0..+12 (character, class, level, max HP, HP, EXP, tile, Str,
  Skill, weapon level, Spd, Luck, Def), $0310 the terrain's avoid bonus, $0320 the item, $0322 the terrain name, $0326 Res (+15 &
  0x7F). Seen in a battle in Mesen: Cain on Grassland (avoid 5) against a Pirate in the Sea (avoid 30).

## Chapters

- **Titles**: the program's own English (a counted table of 25 pointers at main 0x221680: "Marth Embarks" … "Chosen by Fate"); the
  place names are the dictionary's text numbers 0x3B6-0x3CE (the isle of Talys … Dolhr Keep), the cartridge's at 15:$EFB7.
- **Deployment** (8:$8790, u16 pointers by chapter − 1): [count] then [row][column] pairs. Chapter 1 has none: the army stands where
  its records say.
- **Shops** (11:$A4FF, u16 pointers by chapter − 1; read at 11:$A29F): 4-byte entries [row][column][kind][list] ended by F0. A list
  (u16 pointers at 11:$A6C2) is item numbers + 1, ended by F0. The kind names its command (11:$8457, the strings at 11:$8FC2): 1
  ぶきや, the armory; 2 どうぐや, the vendor (the Switch release's English says "Shop"; it sells items, staves and tomes, never a
  sword, lance, axe or bow, as the other games' vendors do, so the app calls it one); 3 とうぎじょう, the arena; 4 あずかりじょ, the
  storage; 5 ひみつのみせ, the secret shop. The command menu (state 14, 6:$9023, calls bank 11's entry 8, 11:$A291; the menu at
  11:$841B) offers the command of the entry whose row and column are the unit's tile ($0501, $0500: 11:$A2B2-$A2BD), so a shop is
  used by standing on it. A secret shop's entry is passed over unless $05F5 bit 0 is set (11:$A2C2-$A2CC): 6:$8F40 sets it when the
  unit selected holds the VIP Card (item value 0x59), and bit 7 for the Silver Card (0x5A), which halves every price (6:$9A4A,
  6:$9BAF, 11:$8996). The four secret shops: Chapter 17 at (25, 24) and Chapter 23 at (15, 27), each on the door above its throne
  (below), a forest among mountains in Chapter 21 at (30, 23), and a plain among mountains in Chapter 24's corner at (1, 1); the
  maps draw the two on doors as doors, with a note.
- **Doors and drawbridges** (6:$9690, the Item command's use of a key, from 6:$9608): a door is tile 0x3D (terrain 13: no class
  enters it). A unit using a Door Key (item value 0x42) finds one on the four tiles beside it (6:$96FA, the offsets at 6:$A50B and
  6:$A517) and writes floor in its place (0xB4, terrain 12). A Bridge Key (0x43) turns a raised drawbridge, tile 0x40 (a river,
  terrain 7: some classes wade it), into a bridge (0x41, terrain 10). A Master Key (0x44) does either, a door first, only for a
  Thief (class 9, 6:$96AA). The maps draw every door (30 in 11 chapters) and drawbridge (Chapters 14 and 20) with a change that
  previews what its key leaves.
- **Places to visit** (3:$A0F1, u16 pointers by chapter − 1; read at 3:$9EAC): 5-byte entries [row][column][a][b][c] ended by a 0
  row; b is the message. What the place is follows its tile: a chest (0xAB), a castle gate or throne to seize (0x4B, 0xAE, or any
  tile but a village marked c 0x20 / 0x10 / 0x08: Chapter 11's gate has a tile drawn as grass), a village (terrain code 2), else a
  house, which only talks. a (3:$9B46) is what it gives: 0 nothing; 1-0x77 an item (a − 1), into the visitor's items, else to storage;
  0x78-0x7F gold (100, 200, 500, 1000, 1500, 2000, 3000, 5000; 3:$9C6E); 0x80 the chapter's village recruit (3:$9466, u16 pointers
  by chapter − 1: whole 27-byte records); 0x81 the same first record and 0x82 the second (27 bytes on, 3:$9D58), each giving nothing
  (message 5) while another character is in your army (3:$9B51-$9BA9, through 3:$8D6D): 0x81 while 0x27 (Samson) is, 0x82 while 0x26
  (Arran) is, so Chapter 16's (7, 19) gives Arran and (10, 19) Samson, one or the other; 0x84 (Chapter 22's village): a visitor
  holding the Starsphere and the Lightsphere (its own items, 3:$9BD4) gives them up for Starlight. Only Marth visits a village (tile
  0xA5) or seizes (3:$9AEA: the acting character must be 1; a Thief, class 9, opens only chests, 3:$9B28). Seizing gives what its
  tile's a says: 1500 gold (Chapter 3), a Silver Sword (Chapter 4), Parthia (Chapter 12), Elice and her Aum (Chapter 23).
- **Reinforcements** (3:$959C, u16 pointers by chapter − 1; 3:$91D0): the foes' 11-byte records. Byte +8: bit 7 clear, the unit arrives
  on that turn; set, every turn after (+8 & 0x7F) up to the chapter's last at 3:$A44E. It arrives only if its tile is free.
- **Talks** (15:$EDB5 the talkers, $EDC4 the foe each talks to, $EDE0 the character it becomes; the Talk command, 3:$9F42, state 0
  at 3:$9F4E): the unit you moved must be the talker ($76F4), the foe on one of its four sides (3:$9FC8). Caeda to
  Castor, Navarre, Jake, Lorenz and Roger; Julian to Rickard; Bantu to Tiki; Marth to Maria, Xane and Darros; Lena to Matthis; Midia
  to Astram; Merric to Wendell (and Ogma to foe 0xBE, セイバー, whom no chapter has). The recruit becomes your unit with its two items
  at full uses (3:$8E52).
- **Recruits with a condition** (3:$A3C1, a list number by chapter − 1, u16 pointers at 3:$A3DA; 3:$8CE0): 4-byte entries [foe][the
  character it becomes][the message shown, 3:$8DC0 into $77F1][a character that must be in your army, 0 none]: Darros (Ch2), Wendell
  (Ch5), Rickard (Ch6), Maria and Minerva (Ch10; Minerva only with Maria), Catria and Palla (Ch14; only with Minerva), Xane (Ch16),
  Est (Ch18; only with Minerva). No talk: 3:$8CE0 runs only in the enemy phase's foe loop (bank 3 entry 0, 3:$800C; state 3 at
  3:$8270, over the foes at $7078), after each foe's whole action (3:$8317 through the state table at 3:$8CCE), and takes the foe in
  when one of the four tiles round where it stopped ($05C0 / $05C1) holds marker 0x2A (3:$8EC4), a class-21 unit on your side: a Lord,
  Marth. So Minerva, Catria, Palla and Est, whom the talk table doesn't name, join only by ending an enemy-phase move next to Marth;
  Darros, Maria and Xane by Marth's talk or so; Wendell by Merric's talk or so, Rickard by Julian's. Minerva, Catria, Palla and Est
  are reinforcements, and a reinforcement on this list with its character missing doesn't come (3:$91EC, the army check at 3:$8D6D).
- **Drops**: the battle keeps a foe's second item (+20) as its drop (6:$AD79 into $0328), and when the foe is defeated, the unit that
  beat it gets it at full uses (6:$935E, then 6:$B10A: the first free slot, else the full-inventory menu). Its first item, the one it
  fights with, is never obtained. Seen in Mesen: Gazzak, set to 1 HP beside Marth, dropped his Vulnerary but not his Steel Axe, and two
  pirates Marth defeated (one weapon each) dropped nothing. A recruit defeated instead drops its second item as any foe does, so the
  weapon page lists that copy both ways ("Dropped by Est, if defeated instead of recruited"). A foe fighting with Imhullu before
  Starlight can be had (Chapter 15's Gharnef; Starlight first comes at Chapter 22's village) can't be struck at all (Imhullu, below), so
  it gives nothing: the Falchion turns up in Chapter 23.
- **When it counts** (the spoiler block): the army a chapter opens with is yours from that chapter (`kit`); a recruit who joins during
  the battle (a village, a talk, the recruit list, Marth's seize: Elice) brings its items from the next (`kit-later`), and what seizing
  gives counts from the next too (`event-later`): seizing ends the chapter.

## Battle (15:$CBB0, the fixed bank)

- **Attack speed**: Spd − the weapon's Wt, not below 0 ($CC4D).
- **Hit** ($CBE5): Skill + the weapon's Hit − (the foe's terrain avoid + its attack speed), held between 0 and 100. With the Levin
  Sword (item 8) or a tome (items 42 and up): the weapon's Hit − the foe's Luck.
- **Damage** ($CC64): Str + Mt − the foe's Def; with an effective weapon (the item's list names the foe's class, 15:$D2EE) Mt is
  counted three times. The Levin Sword and tomes: Mt − the foe's Res, no Str. Held at 40 on both sides, unless your unit fights with
  the Falchion ($CCD4 reads your unit's battle item, $0320; 6:$AD46 always puts your unit on that side).
- **Crit** ($CD16): ((Skill + Luck) / 2 + the weapon's Crit) / 2, not lowered by the foe.
- **The roll** ($CE7E): a random byte × 10 / 25 (so 0-102), held at 100; a hit (or crit) when it's at or below the chance ($CD70),
  none when the chance is 0. Two attacks are rolled for each side; the one with the higher attack speed attacks again ($CB04).
- **Chapter 7** ($CDA9): in a battle with Minerva, Catria, Palla or Est (foes 0x25, 0x30, 0x31, 0x32), every attack misses.
- **The Devil Sword and Devil Axe** ($CE12): only your unit's (the battle item it reads is your unit's), once, on its first strike next
  to the foe that would hit: the wielder takes Str + Mt − its own Def instead when the roll ($CE7E) is at or below 21 − Luck, about
  (22 − Luck) times in 100. A foe's never turns on it.
- **Who can't strike** (the battle effect at 15:$D967, read from 15:$D1AA; each sets the skip flag $034F, read at 15:$CF4E, on the
  opponent it wards off): the Falchion (6, $D20E), next to the foe, wards off any foe but a dragon (classes 23, 24), a Mage, a Bishop or
  a Curate; the Magestone (5, $D1F4) Mages, Bishops and the Levin Sword; the Earthstone (14, $D1EC) every strike from 2 tiles away, and
  next to it Mages, Bishops and the Levin Sword; Imhullu (11, $D1DD, then $D1B7) every opponent not fighting with Starlight (item 52),
  the Falchion's exception passed over.
- **The dragonstones** (6:$AE48): a Manakete (class 17) fighting with the Magestone, Divinestone, Firestone or Earthstone (items 0x21,
  0x22, 0x23, 0x25) is a dragon for the battle, class 23 (the Earthstone's 24, Medeus), its Def raised by the table at 15:$ECF6 (by
  item − 0x1F: 15, 13, 12, 23) and lowered again after (6:$AE95). Serenes Forest gives the Magestone 16 and the Divinestone 15; the
  table wins. The second Magestone record (item 41) isn't one of them, and nothing gives it.
- **Using a weapon** (the range byte's bit 0x40, offered at 11:$8647; 6:$95B5): the Falchion and Gradivus restore all of the holder's
  HP (6:$95DB), Parthia raises its Res to 7 as Pure Water does (6:$95F0); each use spends one (6:$9633), but not at 255 uses
  (6:$963C: the Falchion). A Res raised to 7 drops by 1 each turn (6:$A234), as Barrier's does; a Talisman's lasting 7 (bit 7) stays.
- **The Mercurius** (15:$D116, in the level-up at 15:$D0A0): a unit leveling up with it as its battle item gains 2 in each stat that
  rises when two bits of the frame counter ($30, masks at 15:$D12F) are both clear: about one time in four.
- **The Triangle Attack** (6:$9266): Catria, Palla or Est attacking a foe with three of the four tiles round it held by the three of
  them sets $0483, and both of that unit's strikes are critical (15:$CE04); fighting with the Levin Sword or the Javelin clears it
  (15:$CBCF). The weapon page says so on both, from the chapter after Est, the last of them, joins (Chapter 18) under the spoiler block.
- **Aum** (11:$852E): the Staff command offers it only in Chapter 24 ($7674), to a unit at row 22, column 15 ($0501, $0500), the app's
  (15, 7), just below the altar; its target is picked from the fallen (state 0x3D, 6:$B4F5).
- **Fortify and Barrier**: Fortify (item value 0x3E) heals 10 HP, held at max HP, to every unit of the user's army wherever it stands
  (6:$B43E, $B46F; its battle handler, 15:$D26E, only flags the animation). Barrier (15:$D278) sets the target's Res to 7, 1 less
  each turn after (6:$A234).
- **Beck's Thunderbolt**: his record (Chapter 13's village, 3:$9466 +23) brings it with 54 uses, not the item table's 23; the foes'
  copies are their first items and never drop, so his is the only one you get.
- **No selling**: gold comes only from a visit (3:$9CDD), the arena's winnings (6:$9C32) and a new game (2:$A705, 13:$B038), and every
  read of the price array (6:$9A47, 6:$9BAC, 11:$8993) is a purchase, so the weapon page gives a price only where a shop sells it.
- **Range** (15:$D9C3, by item): bit 1 next to the foe, bit 2 two tiles away (swords 0x0A, bows 0x0C, the Javelin, Hand Axe and
  tomes 0x0E). No weapon triangle: nothing compares the two weapons' types.

## Items (the Items tab: `build-fe1-items.py` into `src/data/fe1/fe1Items.ts`)

Every record past the staves (63-91) with a name; five are unnamed and never placed (68; 75, a booster of field +14 by 5 to 15; 85, 86, 91). The
Item command's Use (6:$95B5) goes by the item's value (its number + 1):
- **Vulnerary** (0x40, 6:$9653): 10 HP, held at max HP. **Pure Water** (0x41, 6:$95F0): Res set to 7, 1 less each turn (6:$A234);
  nothing while Res has bit 7 (a Talisman's).
- **Keys** (0x42-0x44, 6:$9690): above, under Doors and drawbridges.
- **Stat boosters** (0x46-0x4F, 6:$978C): the unit's field at 15:$E3AF (by value − 0x46) raised by 15:$E3B9, held at 15:$E3C3, and
  no use where nothing changes (6:$97B2): the Dracoshield Def +3, the Boots Move +4 (to 12), the Manual weapon level +5, the Secret
  Book Skill +5, the Power Ring Str +4, the Speed Ring Spd +6, the Goddess Icon Luck +7 (each to 20), the Seraph Robe max HP +9 (to
  52); the Talisman's +135 (held at 135) sets Res to 7 with bit 7, which the turn's drop leaves alone.
- **Promotion items** (0x50-0x54, 6:$97DA): Lv 10 or more (+2) and the class (+1) at 6:$989D or 6:$98A2 (by value − 0x50) gives the
  class at 6:$98A7: Paladin's Honor Cavalier to Paladin, Hero Crest Mercenary to Hero, Bishop's Ring Mage or Curate to Bishop, Orion's
  Bolt Archer to Sniper, Skydrake Whip Pegasus Knight to Wyvern Knight.
- **Geosphere** (0x55, 6:$98BB): after the screen shakes, one roll of random(9) + 4 (4-12) for every unit of your army ($6A90) and one
  of random(8) + 8 (8-15) for every foe ($7078), each unit losing it less its own Luck (+11), never below 1 HP (6:$9975).
- **Held** (no Use): the Starsphere (value 0x58) counted in your unit's items before a battle (15:$D34C, $0482) skips spending its
  weapon's use (15:$CEC6, the `dec $0324` at 15:$CF03); the Lightsphere (0x5B, 15:$D343) zeroes the foe's terrain Avoid ($0311, which
  the hit routine reads at 15:$CC05); the VIP Card and Silver Card above, under Shops. Chapter 22's village takes both spheres for
  Starlight (3:$9BD4).
- Prices are the price array's (in tens); 255 is none (the boosters, the Master Key, the Geosphere, the spheres and the cards), and as
  on the weapon page a price is given only where a shop sells the item.

Checked against Fire Emblem Wiki: the secret shops' places and stock match (its chapter pages and its Secret shop page), but for
two slips there, where the game wins:
- Star and Savior (Chapter 17) lists the Pure Water, Vulnerary, Door Key and Bridge Key under the secret shop. They're the vendor's at
  (23, 4) (list 15); the secret shop sells the Master Key, Physic, Barrier, Thoron and Swarm (list 17), as the Secret shop page says.
- The Secret shop page prices Chapter 23's Paladin's Honor, Hero Crest, Bishop's Ring, Orion's Bolt and Skydrake Whip at 2,550; the
  price array (15:$D823) gives 2,000 each, as the chapter page (Dark Pontifex) does.

Not confirmed:
- Whether the cartridge differs from the Famicom original (no published checksum of the original was found to compare against).
- Doors and secret shops were read in the code, not played: whether a foe opens a door (only the Item command's keys were traced),
  and that $0500/$0501 hold the moved unit's tile when the command menu is built (6:$BAFF sets them from the unit's +17/+16 when
  it's picked, 6:$8D71 keeps the tile the cursor picks in $0506/$0507, and the walk steps them there, 6:$BDA0).
- The recruits with a condition (3:$A3DA) were read in the code, not played: that a foe which attacks fights before it joins (the
  check runs after its whole action), and whether a recruit who has died still blocks Chapter 16's other village (3:$8D6D passes over
  a record whose +0x12 is 0xFF).
- Whether a ballista ever attacks twice: Serenes Forest says it never can, but the follow-up check ($CB04) compares only attack speed
  and a broken weapon, and no ballista check was found there or in the strike routine ($CF4E). To be checked in Mesen (the user, 2026-11-29:
  later).
- The visit entries' last byte (c): which villages and castles have 0x20, 0x10 or 0x08 doesn't follow what they are (Jeorge's village
  has 0x20, the Starlight village 0x10); what reads it wasn't found.
- Hellarn (ヘラーン): its handler (effect 13, 15:$D297) sets the target's weapon's uses to 255; no shop, chest, village, unit or foe
  has it, so the weapon page doesn't list it.
