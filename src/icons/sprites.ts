/**
 * The app's own pixel-art icons, bundled as data so nothing depends on the device's emoji font.
 * Each sprite is 10×10: one string per row, one character per pixel, '.' = transparent, every other
 * character looked up in the sprite's palette. Map tiles are 10 units wide, so on the map one sprite
 * pixel = one unit.
 */
export interface Sprite {
  rows: string[]
  palette: Record<string, string>
}

const OUTLINE = '#2b2118'

export const PILLAR: Sprite = {
  palette: { o: '#4a4038', l: '#d8cfbf', m: '#a2978a', d: '#7c7266' },
  rows: [
    '..........',
    '.oooooooo.',
    '.olllllmo.',
    '..ollmdo..',
    '..ollmdo..',
    '..ollmdo..',
    '..ollmdo..',
    '..ollmdo..',
    '.oommmddo.',
    '.oooooooo.',
  ],
}

export const TREE: Sprite = {
  palette: { o: '#1f3d1a', g: '#3f7a32', h: '#6fae52', t: '#6b4a2a' },
  rows: [
    '....oo....',
    '...oghgo..',
    '..ogghggo.',
    '.ogghgggo.',
    '..oggggo..',
    '.ogghgggo.',
    'ogggggggo.',
    '.ooootooo.',
    '....tt....',
    '....tt....',
  ],
}

/** Fates' breakable pots, in the medicine (green) or poison (purple) colours. */
export function vase(body: string, shade: string, light: string): Sprite {
  return {
    palette: { o: OUTLINE, b: body, s: shade, l: light },
    rows: [
      '..........',
      '..oooooo..',
      '...obbo...',
      '..obbbbo..',
      '.olbbbbbo.',
      '.olbbbbso.',
      '.obbbbbso.',
      '..obbbso..',
      '...oooo...',
      '..........',
    ],
  }
}
export const VASE_MEDICINE = vase('#3fbf8f', '#23805c', '#a8f0d0')
export const VASE_POISON = vase('#a35fc9', '#6a3a88', '#dcb8f0')

/** Fort: a little rook. */
export const FORT: Sprite = {
  palette: { o: '#3d342b', s: '#9c948a', l: '#c9c1b6', d: '#5a5047' },
  rows: [
    '.ss.ss.ss.',
    '.slssslss.',
    '.ssssssss.',
    '..slsssd..',
    '..slssdd..',
    '..slsssd..',
    '..slsssd..',
    '.sslssssd.',
    '.oooooooo.',
    '..........',
  ],
}

/** Castle (Genealogy of the Holy War): two towers and a keep with a flag. */
export const CASTLE: Sprite = {
  palette: { o: '#3d342b', s: '#9c948a', l: '#c9c1b6', d: '#2e231a', r: '#c0392b' },
  rows: [
    '....lrr...',
    '....l.....',
    's.s.ll.s.s',
    'sss.ls.sss',
    'slssssssds',
    'slsssssssd',
    'slssddsssd',
    'slssddsssd',
    'oooooooooo',
    '..........',
  ],
}

export const GATE: Sprite = {
  palette: { o: '#3d342b', s: '#9c948a', l: '#c9c1b6', d: '#2e231a' },
  rows: [
    's.ss..ss.s',
    'ssssssssss',
    'sllssssss.',
    'sl.dddd.s.',
    'sldddddds.',
    'sldddddds.',
    'sldddddds.',
    'sldddddds.',
    'oooooooooo',
    '..........',
  ],
}

export const HOUSE: Sprite = {
  palette: { r: '#b5452f', R: '#7d2c1d', w: '#f0e6d2', d: '#6b4a2a', o: OUTLINE },
  rows: [
    '....rr....',
    '...rrrR...',
    '..rrrrrR..',
    '.rrrrrrrR.',
    'oooooooooo',
    '.wwwwwwww.',
    '.wwwddwww.',
    '.wwwddwww.',
    '.wwwddwww.',
    '.oooooooo.',
  ],
}

export const CHEST: Sprite = {
  palette: { o: '#3a240f', b: '#8a5a2b', l: '#b07a40', y: '#e3b341' },
  rows: [
    '..........',
    '..........',
    '.oooooooo.',
    '.ollllllo.',
    '.obbbbbbo.',
    '.ooooyooo.',
    '.obbbybbo.',
    '.obbbbbbo.',
    '.oooooooo.',
    '..........',
  ],
}

export const DOOR: Sprite = {
  palette: { o: '#3a240f', b: '#9a6a35', l: '#c08a4a', y: '#e3b341' },
  rows: [
    '..oooooo..',
    '.oblblbbo.',
    '.oblblbbo.',
    '.oblblbbo.',
    '.oblblyyo.',
    '.oblblbbo.',
    '.oblblbbo.',
    '.oblblbbo.',
    '.oblblbbo.',
    '.oooooooo.',
  ],
}

export const STAIRS: Sprite = {
  palette: { s: '#d6c39a', o: '#7d6a48' },
  rows: [
    '..........',
    '......ssss',
    '......oooo',
    '....ssssss',
    '....oooooo',
    '..ssssssss',
    '..oooooooo',
    'ssssssssss',
    'oooooooooo',
    '..........',
  ],
}

/** Stairs going down (the stairwells the games draw on their floors, where most of their reinforcements come from: the user's
 * call, apart from the stairs a hall climbs): a dark opening, its steps dropping away into it. */
export const STAIRS_DOWN: Sprite = {
  palette: { o: OUTLINE, k: '#100c09', a: '#e6d8b8', b: '#b3a385', c: '#7d6f58' },
  rows: [
    '..........',
    '.oooooooo.',
    '.okkkkkko.',
    '.oaakkkko.',
    '.oaabbkko.',
    '.oaabbcco.',
    '.oaabbcco.',
    '.oaabbcco.',
    '.oooooooo.',
    '..........',
  ],
}

/** A stairwell two tiles wide going down (the Tellius games' lone pairs of stairs with railings: the user's call), its halves: a framed
 * opening, four steps dropping from left to right into the dark. */
const WIDE_STAIRWELL_PALETTE: Sprite['palette'] = { o: OUTLINE, k: '#100c09', a: '#e6d8b8', b: '#b3a385', c: '#7d6f58', d: '#4e4434' }
export const WIDE_STAIRWELL: Record<'left' | 'right', Sprite> = {
  left: {
    palette: WIDE_STAIRWELL_PALETTE,
    rows: [
      '..........',
      '.ooooooooo',
      '.okkkkkkkk',
      '.oaaaakkkk',
      '.oaaaabbbb',
      '.oaaaabbbb',
      '.oaaaabbbb',
      '.oaaaabbbb',
      '.ooooooooo',
      '..........',
    ],
  },
  right: {
    palette: WIDE_STAIRWELL_PALETTE,
    rows: [
      '..........',
      'ooooooooo.',
      'kkkkkkkko.',
      'kkkkkkkko.',
      'kkkkkkkko.',
      'cccckkkko.',
      'ccccddddo.',
      'ccccddddo.',
      'ooooooooo.',
      '..........',
    ],
  },
}

/** Sacae's dwellings (The Binding Blade's and The Blazing Blade's plains: the user's call, little yurt icons, a yurt fort and a yurt
 * house): a white felt yurt with a red band and door, for a house on its tile; and a chieftain's great yurt drawn whole over its castle's
 * three tiles by three, four small yurts at its corners and red steps down from its door to its gate. */
const SACAE_YURT_PALETTE: Sprite['palette'] = { o: '#3a2f2a', w: '#f2ede0', W: '#cfc7b4', r: '#c0392b', R: '#8e2a1c', d: '#4a1610', s: '#d9604a', g: '#e0b84a' }
export const YURT_HOUSE: Sprite = {
  palette: SACAE_YURT_PALETTE,
  rows: [
    '..........',
    '....oo....',
    '..oowwoo..',
    '.owwwwwwo.',
    'owwwwwwwWo',
    'orrrrrrrro',
    'owwwddwwWo',
    'owwwddwwWo',
    'oooooooooo',
    '..........',
  ],
}
export const YURT_FORT: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: { palette: SACAE_YURT_PALETTE, rows: ['....oo....', '..oowwoo..', '.owwwwwwo.', 'owwwwwwwWo', 'orrrrrrrro', 'owwwddwwWo', 'owwwddwwWo', 'oooooooooo', '.......oww', '......ooww'] },
  b: { palette: SACAE_YURT_PALETTE, rows: ['..........', '..........', '..........', '....oo....', '....gg....', '.oooggooo.', 'owwwggwwwo', 'wwwwwwwwww', 'wwwwwwwwww', 'wwwwwwwwww'] },
  c: { palette: SACAE_YURT_PALETTE, rows: ['....oo....', '..oowwoo..', '.owwwwwwo.', 'owwwwwwwWo', 'orrrrrrrro', 'owwwddwwWo', 'owwwddwwWo', 'oooooooooo', 'wwo.......', 'wwoo......'] },
  d: { palette: SACAE_YURT_PALETTE, rows: ['......orrr', '.....oowww', '.....owwww', '.....owwww', '.....owwww', '....oowwww', '.....orrrr', '.....owwww', '.....owwww', '.....owwww'] },
  e: { palette: SACAE_YURT_PALETTE, rows: ['rrrrrrrrrr', 'wwwwwwwwww', 'wwwwwwwwww', 'wwwwwwwwww', 'wwwwwwwwww', 'wwwwwwwwww', 'rrrrrrrrrr', 'wwwRRRRwww', 'wwwRddRwww', 'wwwRddRwww'] },
  f: { palette: SACAE_YURT_PALETTE, rows: ['rrro......', 'wwwoo.....', 'wwwwo.....', 'wwwwo.....', 'wwwwo.....', 'wwwwoo....', 'rrrro.....', 'WWWWo.....', 'WWWWo.....', 'WWWWo.....'] },
  g: { palette: SACAE_YURT_PALETTE, rows: ['....oowwww', '..oowwoooo', '.owwwwwwo.', 'owwwwwwwWo', 'orrrrrrrro', 'owwwddwwWo', 'owwwddwwWo', 'oooooooooo', '..........', '..........'] },
  h: { palette: SACAE_YURT_PALETTE, rows: ['wwwRddRwww', 'oooRddRooo', '..osssso..', '..oRRRRo..', '..osssso..', '..oRRRRo..', '..osssso..', '..oRRRRo..', '..osssso..', '..oooooo..'] },
  i: { palette: SACAE_YURT_PALETTE, rows: ['WWWWoo....', 'oooowwoo..', '.owwwwwwo.', 'owwwwwwwWo', 'orrrrrrrro', 'owwwddwwWo', 'owwwddwwWo', 'oooooooooo', '..........', '..........'] },
}

/** A sarcophagus drawn whole over three tiles by two (Awakening's Paralogue 21, the stone coffin its scene sets in its hall: the user's
 * call): its lid seen from above, a cross carved in it, over its front with a gilt band. Places as a building's (a-c its top, g-i its
 * front). */
const SARCOPHAGUS_PALETTE: Sprite['palette'] = { o: '#262c2b', L: '#aebcb8', s: '#8b9b97', S: '#6c7b77', d: '#4b5653', D: '#3a4341', g: '#c9a54a' }
export const SARCOPHAGUS: Record<'a' | 'b' | 'c' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: SARCOPHAGUS_PALETTE,
    rows: [
      '..........',
      '.ooooooooo',
      '.oLLLLLLLL',
      '.oLLLLLLLL',
      '.oLLssssss',
      '.oLLsLLLLL',
      '.oLLsLLLLL',
      '.oLLsLLLLd',
      '.oLLsLLLLL',
      '.oLLsLLLLL',
    ],
  },
  b: {
    palette: SARCOPHAGUS_PALETTE,
    rows: [
      '..........',
      'oooooooooo',
      'LLLLLLLLLL',
      'LLLLLLLLLL',
      'ssssssssss',
      'LLLLddLLLL',
      'LLLLddLLLL',
      'dddddddddd',
      'LLLLddLLLL',
      'LLLLddLLLL',
    ],
  },
  c: {
    palette: SARCOPHAGUS_PALETTE,
    rows: [
      '..........',
      'ooooooooo.',
      'LLLLLLLSo.',
      'LLLLLLLSo.',
      'ssssssLSo.',
      'LLLLLsLSo.',
      'LLLLLsLSo.',
      'dLLLLsLSo.',
      'LLLLLsLSo.',
      'LLLLLsLSo.',
    ],
  },
  g: {
    palette: SARCOPHAGUS_PALETTE,
    rows: [
      '.oLLssssss',
      '.oLLLLLLLL',
      '.oSSSSSSSS',
      '.oDDDDDDDD',
      '.odddddddd',
      '.ogggggggg',
      '.odddddddd',
      '.oDDDDDDDD',
      '.ooooooooo',
      '..........',
    ],
  },
  h: {
    palette: SARCOPHAGUS_PALETTE,
    rows: [
      'ssssssssss',
      'LLLLLLLLLL',
      'SSSSSSSSSS',
      'DDDDDDDDDD',
      'dddddddddd',
      'gggggggggg',
      'dddddddddd',
      'DDDDDDDDDD',
      'oooooooooo',
      '..........',
    ],
  },
  i: {
    palette: SARCOPHAGUS_PALETTE,
    rows: [
      'ssssssLSo.',
      'LLLLLLLSo.',
      'SSSSSSSSo.',
      'DDDDDDDDo.',
      'ddddddddo.',
      'ggggggggo.',
      'ddddddddo.',
      'DDDDDDDDo.',
      'ooooooooo.',
      '..........',
    ],
  },
}

/** A horse and its carriage over two tiles (Radiant Dawn's Part 3 Ch.12, its 馬 and 馬車: the user's call): the horse facing out, the
 * shafts running back to a covered carriage on its wheels. */
const CARRIAGE_PALETTE: Sprite['palette'] = {
  o: OUTLINE, b: '#8a5a32', B: '#5e3b1f', d: '#2e2218', c: '#e9dfc4', C: '#c4b892', w: '#9a6a3c', W: '#6e4a28', k: '#3a2c20',
}
export const HORSE: Sprite = {
  palette: CARRIAGE_PALETTE,
  rows: [
    '..........',
    '.oo.......',
    'obdo......',
    'obbdoooooo',
    '.oobbbbbbo',
    '...obbbbBo',
    '...obbbbBd',
    '...ob.obBd',
    '...od.od..',
    '..........',
  ],
}
export const CARRIAGE: Sprite = {
  palette: CARRIAGE_PALETTE,
  rows: [
    '..........',
    '..oooooo..',
    '.occccCCo.',
    '.occccCCo.',
    '.owwwwwWo.',
    'ooowwwwWWo',
    '..owwwwWWo',
    '..okkookko',
    '...oo..oo.',
    '..........',
  ],
}

/** Rubble no unit crosses: three small rocks lying apart (the user's call: the three small rocks are for rubble alone, not one heap,
 * which read as mountains, and not for ruins). */
export const RUBBLE: Sprite = {
  palette: { o: '#2e2620', l: '#c2b6a2', m: '#978a76', d: '#6a5e50' },
  rows: [
    '..........',
    '......oo..',
    '.....olmo.',
    '.....ommo.',
    '.oo...oo..',
    'olmo......',
    'ommdo.ooo.',
    '.ooo.olmmo',
    '.....ommdo',
    '......ooo.',
  ],
}

/** Ruins: a broken wall's stub and a fallen block of its stone (rubble the game lays in lines, the walls of a ruin: the user's
 * calls). */
export const RUINS: Sprite = {
  palette: { o: '#3a3028', l: '#d2c6ae', m: '#a89b84', d: '#7a6e5c' },
  rows: [
    '..........',
    '.ooo......',
    '.olmo.....',
    '.olmo.....',
    '.olmo..oo.',
    '.olmd.olmo',
    'oolmdoolmo',
    'ollmmmoddo',
    'odddoddddo',
    'oooooooooo',
  ],
}

/** A cherry tree no unit passes (Fates' Hoshidan gardens, the game's "Cherry Tree"): a crown of pink blossom on its trunk. */
export const CHERRY_TREE: Sprite = {
  palette: { o: '#4a2a3a', p: '#f2a6c4', P: '#d9789e', w: '#ffe0ec', t: '#5a3a26' },
  rows: [
    '...oooo...',
    '..owppPo..',
    '.owpppPPo.',
    'opppwpPPPo',
    'oPpppppPPo',
    '.oPPpPPPo.',
    '..ooottoo.',
    '....otto..',
    '....otto..',
    '...oooooo.',
  ],
}

/** A mountain (grey rock like the peaks, without their snowcaps, lit on its left): every map's but a snowy one's, which keeps the
 * snowy peak (the user's call). */
export const MOUNTAIN: Sprite = {
  palette: { o: '#3f3a36', l: '#aaa196', m: '#8a8178', d: '#5f5850' },
  rows: [
    '..........',
    '....oo....',
    '...olmo...',
    '..ollmmo..',
    '..olmmdo..',
    '.ollmmmdo.',
    '.olmmdmdo.',
    'ollmmmmddo',
    'oooooooooo',
    '..........',
  ],
}

/** A fire trap's tile as the game draws it: cracked lava, crust plates split by glowing cracks (the user's call; it flares on its
 * turns). */
export const LAVA_CRACK: Sprite = {
  palette: { k: '#3a1410', c: '#5e2117', r: '#8e3518', y: '#a8692c' },
  rows: [
    'ckkkrckkkc',
    'kckkrkkckk',
    'kkkryrrrkk',
    'rrrykckyrr',
    'kckrkkkrkc',
    'kkkrkckrkk',
    'ckryrrryck',
    'krrkkckkrr',
    'kkrkckkkrk',
    'ckrkkkckrc',
  ],
}

/** Barrels (the GBA games' ships and storehouses): a banded wooden barrel, standing on the ground around it. */
export const BARREL: Sprite = {
  palette: { o: '#3b2614', w: '#a0703c', W: '#7a5128', l: '#c99a5e', b: '#55565c' },
  rows: [
    '...oooo...',
    '..owlwWo..',
    '.obbbbbbo.',
    '.owlwwWWo.',
    '.owlwwWWo.',
    '.owlwwWWo.',
    '.obbbbbbo.',
    '..owlwWo..',
    '...oooo...',
    '..........',
  ],
}

/** A door mat (the user's call): where a unit visits a house of a town (the Tellius games'), in front of its door, in place of a
 * little house that would sit oddly before a whole house. */
export const DOOR_MAT: Sprite = {
  palette: { o: '#4a2a18', r: '#a8432a', y: '#d9a441', f: '#e0cfa0' },
  rows: [
    '..........',
    '..........',
    '.oooooooo.',
    'forrrrrrof',
    'foryyyyrof',
    'forrrrrrof',
    '.oooooooo.',
    '..........',
    '..........',
    '..........',
  ],
}

/** Bones (the GBA games' deserts): two crossed bones, no skull, so they're never a boss's marker. */
export const BONES: Sprite = {
  palette: { o: '#5a5246', b: '#efe9d8', s: '#c9c0a8' },
  rows: [
    '.oo....oo.',
    'obbo..obbo',
    'obso..obso',
    '.oobooboo.',
    '...obbo...',
    '...obso...',
    '.ooboosoo.',
    'obbo..obbo',
    'obso..obso',
    '.oo....oo.',
  ],
}

export const SNOW_PEAK: Sprite = {
  palette: { o: '#5a6b7a', w: '#ffffff', m: '#a9bccb', d: '#7f93a4' },
  rows: [
    '..........',
    '....oo....',
    '...owwo...',
    '..owwwmo..',
    '..owmmmo..',
    '.ommmmmdo.',
    '.ommmmddo.',
    'ommmmmmddo',
    'oooooooooo',
    '..........',
  ],
}

export const HEAL: Sprite = {
  palette: { w: '#effffb', o: '#1f7a6a' },
  rows: [
    '..........',
    '...oooo...',
    '...owwo...',
    '.ooowwooo.',
    '.owwwwwwo.',
    '.owwwwwwo.',
    '.ooowwooo.',
    '...owwo...',
    '...oooo...',
    '..........',
  ],
}

export const DRAGON_VEIN: Sprite = {
  palette: { o: '#0e5a66', c: '#36d3e8', l: '#b8f6ff', w: '#ffffff' },
  rows: [
    '....oo....',
    '...ocwo...',
    '..occlco..',
    '..oclcco..',
    '.occlccco.',
    '.occcwcco.',
    '..occcco..',
    '...occo...',
    '....oo....',
    '..........',
  ],
}

export const SKULL: Sprite = {
  palette: { o: '#3a0d0d', w: '#f1ece0', s: '#c9c0ae' },
  rows: [
    '..oooooo..',
    '.owwwwwwo.',
    'owwwwwwwso',
    'owoowwoowo',
    'owoowwoowo',
    'owwwoowwso',
    '.owwwwwso.',
    '..owowoo..',
    '..owwwwo..',
    '...oooo...',
  ],
}

/** A boss arriving later: the boss's skull outlined in the reinforcement ring's orange. */
export const BOSS_REINFORCEMENT: Sprite = { ...SKULL, palette: { ...SKULL.palette, o: '#c2410c' } }

/** A small soldier: green for allies, red for named enemies. */
export function figure(body: string, shade: string, outline = OUTLINE): Sprite {
  return {
    palette: { o: outline, b: body, s: shade, k: '#f1d3b0' },
    rows: [
      '...oooo...',
      '..obbbbo..',
      '..okkkko..',
      '...okko...',
      '..obbbbo..',
      '.obbbbbso.',
      '.okbbbsko.',
      '..obbbso..',
      '..obo.so..',
      '..oo..oo..',
    ],
  }
}
export const ALLY = figure('#3fa35a', '#226b38')
/** A named partner unit (Path of Radiance's army 3): the ally's figure in yellow. */
export const PARTNER = figure('#e2b93b', '#8a6a12')
export const NAMED_ENEMY = figure('#c9443b', '#82241e')
/** A named foe arriving later: the named foe's figure in the reinforcement ring's orange. */
export const NAMED_REINFORCEMENT = figure('#e0603a', '#9a3412')

/** Common foes are deliberately plain: they mark where an enemy is without competing for attention. */
export const COMMON_ENEMY: Sprite = {
  palette: { o: '#5a0f0f', r: '#d9443b', l: '#f08a80' },
  rows: [
    '..........',
    '..........',
    '...oooo...',
    '..orrrro..',
    '..orlrro..',
    '..orrrro..',
    '..orrrro..',
    '...oooo...',
    '..........',
    '..........',
  ],
}

/** A generic green unit (another army's soldier, a horse): plain, like a common foe. The person icon is kept
 * for named green units, to draw the eye to them. */
export const COMMON_ALLY: Sprite = {
  palette: { o: '#0f4a1f', r: '#3fa35a', l: '#8fdc9f' },
  rows: COMMON_ENEMY.rows,
}

/** A partner unit with no name of its own: a plain yellow dot. */
export const COMMON_PARTNER: Sprite = {
  palette: { o: '#5a4505', r: '#e2b93b', l: '#f7e08a' },
  rows: COMMON_ENEMY.rows,
}

/** Two common foes paired up on one tile. */
export const COMMON_PAIR: Sprite = {
  palette: { o: '#5a0f0f', r: '#d9443b', l: '#f08a80' },
  rows: [
    '.oooo.....',
    'orlrro....',
    'orrrro....',
    'orrrooooo.',
    '.ooorlrro.',
    '...orrrro.',
    '...orrrro.',
    '....oooo..',
    '..........',
    '..........',
  ],
}

/** An enemy reinforcement: a hollow red ring, so arrivals read apart from the foes already on the map. */
export const REINFORCEMENT: Sprite = {
  palette: { o: '#5a0f0f', r: '#e0603a' },
  rows: [
    '..........',
    '...oooo...',
    '..orrrro..',
    '.oro..oro.',
    '.or....ro.',
    '.or....ro.',
    '.oro..oro.',
    '..orrrro..',
    '...oooo...',
    '..........',
  ],
}

/** A unit joining your army mid-chapter: a blue figure, the colour of your starting tiles. */
export const JOINER = figure('#3b82f6', '#1e4fa8')

/**
 * The colour-blind friendly markers (the map page's switch, off by default): each army a shape or an edge of its own, in Okabe and Ito's
 * colours, which stay apart for red-green and blue-yellow colour blindness alike. Foes are vermillion dots, green units bluish-green
 * diamonds and figures edged in white, partner and neutral units yellow triangles, units joining you sky blue, and arrivals hollow in
 * orange (the ring, a dark figure edged in orange, the skull edged in orange).
 */
export const COLOUR_BLIND = (() => {
  const vermillion = { o: '#4a1800', r: '#d55e00', l: '#f2a36b' }
  const white = '#f5f5f5'
  return {
    commonEnemy: { palette: vermillion, rows: COMMON_ENEMY.rows } as Sprite,
    commonPair: { palette: vermillion, rows: COMMON_PAIR.rows } as Sprite,
    namedEnemy: figure('#d55e00', '#8a3c00'),
    commonAlly: {
      palette: { o: white, r: '#009e73', l: '#7fd6bb' },
      rows: [
        '..........',
        '....oo....',
        '...orro...',
        '..orlrro..',
        '.orrrrrro.',
        '.orrrrrro.',
        '..orrrro..',
        '...orro...',
        '....oo....',
        '..........',
      ],
    } as Sprite,
    ally: figure('#009e73', '#006b4e', white),
    commonPartner: {
      palette: { o: '#4a4300', r: '#f0e442', l: '#fbf6b5' },
      rows: [
        '..........',
        '....oo....',
        '...orro...',
        '...orro...',
        '..orlrro..',
        '..orrrro..',
        '.orrrrrro.',
        '.orrrrrro.',
        '.oooooooo.',
        '..........',
      ],
    } as Sprite,
    partner: figure('#f0e442', '#a39a1d'),
    joiner: figure('#56b4e9', '#2b7bb0'),
    reinforcement: { palette: { o: '#3d2600', r: '#e69f00' }, rows: REINFORCEMENT.rows } as Sprite,
    namedReinforcement: figure('#3a2a14', '#24190b', '#e69f00'),
    bossReinforcement: { ...SKULL, palette: { ...SKULL.palette, o: '#e69f00' } } as Sprite,
  }
})()

/** Badge for "drops an item on defeat": a little gold sack, drawn in a tile's top-right corner. */
export const DROP_BADGE: Sprite = {
  palette: { o: '#3a240f', y: '#e3b341', l: '#fbe7a1', s: '#a8781f', t: '#c98a2b' },
  rows: [
    '..........',
    '...t..t...',
    '....tt....',
    '...oyyo...',
    '..oyyyyo..',
    '.oylyyyso.',
    '.oyyyyyso.',
    '.oyyyysso.',
    '..oooooo..',
    '..........',
  ],
}

/** Badge for a boss or named foe that can be captured: a coil of rope, drawn in the bottom-right corner. */
export const CAPTURE_BADGE: Sprite = {
  palette: { o: '#3a2a12', r: '#c9a066', l: '#ead2a0' },
  rows: [
    '..........',
    '...oooo...',
    '..orrlro..',
    '.oro..oro.',
    '.or....ro.',
    '.or....ro.',
    '.oro..oro.',
    '..orrrrooo',
    '...oooo.oo',
    '..........',
  ],
}

/** Badge for a foe holding something rare you can take from it but it doesn't drop (a thief's Steal, or a capture): a cut gem,
 * drawn in the top-left corner. */
export const STEAL_BADGE: Sprite = {
  palette: { o: '#3d1238', l: '#ffe1f7', c: '#e45bc9', d: '#9c2d8c' },
  rows: [
    '..........',
    '..oooooo..',
    '.olllccdo.',
    'olccccccdo',
    'oooooooooo',
    '.occccddo.',
    '..occcdo..',
    '...ocdo...',
    '....oo....',
    '..........',
  ],
}

/* Weapon notes: what a weapon is effective against, and its special rules. */

/** A knight's helm: effective against armoured units. */
export const ARMOR_HELM: Sprite = {
  palette: { o: '#2b2b33', l: '#e4e6ea', m: '#a9aeb8', d: '#6f7480', k: '#1a1a20' },
  rows: [
    '...oooo...',
    '..ollmmo..',
    '.ollmmmdo.',
    '.olmmmmdo.',
    '.okkkkkko.',
    '.ommmmmdo.',
    '.omdmdmdo.',
    '.ommmmmdo.',
    '..oddddo..',
    '...oooo...',
  ],
}

/** A dragon's head: effective against dragons. */
export const DRAGON_HEAD: Sprite = {
  palette: { o: '#1d2e1a', g: '#5c9a3c', h: '#c9b77a', y: '#f2d24b', w: '#f4f1e6' },
  rows: [
    'oo........',
    '.ohoo.....',
    '..oggooo..',
    '.ogyggggo.',
    '.ogggggggo',
    '.oggggwwwo',
    '.oggoooooo',
    '.oggwwwo..',
    '..ogggggo.',
    '...ooooo..',
  ],
}

/** Grima: a horned purple head with its six red eyes, effective against Grima (Awakening's Falchions), apart from the dragons' head. */
export const GRIMA: Sprite = {
  palette: { k: '#1a0b24', p: '#4c1d95', r: '#ef4444' },
  rows: [
    'k........k',
    'kk......kk',
    '.kkkkkkkk.',
    '.kprpprpk.',
    '.kppppppk.',
    '.kprpprpk.',
    '.kppppppk.',
    '.kprpprpk.',
    '..kppppk..',
    '...kkkk...',
  ],
}

/** A wing: effective against fliers. */
export const WING: Sprite = {
  palette: { o: '#3a3f4a', l: '#f6f7fb', s: '#b9c0cf' },
  rows: [
    '.......oo.',
    '.....oollo',
    '...oollllo',
    '.oolllllo.',
    'olllllllo.',
    'olslslslo.',
    '.olslslo..',
    '..olslo...',
    '...ooo....',
    '..........',
  ],
}

/** A cracked stretch of wall: effective against breakable doors and walls (Path of Radiance's axes). */
export const BREACH: Sprite = {
  palette: { o: '#2b2b33', s: '#a9a39a', l: '#d8d2c6', d: '#6d675f', k: '#1a1a20' },
  rows: [
    'oooooooooo',
    'olslskslso',
    'oddddkdddo',
    'oslskslslo',
    'odddkddddo',
    'oslkslslso',
    'oddkdddddo',
    'oslskslslo',
    'oddddkdddo',
    'oooooooooo',
  ],
}

/** A horse's head: effective against mounted units (and, in Fates, beasts). */
export const HORSE_HEAD: Sprite = {
  palette: { o: '#2a1a0e', b: '#a5703f', m: '#4a2f17', y: '#111111', n: '#7a5030' },
  rows: [
    '....o.o...',
    '...obobo..',
    '..obbbbmo.',
    '.obybbbmo.',
    'obbbbbbbmo',
    'onbbbbbbmo',
    '.oobbbbbmo',
    '...obbbbmo',
    '...obbbbbo',
    '...ooooooo',
  ],
}

/** A horned mask: effective against monsters (Faceless, Stoneborn and the like). */
export const MONSTER: Sprite = {
  palette: { o: '#22142c', p: '#7b4fa3', y: '#f6e05e', w: '#efe7d3' },
  rows: [
    '.o......o.',
    '.oo....oo.',
    '..oooooo..',
    '.oppppppo.',
    '.oyyppyyo.',
    '.oppppppo.',
    '.opwpwpwo.',
    '..oppppo..',
    '...oooo...',
    '..........',
  ],
}

/** A sword: effective against sword users. */
export const SWORD_ICON: Sprite = {
  palette: { s: '#5c6370', l: '#e8ebf0', g: '#d4a72c', b: '#7a4e25' },
  rows: [
    '....ls....',
    '....ls....',
    '....ls....',
    '....ls....',
    '....ls....',
    '..gggggg..',
    '....bb....',
    '....bb....',
    '....gg....',
    '..........',
  ],
}

/** A lance: effective against lance users. */
export const LANCE_ICON: Sprite = {
  palette: { s: '#5c6370', l: '#e8ebf0', b: '#8a5a2b' },
  rows: [
    '....ss....',
    '...slls...',
    '..slllls..',
    '..ssssss..',
    '....bb....',
    '....bb....',
    '....bb....',
    '....bb....',
    '....bb....',
    '....bb....',
  ],
}

/** A double-headed axe: effective against axe users. */
export const AXE_ICON: Sprite = {
  palette: { s: '#5c6370', l: '#e8ebf0', b: '#8a5a2b' },
  rows: [
    '....bb....',
    'ss..bb..ss',
    'slssbbssls',
    'sllsbbslls',
    'slssbbssls',
    'ss..bb..ss',
    '....bb....',
    '....bb....',
    '....bb....',
    '....bb....',
  ],
}

/** A tome: effective against tome users. */
export const TOME_ICON: Sprite = {
  palette: { o: '#2a1610', r: '#a8322a', y: '#e8c14a', p: '#efe6cf' },
  rows: [
    '..........',
    '.oooooooo.',
    '.orrrrrpo.',
    '.orryrrpo.',
    '.oryyyrpo.',
    '.orryrrpo.',
    '.orrrrrpo.',
    '.oooooooo.',
    '..........',
    '..........',
  ],
}

/** A magic sparkle: the weapon hits with Magic against Resistance. */
export const MAGIC: Sprite = {
  palette: { p: '#8b6cf0', l: '#efeaff' },
  rows: [
    '....pp....',
    '....pp....',
    '...pllp...',
    'pppllllppp',
    'pppllllppp',
    '...pllp...',
    '....pp....',
    '....pp....',
    '..........',
    '..........',
  ],
}

/** An upside-down triangle: reverses the weapon triangle (and doubles its effects). */
export const REVERSED_TRIANGLE: Sprite = {
  palette: { o: '#0f3b44', c: '#38c6d9', l: '#a6eef7' },
  rows: [
    'oooooooooo',
    'olccccccco',
    '.occcccco.',
    '.occcccco.',
    '..occcco..',
    '..occcco..',
    '...occo...',
    '...occo...',
    '....oo....',
    '..........',
  ],
}

/** A crit spark crossed out: can't land critical hits. */
export const NO_CRIT: Sprite = {
  palette: { r: '#e0453a', y: '#f2c94c' },
  rows: [
    '...rrrr...',
    '.rr....rr.',
    '.r..y.rrr.',
    'r..yyrr..r',
    'r.yyrryy.r',
    'r..rryy..r',
    'r.rr.y...r',
    '.rrr....r.',
    '.rr....rr.',
    '...rrrr...',
  ],
}

/** Two strikes with the second crossed out: can't make a follow-up attack. */
export const NO_FOLLOW_UP: Sprite = {
  palette: { w: '#e5e7eb', d: '#6b7280', r: '#e0453a' },
  rows: [
    '..........',
    '.ww...dd..',
    '..ww...dd.',
    '...ww...dd',
    '..ww..dd..',
    '.ww..dd...',
    '......r..r',
    '.......rr.',
    '.......rr.',
    '......r..r',
  ],
}

/** A gold ×2: the Brave weapons' two hits in a row (in Fates only when it starts the fight). */
export const BRAVE: Sprite = {
  palette: { y: '#e8c14a' },
  rows: [
    '..........',
    '.......yy.',
    'y...y.y..y',
    '.y.y.....y',
    '..y.....y.',
    '.y.y...y..',
    'y...y.y...',
    '......yyyy',
    '..........',
    '..........',
  ],
}

/** A red up-arrow: the weapon's Mt doubles (on counterattacks, when attacking, or when Skill is higher). */
export const MIGHT_UP: Sprite = {
  palette: { o: '#4a0f0c', r: '#e0453a' },
  rows: [
    '....oo....',
    '...orro...',
    '..orrrro..',
    '.orrrrrro.',
    'oooorroooo',
    '...orro...',
    '...orro...',
    '...orro...',
    '...orro...',
    '...oooo...',
  ],
}

/** A crack: a wall or partition that can be attacked down. Light, so it shows on dark wall tiles. */
/** A change the chapter's script makes to the map (the user: apart from a wall you break, so the two can't be mixed up): a gold
 * star burst on its tile, tap it for what changes and when. */
export const MAP_EVENT: Sprite = {
  palette: { o: '#2a2112', y: '#f2c94c', w: '#fff3c4' },
  rows: [
    '....o.....',
    '...oyo....',
    '.o.oyo.o..',
    '.oyoyoyo..',
    '..oywwyo..',
    'ooyywwyyoo',
    '..oyyyyo..',
    '.oyo.oyo..',
    '.oo...oo..',
    '..........',
  ],
}

export const CRACK: Sprite = {
  palette: { l: '#f1e3c2', d: '#1c1712' },
  rows: [
    '....l.....',
    '....ld....',
    '...ld.....',
    '...lld....',
    '.....ld...',
    '......lld.',
    '.....ld...',
    '....ld....',
    '..lld.....',
    '..........',
  ],
}

/** A paw print: effective against laguz (Path of Radiance's beast, bird and dragon tribes). */
export const PAW: Sprite = {
  palette: { b: '#d39a5c' },
  rows: [
    '..bb..bb..',
    '..bb..bb..',
    'bb......bb',
    'bb......bb',
    '...bbbb...',
    '..bbbbbb..',
    '..bbbbbb..',
    '...bbbb...',
    '..........',
    '..........',
  ],
}

/** A lion's face in its mane: effective against beast laguz (Path of Radiance). */
export const LION_HEAD: Sprite = {
  palette: { m: '#9a4d1c', f: '#e8b04a', e: '#1a1208', n: '#5a2e14' },
  rows: [
    '..mmmmmm..',
    '.mmmmmmmm.',
    'mmmffffmmm',
    'mmffffffmm',
    'mfeffffefm',
    'mffffffffm',
    'mmffnnffmm',
    '.mmfnnfmm.',
    '..mmffmm..',
    '...mmmm...',
  ],
}

/** A grey boulder: rolls down a fixed path when set off (Path of Radiance Ch.25). */
export const BOULDER: Sprite = {
  palette: { o: '#2b2724', g: '#8a8580', l: '#c4beb6', d: '#5e5954' },
  rows: [
    '..........',
    '...oooo...',
    '..ollggo..',
    '.ollgggdo.',
    '.olggggdo.',
    '.oggggddo.',
    '.ogggdddo.',
    '..odddoo..',
    '...ooo....',
    '..........',
  ],
}

/** A heap of a few stones no unit crosses (Echoes' Rock and Stones, the shrines' heaps: the user, a few stones, not one boulder like
 * the pushable rocks or rubble's three small pebbles): a stone on two at its foot. */
export const STONE_PILE: Sprite = {
  palette: { o: '#2b2724', g: '#8a8580', l: '#c4beb6', d: '#5e5954' },
  rows: [
    '..........',
    '....ooo...',
    '...olggo..',
    '...ogggdo.',
    '.ooooddoo.',
    'olllgoolgo',
    'olgggdolgo',
    'ogggddogdo',
    '.oddddoddo',
    '..oooo.oo.',
  ],
}

/** A gold glint: something buried here to dig up. */
export const BURIED: Sprite = {
  palette: { y: '#c2410c', w: '#fff7ed' },
  rows: [
    '....y.....',
    '....y.....',
    '...ywy....',
    'yyywwwyyy.',
    '...ywy....',
    '....y...y.',
    '....y..ywy',
    '........y.',
    '..........',
    '..........',
  ],
}

/** A shiny spot (Fates' challenge battles): an eight-rayed cyan sparkle, apart from the orange glint of something buried. */
export const SHINY: Sprite = {
  palette: { c: '#22d3ee', w: '#ecfeff' },
  rows: [
    '....c.....',
    '.c..c..c..',
    '..c.c.c...',
    '...cwc....',
    'cccwwwccc.',
    '...cwc....',
    '..c.c.c...',
    '.c..c..c..',
    '....c.....',
    '..........',
  ],
}

/** An event tile (Awakening): the question-mark bubble the game shows over a unit that stops on one. */
export const EVENT_TILE: Sprite = {
  palette: { b: '#facc15', q: '#1c1917' },
  rows: [
    '.bbbbbbb..',
    'bbbqqqbbb.',
    'bbqbbbqbb.',
    'bbbbbbqbb.',
    'bbbbbqbbb.',
    'bbbbqbbbb.',
    'bbbbbbbbb.',
    '.bbbqbbb..',
    '...bb.....',
    '...b......',
  ],
}

/** A ballista: a wooden frame with a drawn bow and a bolt laid on it. */
export const BALLISTA: Sprite = {
  palette: { o: '#2b1d10', w: '#9a6b3a', l: '#d9b27a', s: '#cbd5e1' },
  rows: [
    '..o....o..',
    '.ol....lo.',
    'ol..ss..lo',
    'o..oswo..o',
    '...owwo...',
    '..oowwoo..',
    '..owwwwo..',
    '.ow.ww.wo.',
    '.o..oo..o.',
    '..........',
  ],
}

/** A house on fire (Radiant Dawn Part 3 Ch.9's arson): flames alone, unlike the torch on its stick. */
export const FLAME: Sprite = {
  palette: { o: '#7c2d12', r: '#ea580c', y: '#fde047', w: '#fef9c3' },
  rows: [
    '....o.....',
    '...oro..o.',
    '...orro.ro',
    '..orrro.ro',
    '.orryrrorr',
    '.orryyrrro',
    'orryywyrro',
    'orryywyyro',
    '.orryyyro.',
    '..oooooo..',
  ],
}

/** A gas vent (The Blazing Blade's and The Sacred Stones' traps): purple gas puffing up from an iron grate. */
export const GAS_VENT: Sprite = {
  palette: { o: '#3f3f46', d: '#18181b', p: '#6b21a8', g: '#c084fc' },
  rows: [
    '..pp..pp..',
    '.pggppggp.',
    '..pggggp..',
    '...pggp...',
    '....pp....',
    '.oooooooo.',
    '.odododoo.',
    '.oooooooo.',
    '.odododoo.',
    '.oooooooo.',
  ],
}

/** An arrow launcher (The Sacred Stones' Tower): an arrow rising from its slot in the floor. */
export const ARROW_TRAP: Sprite = {
  palette: { w: '#e5e7eb', b: '#92400e', f: '#dc2626', o: '#3f3f46', d: '#18181b' },
  rows: [
    '....w.....',
    '...www....',
    '..wwwww...',
    '....b.....',
    '....b.....',
    '...fbf....',
    '..f.b.f...',
    '..f.b.f...',
    '.oooooooo.',
    '.oddddddo.',
  ],
}

/** Radiant Dawn's Tower floors: a healing ring, and three shields for Def, Def x2 and Res. */
export const HEAL_FLOOR: Sprite = {
  palette: { o: '#14532d', g: '#4ade80', w: '#f0fdf4' },
  rows: [
    '..oooooo..',
    '.oggggggo.',
    'oggowwoggo',
    'oggowwoggo',
    'ogwwwwwwgo',
    'ogwwwwwwgo',
    'oggowwoggo',
    'oggowwoggo',
    '.oggggggo.',
    '..oooooo..',
  ],
}
/** The Tower's Defense, strong Defense and Resistance floors (Radiant Dawn's Endgame), as patterns laid in its flagstone rather than
 * an icon on each tile (the user: with nearly every tile one, icons were too busy). Each joins its neighbours edge to edge; a map
 * takes its own design for each kind (`floorPattern`). */
export const FLOOR_PATTERNS: Record<'def' | 'def2' | 'res' | 'heal' | 'ward' | 'avo', Sprite[]> = {
  // A floor that gives Avoid where the map's Def floors look alike (Three Houses' Avo Floor beside its Cover: the user, two kinds of
  // tile drawn alike): a gold ring round a dot, joined corner to corner by faint studs (the user's third look: not chevrons, which
  // read as a ledge's).
  avo: [
    {
      palette: { t: 'rgba(250, 210, 110, 0.6)', l: 'rgba(255, 240, 190, 0.22)' },
      rows: [
        'l........l',
        '...tttt...',
        '..t....t..',
        '.t......t.',
        '.t..tt..t.',
        '.t..tt..t.',
        '.t......t.',
        '..t....t..',
        '...tttt...',
        'l........l',
      ],
    },
  ],
  // Thracia 776's magic floors and seals: a pattern laid over three tiles by three, its pieces a-i by place (the user: a 3x3 pattern
  // for the sigils, with no symbols in it): a frame knotted at its corners, a diamond through the middle, a square at the heart.
  ward: [
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..........',
        '.lll......',
        '.lllllllll',
        '.lll......',
        '..l.kkkkkk',
        '..l.k.....',
        '..l.k.....',
        '..l.k.....',
        '..l.k.....',
        '..l.k....l',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..........',
        '..........',
        'llllllllll',
        '..........',
        'kkkkllkkkk',
        '...l..l...',
        '..l....l..',
        '.l......l.',
        'l........l',
        '..........',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..........',
        '......lll.',
        'lllllllll.',
        '......lll.',
        'kkkkkk.l..',
        '.....k.l..',
        '.....k.l..',
        '.....k.l..',
        '.....k.l..',
        'l....k.l..',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..l.k...l.',
        '..l.k..l..',
        '..l.k.l...',
        '..l.kl....',
        '..l.l.....',
        '..l.l.....',
        '..l.kl....',
        '..l.k.l...',
        '..l.k..l..',
        '..l.k...l.',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..........',
        '..........',
        '..llllll..',
        '..l....l..',
        '..l.kk.l..',
        '..l.kk.l..',
        '..l....l..',
        '..llllll..',
        '..........',
        '..........',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '.l...k.l..',
        '..l..k.l..',
        '...l.k.l..',
        '....lk.l..',
        '.....l.l..',
        '.....l.l..',
        '....lk.l..',
        '...l.k.l..',
        '..l..k.l..',
        '.l...k.l..',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..l.k....l',
        '..l.k.....',
        '..l.k.....',
        '..l.k.....',
        '..l.k.....',
        '..l.kkkkkk',
        '.lll......',
        '.lllllllll',
        '.lll......',
        '..........',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        '..........',
        'l........l',
        '.l......l.',
        '..l....l..',
        '...l..l...',
        'kkkkllkkkk',
        '..........',
        'llllllllll',
        '..........',
        '..........',
      ],
    },
    {
      palette: { l: 'rgba(225, 205, 255, 0.55)', k: 'rgba(40, 20, 70, 0.4)' },
      rows: [
        'l....k.l..',
        '.....k.l..',
        '.....k.l..',
        '.....k.l..',
        '.....k.l..',
        'kkkkkk.l..',
        '......lll.',
        'lllllllll.',
        '......lll.',
        '..........',
      ],
    },
  ],
  // A healing floor (the Tower's, Radiant Dawn's Endgame): a green lattice of crosses laid in the floor, joining tile to tile (the
  // user: a heal tile texture, not a badge on each).
  heal: [
    {
      palette: { t: 'rgba(120, 210, 140, 0.5)', l: 'rgba(220, 255, 225, 0.2)' },
      rows: [
        '....tl....',
        '....tl....',
        '...tttt...',
        '..tt..tt..',
        'tttt..tttt',
        'llll..llll',
        '..tt..tt..',
        '...tttt...',
        '....tl....',
        '....tl....',
      ],
    },
  ],
  def: [
    {
      palette: { t: 'rgba(222, 228, 234, 0.5)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '....tt....',
        '...tllt...',
        '..tl..lt..',
        '.tl....lt.',
        'tl......lt',
        'tl......lt',
        '.tl....lt.',
        '..tl..lt..',
        '...tllt...',
        '....tt....',
      ],
    },
    {
      palette: { t: 'rgba(222, 228, 234, 0.5)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        'l........l',
        '.tttttttt.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.tttttttt.',
        'l........l',
      ],
    },
    {
      palette: { t: 'rgba(222, 228, 234, 0.5)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '....tl....',
        '....tl....',
        '....tl....',
        '....tl....',
        'tttttttttt',
        'lllltlllll',
        '....tl....',
        '....tl....',
        '....tl....',
        '....tl....',
      ],
    },
    {
      palette: { t: 'rgba(222, 228, 234, 0.5)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '.t......t.',
        'tt..tt..tt',
        '..tt..tt..',
        '..t....t..',
        '.t......t.',
        '.t......t.',
        '..t....t..',
        '..tt..tt..',
        'tt..tt..tt',
        '.t......t.',
      ],
    },
    {
      palette: { t: 'rgba(222, 228, 234, 0.5)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        'tl...tl...',
        'l...tl...t',
        '...tl...tl',
        '..tl...tl.',
        '.tl...tl..',
        'tl...tl...',
        'l...tl...t',
        '...tl...tl',
        '..tl...tl.',
        '.tl...tl..',
      ],
    },
  ],
  def2: [
    {
      palette: { t: 'rgba(241, 210, 122, 0.6)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '....tt....',
        '...tllt...',
        '..tl..lt..',
        '.tl....lt.',
        'tl......lt',
        'tl......lt',
        '.tl....lt.',
        '..tl..lt..',
        '...tllt...',
        '....tt....',
      ],
    },
    {
      palette: { t: 'rgba(241, 210, 122, 0.6)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        'l........l',
        '.tttttttt.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.tttttttt.',
        'l........l',
      ],
    },
    {
      palette: { t: 'rgba(241, 210, 122, 0.6)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '....tl....',
        '....tl....',
        '....tl....',
        '....tl....',
        'tttttttttt',
        'lllltlllll',
        '....tl....',
        '....tl....',
        '....tl....',
        '....tl....',
      ],
    },
    {
      palette: { t: 'rgba(241, 210, 122, 0.6)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '.t......t.',
        'tt..tt..tt',
        '..tt..tt..',
        '..t....t..',
        '.t......t.',
        '.t......t.',
        '..t....t..',
        '..tt..tt..',
        'tt..tt..tt',
        '.t......t.',
      ],
    },
    {
      palette: { t: 'rgba(241, 210, 122, 0.6)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        'tl...tl...',
        'l...tl...t',
        '...tl...tl',
        '..tl...tl.',
        '.tl...tl..',
        'tl...tl...',
        'l...tl...t',
        '...tl...tl',
        '..tl...tl.',
        '.tl...tl..',
      ],
    },
  ],
  res: [
    {
      palette: { t: 'rgba(206, 168, 242, 0.55)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '....tt....',
        '...tllt...',
        '..tl..lt..',
        '.tl....lt.',
        'tl......lt',
        'tl......lt',
        '.tl....lt.',
        '..tl..lt..',
        '...tllt...',
        '....tt....',
      ],
    },
    {
      palette: { t: 'rgba(206, 168, 242, 0.55)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        'l........l',
        '.tttttttt.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.t......t.',
        '.tttttttt.',
        'l........l',
      ],
    },
    {
      palette: { t: 'rgba(206, 168, 242, 0.55)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '....tl....',
        '....tl....',
        '....tl....',
        '....tl....',
        'tttttttttt',
        'lllltlllll',
        '....tl....',
        '....tl....',
        '....tl....',
        '....tl....',
      ],
    },
    {
      palette: { t: 'rgba(206, 168, 242, 0.55)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        '.t......t.',
        'tt..tt..tt',
        '..tt..tt..',
        '..t....t..',
        '.t......t.',
        '.t......t.',
        '..t....t..',
        '..tt..tt..',
        'tt..tt..tt',
        '.t......t.',
      ],
    },
    {
      palette: { t: 'rgba(206, 168, 242, 0.55)', l: 'rgba(255, 255, 255, 0.16)' },
      rows: [
        'tl...tl...',
        'l...tl...t',
        '...tl...tl',
        '..tl...tl.',
        '.tl...tl..',
        'tl...tl...',
        'l...tl...t',
        '...tl...tl',
        '..tl...tl.',
        '.tl...tl..',
      ],
    },
  ],
}

/** The Tower's Defense and Resistance floors (Radiant Dawn), as the game draws them: the hall's own flagstone with an emblem inlaid in a
 * carved square (the user's call: the floor's colour and texture, not a big shield). Drawn over the map's floor colour, so the carving
 * is a shade of it: a silver shield (Def +10), a gold one (Def +15), a violet rune (Res). */
const SIGIL_PALETTE = { d: 'rgba(0,0,0,0.22)', l: 'rgba(255,255,255,0.2)', o: 'rgba(0,0,0,0.42)' }
export const DEF_SIGIL: Sprite = {
  palette: { ...SIGIL_PALETTE, s: '#dfe3e8', S: '#a9b0b8' },
  rows: [
    '..........',
    '.dddddddd.',
    '.d......l.',
    '.d.osso.l.',
    '.d.osSo.l.',
    '.d.osSo.l.',
    '.d..oo..l.',
    '.d......l.',
    '.dllllllll',
    '..........',
  ],
}
export const DEF2_SIGIL: Sprite = {
  palette: { ...SIGIL_PALETTE, s: '#f1d27a', S: '#b8902e' },
  rows: [
    '..........',
    '.dddddddd.',
    '.d......l.',
    '.d.osso.l.',
    '.d.oSSo.l.',
    '.d.osSo.l.',
    '.d..oo..l.',
    '.d......l.',
    '.dllllllll',
    '..........',
  ],
}
export const RES_SIGIL: Sprite = {
  palette: { ...SIGIL_PALETTE, v: '#cfa8f2', V: '#8e5cc4' },
  rows: [
    '..........',
    '.dddddddd.',
    '.d......l.',
    '.d..ov..l.',
    '.d.ovVv.l.',
    '.d..vVo.l.',
    '.d...o..l.',
    '.d......l.',
    '.dllllllll',
    '..........',
  ],
}

export const DEF_FLOOR: Sprite = {
  palette: { o: '#1f2937', l: '#e5e7eb', m: '#9ca3af', d: '#6b7280' },
  rows: [
    '.oooooooo.',
    '.ollllmmo.',
    '.olllmmmo.',
    '.ollmmmdo.',
    '.ollmmmdo.',
    '.olmmmddo.',
    '..ommmdo..',
    '..ommddo..',
    '...oddo...',
    '....oo....',
  ],
}
export const DEF2_FLOOR: Sprite = {
  palette: { o: '#713f12', y: '#fde047', g: '#ca8a04', d: '#854d0e' },
  rows: [
    '.oooooooo.',
    '.oyyyyygo.',
    '.oddddddo.',
    '.oyyyyggo.',
    '.oddddddo.',
    '.oyyyggdo.',
    '..oyyggo..',
    '..oyggdo..',
    '...oggo...',
    '....oo....',
  ],
}
export const RES_FLOOR: Sprite = {
  palette: { o: '#3b0764', v: '#a855f7', l: '#e9d5ff', w: '#ffffff' },
  rows: [
    '.oooooooo.',
    '.ovvvvvvo.',
    '.ovvwvvvo.',
    '.ovwwwvvo.',
    '.ovvwvvvo.',
    '.ovvvvlvo.',
    '..ovvvlo..',
    '..ovvllo..',
    '...ovlo...',
    '....oo....',
  ],
}

/** Burning ground (Radiant Dawn Part 3 Ch.8): low flames licking up from glowing cracks in the floor, unlike
 * the single tall flame of a burning house. */
export const BURNING_GROUND: Sprite = {
  palette: { o: '#7c2d12', r: '#ea580c', y: '#fde047', k: '#451a03' },
  rows: [
    '..........',
    '.o....o...',
    '.ro..oro..',
    'ory.oryro.',
    'oryroyyrro',
    'ryyyyyyyyr',
    'kkrkkkrkkk',
    'kyykkkkyyk',
    'kkkkyykkkk',
    'kkkkkkkkkk',
  ],
}

/** Bamboo spikes: three sharpened stakes, cut on the slant, standing out of the ground. */
export const SPIKES: Sprite = {
  palette: { g: '#a3b86c', d: '#5f7a2e', k: '#5b4a2a' },
  rows: [
    '..........',
    '.g...g....',
    '.gg..gg..g',
    '.gd..gd..g',
    '.gd..gd.gg',
    '.gd..gd.gd',
    '.gd..gd.gd',
    '.gd..gd.gd',
    'kkkkkkkkkk',
    '..........',
  ],
}

/** Revelation 26's guardian floor (守護床: Avo +40, heals 20%): a golden ring with a sparkle at its heart. */
export const WARD: Sprite = {
  palette: { o: '#b45309', y: '#facc15', w: '#fffbeb' },
  rows: [
    '..........',
    '..oooooo..',
    '.o..yy..o.',
    'o...yy...o',
    'o.yywwyy.o',
    'o.yywwyy.o',
    'o...yy...o',
    '.o..yy..o.',
    '..oooooo..',
    '..........',
  ],
}

/** A summoning sigil (Birthright's Endgame, 召喚床: costs 2 to cross): a purple circle with a triangle drawn in it. */
export const SIGIL: Sprite = {
  palette: { p: '#3b0764', l: '#fae8ff' },
  rows: [
    '..pppppp..',
    '.p......p.',
    'p...ll...p',
    'p..l..l..p',
    'p.l....l.p',
    'p.llllll.p',
    'p........p',
    '.p......p.',
    '..pppppp..',
    '..........',
  ],
}

/** A fissure (亀裂: Def -1, Avo -20): a wide rift splitting the ground across, unlike a breakable wall's thin upright crack. */
export const FISSURE: Sprite = {
  palette: { k: '#1c1410', e: '#b08a64' },
  rows: [
    '..........',
    '..........',
    '.e.....e..',
    'ekee..ekee',
    'kkkkeekkkk',
    '.kkkkkkkk.',
    '..kk..kk..',
    '...k...k..',
    '..........',
    '..........',
  ],
}

/** An acid bog (毒沼: 10% of HP a turn): bubbles rising from a purple pool. */
export const ACID_BOG: Sprite = {
  palette: { p: '#6b2f8a', l: '#d8b4fe', o: '#4c1d63' },
  rows: [
    '..........',
    '......lo..',
    '..lo..oo..',
    '..oo......',
    '.....lo...',
    '.....oo...',
    '.pppppppp.',
    'pplppppppp',
    'ppppppplpp',
    '.pppppppp.',
  ],
}

/** Muck (Def -1, Avo -20, 20% of HP a turn, slow going): lumps of brown mud. */
export const MUCK: Sprite = {
  palette: { m: '#94704a', l: '#d2ae84', o: '#2e2014' },
  rows: [
    '..........',
    '..........',
    '...mm.....',
    '..mlmm.mm.',
    '.mmmmmmlm.',
    'mmlmmmmmmm',
    'mmmmmlmmmm',
    'oooooooooo',
    '..........',
    '..........',
  ],
}

/** Caltrops (撒菱: Def -3, Avo -30, 30% of HP a turn): three iron spikes scattered on the floor. */
export const CALTROPS: Sprite = {
  palette: { g: '#cbd5e1', d: '#475569' },
  rows: [
    '..........',
    '..g.......',
    '.gdg...g..',
    '..d...gdg.',
    '.......d..',
    '...g......',
    '..gdg..g..',
    '...d..gdg.',
    '.......d..',
    '..........',
  ],
}

/** A pit: a hole in the boards, its broken planks around the rim. */
export const PIT: Sprite = {
  palette: { o: '#1a140e', p: '#8a6a44', l: '#b08a5a', d: '#0b0912' },
  rows: [
    '..........',
    '.pl..lp...',
    'plooooolp.',
    '.oddddddo.',
    'lodddddddo',
    '.oddddddol',
    'ploddddop.',
    '.loooooo..',
    '..pl..lp..',
    '..........',
  ],
}

/** A hidden pit not yet sprung (Path of Radiance's Ch.23, Radiant Dawn's Part 3 Ch.11): the ground it hides under, with only a
 * trapdoor's faint seam, drawn faded over it (the user, 2026-12-24: the bridge until it springs, then the hole; not a hole from the
 * start). */
export const HIDDEN_PIT: Sprite = {
  palette: { d: '#2a231c' },
  rows: [
    '..........',
    '.dd.dd.dd.',
    '.d......d.',
    '..........',
    '.d......d.',
    '.d......d.',
    '..........',
    '.d......d.',
    '.dd.dd.dd.',
    '..........',
  ],
}

/** A mountain trail (Def +1, Avo +10; slow for armour and horses): a winding footpath. */
export const TRAIL: Sprite = {
  palette: { p: '#d8bf8a', d: '#6b5233' },
  rows: [
    '..........',
    '..pp......',
    '...pp..d..',
    '....pp....',
    '...pp.....',
    '..pp...d..',
    '...pp.....',
    '.d..pp....',
    '.....pp...',
    '..........',
  ],
}

/** The coast (Path of Radiance: a trail's stats by the sea): foam breaking on sand. */
/** A coast's other looks, picked tile by tile so a beach doesn't repeat (the user's call): a lone wave, sand with a shell, wet
 * sand and a line of foam, pebbles. */
export const COAST_VARIANTS: Sprite[] = [
  {
    palette: { w: '#eef5f7', b: '#5fa3bd', g: '#8f7a52' },
    rows: [
      '..........',
      '......g...',
      '..........',
      '..ww...ww.',
      '.w..wbw..w',
      '......w...',
      '..........',
      '.g........',
      '.......g..',
      '..........',
    ],
  },
  {
    palette: { s: '#f3e3d2', S: '#d19a8a', g: '#8f7a52' },
    rows: [
      '..........',
      '...g......',
      '........g.',
      '..........',
      '....sSs...',
      '...sSsSs..',
      '...sssss..',
      '.g........',
      '......g...',
      '..........',
    ],
  },
  {
    palette: { d: '#97815a', w: '#eef5f7', g: '#8f7a52' },
    rows: [
      '..........',
      '.g.....g..',
      '..........',
      '..dddd....',
      '.dddddddd.',
      '..dddddd..',
      '..........',
      'ww..ww..ww',
      '..ww..ww..',
      '..........',
    ],
  },
  {
    palette: { p: '#cfc6b4', P: '#8e8573', g: '#8f7a52' },
    rows: [
      '..........',
      '..pp......',
      '..PP...g..',
      '.......pp.',
      '.g.....PP.',
      '..........',
      '....pp....',
      '....PP..g.',
      '.g........',
      '..........',
    ],
  },
]

export const COAST: Sprite = {
  palette: { w: '#eef5f7', b: '#5fa3bd' },
  rows: [
    '..........',
    '.ww...ww..',
    'w..wbw..w.',
    '....w....w',
    '..........',
    '..........',
    '.ww...ww..',
    'w..wbw..w.',
    '....w....w',
    '..........',
  ],
}

/** Supplies to burn (Radiant Dawn Part 3 Ch.3): grain sacks with a flame licking at them. */
export const SUPPLIES: Sprite = {
  palette: { o: '#3a2a1a', s: '#d6b77a', d: '#a8864d', t: '#7a5a2e', y: '#fde047', r: '#f97316' },
  rows: [
    '.......y..',
    '......yry.',
    '..oo..rrr.',
    '.osso..r..',
    '.ossdoo...',
    'osssdtso..',
    'ossdtsssdo',
    'osssttssdo',
    '.oodoossdo',
    '...oooooo.',
  ],
}

/** An armory (The Binding Blade): a striped shop awning over crossed swords. */
export const ARMORY: Sprite = {
  palette: { a: '#b5452f', w: '#f0e6d2', o: OUTLINE, l: '#e8ebf0', g: '#d4a72c', b: '#7a4e25' },
  rows: [
    '.awawawaw.',
    'awawawawaw',
    'oooooooooo',
    '.l......l.',
    '..l....l..',
    '...l..l...',
    '....ll....',
    '...gllg...',
    '..gb..bg..',
    '.b......b.',
  ],
}

/** A vendor (item shop): a blue-striped awning over a potion. */
export const VENDOR: Sprite = {
  palette: { a: '#2f6f9f', w: '#f0e6d2', o: OUTLINE, c: '#b08c56', p: '#4ade80', h: '#bbf7d0' },
  rows: [
    '.awawawaw.',
    'awawawawaw',
    'oooooooooo',
    '....cc....',
    '....oo....',
    '...o..o...',
    '..ohpppo..',
    '..oppppo..',
    '..oppppo..',
    '...oooo...',
  ],
}

/** A secret shop (it lets in only a Member Card's holder): a dark purple awning over a gold card. */
export const SECRET_SHOP: Sprite = {
  palette: { a: '#5b2a7a', w: '#c9b0e0', o: OUTLINE, g: '#d4a72c', y: '#f5dc7a' },
  rows: [
    '.awawawaw.',
    'awawawawaw',
    'oooooooooo',
    '..........',
    '.oooooooo.',
    '.ogggggyo.',
    '.ogoooogo.',
    '.ogggggyo.',
    '.oooooooo.',
    '..........',
  ],
}

/** An arena: a round stone front with two tiers of arches. */
export const ARENA: Sprite = {
  palette: { o: '#6b5f52', s: '#d8cfbf', d: '#4a4038' },
  rows: [
    '..........',
    '.oooooooo.',
    'osssssssso',
    'osdsdsdsdo',
    'osdsdsdsdo',
    'oooooooooo',
    'osdsdsdsdo',
    'osdsdsdsdo',
    'oooooooooo',
    '..........',
  ],
}

/** A peak: two sharp, dark crags with snow on top (taller and rockier than a mountain). */
export const PEAK: Sprite = {
  palette: { o: '#3f3a36', w: '#ffffff', m: '#8a8178', d: '#5f5850' },
  rows: [
    '...o......',
    '..owo.....',
    '..owmo.o..',
    '.ommmoowo.',
    '.ommdmowmo',
    'ommmmdmmmo',
    'ommmmmdmmo',
    'ommmmmmddo',
    'oooooooooo',
    '..........',
  ],
}

/** A peak on a map without snow (the user, Melkaen Coast: rock, not snowcapped): the peak's crags, their tips bare rock. */
export const ROCK_PEAK: Sprite = { ...PEAK, palette: { ...PEAK.palette, w: '#b8ad9e' } }

/** A bulwark (Echoes): a timber barricade of crossed stakes that mounted units can't cross. */
export const BULWARK: Sprite = {
  palette: { o: '#3a2a1a', w: '#a8743a', d: '#7a5228' },
  rows: [
    '..........',
    '.o......o.',
    '.ow....wo.',
    '..ow..wo..',
    '.ooowwooo.',
    '.wwwddwww.',
    '..ow..wo..',
    '.ow....wo.',
    '.o......o.',
    '..........',
  ],
}

/** A tunnel (Mystery of the Emblem): a rounded rocky mound with a dark arched mouth at its foot. */
export const TUNNEL: Sprite = {
  palette: { o: '#3f3a36', m: '#8a8178', l: '#ada397', d: '#1e1a16' },
  rows: [
    '..........',
    '...oooo...',
    '..omllmo..',
    '.ommllmmo.',
    '.ommddmmo.',
    'ommddddmmo',
    'ommddddmmo',
    'ommddddmmo',
    'oooooooooo',
    '..........',
  ],
}

/** A grave (Echoes' cemeteries): a rounded headstone with a cross. */
export const GRAVE: Sprite = {
  palette: { o: '#3a3a3a', s: '#c8c8c0', d: '#8a8a82' },
  rows: [
    '...oooo...',
    '..ossssd..',
    '.ossoossd.',
    '.ossoossd.',
    '.oooooood.',
    '.ossoossd.',
    '.ossoossd.',
    '.ossssssd.',
    'oooooooooo',
    '..........',
  ],
}

/** A monster's health bars (Three Houses): the pips along the bottom of its marker, one per bar. */
export const HEALTH_PIPS: Sprite = {
  palette: { o: '#0a0a0a', g: '#4ade80' },
  rows: [
    '..........',
    '..........',
    '..........',
    'oooooooooo',
    'oggoggoggo',
    'oggoggoggo',
    'oooooooooo',
    '..........',
    '..........',
    '..........',
  ],
}

/** A Crest Stone set in a wall (Three Houses' Holy Tomb): a red stone in a grey setting, which the chapter's looters take. */
export const CREST_STONE: Sprite = {
  palette: { o: '#2e2a26', g: '#8f8a80', y: '#d9a441', r: '#c0392b', l: '#f2a49a' },
  rows: [
    '..........',
    '...oooo...',
    '..oggggo..',
    '.oggyyggo.',
    '.ogyrlygo.',
    '.ogyrrygo.',
    '.oggyyggo.',
    '..oggggo..',
    '...oooo...',
    '..........',
  ],
}

/** Fell ground (Thabes' ruins): cracked purple floor that costs a unit 20 Avoid. */
export const FELL_FLOOR: Sprite = {
  palette: { o: '#2a1a3a', p: '#8a5aa8', d: '#5a3a70' },
  rows: [
    '..........',
    '.pp..o.pp.',
    '.p..o...p.',
    '...o.o....',
    '..o...oo..',
    '.o..p...o.',
    '...ppp.o..',
    '.o..p..o..',
    '.pp.o...p.',
    '..........',
  ],
}

/** Thick wood (Fates): a wall of trees only fliers cross, darker and denser than the woods' single tree. */
export const THICK_WOOD: Sprite = {
  palette: { o: '#10200d', g: '#2a5521', h: '#477f37', d: '#1b3816' },
  rows: [
    '.oo..oo...',
    'oghooghoo.',
    'ogggoggggo',
    'oggdgogdgo',
    '.oggoggggo',
    'oghggoghgo',
    'ogggdggggo',
    'oggggoggdo',
    '.ooggoggo.',
    '...oo.oo..',
  ],
}

/** Trees on a map whose trees are snowy (Radiant Dawn's Part 3 Endgame and Part 4 Prologue: pale grey-blue on the game's
 * minimap): the tree and thick wood with snow on their boughs. */
export const SNOW_TREE: Sprite = {
  palette: { o: '#33424f', g: '#6f8796', h: '#e8eef4', w: '#c9d5df', t: '#5b4a3a' },
  rows: [
    '....oo....',
    '...ohhho..',
    '..oghwhgo.',
    '.ogghhggo.',
    '..ohhhho..',
    '.ogwhgwgo.',
    'ohhhhhhho.',
    '.ooootooo.',
    '....tt....',
    '....tt....',
  ],
}
export const SNOW_THICK_WOOD: Sprite = {
  palette: { o: '#26323c', g: '#5d7484', h: '#e8eef4', d: '#465a68', w: '#c9d5df' },
  rows: [
    '.oo..oo...',
    'ohhoohhoo.',
    'ogwgohhhwo',
    'oggdgogdgo',
    '.ohhohhhho',
    'oghggoghgo',
    'ohhhdgwhgo',
    'oggggohhdo',
    '.ooggoggo.',
    '...oo.oo..',
  ],
}

/** An old gate (Fates' 廃墟門): the castle gate's posts, broken, with no lintel left. */
export const OLD_GATE: Sprite = {
  palette: { o: '#3d342b', s: '#8f877c', l: '#b9b1a5', r: '#6f665b' },
  rows: [
    'ss........',
    'sss..s....',
    'slss.ss...',
    'sl....ss..',
    'sl.....s..',
    'sl.....ss.',
    'sl.....ss.',
    'sl..r..ss.',
    'oooorroooo',
    '..........',
  ],
}

/** A gateway (Fates' 門口, the Rainbow Sage's): a roofed wooden gate with an open way through. */
export const GATEWAY: Sprite = {
  palette: { t: '#3a3a46', r: '#a8402e', d: '#5a2018' },
  rows: [
    '.tttttttt.',
    'tttttttttt',
    '.rrrrrrrr.',
    '.r.r..r.r.',
    '.r......r.',
    '.r......r.',
    '.r......r.',
    '.r......r.',
    '.d......d.',
    '..........',
  ],
}

/** A cracked wall (Thracia 776's: a foe's raze breaks it): the wall's courses with a crack running down them. */
export const CRACKED_WALL: Sprite = {
  palette: { o: '#2b2622', S: '#8a8478', D: '#5e594f', k: '#1c1916' },
  rows: [
    'oooooooooo',
    'SSSDSSkSDS',
    'SDSSSSkSSS',
    'oooooookoo',
    'SSDSSSkSSD',
    'SSSSSkkSSS',
    'oooookoooo',
    'SDSSkSSDSS',
    'SSSSkSSSSD',
    'oooooooooo',
  ],
}

/** Rubble that blocks everyone, fliers too (Fates' indoor rubble): a heap filling the tile, unlike the low rubble fliers cross. */
export const RUBBLE_WALL: Sprite = {
  palette: { o: '#1e1a16', r: '#6a5e52', l: '#9c8e7e' },
  rows: [
    '..oo..oo..',
    '.olro.olro',
    'olrrrolrro',
    'orrrrorrro',
    'oolrroolro',
    'olrrrrolro',
    'orrlrrrrro',
    'orrrrlrrro',
    'orrrrrrrro',
    'oooooooooo',
  ],
}

/** A boat's bow (Fates' Birthright 12's boats: the user, a cap for each boat's end over the water), pointing east, its deck to the west:
 * the deck's wood and planks running on into the hull's point, a gold tip. Turned the way each points. */
export const BOAT_BOW: Sprite = {
  palette: { o: '#2b1d12', w: '#76553a', d: '#4f3927', g: '#d6b04c' },
  rows: [
    'wwwwwoo...',
    'wwwwwwwo..',
    'wwwwwwwwo.',
    'dddddddwwo',
    'wwwwwwwwgg',
    'wwwwwwwwgg',
    'dddddddwwo',
    'wwwwwwwwo.',
    'wwwwwwwo..',
    'wwwwwoo...',
  ],
}

/** An obstacle (Fates' 障害物: Revelation 13's and Paralogue 21's, the user: its own icon, not a wall): a barricade of dark planks with
 * a pale cross brace, on the ground. */
export const OBSTACLE: Sprite = {
  palette: { o: '#1d140d', d: '#4b3727', D: '#3a2a1d', L: '#a3825a' },
  rows: [
    '..........',
    '.oooooooo.',
    '.oLddddLo.',
    '.odLDDLdo.',
    '.ooDLLDoo.',
    '.odDLLDdo.',
    '.odLDDLdo.',
    '.oLddddLo.',
    '.oooooooo.',
    '..........',
  ],
}

/** A warp sigil (Fates' Revelation 18: the game's Sigils, each sending a unit to its platform): a green spiral on the ground. */
export const WARP_SIGIL: Sprite = {
  palette: { o: '#1f3a24', g: '#4c9a5a', G: '#86d08f' },
  rows: [
    '..........',
    '...oooo...',
    '..oGgggo..',
    '.oGgoogGo.',
    '.ogoGgogo.',
    '.ogoGoGgo.',
    '.oGgooggo.',
    '..oggGgo..',
    '...oooo...',
    '..........',
  ],
}

/** A warp platform (Fates' Revelation 18: where a sigil sends a unit, the user's (13, 21)): a gold spiral disc on the ground. */
export const WARP_PAD: Sprite = {
  palette: { o: '#3a2a10', y: '#b8892f', Y: '#f0cf6a' },
  rows: [
    '..........',
    '...oooo...',
    '..oYyyyo..',
    '.oYyooyYo.',
    '.oyoYyoyo.',
    '.oyoYoYyo.',
    '.oYyooyyo.',
    '..oyyYyo..',
    '...oooo...',
    '..........',
  ],
}

/** A flame wall up (Fates' Revelation 16: the user, a fire wall tile): flames rising off a glowing seam, on its dark ground. */
export const FLAME_WALL: Sprite = {
  palette: { o: '#2a0f08', r: '#a33a1c', f: '#d8692a', y: '#f2b54a', e: '#5a2012' },
  rows: [
    '..f....f..',
    '.ff..f.ff.',
    '.fyf.fffy.',
    'ffyfffyfff',
    'fyyyfyyyyf',
    'rfyyyyyyfr',
    'rrfyyyyfrr',
    'errfffffre',
    'eerrrrrree',
    'oooooooooo',
  ],
}

/** A flame wall down (Fates' Revelation 16, the user: its down version; a challenge's all down): its seam in the ground, embers in it. */
export const FLAME_VENT: Sprite = {
  palette: { o: '#2a0f08', e: '#5a2012', r: '#a33a1c', y: '#e0913a' },
  rows: [
    '..........',
    '..........',
    '..........',
    '..........',
    '..........',
    '..........',
    'oooooooooo',
    'oeryeeryeo',
    'oooooooooo',
    '..........',
  ],
}

/** Snow and ice to dig through (Revelation 10): a cracked block. */
export const ICE_BLOCK: Sprite = {
  palette: { o: '#5d7c93', w: '#f4fbff', b: '#cfe6f3', d: '#9cc3dc' },
  rows: [
    'oooooooooo',
    'owwwwwwwbo',
    'owwbwwwwbo',
    'owbbwwwbdo',
    'owwwwwbbdo',
    'obwwwwwwdo',
    'owwbbwwwdo',
    'owwwwwwddo',
    'obdddddddo',
    'oooooooooo',
  ],
}

/** A house units stand in with something to visit (the GBA games' houses and inns): Avo like a village's, but no looter goes for it,
 * so it isn't drawn as one; its door open (the user's call: open where there's something to visit). */
export const COTTAGE: Sprite = {
  palette: { r: '#5b7186', R: '#3d4f60', c: '#8a6a52', w: '#e8dcc0', y: '#f2c94c', d: '#6b4a2a', k: '#1c140e', o: OUTLINE },
  rows: [
    '......cc..',
    '..rrrrcc..',
    '.rrrrrrrR.',
    'rrrrrrrrrR',
    'oooooooooo',
    '.wwwwwwww.',
    '.wyywwdkw.',
    '.wyywwdkw.',
    '.wwwwwdkw.',
    '.oooooooo.',
  ],
}

/** A house with nothing to visit (the GBA games' house tiles, stood in for Avo 10): part of the village's scenery, drawn like its
 * houses with a muted brown roof and its door shut, so the villages and houses you can visit stand out (the user's calls: a house's door
 * shut where there's nothing to visit). */
export const TOWN_HOUSE: Sprite = {
  palette: { o: OUTLINE, r: '#8d7a64', R: '#5e4f40', w: '#e3d9c2', d: '#6b4a2a' },
  rows: [
    '..........',
    '...oooo...',
    '..orrrro..',
    '.orrrrrro.',
    '.oRRRRRRo.',
    '..owwwwo..',
    '..owddwo..',
    '..owddwo..',
    '..oooooo..',
    '..........',
  ],
}

/** A snag: a fallen tree across a bridge (the GBA games), attacked down like a cracked wall. */
export const SNAG: Sprite = {
  palette: { o: '#2b1d10', b: '#9a6b3c', B: '#6e4a26', e: '#e6c08a', l: '#c9955a' },
  rows: [
    '..........',
    '..........',
    '......o...',
    '.....obo..',
    '.ooooobooo',
    'oelobbbbbo',
    'oleobbbbbo',
    'oeloBBBBBo',
    '.ooooooooo',
    '..........',
  ],
}

/** Three Houses' swamp (Prt -1, 10% of HP a turn, slow going): murky green water with reeds and a bubble. */
export const SWAMP: Sprite = {
  palette: { w: '#4a5a32', d: '#2f3a1f', b: '#b5c77a', r: '#7d8f45' },
  rows: [
    '..........',
    '.r......r.',
    '.r..b...r.',
    '.rr.....rr',
    '..........',
    '.wwwwwwww.',
    'wwdwwwbwww',
    'wwwwdwwwww',
    '.wwwwwwdw.',
    '..........',
  ],
}

/** A floor trap (Three Houses' Arianrhod: 20% of HP a turn): an iron grate glowing red at its heart. */
export const FLOOR_TRAP: Sprite = {
  palette: { o: '#2e2a26', g: '#8f8a80', r: '#c0392b', y: '#f59e0b' },
  rows: [
    '..........',
    '.oooooooo.',
    '.og.gg.go.',
    '.oggrrggo.',
    '.o.ryyr.o.',
    '.o.ryyr.o.',
    '.oggrrggo.',
    '.og.gg.go.',
    '.oooooooo.',
    '..........',
  ],
}

/** An onager (Three Houses: a siege engine a unit on it fires): a throwing arm on a wheeled frame. */
export const ONAGER: Sprite = {
  palette: { o: '#2b1d10', w: '#9a6b3a', y: '#d9b27a', s: '#7d7468' },
  rows: [
    '.......ss.',
    '......oyso',
    '.....oyo..',
    '....oyo...',
    '...oyo....',
    '.oooyooooo',
    '.owwwwwwwo',
    '.oo.oo.oo.',
    '.oo....oo.',
    '..........',
  ],
}

/** A fire orb (a siege engine a unit on it fires): a glowing orb on a stone stand. */
export const FIRE_ORB: Sprite = {
  palette: { o: '#2b1d10', p: '#8a4f8f', r: '#d07ae0', l: '#f6d5fb', g: '#7d7468' },
  rows: [
    '..........',
    '...oooo...',
    '..oprrpo..',
    '.oprllrpo.',
    '.oprllrpo.',
    '..oprrpo..',
    '...oooo...',
    '....gg....',
    '..gggggg..',
    '..........',
  ],
}

/** Fog laid over a tile (Engage's Dragon Vein): two drifting grey-white banks. */
export const FOG: Sprite = {
  palette: { g: '#9ca3af', w: '#f3f4f6' },
  rows: [
    '..........',
    '..gggg....',
    '.gwwwwgg..',
    'gwwwwwwwg.',
    '.gggwwwwg.',
    '....gggg..',
    '..ggg.....',
    '.gwwwggg..',
    'gwwwwwwwgg',
    '.ggggggg..',
  ],
}

/** Water laid over a tile (Engage's Dragon Vein): a rippling blue pool. */
export const PUDDLE: Sprite = {
  palette: { d: '#1e3a8a', b: '#3b82f6', l: '#bfdbfe' },
  rows: [
    '..........',
    '...dddd...',
    '.ddbbbbdd.',
    'dbbllllbbd',
    'dblbbbblbd',
    'dblbllblbd',
    'dbbllllbbd',
    '.ddbbbbdd.',
    '...dddd...',
    '..........',
  ],
}

/** Stone pillars laid over a tile (Engage's Dragon Vein): two rough grey columns, the left one taller. */
export const STONE_PILLARS: Sprite = {
  palette: { o: '#3f3a34', l: '#d6d3d1', m: '#a8a29e', d: '#78716c' },
  rows: [
    '..oo......',
    '.olmo.....',
    '.olmo..oo.',
    '.olmd.olmo',
    '.olmd.olmo',
    '.olmd.olmd',
    'oolmdoolmd',
    'olmmddlmmd',
    'oooooooooo',
    '..........',
  ],
}

/** Miasma laid over a tile (the Corrupted's): dark violet bubbles rising off the ground. */
export const MIASMA: Sprite = {
  palette: { o: '#2e1065', p: '#7e22ce', l: '#d8b4fe' },
  rows: [
    '......oo..',
    '.oo..oplo.',
    'oplo.oppo.',
    'oppo..oo..',
    '.oo..oo...',
    '....oplo..',
    '.oo.oppo..',
    'oplo.oo.oo',
    'oppo..oplo',
    '.oo....oo.',
  ],
}

/** Frost laid over a tile (Engage's Dragon Vein: Mov +2): a pale snowflake. */
export const FROST: Sprite = {
  palette: { b: '#38bdf8', w: '#f0f9ff' },
  rows: [
    '....b.....',
    '.b..w..b..',
    '..b.w.b...',
    '...bwb....',
    'bwwwwwwwb.',
    '...bwb....',
    '..b.w.b...',
    '.b..w..b..',
    '....b.....',
    '..........',
  ],
}

/**
 * A multi-tile building's pieces (the user's call), a sprite for each place in it: a, b, c along its top (left, middle, right),
 * d, e, f through its middle, g, h, i along its front (scripts/gba_walls.py places them). A village: houses, trees and a well in a
 * fenced yard, its gate in the front's middle; a castle: blue-roofed towers at its corners, battlements, a banner and an arched
 * wall. A 3 x 2 building takes the top and front rows, a wider one repeats the middle column.
 */
const VILLAGE_PIECE_PALETTE: Sprite['palette'] = {
  o: OUTLINE, f: '#4d3d27', p: '#ece4cf', r: '#c4462f', R: '#8e2a1c', w: '#efe6cf', n: '#5b7fa6', d: '#5c4a36', g: '#3f6e2e',
  h: '#6fae52', t: '#6b4a2a', b: '#4f8fc0', y: '#d8c18f',
}

export const VILLAGE_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      'fpfpfpfpfp',
      'p.........',
      'f..oooo...',
      'p.orrrro..',
      'forrrrrro.',
      'poRRRRRRo.',
      'f.owwwwo..',
      'p.ownwdo..',
      'f.oooooo..',
      'p.........',
    ],
  },
  b: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      'fpfpfpfpfp',
      '..........',
      '.ggg......',
      'ghhhg.....',
      'ghhgg.....',
      '.ggg..ggg.',
      '..t..ghhhg',
      '..t...ggg.',
      '..........',
      '..........',
    ],
  },
  c: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      'fpfpfpfpfp',
      '.........p',
      '...oooo..f',
      '..orrrro.p',
      '.orrrrrrof',
      '.oRRRRRRop',
      '..owwwwo.f',
      '..odwnwo.p',
      '..oooooo.f',
      '.........p',
    ],
  },
  d: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      'f.........',
      'p....ggg..',
      'f...ghhhg.',
      'p...ghhgg.',
      'f....ggg..',
      'p.....t...',
      'f.ggg.t...',
      'pghhhg....',
      'f.ggg.....',
      'p.........',
    ],
  },
  e: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      '..........',
      '..........',
      '....oo....',
      '...obbo...',
      '...obbo...',
      '....oo....',
      '....yy....',
      '....yy....',
      '....yy....',
      '....yy....',
    ],
  },
  f: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      '.........f',
      '.........p',
      '...oooo..f',
      '..orrrro.p',
      '..oRRRRo.f',
      '...owwo..p',
      '...owdo..f',
      '...oooo..p',
      '.........f',
      '.........p',
    ],
  },
  g: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      'f.oooo....',
      'porrrro...',
      'foRRRRo...',
      'p.owwo....',
      'f.owdo....',
      'p.oooo....',
      'f....ggg..',
      'p...ghhhg.',
      'f....ggg..',
      'ppfpfpfpfp',
    ],
  },
  h: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      '....yy....',
      '....yy....',
      '.gggyy....',
      'ghhhgy....',
      '.gggyy....',
      '....yy....',
      '....yy....',
      '....yy....',
      '...fyyf...',
      'fpffyyfpfp',
    ],
  },
  i: {
    palette: VILLAGE_PIECE_PALETTE,
    rows: [
      '.........f',
      '....ggg..p',
      '...ghhhg.f',
      '...ghhgg.p',
      '....ggg..f',
      '.....t...p',
      '.ggg.t...f',
      'ghhhg....p',
      '.ggg.....f',
      'fpfpfpfpfp',
    ],
  },
}

/** More of a village's middle and edge pieces, for a building wider or taller than 3 (a town's blocks): picked tile by tile so a
 * big block is houses, trees and bushes, not one piece repeated. */
export const VILLAGE_VARIANTS: Record<'b' | 'd' | 'e' | 'f' | 'h', Sprite[]> = {
  b: [
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        'fpfpfpfpfp',
        '..........',
        '...oooo...',
        '..orrrro..',
        '.orrrrrro.',
        '.oRRRRRRo.',
        '..owwwwo..',
        '..ownwdo..',
        '..oooooo..',
        '..........',
      ],
    },
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        'fpfpfpfpfp',
        '..........',
        '..oooo....',
        '.orrrro...',
        '.oRRRRo...',
        '..owwo....',
        '..owdoggg.',
        '..oooghhhg',
        '......ggg.',
        '..........',
      ],
    },
  ],
  h: [
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        '..........',
        '...oooo...',
        '..orrrro..',
        '.orrrrrro.',
        '.oRRRRRRo.',
        '..owwwwo..',
        '..ownwdo..',
        '..oooooo..',
        '..........',
        'fpfpfpfpfp',
      ],
    },
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        '..........',
        '.....ggg..',
        '..ggghhhg.',
        '.ghhghhgg.',
        '..gggggg..',
        '......t...',
        '......t...',
        '..........',
        '..........',
        'fpfpfpfpfp',
      ],
    },
  ],
  d: [
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        'f.........',
        'p.........',
        'f..oooo...',
        'p.orrrro..',
        'f.oRRRRo..',
        'p..owwo...',
        'f..owdo...',
        'p..oooo...',
        'f.........',
        'p.........',
      ],
    },
  ],
  f: [
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        '.........f',
        '..ggg....p',
        '.ghhhg...f',
        '.ghhgg...p',
        '..ggg....f',
        '...t.....p',
        '...t.ggg.f',
        '....ghhhgp',
        '.....ggg.f',
        '.........p',
      ],
    },
  ],
  e: [
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        '..........',
        '...oooo...',
        '..orrrro..',
        '.orrrrrro.',
        '.oRRRRRRo.',
        '..owwwwo..',
        '..ownwdo..',
        '..oooooo..',
        '..........',
        '..........',
      ],
    },
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        '..........',
        '.oooo.....',
        'orrrro....',
        'oRRRRo....',
        '.owwo.....',
        '.owdo.....',
        '.oooo.ggg.',
        '.....ghhhg',
        '......ggg.',
        '..........',
      ],
    },
    {
      palette: VILLAGE_PIECE_PALETTE,
      rows: [
        '..........',
        '.ggg......',
        'ghhhg.....',
        'ghhgg.ggg.',
        '.ggg.ghhhg',
        '..t..ghhgg',
        '..t...ggg.',
        '.......t..',
        '.......t..',
        '..........',
      ],
    },
  ],
}

const CASTLE_PIECE_PALETTE: Sprite['palette'] = {
  o: OUTLINE, S: '#bdb6a6', D: '#8a8274', B: '#4f6f9a', L: '#7896c0', k: OUTLINE, r: '#c4462f', y: '#e0c060',
}

export const CASTLE_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      '....oo....',
      '...oLBo...',
      '..oLLBBo..',
      '.oLBBBBBo.',
      '.oooooooo.',
      '.oSSSSSSoo',
      '.oSkSSkSoS',
      '.oSSSSSSoD',
      '.oSDSSDSoS',
      '.oSSSSSSoS',
    ],
  },
  b: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      '..........',
      '..........',
      '..........',
      '..........',
      'oo.oo.oo.o',
      'oooooooooo',
      'SSSDSSSSDS',
      'SDSSSSDSSS',
      'SSSSDSSSSD',
      'DSSSSSSDSS',
    ],
  },
  c: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      '....oo....',
      '...oBLo...',
      '..oBBLLo..',
      '.oBBBBBLo.',
      '.oooooooo.',
      'ooSSSSSSo.',
      'SoSkSSkSo.',
      'DoSSSSSSo.',
      'SoSDSSDSo.',
      'SoSSSSSSo.',
    ],
  },
  d: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      '.oSSSSSSoS',
      '.oSDSSDSoS',
      '.oSSkSSSoD',
      '.oSSSSSSoS',
      '.oSDSSDSoS',
      '.oSSSSSSoS',
      '.oSSkSSSoD',
      '.oSSSSSSoS',
      '.oSDSSDSoS',
      '.oSSSSSSoS',
    ],
  },
  e: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      'SSSDSSSSDS',
      'SDSSoySSSS',
      'SSSSoyrrSD',
      'DSSSoyrrrS',
      'SSSSoyrrSS',
      'SDSSoySSDS',
      'SSSSoySSSS',
      'DSSSoySSSD',
      'SSSDSSSSSS',
      'SDSSSSDSSS',
    ],
  },
  f: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      'SoSSSSSSo.',
      'SoSDSSDSo.',
      'DoSSSkSSo.',
      'SoSSSSSSo.',
      'SoSDSSDSo.',
      'SoSSSSSSo.',
      'DoSSSkSSo.',
      'SoSSSSSSo.',
      'SoSDSSDSo.',
      'SoSSSSSSo.',
    ],
  },
  g: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      '.oSSSSSSoS',
      '.oSDSSDSoS',
      '.oSSkSSSoD',
      '.oSSSSSSoS',
      '.oSDSSDSoS',
      'ooSSSSSSoS',
      'oSSDSSSSDS',
      'oSSSSSDSSS',
      'oDSSSSSSSS',
      'oooooooooo',
    ],
  },
  h: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      'SSSDSSSSDS',
      'SDSSSSDSSS',
      'SSSooooSSD',
      'DSoDDDDoSS',
      'SSoDkkDoDS',
      'SDoDkkDoSS',
      'SSoDkkDoSS',
      'DSoDkkDoSD',
      'SSoDkkDoSS',
      'oooooooooo',
    ],
  },
  i: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      'SoSSSSSSo.',
      'SoSDSSDSo.',
      'DoSSSkSSo.',
      'SoSSSSSSo.',
      'SoSDSSDSo.',
      'SoSSSSSSoo',
      'SDSSSSDSSo',
      'SSSDSSSSSo',
      'SSSSSSSSDo',
      'oooooooooo',
    ],
  },
}

const TOWN_HOUSE_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#b5452f', R: '#8e2a1c', l: '#d0634a', w: '#e8dcc0', s: '#c9bb9c', n: '#5b7fa6', d: '#6b4a2a', b: '#8a6a44',
  y: '#e0c060',
}

/** A town house over its tiles (the user's call: one house, not a village):
 * roof along its top, plaster walls, a front with its door; one window or none to a tile, so it reads as a house. Its places
 * as a village's: a-c top, d-f middle, g-i front. */
export const HOUSE_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      '....oooooo',
      '...oolllll',
      '..oorrrrrr',
      '.ooRRRRRRR',
      'oorrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oooooooooo',
    ],
  },
  b: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'llllllllll',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'oooooooooo',
    ],
  },
  c: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooo....',
      'llllloo...',
      'rrrrrroo..',
      'RRRRRRRoo.',
      'rrrrrrrroo',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'oooooooooo',
    ],
  },
  d: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'obbbbbbbbb',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
    ],
  },
  e: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbb',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
    ],
  },
  f: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
    ],
  },
  g: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'obbbbbbbbb',
      'owwwwwwwww',
      'owwonnowww',
      'owwonnowww',
      'owwonnowww',
      'owwsssswww',
      'owwwwwwwww',
      'owwwwwwwww',
      'owwwwwwwww',
      'oooooooooo',
    ],
  },
  h: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbb',
      'wwwwwwwwww',
      'wwwoooowww',
      'wwoddddoww',
      'wwoddddoww',
      'wwodddyoww',
      'wwoddddoww',
      'wwoddddoww',
      'wwoddddoww',
      'oooooooooo',
    ],
  },
  i: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbo',
      'wwwwwwwwwo',
      'wwwonnowwo',
      'wwwonnowwo',
      'wwwonnowwo',
      'wwwsssswwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'wwwwwwwwwo',
      'oooooooooo',
    ],
  },
}

/** A fountain drawn whole (Path of Radiance's Endgame courtyard): a stone basin's rim along its outer sides, water inside, a jet on a
 * plinth in its middle. Places as HOUSE_PIECES'. */
const FOUNTAIN_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#ddd6c8', R: '#a39b8b', w: '#4f97cc', W: '#a9dcf5', s: '#ffffff', S: '#d6f0ff', p: '#c9c1b2', P: '#9a9282',
}
export const FOUNTAIN_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      '.ooooooooo',
      'orrrrrrrrr',
      'orRRRRRRRR',
      'orRwwwwwww',
      'orRwwwwwww',
      'orRwwwwWww',
      'orRwwWwwww',
      'orRwwwwwww',
      'orRwwwwwWw',
      'orRwwwwwww',
    ],
  },
  b: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'oooooooooo',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwWww',
      'wwwwwWwwww',
      'wwWwwwwwww',
      'wwwwwwwwWw',
      'wwwwwwwwww',
    ],
  },
  c: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'ooooooooo.',
      'rrrrrrrrro',
      'RRRRRRRRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwwWwRro',
      'wwWwwwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
    ],
  },
  d: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'orRwwwwwww',
      'orRwwwwwww',
      'orRwWwwwww',
      'orRwwwwwww',
      'orRwwwwwww',
      'orRwwwwWww',
      'orRwwWwwww',
      'orRwwwwwww',
      'orRwwwwwWw',
      'orRwwwwwww',
    ],
  },
  e: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwsswwww',
      'wwwsSSswww',
      'wwwwSSwwww',
      'wwwpPPpWww',
      'wwwppppwww',
      'wwWwwwwwww',
      'wwwwwwwwWw',
      'wwwwwwwwww',
    ],
  },
  f: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwWwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwwWwRro',
      'wwWwwwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
    ],
  },
  g: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'orRwwwwwww',
      'orRwwwwwww',
      'orRwWwwwww',
      'orRwwwwwww',
      'orRwwwwwww',
      'orRwwwwWww',
      'orRwwWwwww',
      'orRRRRRRRR',
      'orRRRRRRRR',
      '.ooooooooo',
    ],
  },
  h: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwWwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwWww',
      'wwwwwWwwww',
      'RRRRRRRRRR',
      'RRRRRRRRRR',
      'oooooooooo',
    ],
  },
  i: {
    palette: FOUNTAIN_PALETTE,
    rows: [
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwWwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwwwwRro',
      'wwwwwWwRro',
      'RRRRRRRRro',
      'RRRRRRRRro',
      'ooooooooo.',
    ],
  },
}

/** Houses packed so close that only their roofs show (Radiant Dawn's Part 1 Ch.1 and Ch.3, the user's calls): shingle courses that
 * run on from tile to tile, edged only where the roof ends; places as HOUSE_PIECES'. A door under the eave where a house can be visited,
 * and a chimney on the tiles the user picked. */
export const ROOFTOP_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'olllllllll',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
    ],
  },
  b: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'llllllllll',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
    ],
  },
  c: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'lllllllllo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
    ],
  },
  d: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
    ],
  },
  e: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
    ],
  },
  f: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
    ],
  },
  g: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'oRRRRRRRRR',
      'oooooooooo',
    ],
  },
  h: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'RRRRRRRRRR',
      'oooooooooo',
    ],
  },
  i: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'RRRRRRRRRo',
      'oooooooooo',
    ],
  },
}
export const ROOFTOP_DOORS: Record<'g' | 'h' | 'i', Sprite> = {
  g: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'oooooooooo',
      'owwoddowww',
      'owwoddowww',
      'owwoddywww',
      'owwoddowww',
      'oooooooooo',
    ],
  },
  h: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'oooooooooo',
      'wwwoddowww',
      'wwwoddowww',
      'wwwoddywww',
      'wwwoddowww',
      'oooooooooo',
    ],
  },
  i: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'oooooooooo',
      'wwwoddowwo',
      'wwwoddowwo',
      'wwwoddywwo',
      'wwwoddowwo',
      'oooooooooo',
    ],
  },
}
export const CHIMNEY: Sprite = {
  palette: { o: '#3b2614', b: '#9a5a3c', B: '#6e3a26', s: 'rgba(230, 230, 230, 0.55)' },
  rows: [
    '.....s....',
    '......s...',
    '.....oooo.',
    '.....obBo.',
    '.....obBo.',
    '.....obBo.',
    '..........',
    '..........',
    '..........',
    '..........',
  ],
}

/** A town house turned side-on (taller than it's wide), seen as its roof alone (the user's call: not a tall silo): the ridge
 * runs front to back, the left slope in shade and the right one lit. Places as HOUSE_PIECES': j-l its back, m-o its middle,
 * p-r its front. */
export const HOUSE_SIDE_PIECES: Record<'j' | 'k' | 'l' | 'm' | 'n' | 'o' | 'p' | 'q' | 'r', Sprite> = {
  j: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
    ],
  },
  k: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
    ],
  },
  l: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oooooooooo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
    ],
  },
  m: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
    ],
  },
  n: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
    ],
  },
  o: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
    ],
  },
  p: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oRrRRrRRrl',
      'oooooooooo',
    ],
  },
  q: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oRrRrlrlro',
      'oooooooooo',
    ],
  },
  r: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'lrlrrlrrlo',
      'oooooooooo',
    ],
  },
}

/** A town house's walls and front ends with a window where
 * the piece has none, or none where it has one: picked tile by tile. */
export const HOUSE_VARIANTS: Record<'d' | 'e' | 'f' | 'g' | 'i', Sprite[]> = {
  d: [
    {
      palette: TOWN_HOUSE_PALETTE,
      rows: [
        'obbbbbbbbb',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwonnowww',
        'owwonnowww',
        'owwonnowww',
        'owwsssswww',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
      ],
    },
  ],
  e: [
    {
      palette: TOWN_HOUSE_PALETTE,
      rows: [
        'bbbbbbbbbb',
        'wwwwwwwwww',
        'wwwwwwwwww',
        'wwwonnowww',
        'wwwonnowww',
        'wwwonnowww',
        'wwwsssswww',
        'wwwwwwwwww',
        'wwwwwwwwww',
        'wwwwwwwwww',
      ],
    },
  ],
  f: [
    {
      palette: TOWN_HOUSE_PALETTE,
      rows: [
        'bbbbbbbbbo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwonnowwo',
        'wwwonnowwo',
        'wwwonnowwo',
        'wwwsssswwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
      ],
    },
  ],
  g: [
    {
      palette: TOWN_HOUSE_PALETTE,
      rows: [
        'obbbbbbbbb',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
        'owwwwwwwww',
        'oooooooooo',
      ],
    },
  ],
  i: [
    {
      palette: TOWN_HOUSE_PALETTE,
      rows: [
        'bbbbbbbbbo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'wwwwwwwwwo',
        'oooooooooo',
      ],
    },
  ],
}

/** A wide house's front past its door (a window, or a blank wall), and a
 * 2-wide house's door in its left tile. */
export const HOUSE_FRONT: Record<'window' | 'blank' | 'door-left' | 'door-right', Sprite> = {
  window: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbb',
      'wwwwwwwwww',
      'wwwonnowww',
      'wwwonnowww',
      'wwwonnowww',
      'wwwsssswww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'oooooooooo',
    ],
  },
  blank: {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbb',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'oooooooooo',
    ],
  },
  'door-left': {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'obbbbbbbbb',
      'owwwwwwwww',
      'owwoooowww',
      'owoddddoww',
      'owoddddoww',
      'owodddyoww',
      'owoddddoww',
      'owoddddoww',
      'owoddddoww',
      'oooooooooo',
    ],
  },
  // A door at a house's right end, over a door mat there.
  'door-right': {
    palette: TOWN_HOUSE_PALETTE,
    rows: [
      'bbbbbbbbbo',
      'wwwwwwwwwo',
      'wwwoooowwo',
      'wwoddddowo',
      'wwoddddowo',
      'wwodddyowo',
      'wwoddddowo',
      'wwoddddowo',
      'wwoddddowo',
      'oooooooooo',
    ],
  },
}

/** A house's front with its door, by place: in its middle, or at its left or right end (the user's call, the zoomed-in maps: a
 * house's door open where there's something to visit, shut where there isn't, and no door mat). */
const OPEN_DOOR_PALETTE: Sprite['palette'] = { ...TOWN_HOUSE_PALETTE, k: '#1c140e' }
export const HOUSE_DOOR: Record<'open' | 'shut' | 'open-left' | 'shut-left' | 'open-right' | 'shut-right', Sprite> = {
  open: {
    palette: OPEN_DOOR_PALETTE,
    rows: [
      'bbbbbbbbbb',
      'wwwwwwwwww',
      'wwwoooowww',
      'wwodkkkoww',
      'wwodkkkoww',
      'wwodkkkoww',
      'wwodkkkoww',
      'wwodkkkoww',
      'wwodbbboww',
      'oooooooooo',
    ],
  },
  'open-left': {
    palette: OPEN_DOOR_PALETTE,
    rows: [
      'obbbbbbbbb',
      'owwwwwwwww',
      'owwoooowww',
      'owodkkkoww',
      'owodkkkoww',
      'owodkkkoww',
      'owodkkkoww',
      'owodkkkoww',
      'owodbbboww',
      'oooooooooo',
    ],
  },
  'open-right': {
    palette: OPEN_DOOR_PALETTE,
    rows: [
      'bbbbbbbbbo',
      'wwwwwwwwwo',
      'wwwoooowwo',
      'wwodkkkowo',
      'wwodkkkowo',
      'wwodkkkowo',
      'wwodkkkowo',
      'wwodkkkowo',
      'wwodbbbowo',
      'oooooooooo',
    ],
  },
  shut: HOUSE_PIECES.h,
  'shut-left': HOUSE_FRONT['door-left'],
  'shut-right': HOUSE_FRONT['door-right'],
}

/** A shop's roof over a town house's pieces (the GBA games' armories, vendors and secret shops drawn as their buildings: the user's
 * call): slate for an armory, green for a vendor, purple for a secret shop. */
export const SHOP_ROOF: Record<'armory' | 'vendor' | 'secret', Sprite['palette']> = {
  armory: { r: '#5b7186', R: '#3d4f60', l: '#7f97ad' },
  vendor: { r: '#4f8a4a', R: '#36633a', l: '#73ad6a' },
  secret: { r: '#6a3d8a', R: '#4a2a62', l: '#8f63ae' },
}

/** The sign a shop hangs on its roof over its door: a sword, a potion, a member's card. */
const SIGN_PALETTE: Sprite['palette'] = { o: '#2b2118', p: '#efe3c2', l: '#dfe6ee', g: '#d4a72c', b: '#7a4e25', c: '#b08c56', v: '#4ade80', V: '#1f9d55', y: '#f5dc7a' }
/** The signs on a dark board, their sword, potion or card bright (`clearSigns`: the user, the sword on the light board was nearly
 * invisible). */
const CLEAR_SIGN_PALETTE: Sprite['palette'] = {
  o: '#1c120b', d: '#563a22', l: '#f4f7fb', g: '#e6b53c', v: '#5fe08f', V: '#1f9d55', c: '#c79a5a', y: '#f5dc7a',
}
export const SHOP_SIGN_CLEAR: Record<'armory' | 'vendor' | 'secret', Sprite> = {
  armory: {
    palette: CLEAR_SIGN_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..oddldo..',
      '..oddldo..',
      '..oddldo..',
      '..oggggo..',
      '..oddgdo..',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
  vendor: {
    palette: CLEAR_SIGN_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..oddcdo..',
      '..odvvdo..',
      '..ovVvvo..',
      '..ovvvvo..',
      '..odvvdo..',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
  secret: {
    palette: CLEAR_SIGN_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..oddddo..',
      '..oyyyyo..',
      '..oyooyo..',
      '..oyyyyo..',
      '..oddddo..',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
}
export const SHOP_SIGN: Record<'armory' | 'vendor' | 'secret', Sprite> = {
  armory: {
    palette: SIGN_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..opplpo..',
      '..opplpo..',
      '..opplpo..',
      '..oggggo..',
      '..oppbpo..',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
  vendor: {
    palette: SIGN_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..oppcpo..',
      '..opvvpo..',
      '..ovVvvo..',
      '..ovvvvo..',
      '..opvvpo..',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
  secret: {
    palette: SIGN_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..oppppo..',
      '..oyyyyo..',
      '..oyooyo..',
      '..oyyyyo..',
      '..oppppo..',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
}

/** An arena drawn whole (the GBA games' colosseums): a round stone front of two tiers of arches, banners on its top, its gate in
 * the middle of its front. Places as a house's (a-c its top, g-i its front). */
const ARENA_PALETTE: Sprite['palette'] = { o: '#4a4038', s: '#d8cfbf', S: '#b5aa96', d: '#3a312a', r: '#b5452f', R: '#7d2c1d', p: '#8a6a44', k: '#1c140e' }
export const ARENA_PIECES: Record<'a' | 'b' | 'c' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: ARENA_PALETTE,
    rows: [
      '...r......',
      '...rR.....',
      '...p......',
      '..oooooooo',
      'osSSSSSSSS',
      'osdsdsdsds',
      'osdsdsdsds',
      'osSSSSSSSS',
      'oooooooooo',
      'osssssssss',
    ],
  },
  b: {
    palette: ARENA_PALETTE,
    rows: [
      '..........',
      '..........',
      '..........',
      'oooooooooo',
      'SSSSSSSSSS',
      'dsdsdsdsds',
      'dsdsdsdsds',
      'SSSSSSSSSS',
      'oooooooooo',
      'ssssssssss',
    ],
  },
  c: {
    palette: ARENA_PALETTE,
    rows: [
      '..r.......',
      '..rR......',
      '..p.......',
      'oooooooo..',
      'SSSSSSSSso',
      'dsdsdsdsso',
      'dsdsdsdsso',
      'SSSSSSSSso',
      'oooooooooo',
      'ssssssssso',
    ],
  },
  g: {
    palette: ARENA_PALETTE,
    rows: [
      'osddsddsdd',
      'osddsddsdd',
      'osddsddsdd',
      'osSSSSSSSS',
      'osssssssss',
      'osddsddsdo',
      'osddsddsdo',
      'osddsddsdo',
      'osSSSSSSSo',
      'oooooooooo',
    ],
  },
  h: {
    palette: ARENA_PALETTE,
    rows: [
      'sddsddsdds',
      'sddsddsdds',
      'sddsddsdds',
      'SSSSSSSSSS',
      'ooooooooss',
      'ookkkkoood',
      'kkkkkkkkod',
      'kkkkkkkkod',
      'kkkkkkkkoS',
      'oooooooooo',
    ],
  },
  i: {
    palette: ARENA_PALETTE,
    rows: [
      'ddsddsddso',
      'ddsddsddso',
      'ddsddsddso',
      'SSSSSSSSSo',
      'ssssssssso',
      'sddsddsdso',
      'sddsddsdso',
      'sddsddsdso',
      'SSSSSSSSso',
      'oooooooooo',
    ],
  },
}

/** A shop standing alone on its tile, on a zoomed-in map (the user's call: the shops their own set there): a small house, its roof in
 * its shop's colour (SHOP_ROOF) with its sign on it (SMALL_SHOP_SIGN), its door open. */
export const SMALL_SHOP: Sprite = {
  palette: OPEN_DOOR_PALETTE,
  rows: [
    '...oooo...',
    '..orrrro..',
    '.orrrrrro.',
    'orrrrrrrro',
    'oRRRRRRRRo',
    '.owwwwwwo.',
    '.ownwwdko.',
    '.ownwwdko.',
    '.owwwwdbo.',
    '.oooooooo.',
  ],
}
export const SMALL_SHOP_SIGN: Record<'armory' | 'vendor' | 'secret', Sprite> = {
  armory: {
    palette: SIGN_PALETTE,
    rows: [
      '..........',
      '....oo....',
      '...olgo...',
      '...oloo...',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
    ],
  },
  vendor: {
    palette: SIGN_PALETTE,
    rows: [
      '..........',
      '....oo....',
      '...ovvo...',
      '...ovvo...',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
    ],
  },
  secret: {
    palette: SIGN_PALETTE,
    rows: [
      '..........',
      '....oo....',
      '...oyyo...',
      '...oyyo...',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
    ],
  },
}

/** One sprite laid over another (a shop's sign on its roof): the top's pixels win, its colours kept apart from the base's. */
export function layered(base: Sprite, top: Sprite): Sprite {
  const free = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'].filter((c) => !(c in base.palette))
  const key: Record<string, string> = {}
  const palette = { ...base.palette }
  for (const [c, colour] of Object.entries(top.palette)) {
    key[c] = free.shift()!
    palette[key[c]] = colour
  }
  return { palette, rows: base.rows.map((row, y) => [...row].map((ch, x) => (top.rows[y][x] !== '.' ? key[top.rows[y][x]] : ch)).join('')) }
}

/** A sprite in other colours (a shop's roof). */
export const recoloured = (s: Sprite, colours: Sprite['palette']): Sprite => ({ ...s, palette: { ...s.palette, ...colours } })

const CHURCH_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#5a6b85', R: '#43516a', l: '#7d8ea8', S: '#c4bdad', D: '#968e80', g: '#6f8fc7', G: '#b0507a', y: '#e0c060',
  d: '#6b4a2a',
}

/** A church over its tiles: a slate roof with a gold cross on its ridge,
 * grey stone walls with tall stained-glass windows and a rose window, an arched door. Places as a village's. */
export const CHURCH_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: CHURCH_PALETTE,
    rows: [
      '....oooooo',
      '...oolllll',
      '..oorrrrrr',
      '.ooRRRRRRR',
      'oorrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oooooooooo',
    ],
  },
  b: {
    palette: CHURCH_PALETTE,
    rows: [
      'oooo..oooo',
      'lllloyolll',
      'rrrrryyrrr',
      'RRRRoyoRRR',
      'rrrrryrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'oooooooooo',
    ],
  },
  c: {
    palette: CHURCH_PALETTE,
    rows: [
      'oooooo....',
      'llllloo...',
      'rrrrrroo..',
      'RRRRRRRoo.',
      'rrrrrrrroo',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'oooooooooo',
    ],
  },
  d: {
    palette: CHURCH_PALETTE,
    rows: [
      'oDDDDDDDDD',
      'oSSSSSSSSS',
      'oSSoooSSSS',
      'oSogggoSSS',
      'oSoGGGoSSS',
      'oSogggoSSS',
      'oSoGGGoSSS',
      'oSoooooSSS',
      'oSSSSSSSSS',
      'oSSSSDSSSS',
    ],
  },
  e: {
    palette: CHURCH_PALETTE,
    rows: [
      'DDDDDDDDDD',
      'SSSSSSSSSS',
      'SSSoooSSSS',
      'SSogGgoSSS',
      'SSoGgGoSSS',
      'SSogGgoSSS',
      'SSSoooSSSS',
      'SSSSSSSSSS',
      'DSSSSDSSSS',
      'SSSSSSSSSS',
    ],
  },
  f: {
    palette: CHURCH_PALETTE,
    rows: [
      'DDDDDDDDDo',
      'SSSSSSSSSo',
      'SSSSoooSSo',
      'SSSogggoSo',
      'SSSoGGGoSo',
      'SSSogggoSo',
      'SSSoGGGoSo',
      'SSSoooooSo',
      'SSSSSSSSSo',
      'SSSSDSSSSo',
    ],
  },
  g: {
    palette: CHURCH_PALETTE,
    rows: [
      'oDDDDDDDDD',
      'oSSSSSSSSS',
      'oSSoooSSSS',
      'oSogggoSSS',
      'oSoGGGoSSS',
      'oSogggoSSS',
      'oSoooooSSS',
      'oSSSSSSSSS',
      'oSSSSSSSSS',
      'oooooooooo',
    ],
  },
  h: {
    palette: CHURCH_PALETTE,
    rows: [
      'DDDDDDDDDD',
      'SSSooooSSS',
      'SSoddddoSS',
      'SoddddddoS',
      'SoddddddoS',
      'SoddddydoS',
      'SoddddddoS',
      'SoddddddoS',
      'SoddddddoS',
      'oooooooooo',
    ],
  },
  i: {
    palette: CHURCH_PALETTE,
    rows: [
      'DDDDDDDDDo',
      'SSSSSSSSSo',
      'SSSSoooSSo',
      'SSSogggoSo',
      'SSSoGGGoSo',
      'SSSogggoSo',
      'SSSoooooSo',
      'SSSSSSSSSo',
      'SSSSSSSSSo',
      'oooooooooo',
    ],
  },
}

const CAMP_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#6e5644', R: '#4a392d', l: '#8a705a', w: '#9a7448', W: '#7a5a36', k: OUTLINE, d: '#5c4228', y: '#c9a050',
  b: '#3d4a5c',
}

/** A prison camp's barracks over its tiles: plank walls under a dark shingle
 * roof, barred windows, a plank door. Places as a village's. */
export const CAMP_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: CAMP_PALETTE,
    rows: [
      '....oooooo',
      '...oolllll',
      '..oorrrrrr',
      '.ooRRRRRRR',
      'oorrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oRRRRRRRRR',
      'orrrrrrrrr',
      'oooooooooo',
    ],
  },
  b: {
    palette: CAMP_PALETTE,
    rows: [
      'oooooooooo',
      'llllllllll',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'RRRRRRRRRR',
      'rrrrrrrrrr',
      'oooooooooo',
    ],
  },
  c: {
    palette: CAMP_PALETTE,
    rows: [
      'oooooo....',
      'llllloo...',
      'rrrrrroo..',
      'RRRRRRRoo.',
      'rrrrrrrroo',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'RRRRRRRRRo',
      'rrrrrrrrro',
      'oooooooooo',
    ],
  },
  d: {
    palette: CAMP_PALETTE,
    rows: [
      'oWWWWWWWWW',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
    ],
  },
  e: {
    palette: CAMP_PALETTE,
    rows: [
      'WWWWWWWWWW',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
      'wWwwWwwWww',
    ],
  },
  f: {
    palette: CAMP_PALETTE,
    rows: [
      'WWWWWWWWWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
    ],
  },
  g: {
    palette: CAMP_PALETTE,
    rows: [
      'oWWWWWWWWW',
      'oWwwWwwWww',
      'oWoooooowW',
      'oWobkbkbow',
      'oWobkbkbow',
      'oWoooooowW',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oWwwWwwWww',
      'oooooooooo',
    ],
  },
  h: {
    palette: CAMP_PALETTE,
    rows: [
      'WWWWWWWWWW',
      'wWwwWwwWww',
      'wWoooooWww',
      'wWodddoWww',
      'wWodddoWww',
      'wWoddyoWww',
      'wWodddoWww',
      'wWodddoWww',
      'wWodddoWww',
      'oooooooooo',
    ],
  },
  i: {
    palette: CAMP_PALETTE,
    rows: [
      'WWWWWWWWWo',
      'wwWwwWwwWo',
      'WwooooooWo',
      'wobkbkboWo',
      'wobkbkboWo',
      'WwooooooWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'wwWwwWwwWo',
      'oooooooooo',
    ],
  },
}

/** A watchtower: a lookout hut on four legs, a ladder up. */
export const WATCHTOWER: Sprite = {
  palette: { o: OUTLINE, r: '#6e5644', w: '#9a7448', W: '#6e5232', k: OUTLINE },
  rows: [
    '...oooo...',
    '..orrrro..',
    '.orrrrrro.',
    '.owwkkwwo.',
    '.oWWWWWWo.',
    '..ow..wo..',
    '..oWkkWo..',
    '..ow..wo..',
    '..oWkkWo..',
    '..oo..oo..',
  ],
}

/** A wide church's front past its door: a stained-glass window. */
export const CHURCH_FRONT_PLAIN: Sprite = {
  palette: CHURCH_PALETTE,
  rows: [
    'DDDDDDDDDD',
    'SSSSSSSSSS',
    'SSSoooSSSS',
    'SSogggoSSS',
    'SSoGGGoSSS',
    'SSogggoSSS',
    'SSoooooSSS',
    'SSSSSSSSSS',
    'SSSSSSSSSS',
    'oooooooooo',
  ],
}

/** A long barracks' front past its door: a barred window. */
export const CAMP_FRONT_PLAIN: Sprite = {
  palette: CAMP_PALETTE,
  rows: [
    'WWWWWWWWWW',
    'wWwwWwwWww',
    'wWoooooowW',
    'wWobkbkbow',
    'wWobkbkbow',
    'wWoooooowW',
    'wWwwWwwWww',
    'wWwwWwwWww',
    'wWwwWwwWww',
    'oooooooooo',
  ],
}

const STALL_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#c4462f', w: '#f2ecdc', t: '#8a6a44', T: '#5e4630', a: '#d9a441', g: '#6fae52', p: '#b07ad0', y: '#e8c84a',
}

/** A market's stalls along its tiles: a striped awning over a counter of goods, its ends on posts. */
export const MARKET_STALL: Record<'left' | 'mid' | 'right' | 'alone', Sprite> = {
  left: {
    palette: STALL_PALETTE,
    rows: [
      '.ooooooooo',
      'orrwwrrwwr',
      'orrwwrrwwr',
      '.ooooooooo',
      '.t........',
      '.t........',
      '.tagyapgay',
      'ottttttttt',
      '.TTTTTTTTT',
      '.T........',
    ],
  },
  mid: {
    palette: STALL_PALETTE,
    rows: [
      'oooooooooo',
      'wrrwwrrwwr',
      'wrrwwrrwwr',
      'oooooooooo',
      '..........',
      '..........',
      'pgaypagyap',
      'tttttttttt',
      'TTTTTTTTTT',
      '..........',
    ],
  },
  right: {
    palette: STALL_PALETTE,
    rows: [
      'ooooooooo.',
      'rwwrrwwrro',
      'rwwrrwwrro',
      'ooooooooo.',
      '........t.',
      '........t.',
      'yagpaygat.',
      'ttttttttto',
      'TTTTTTTTT.',
      '........T.',
    ],
  },
  alone: {
    palette: STALL_PALETTE,
    rows: [
      '.oooooooo.',
      'orrwwrrwwo',
      'orrwwrrwwo',
      '.oooooooo.',
      '.t......t.',
      '.t......t.',
      '.tagyapgt.',
      'otttttttto',
      '.TTTTTTTT.',
      '.T......T.',
    ],
  },
}

/** Crates stacked on one tile (a town's cargo). */
export const CRATES: Sprite = {
  palette: { o: '#3b2614', w: '#b88a52', W: '#8a6236', l: '#d4a86e' },
  rows: [
    '..........',
    '.oooooo...',
    '.olwwwWo..',
    '.owlwlWo..',
    '.owwlwWooo',
    '.oooooooWW',
    '..owlwwWlw',
    '..owwlwlWW',
    '..owwwlwWW',
    '..oooooooo',
  ],
}

/** Supplies over a block of tiles (Awakening's ports and ships: the user, a 2x2 of boxes, not a crate on each tile): a crate a tile,
 * stacked into one heap, its outline round the heap's edge (`top`, `left`, `right`, `bottom`: the heap ends there), the seams between
 * its crates in the wood's shade. */
const CRATE_FACE = ['wwwwwwww', 'wlwwwwlw', 'WWWWWWWW', 'wwwwwwww', 'wwwlwwww', 'WWWWWWWW', 'wlwwwwlw', 'wwwwwwww']
export function cratePiece(top: boolean, left: boolean, right: boolean, bottom: boolean): Sprite {
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const edge = (y === 0 && top) || (y === 9 && bottom) || (x === 0 && left) || (x === 9 && right)
      if (edge) return 'o'
      if (y === 0 || y === 9 || x === 0 || x === 9) return 'W'
      return CRATE_FACE[y - 1][x - 1]
    }).join(''))
  return { palette: CRATES.palette, rows }
}

/** Supplies a ship carries as cargo (Echoes': the user, a + on the crate so it reads as supplies): the sprite with the supply tile's
 * green + centred on (cx, cy). */
export function supplyMarked(s: Sprite, cx: number, cy: number): Sprite {
  const plus = new Set([`${cx},${cy - 1}`, `${cx - 1},${cy}`, `${cx},${cy}`, `${cx + 1},${cy}`, `${cx},${cy + 1}`])
  return { palette: { ...s.palette, g: '#2f9e44' }, rows: s.rows.map((row, y) => [...row].map((ch, x) => (plus.has(`${x},${y}`) ? 'g' : ch)).join('')) }
}
/** A ship's cargo of supplies on one tile: its crates, the front one marked with the green +. */
export const SUPPLY_CRATES = supplyMarked(CRATES, 5, 7)

/** A flower garden over its tiles (Awakening's Harvest Scramble: the user, gardens): hedges and leaves edge to edge, so a block of it
 * reads as one bed, flowers red and yellow among them. */
export const GARDEN: Sprite = {
  palette: { g: '#3f6b2e', G: '#2c4f22', l: '#5f8f3e', r: '#d84a4a', y: '#f2d04a' },
  rows: [
    'gGglgGgGlg',
    'lgGgGlgrgG',
    'GgryGgGgGg',
    'gGgGlgGlgG',
    'lgGgGyGgGl',
    'gGlgGgGgrg',
    'GgGrgGlgGg',
    'glGgGgGyGg',
    'gGgGlgGgGl',
    'GgyGgGrgGg',
  ],
}

/** A round fountain over a block of tiles (`roundFountains`: Awakening's Harvest Scramble, the user): the tile (`tx`, `ty` from the
 * block's top left) of a basin inscribed in the block (`bw` x `bh` tiles), its rim and outline round, the ground beyond it showing. */
const ROUND_FOUNTAIN = new Map<string, Sprite>()
// The square fountain's spout (FOUNTAIN_PIECES.e): its jet and base, the water round them left to the basin.
const FOUNTAIN_SPOUT = [
  'wwwwwwwwww',
  'wwwwwwwwww',
  'wwwwsswwww',
  'wwwsSSswww',
  'wwwwSSwwww',
  'wwwpPPpwww',
  'wwwppppwww',
  'wwwwwwwwww',
  'wwwwwwwwww',
  'wwwwwwwwww',
]
export function roundFountainPiece(tx: number, ty: number, bw: number, bh: number): Sprite {
  const key = `${tx},${ty},${bw},${bh}`
  const cached = ROUND_FOUNTAIN.get(key)
  if (cached) return cached
  const r = Math.min(bw, bh) * 5
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const d = Math.hypot(tx * 10 + x + 0.5 - bw * 5, ty * 10 + y + 0.5 - bh * 5)
      if (d > r) return '.'
      if (d > r - 1) return 'o'
      if (d > r - 2.2) return 'r'
      if (d > r - 3.2) return 'R'
      // A spout on the basin's middle tile and the four touching it (the user: the centre five), its jet over a stone base.
      const cx = Math.floor(bw / 2), cy = Math.floor(bh / 2)
      if (Math.abs(tx - cx) + Math.abs(ty - cy) <= 1 && FOUNTAIN_SPOUT[y][x] !== 'w') return FOUNTAIN_SPOUT[y][x]
      return (tx * 10 + x + 2 * (ty * 10 + y)) % 13 === 0 ? 'W' : 'w'
    }).join(''))
  const sprite = { palette: FOUNTAIN_PALETTE, rows }
  ROUND_FOUNTAIN.set(key, sprite)
  return sprite
}

/** A frozen fountain over a block of tiles (Fates' Birthright 17 and Conquest 8: the user, a fountain that's frozen): a round basin of
 * frosted stone, its water ice with a blue swirl frozen in it; the tile (`tx`, `ty` from the block's top left) of a basin inscribed in
 * the block (`bw` x `bh` tiles), the ground beyond it showing. */
const FROZEN_FOUNTAIN_PALETTE: Sprite['palette'] = {
  o: '#46677a', r: '#eef7fb', R: '#b7cfdc', w: '#a9d7ef', W: '#e9f8ff', b: '#3d7fc4', B: '#7fb7e6',
}
const FROZEN_FOUNTAIN = new Map<string, Sprite>()
export function frozenFountainPiece(tx: number, ty: number, bw: number, bh: number): Sprite {
  const key = `${tx},${ty},${bw},${bh}`
  const cached = FROZEN_FOUNTAIN.get(key)
  if (cached) return cached
  const r = Math.min(bw, bh) * 5
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const dx = tx * 10 + x + 0.5 - bw * 5
      const dy = ty * 10 + y + 0.5 - bh * 5
      const d = Math.hypot(dx, dy)
      if (d > r) return '.'
      if (d > r - 1) return 'o'
      if (d > r - 2.2) return 'r'
      if (d > r - 3.2) return 'R'
      // The swirl frozen in it: two arms winding in to the middle.
      const arm = ((((Math.atan2(dy, dx) / (2 * Math.PI)) * 2 + d / 4.5) % 1) + 1) % 1
      if (arm < 0.2) return 'b'
      if (arm < 0.32) return 'B'
      return (tx * 10 + x + 2 * (ty * 10 + y)) % 11 === 0 ? 'W' : 'w'
    }).join(''))
  const sprite = { palette: FROZEN_FOUNTAIN_PALETTE, rows }
  FROZEN_FOUNTAIN.set(key, sprite)
  return sprite
}

/** Ice crystals over a block two tiles by two (Fates' Birthright 17 and Conquest 8: the user, ice blocks, not stone): three shards of ice
 * standing on the snow, lit from the left. Places as STATUE's. */
const ICE_CRYSTAL_PALETTE: Sprite['palette'] = { o: '#2f5d6b', C: '#dff7f5', c: '#9fdbe0', d: '#5aa7b7' }
export const ICE_CRYSTALS: Record<'a' | 'b' | 'c' | 'd', Sprite> = {
  a: {
    palette: ICE_CRYSTAL_PALETTE,
    rows: [
      '..........',
      '..........',
      '.........o',
      '........oc',
      '.......oCc',
      '.......oCc',
      '.......oCc',
      'o......oCc',
      'ooo....oCc',
      'ocdo...oCc',
    ],
  },
  b: {
    palette: ICE_CRYSTAL_PALETTE,
    rows: [
      '..........',
      '..........',
      'o.........',
      'co........',
      'cdo.......',
      'cdo.......',
      'cdo.....oo',
      'cdo....oco',
      'cdo...oCco',
      'cdo..oCCco',
    ],
  },
  c: {
    palette: ICE_CRYSTAL_PALETTE,
    rows: [
      'occdo..oCc',
      'oCcdo..oCc',
      'oCcco..oCc',
      'oCccdo.oCc',
      '.oCcdo.oCc',
      '.oCccdooCc',
      '.oCCcdooCc',
      '..oCcooooo',
      '..ooo.....',
      '..........',
    ],
  },
  d: {
    palette: ICE_CRYSTAL_PALETTE,
    rows: [
      'cdo..oCcco',
      'cdo..oCcco',
      'cdo.oCCcdo',
      'cdo.oCccdo',
      'cdo.oCcco.',
      'cdooCCcdo.',
      'cdooCccdo.',
      'ooooocco..',
      '.....ooo..',
      '..........',
    ],
  },
}

/** Canopies and roofs seen from above, in their paint (Fates': Birthright 22's market stalls, the user; Paralogue 21's plank roofs, the
 * user, its houses all roofs; Paralogue 20's stalls): each over its own block of tiles, its ridge along its long side, lit on one side
 * of it, its boards running along it. `i`, `j`: the tile's place from the block's top left; `cw` x `ch`: the block in tiles. */
export const CANOPY_COLOURS = {
  red: { c: '#a2473b', C: '#7c342b', s: '#b95c4e' },
  blue: { c: '#41708d', C: '#30566d', s: '#5885a2' },
  yellow: { c: '#c0a04f', C: '#977d3b', s: '#d3b566' },
  orange: { c: '#c8663f', C: '#9b4b2e', s: '#dc7d55' },
  purple: { c: '#4f3a5c', C: '#382843', s: '#665074' },
  // Three Houses' roofs, as its towns paint them: slate, grey stone, sun-bleached tan, green copper and weathered wood.
  slate: { c: '#4c5a6b', C: '#384352', s: '#61718a' },
  grey: { c: '#7a7a76', C: '#5c5c59', s: '#929290' },
  tan: { c: '#b49f78', C: '#8f7c5a', s: '#c9b590' },
  green: { c: '#4d7563', C: '#385849', s: '#628d79' },
  brown: { c: '#7a5236', C: '#5b3c27', s: '#93684a' },
} as const
export type CanopyColour = keyof typeof CANOPY_COLOURS
const CANOPY = new Map<string, Sprite>()
export function canopyPiece(colour: CanopyColour, i: number, j: number, cw: number, ch: number): Sprite {
  const key = `${colour},${i},${j},${cw},${ch}`
  const cached = CANOPY.get(key)
  if (cached) return cached
  const W = cw * 10
  const H = ch * 10
  const tall = ch > cw
  const mid = (tall ? W : H) / 2
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const X = i * 10 + x
      const Y = j * 10 + y
      if (X === 0 || Y === 0 || X === W - 1 || Y === H - 1) return 'o'
      const across = tall ? X : Y
      if (Math.abs(across + 0.5 - mid) < 0.6) return 'r'
      const lit = across + 0.5 < mid
      const board = across % 3 === 1
      return lit ? (board ? 's' : 'c') : board ? 'c' : 'C'
    }).join(''))
  const p = CANOPY_COLOURS[colour]
  const sprite = { palette: { o: '#2b211a', r: '#3d2b20', c: p.c, C: p.C, s: p.s }, rows }
  CANOPY.set(key, sprite)
  return sprite
}

/** A house standing in ruins, seen from above (Three Houses' Crimson Flower 37: the user, Fhirdiad's houses all stand, every one in
 * ruins): `canopyPiece`'s roof in its paint over the standing walls, caved in, the burnt-out dark of the house showing through with its
 * charred ridge beam and rafters still across it (some fallen), the shingles round each hole sooted and a few gone. One hole in a house
 * up to two tiles long, two in a longer one; `seed` (the house's place on the map) places them, so no two houses look alike. */
const RUIN_ROOF = new Map<string, Sprite>()
const ruinHash = (...ns: number[]) => {
  let h = 2166136261
  for (const n of ns) h = Math.imul(h ^ n, 16777619)
  h = Math.imul(h ^ (h >>> 13), 0x5bd1e995)
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296
}
const sooted = (hex: string) =>
  '#' + [1, 3, 5].map((k) => Math.round(parseInt(hex.slice(k, k + 2), 16) * 0.55).toString(16).padStart(2, '0')).join('')
export function ruinedRoofPiece(colour: CanopyColour, i: number, j: number, cw: number, ch: number, seed: number): Sprite {
  const key = `${colour},${i},${j},${cw},${ch},${seed}`
  const cached = RUIN_ROOF.get(key)
  if (cached) return cached
  const W = cw * 10
  const H = ch * 10
  const tall = ch > cw
  const long = tall ? H : W
  const short = tall ? W : H
  const mid = short / 2
  const n = long > 20 ? 2 : 1
  const holes = Array.from({ length: n }, (_, k) => ({
    a: (long * (k + 0.5)) / n + (ruinHash(seed, k, 1) - 0.5) * (long / n) * 0.3,
    b: mid + (ruinHash(seed, k, 2) - 0.5) * short * 0.25,
    ra: (long / n) * (0.26 + ruinHash(seed, k, 3) * 0.12),
    rb: short * (0.26 + ruinHash(seed, k, 4) * 0.1),
    p1: ruinHash(seed, k, 5) * 2 * Math.PI,
    p2: ruinHash(seed, k, 6) * 2 * Math.PI,
  }))
  // A hole's edge ragged: its radius swelling and shrinking round it.
  const inHole = (a: number, b: number, grow: number) => holes.some((o) => {
    const da = (a + 0.5 - o.a) / (o.ra * grow)
    const db = (b + 0.5 - o.b) / (o.rb * grow)
    const t = Math.atan2(db, da)
    return Math.hypot(da, db) < 1 + 0.2 * Math.sin(3 * t + o.p1) + 0.12 * Math.sin(5 * t + o.p2)
  })
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const X = i * 10 + x
      const Y = j * 10 + y
      if (X === 0 || Y === 0 || X === W - 1 || Y === H - 1) return 'o'
      const across = tall ? X : Y
      const along = tall ? Y : X
      const lit = across + 0.5 < mid
      const ridge = Math.abs(across + 0.5 - mid) < 0.6
      // The eaves stay, over the walls standing under them.
      const eaves = X < 2 || Y < 2 || X > W - 3 || Y > H - 3
      if (!eaves && inHole(along, across, 1)) {
        if (ridge) return 'R'
        if (along % 3 === 1 && ruinHash(seed, Math.floor(along / 3), lit ? 7 : 8) > 0.3) return lit ? 'b' : 'B'
        return ruinHash(seed, X, Y, 10) < 0.1 ? 'a' : 'h'
      }
      if (ridge) return 'r'
      if ((!eaves && inHole(along, across, 1.3)) || ruinHash(seed, X, Y, 9) < 0.03) return 'k'
      const board = across % 3 === 1
      return lit ? (board ? 's' : 'c') : board ? 'c' : 'C'
    }).join(''))
  const p = CANOPY_COLOURS[colour]
  const sprite = {
    palette: { o: '#2b211a', r: '#3d2b20', c: p.c, C: p.C, s: p.s, k: sooted(p.C), h: '#17120f', a: '#3a3430', b: '#6e4d34', B: '#563b28', R: '#4b3323' },
    rows,
  }
  RUIN_ROOF.set(key, sprite)
  return sprite
}

/** A destroyed house seen from above, its roof gone (Three Houses' Chapel Ruins: the user, its ruins are destroyed houses, as its
 * photos show them roofless): the ring of its stone walls, crumbled through in a place or two, the floor inside shaded under its north
 * and west walls, heaps of the fallen roof with broken slabs round them, and in a house longer than two tiles a fallen beam across it.
 * `seed` (the house's place on the map) varies them, as `ruinedRoofPiece`'s. */
const RUIN_SHELL = new Map<string, Sprite>()
const SHELL_PALETTE: Sprite['palette'] = {
  o: '#2f2d29', w: '#c4c0b4', W: '#9d998d', S: '#7f7a6e', f: '#aaa497', F: '#9c968a', h: '#8f7f61', H: '#ad9b78', d: '#655842',
  g: '#6f7674', G: '#959c99', b: '#5b4431',
}
export function ruinedShellPiece(i: number, j: number, cw: number, ch: number, seed: number): Sprite {
  const key = `${i},${j},${cw},${ch},${seed}`
  const cached = RUIN_SHELL.get(key)
  if (cached) return cached
  const W = cw * 10
  const H = ch * 10
  const long = Math.max(W, H)
  const tall = H > W
  const n = long > 20 ? 2 : 1
  // The fallen roof's heaps, along the house's length.
  const heaps = Array.from({ length: n }, (_, k) => {
    const a = (long * (k + 0.5)) / n + (ruinHash(seed, k, 11) - 0.5) * (long / n) * 0.4
    const b = Math.min(W, H) / 2 + (ruinHash(seed, k, 12) - 0.5) * 2
    return { x: tall ? b : a, y: tall ? a : b, r: Math.min(3.4, Math.min(W, H) * 0.26) + ruinHash(seed, k, 13) * 0.8, p: ruinHash(seed, k, 14) * 2 * Math.PI }
  })
  const heapAt = (X: number, Y: number) => heaps.find((o) => {
    const dx = X + 0.5 - o.x
    const dy = Y + 0.5 - o.y
    return Math.hypot(dx, dy) < o.r * (1 + 0.18 * Math.sin(3 * Math.atan2(dy, dx) + o.p))
  })
  // The wall crumbled through: a gap of two or three pixels in one or two of its sides.
  const ring = 2 * (W + H) - 12
  const gaps = Array.from({ length: n }, (_, k) => ({ at: Math.floor(ruinHash(seed, k, 15) * ring), len: 2 + Math.floor(ruinHash(seed, k, 16) * 2) }))
  const ringPos = (X: number, Y: number) => (Y === 1 ? X - 1 : X === W - 2 ? W - 3 + Y - 1 : Y === H - 2 ? W - 3 + H - 3 + (W - 2 - X) : 2 * (W - 3) + H - 3 + (H - 2 - Y))
  // A beam fallen across a longer house: up to twelve pixels long, at a slant to the house's length, between its heaps.
  const beam = long > 20 ? (() => {
    const len = Math.min(long * 0.4, 12)
    const turn = (tall ? Math.PI / 2 : 0) + (ruinHash(seed, 17) - 0.5) * 1.1
    const cx = tall ? W / 2 : long / 2 + (ruinHash(seed, 18) - 0.5) * long * 0.3
    const cy = tall ? long / 2 + (ruinHash(seed, 18) - 0.5) * long * 0.3 : H / 2
    return { ax: cx - (Math.cos(turn) * len) / 2, ay: cy - (Math.sin(turn) * len) / 2, bx: cx + (Math.cos(turn) * len) / 2, by: cy + (Math.sin(turn) * len) / 2 }
  })() : undefined
  const onBeam = (X: number, Y: number) => {
    if (!beam) return false
    const { ax, ay, bx, by } = beam
    const t = Math.max(0, Math.min(1, ((X + 0.5 - ax) * (bx - ax) + (Y + 0.5 - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    return Math.hypot(X + 0.5 - ax - t * (bx - ax), Y + 0.5 - ay - t * (by - ay)) < 0.6
  }
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const X = i * 10 + x
      const Y = j * 10 + y
      if (X === 0 || Y === 0 || X === W - 1 || Y === H - 1) return 'o'
      if (X === 1 || Y === 1 || X === W - 2 || Y === H - 2) {
        const p = ringPos(X, Y)
        if (gaps.some((g) => (p - g.at + ring) % ring < g.len)) return ruinHash(seed, X, Y, 19) < 0.5 ? 'g' : 'S'
        return Y === 1 || X === 1 ? 'w' : 'W'
      }
      const heap = heapAt(X, Y)
      if (heap) {
        const dx = X + 0.5 - heap.x
        const dy = Y + 0.5 - heap.y
        return Math.hypot(dx, dy) > heap.r - 0.9 && dx + dy > 0 ? 'd' : dx + dy < -heap.r * 0.4 ? 'H' : 'h'
      }
      if (onBeam(X, Y)) return 'b'
      const r = ruinHash(seed, X, Y, 20)
      if (r < 0.07) return 'g'
      if (r < 0.1) return 'G'
      if (X === 2 || Y === 2) return 'S'
      return r > 0.85 ? 'F' : 'f'
    }).join(''))
  const sprite = { palette: SHELL_PALETTE, rows }
  RUIN_SHELL.set(key, sprite)
  return sprite
}

/** A round yurt seen from above (Fates' Birthright 8: the user, its houses as yurts): its felt roof in rings round the crown, the poles
 * running out from it, lit from the top left; the tile (`tx`, `ty` from the block's top left) of a yurt inscribed in its block (`bw` x
 * `bh` tiles), the ground beyond it showing. */
const YURT_ROOF_PALETTE: Sprite['palette'] = { o: '#2e2014', f: '#94784f', F: '#7d6341', l: '#b0946a', p: '#54432f', c: '#463626', h: '#221910' }
const ROUND_YURT = new Map<string, Sprite>()
export function roundYurtPiece(tx: number, ty: number, bw: number, bh: number): Sprite {
  const key = `${tx},${ty},${bw},${bh}`
  const cached = ROUND_YURT.get(key)
  if (cached) return cached
  const r = Math.min(bw, bh) * 5 - 0.3
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const dx = tx * 10 + x + 0.5 - bw * 5
      const dy = ty * 10 + y + 0.5 - bh * 5
      const d = Math.hypot(dx, dy)
      if (d > r) return '.'
      if (d > r - 1) return 'o'
      if (d < 1.6) return 'h'
      if (d < 3) return 'c'
      // Twelve poles from the crown to the rim.
      const turn = (((Math.atan2(dy, dx) / (2 * Math.PI)) * 12) % 1 + 1) % 1
      if (d > 3.5 && (turn < 0.07 || turn > 0.93)) return 'p'
      if (dx + dy < -r * 0.45) return 'l'
      return Math.floor((r - d) / 3) % 2 ? 'F' : 'f'
    }).join(''))
  const sprite = { palette: YURT_ROOF_PALETTE, rows }
  ROUND_YURT.set(key, sprite)
  return sprite
}

/** A small garden over a block three tiles by three (Fates' Birthright 9: the user, a tree and stones): a mossy mound with a tree on it,
 * stones round it on the gravel, which shows through. The tile (`tx`, `ty`) from the block's top left. */
const ZEN_GARDEN_PALETTE: Sprite['palette'] = {
  o: '#2f3b22', m: '#6d8a43', M: '#87a456', t: '#3c6a2e', T: '#5a8d3e', k: '#4a4a46', s: '#8f8e88', S: '#bdbcb4',
}
const ZEN_STONES: [number, number, number][] = [[5, 6, 2.6], [24.5, 7, 2.2], [6, 24, 2.4], [25, 24.5, 2], [16, 26.5, 1.6]]
const ZEN_GARDEN = new Map<string, Sprite>()
export function zenGardenPiece(tx: number, ty: number): Sprite {
  const key = `${tx},${ty}`
  const cached = ZEN_GARDEN.get(key)
  if (cached) return cached
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const X = tx * 10 + x + 0.5
      const Y = ty * 10 + y + 0.5
      const dT = Math.hypot(X - 14.5, Y - 13.5)
      if (dT < 7) return dT > 6.2 ? 'o' : X - 14.5 + (Y - 13.5) < -2.5 || (Math.round(X) * 7 + Math.round(Y) * 3) % 11 === 0 ? 'T' : 't'
      const dM = Math.hypot(X - 15, Y - 15.5)
      if (dM < 10) return dM > 9.2 ? 'o' : X - 15 + (Y - 15.5) < -4 ? 'M' : 'm'
      for (const [sx, sy, sr] of ZEN_STONES) {
        const d = Math.hypot(X - sx, Y - sy)
        if (d < sr) return d > sr - 0.8 ? 'k' : X - sx + (Y - sy) < -0.6 ? 'S' : 's'
      }
      return '.'
    }).join(''))
  const sprite = { palette: ZEN_GARDEN_PALETTE, rows }
  ZEN_GARDEN.set(key, sprite)
  return sprite
}

/** A big blossom tree over a block of tiles, two by two at most (Fates' Conquest 24: the user, larger trees): its canopy in lobes, lit
 * from the top left, a fleck here and there. The tile (`tx`, `ty`) from the block's top left; the block `bw` x `bh` tiles. */
const BIG_TREE_PALETTE: Sprite['palette'] = { o: '#4a2a3a', p: '#f2a6c4', P: '#d9789e', w: '#ffe0ec', f: '#b85c82' }
const BIG_TREE = new Map<string, Sprite>()
export function bigTreePiece(tx: number, ty: number, bw: number, bh: number): Sprite {
  const key = `${tx},${ty},${bw},${bh}`
  const cached = BIG_TREE.get(key)
  if (cached) return cached
  const W = bw * 10
  const H = bh * 10
  const R = Math.min(W, H) / 2
  const lobes: [number, number, number][] = [[W / 2, H / 2, R * 0.6]]
  for (let k = 0; k < 6; k++) {
    const a = ((k * 60 + 15) * Math.PI) / 180
    lobes.push([W / 2 + Math.cos(a) * (W / 2 - R * 0.42), H / 2 + Math.sin(a) * (H / 2 - R * 0.42), R * 0.42])
  }
  const inside = (X: number, Y: number) => lobes.some(([cx, cy, r]) => Math.hypot(X + 0.5 - cx, Y + 0.5 - cy) < r)
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const X = tx * 10 + x
      const Y = ty * 10 + y
      if (!inside(X, Y)) return '.'
      if (!inside(X + 1, Y) || !inside(X - 1, Y) || !inside(X, Y + 1) || !inside(X, Y - 1)) return 'o'
      const v = (X - W / 2) / W + (Y - H / 2) / H
      const hash = (X * 7 + Y * 13) % 17
      if (hash === 0) return 'f'
      if (v < -0.22 && hash % 3 === 0) return 'w'
      return v > 0.12 ? 'P' : 'p'
    }).join(''))
  const sprite = { palette: BIG_TREE_PALETTE, rows }
  BIG_TREE.set(key, sprite)
  return sprite
}

/** Whether a pixel of a tile in a block falls outside the block's rounded outer corners (2: cut, 1: the outline round the corner, 0: in). */
function cornerCut(x: number, y: number, top: boolean, left: boolean, right: boolean, bottom: boolean): number {
  let d = 9
  if (top && left) d = Math.min(d, x + y)
  if (top && right) d = Math.min(d, 9 - x + y)
  if (bottom && left) d = Math.min(d, x + 9 - y)
  if (bottom && right) d = Math.min(d, 18 - x - y)
  return d < 2 ? 2 : d === 2 ? 1 : 0
}

// Cracks across a block's tiles, varied tile to tile: [x, y] pixels.
const BLOCK_CRACKS: [number, number][][] = [
  [[3, 3], [4, 4], [4, 5], [5, 6]],
  [[6, 2], [5, 3], [5, 4]],
  [[2, 6], [3, 6], [4, 7]],
  [[7, 5], [6, 6], [6, 7], [5, 7]],
]

/** A boulder over a block of tiles (Awakening's Chapter 9's rocks and the Hot-Spring Scramble's boulders: the user, large boulders, not a rock
 * on each tile): its rock a tile at a time, rounded at the block's outer corners, lit along its top and left, shaded along its bottom
 * and right, a crack here and there (`v`, the tile's variety). */
export function boulderPiece(top: boolean, left: boolean, right: boolean, bottom: boolean, v: number): Sprite {
  const crack = new Set(BLOCK_CRACKS[v % 4].map(([x, y]) => x * 10 + y))
  // Its outer sides lumpy: the outline pushed in a pixel here and there, so the boulder reads as rock, not a cut block.
  const lump = (i: number, side: number) => i > 2 && i < 7 && (i * 3 + v + side) % 5 === 0
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const t = top ? (lump(x, 0) ? 1 : 0) : -1
      const b = bottom ? (lump(x, 1) ? 8 : 9) : 10
      const l = left ? (lump(y, 2) ? 1 : 0) : -1
      const r = right ? (lump(y, 3) ? 8 : 9) : 10
      if (y < t || y > b || x < l || x > r) return '.'
      // Rounder at its outer corners than a heap of crates: three pixels cut.
      let d = 9
      if (top && left) d = Math.min(d, x + y)
      if (top && right) d = Math.min(d, 9 - x + y)
      if (bottom && left) d = Math.min(d, x + 9 - y)
      if (bottom && right) d = Math.min(d, 18 - x - y)
      if (d < 3) return '.'
      if (d === 3 || y === t || y === b || x === l || x === r) return 'o'
      if ((top && y === t + 1) || (left && x === l + 1)) return 'l'
      if ((bottom && y >= b - 2) || (right && x >= r - 1)) return 'd'
      if (crack.has(x * 10 + y) || (x * 3 + y * 5 + v) % 13 === 0) return 'd'
      if ((x + 2 * y + v) % 11 === 0) return 'l'
      return 'g'
    }).join(''))
  return { palette: { o: '#2b2724', g: '#8a8580', l: '#c4beb6', d: '#5e5954' }, rows }
}

/** Large stone rubble over a block of tiles (Awakening's Apotheosis, fallen blocks of its pillars: the user, large stone rubble): big
 * cut blocks tumbled together, their joints lined up tile to tile, the heap rounded at its outer corners, a crack here and there. */
export function slabPiece(top: boolean, left: boolean, right: boolean, bottom: boolean, v: number): Sprite {
  const crack = new Set(BLOCK_CRACKS[(v + 1) % 4].map(([x, y]) => x * 10 + y))
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const cut = cornerCut(x, y, top, left, right, bottom)
      if (cut === 2) return '.'
      if (cut === 1 || (y === 0 && top) || (y === 9 && bottom) || (x === 0 && left) || (x === 9 && right)) return 'o'
      // Joints: one across the tile's middle, the blocks above and below it offset, as a wall's courses.
      if (y === 5 || (y < 5 && x === 6) || (y > 5 && x === 2)) return 'd'
      if (y === 1 || y === 6) return 'l'
      if (crack.has(x * 10 + y)) return 'd'
      return 'm'
    }).join(''))
  return { palette: { o: '#3a3028', l: '#d2c6ae', m: '#a89b84', d: '#7a6e5c' }, rows }
}

/** A table holding vases, seen from above (Fates' Paralogue 22, its partitions three tiles long: the user, '1x3 tables holding vases'):
 * one wooden top along a run of tiles, a tile at a time, its rim and corners only where the table ends (`top` and the rest: that side
 * has no table beyond it), its grain along the table, and a blue vase standing on each tile. */
export function vaseTablePiece(top: boolean, left: boolean, right: boolean, bottom: boolean, along: 'ns' | 'ew'): Sprite {
  const x0 = left ? 1 : 0, x1 = right ? 8 : 9, y0 = top ? 1 : 0, y1 = bottom ? 8 : 9
  // The vase: a rim, a neck, a round body with a lit side, on its foot (x 3-6, y 2-7).
  const VASE = ['.kk.', 'kwwk', 'kBbk', 'kBbk', 'kbbk', '.kk.']
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      if (x < x0 || x > x1 || y < y0 || y > y1) return '.'
      if (y >= 2 && y <= 7 && x >= 3 && x <= 6 && VASE[y - 2][x - 3] !== '.') return VASE[y - 2][x - 3]
      // Its corners rounded a pixel where two of its edges meet.
      const edgeX = (x === x0 && left) || (x === x1 && right)
      const edgeY = (y === y0 && top) || (y === y1 && bottom)
      if (edgeX && edgeY) return '.'
      if (edgeX || edgeY) return 'o'
      if ((top && y === y0 + 1) || (left && x === x0 + 1)) return 'L'
      if ((bottom && y === y1 - 1) || (right && x === x1 - 1)) return 'D'
      const across = along === 'ns' ? x : y
      return across === 2 || across === 7 ? 'g' : 'W'
    }).join(''))
  return {
    palette: { o: '#3a2616', L: '#c9955c', W: '#a8743f', g: '#8f6034', D: '#7c5129', k: '#1f2a44', w: '#e8eef6', B: '#9cc0e8', b: '#4f7cc0' },
    rows,
  }
}

/** A great bone over a block of tiles (Awakening's Chapter 10, the giant skeleton's ribs: the user, one bone structure, not an icon a
 * tile): pale bone a tile at a time, rounded at the block's outer corners, its grain running along the bone (`along`), shaded along its
 * outer sides, a pore here and there. */
export function bonePiece(top: boolean, left: boolean, right: boolean, bottom: boolean, along: 'ns' | 'ew', v: number): Sprite {
  const pores = new Set([[2 + (v % 3) * 2, 2 + v], [7 - v, 6 + (v % 2)]].map(([x, y]) => x * 10 + y))
  const rows = Array.from({ length: 10 }, (_, y) =>
    Array.from({ length: 10 }, (_, x) => {
      const cut = cornerCut(x, y, top, left, right, bottom)
      if (cut === 2) return '.'
      if (cut === 1 || (y === 0 && top) || (y === 9 && bottom) || (x === 0 && left) || (x === 9 && right)) return 'o'
      if ((top && y === 1) || (left && x === 1)) return 'l'
      if ((bottom && y === 8) || (right && x === 8)) return 's'
      // The grain: two lines along the bone, broken here and there, so the tiles' lines meet across their edges.
      const across = along === 'ns' ? x : y
      const length = along === 'ns' ? y : x
      if ((across === 3 || across === 6) && (length + v + across) % 5 !== 0) return 's'
      if (pores.has(x * 10 + y)) return 'p'
      return 'b'
    }).join(''))
  return { palette: { o: '#4a3f2e', b: '#e2d6b4', s: '#bfb08a', p: '#9c8a66', l: '#f4ecd6' }, rows }
}

/** Rubble's other pieces, so a line of it isn't the same stones over and over (Awakening's The Future Past 3, along its pillars and
 * arches: the user, different rubble pieces): a fallen column's drum, a broken block, a fallen arch's stones. */
export const RUBBLE_VARIANTS: Sprite[] = [
  {
    palette: { o: '#2e2620', l: '#c2b6a2', m: '#978a76', d: '#6a5e50' },
    rows: [
      '..........',
      '..........',
      '.oooooooo.',
      'olllldlllo',
      'olmmmdmmdo',
      'olmmmdmmdo',
      'ommmmdmmdo',
      '.oooooooo.',
      '..........',
      '..........',
    ],
  },
  {
    palette: { o: '#2e2620', l: '#c2b6a2', m: '#978a76', d: '#6a5e50' },
    rows: [
      '..........',
      '.ooooo....',
      '.olllmoo..',
      '.olmmmmmo.',
      '.olmmdmmo.',
      '.olmdmmdo.',
      '.ommmmmdo.',
      '..oooooo..',
      '..........',
      '..........',
    ],
  },
  {
    palette: { o: '#2e2620', l: '#c2b6a2', m: '#978a76', d: '#6a5e50' },
    rows: [
      '..........',
      '..oooooo..',
      '.ollllllo.',
      'olmmmmmmlo',
      'ommoooommo',
      'omo....omo',
      'odo....odo',
      'oo......oo',
      '..........',
      '..........',
    ],
  },
]

/** The props the Tellius maps' models put on an odds-and-ends tile (the user's call: drawn as the game's model shows them). */
export const PROP_SPRITES: Record<'box' | 'cart' | 'flowerpot' | 'statue' | 'pillar' | 'sandbags' | 'gold', Sprite> = {
  // Crates stacked to the tile's edges, so a row of them reads as one stack (the user: the old crates looked off side by side).
  box: {
    palette: { o: '#3b2614', w: '#b88a52', W: '#8a6236', l: '#d4a86e' },
    rows: [
      '..oooooo..',
      '..olwwWo..',
      '..owlwWo..',
      '..oooooo..',
      'oooooooooo',
      'olwwWolwWo',
      'owlwWowlWo',
      'owwlWowwlo',
      'owwwWowwWo',
      'oooooooooo',
    ],
  },
  cart: {
    palette: { o: '#3b2614', w: '#a0703c', W: '#7a5128', l: '#c99a5e', k: '#55565c' },
    rows: [
      '..........',
      '..........',
      'oooooooo..',
      'olwlwlwoo.',
      'owwwwwwWoo',
      'oooooooooo',
      '.okko.okko',
      'okllko.oko',
      '.okko...o.',
      '..oo......',
    ],
  },
  flowerpot: {
    palette: { o: '#3b2614', g: '#4f8a3a', G: '#2f5a24', f: '#e06a7a', y: '#f0d060', c: '#b5653d', C: '#8a4526' },
    rows: [
      '..f..y....',
      '.fyf.g.f..',
      '..gGgfyf..',
      '.gGgGg.gG.',
      '..GgGgGg..',
      '.oooooooo.',
      '.occccCCo.',
      '..occcCo..',
      '..occcCo..',
      '...oooo...',
    ],
  },
  statue: {
    palette: { o: '#2e2f33', s: '#c9c6bd', S: '#9a978f', l: '#e6e3da' },
    rows: [
      '....oo....',
      '...olso...',
      '...osSo...',
      '..olssSo..',
      '..osssSo..',
      '...osSo...',
      '...osSo...',
      '.oooooooo.',
      '.olsssSSo.',
      '.oooooooo.',
    ],
  },
  pillar: {
    palette: { o: '#22343a', s: '#6f9aa0', S: '#4a7076', l: '#a9cfd2' },
    rows: [
      '..........',
      '..oooooo..',
      '...olSo...',
      '...olSo...',
      '...olSo...',
      '...olSo...',
      '...olSo...',
      '...olSo...',
      '..oooooo..',
      '.oossssoo.',
    ],
  },
  sandbags: {
    palette: { o: '#4a3b24', s: '#c9b07a', S: '#9c8456', l: '#e0cc98' },
    rows: [
      '..........',
      '..........',
      '...oooo...',
      '..olssSo..',
      '.oooooooo.',
      'olssSolsSo',
      'osSSSosSSo',
      'oooooooooo',
      '..........',
      '..........',
    ],
  },
  gold: {
    palette: { o: '#6b4a10', y: '#e3b02e', Y: '#ffe489', d: '#a87a18' },
    rows: [
      '..........',
      '..........',
      '....oo....',
      '...oyYo...',
      '..oyyYyo..',
      '.oyYyyyyo.',
      'oyyyyYyydo',
      'odyyyyyddo',
      '.oooooooo.',
      '..........',
    ],
  },
}

/** Odds and ends lying about (the games' small props, carts): a sack, a crate and a jar. */
export const ODDS_AND_ENDS: Sprite = {
  palette: { o: '#3b2614', w: '#b88a52', W: '#8a6236', l: '#d4a86e', s: '#cdbb8e', S: '#a8946a', j: '#9c5a3c', J: '#6e3a26', b: '#55565c' },
  rows: [
    '..........',
    '..oo......',
    '.osso..oo.',
    '.osSso.ojj',
    'osssSo.ojJ',
    'osssSooooJ',
    'oSSSSowwWo',
    '.oooooolwW',
    '.....owwwW',
    '.....ooooo',
  ],
}

/** Odds and ends inside a castle (the user's call: most of the props in stone halls are lights): a brass candlestick, lit. */
export const CANDLESTICK: Sprite = {
  palette: { o: '#3b2614', y: '#ffb52e', W: '#fff2a8', w: '#f2ead2', g: '#d8a93a', G: '#9c7424' },
  rows: [
    '....yy....',
    '...yWWy...',
    '....yy....',
    '...owwo...',
    '...owwo...',
    '..oGggGo..',
    '....gG....',
    '....gG....',
    '...oggo...',
    '..oGgggGo.',
  ],
}

/** Lava no one crosses: molten and glowing, a little crust drifting on it (burning ground and fire traps are cracked lava). */
export const LAVA_POOL: Sprite = {
  // Toned down (the user: the bright lava was hard to look at across a whole map).
  palette: { k: '#2e100c', r: '#8e3518', y: '#a8692c', w: '#b88a4e' },
  rows: [
    'rryyrrrryr',
    'ryywyrkkrr',
    'rryyyrrkry',
    'yrrrrrrryy',
    'yyrkkrryyw',
    'ryrrkryywy',
    'rrryrrrryy',
    'ywyyrrkkrr',
    'yyyrrrrkrr',
    'rryrrryrry',
  ],
}


export const ALL_SPRITES = {
  ...Object.fromEntries(Object.entries(VILLAGE_PIECES).map(([k, v]) => [`VILLAGE_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(CASTLE_PIECES).map(([k, v]) => [`CASTLE_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(HOUSE_PIECES).map(([k, v]) => [`HOUSE_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(HOUSE_SIDE_PIECES).map(([k, v]) => [`HOUSE_SIDE_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(ROOFTOP_PIECES).map(([k, v]) => [`ROOFTOP_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(ROOFTOP_DOORS).map(([k, v]) => [`ROOFTOP_DOOR_${k}`, v])),
  CHIMNEY,
  ...Object.fromEntries(Object.entries(FOUNTAIN_PIECES).map(([k, v]) => [`FOUNTAIN_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(MARKET_STALL).map(([k, v]) => [`MARKET_STALL_${k}`, v])),
  ...Object.fromEntries(Object.entries(HOUSE_VARIANTS).flatMap(([k, vs]) => vs.map((v, i) => [`HOUSE_VARIANT_${k}${i}`, v]))),
  ...Object.fromEntries(Object.entries(HOUSE_FRONT).map(([k, v]) => [`HOUSE_FRONT_${k}`, v])),
  ...Object.fromEntries(Object.entries(CHURCH_PIECES).map(([k, v]) => [`CHURCH_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(CAMP_PIECES).map(([k, v]) => [`CAMP_PIECE_${k}`, v])),
  ...Object.fromEntries(COAST_VARIANTS.map((v, i) => [`COAST_VARIANT_${i}`, v])),
  ...Object.fromEntries(Object.entries(PROP_SPRITES).map(([k, v]) => [`PROP_${k}`, v])),
  ...Object.fromEntries(Object.entries(FLOOR_PATTERNS).flatMap(([k, vs]) => vs.map((v, i) => [`FLOOR_PATTERN_${k}${i}`, v]))),
  SNOW_TREE, SNOW_THICK_WOOD, CRATES, ODDS_AND_ENDS, CANDLESTICK, LAVA_POOL, DEF_SIGIL, DEF2_SIGIL, RES_SIGIL, WATCHTOWER, CHURCH_FRONT_PLAIN, CAMP_FRONT_PLAIN, DOOR_MAT,
  ...Object.fromEntries(Object.entries(VILLAGE_VARIANTS).flatMap(([k, vs]) => vs.map((v, i) => [`VILLAGE_VARIANT_${k}${i}`, v]))),
  FOG, PUDDLE, STONE_PILLARS, MIASMA, FROST,
  SWAMP, FLOOR_TRAP, ONAGER, FIRE_ORB,
  TOWN_HOUSE, MOUNTAIN, LAVA_CRACK, BARREL, BONES, PILLAR, TREE, VASE_MEDICINE, VASE_POISON, FORT, GATE, HOUSE, CHEST, DOOR, STAIRS, RUBBLE, RUINS,
  CRACKED_WALL,
  SNOW_PEAK, HEAL, DRAGON_VEIN, SKULL, ALLY, NAMED_ENEMY, COMMON_ENEMY, COMMON_PAIR, DROP_BADGE, CAPTURE_BADGE, STEAL_BADGE,
  REINFORCEMENT, JOINER, COMMON_ALLY,
  ARMOR_HELM, DRAGON_HEAD, GRIMA, WING, HORSE_HEAD, MONSTER, SWORD_ICON, LANCE_ICON, AXE_ICON, TOME_ICON, MAGIC, REVERSED_TRIANGLE, NO_CRIT, NO_FOLLOW_UP,
  BRAVE, MIGHT_UP, CRACK, PAW, LION_HEAD, BOULDER, BURIED, SHINY, BALLISTA, PIT, SUPPLIES, FLAME,
  HEAL_FLOOR, DEF_FLOOR, DEF2_FLOOR, RES_FLOOR, BURNING_GROUND, SPIKES, ARMORY, VENDOR, SECRET_SHOP, ARENA, PEAK, BULWARK, GRAVE, FELL_FLOOR,
  THICK_WOOD, OLD_GATE, GATEWAY, RUBBLE_WALL, ICE_BLOCK, COTTAGE, SNAG, TUNNEL,
}

/** A ledge: two down-pointing chevrons, the way the ground drops. */
export const LEDGE: Sprite = {
  palette: { o: '#4a3a28' },
  rows: [
    '..........',
    '.o......o.',
    '..o....o..',
    '...o..o...',
    '....oo....',
    '.o......o.',
    '..o....o..',
    '...o..o...',
    '....oo....',
    '..........',
  ],
}

/** A torch on its post, lit. */
export const TORCH: Sprite = {
  palette: { o: '#3a2a1a', y: '#fde047', r: '#f97316', w: '#8b5a2b' },
  rows: [
    '....y.....',
    '...yry....',
    '...rrr....',
    '..ryyyr...',
    '...rrr....',
    '...owo....',
    '....w.....',
    '....w.....',
    '....w.....',
    '...ooo....',
  ],
}

/** A foe's own weapon: a bold red X, for what the player can never use. */
export const NOT_FOR_PLAYER: Sprite = {
  palette: { r: '#c0392b', d: '#8e2a20' },
  rows: [
    'rr......rr',
    'rrr....rrr',
    '.rrr..rrr.',
    '..rrrrrr..',
    '...rrrr...',
    '...rrrr...',
    '..rrrrrr..',
    '.rrr..rrr.',
    'rrr....rrr',
    'rr......rr',
  ],
}

/** A thicket (Genealogy of the Holy War: Avo 40, only barbarians, hunters and fliers get in): crowns crowded over brambles. */
export const THICKET: Sprite = {
  palette: { o: '#13260f', g: '#2e5e24', h: '#4f8a3c', b: '#5a3d22' },
  rows: [
    '.oo...oo..',
    'oggo.ogho.',
    'ohggoogggo',
    'ogggohgggo',
    '.ooggggoo.',
    '.oghggggo.',
    'oggggghggo',
    '.oooggooo.',
    'b.b.oo.b.b',
    '.b.b..b.b.',
  ],
}

/** Coral (Echoes' sea shrine, which plays as its pillars: the user's review, drawn as what the game names it): red branches fanning up
 * from its foot, their tips lit. */
export const CORAL: Sprite = {
  palette: { o: '#4a1a10', r: '#d2452a', R: '#9c2c18', y: '#f2a05a' },
  rows: [
    '..y...y...',
    '.oro.oro.y',
    '.oro.oro.o',
    'yoroooro.o',
    'oorrrrRoro',
    '.oorrRRro.',
    '...orRRo..',
    '..yorRo...',
    '...oRRo...',
    '..oooooo..',
  ],
}

/** A church (Genealogy of the Holy War: it heals a unit standing in it at the start of the turn): a chapel under its cross. */
export const CHURCH: Sprite = {
  palette: { y: '#f2d27a', r: '#6f5a8c', R: '#4e3f63', w: '#e8e0d0', d: '#6b4a2a', o: '#2b2430' },
  rows: [
    '....y.....',
    '...yyy....',
    '....y.....',
    '...rrR....',
    '..rrrrR...',
    '.rrrrrrR..',
    'oooooooooo',
    '.wwwddwww.',
    '.wwwddwww.',
    '.oooooooo.',
  ],
}

/**
 * A village (Shadow Dragon and the Blade of Light's and Mystery of the Emblem's: a wall tile over the village you visit, grassland on
 * both sides), drawn as the game draws it, over three tiles wide and two tall: a small house about a tile wide (the user: not a
 * mansion) with a low stone wall close round it, its door on the tile you visit (`middleFront`) and a path out through the gateway;
 * the wall's sides on the grass either side.
 */
const VILLAGE_HOUSE_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#c4462f', R: '#8e2a1c', D: '#6e2416', c: '#7a6656', w: '#efe6cf', n: '#5b7fa6', N: '#9fc0dc', d: '#6b4a2a',
  y: '#e0c060', s: '#d8cfbd', S: '#9a9080', P: '#c9b48a', h: '#3f7a32', g: '#6fae52',
}
export const VILLAGE_HOUSE: Record<'leftTop' | 'middleTop' | 'rightTop' | 'leftFront' | 'middleFront' | 'rightFront', Sprite> = {
  leftTop: {
    palette: VILLAGE_HOUSE_PALETTE,
    rows: [
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '......oooo',
      '.....sssso',
      '.....SSSor',
      '.....ooorr',
      '.....osooo',
    ],
  },
  middleTop: {
    palette: VILLAGE_HOUSE_PALETTE,
    rows: [
      '.......oo.',
      '......occo',
      '..ooooocco',
      '..orrRRcco',
      '.orrrRRRo.',
      'orrrrRRRRo',
      'RrRrRRDRDR',
      'rrrrrRRRRR',
      'rrrrrRRRRR',
      'oooooooooo',
    ],
  },
  rightTop: {
    palette: VILLAGE_HOUSE_PALETTE,
    rows: [
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      'oooo......',
      'ossss.....',
      'RoSSS.....',
      'RRooo.....',
      'oooso.....',
    ],
  },
  leftFront: {
    palette: VILLAGE_HOUSE_PALETTE,
    rows: [
      '.....oso.o',
      '.....oso.o',
      '.....oso.o',
      '.....oso.o',
      '.....oso.o',
      '.....oso.o',
      '.....ooooo',
      '.....sssss',
      '.....SSSSS',
      '.....ooooo',
    ],
  },
  middleFront: {
    palette: VILLAGE_HOUSE_PALETTE,
    rows: [
      'wwwwwwwwww',
      'wNnooooNnw',
      'wnnoddonnw',
      'wwwodyowww',
      'wwwoddowww',
      'oooooooooo',
      'ooS.PP.Soo',
      'ssS.PP.Sss',
      'SSS.PP.SSS',
      'ooo.PP.ooo',
    ],
  },
  rightFront: {
    palette: VILLAGE_HOUSE_PALETTE,
    rows: [
      'o.oso.....',
      'o.oso.....',
      'o.oso.....',
      'o.oso.....',
      'o.oso.....',
      'o.oso.....',
      'ooooo.....',
      'sssss.....',
      'SSSSS.....',
      'ooooo.....',
    ],
  },
}

/** A village of two tiles in the DS games (Shadow Dragon's and New Mystery's), drawn as they draw it (the user's call, 2026-11-22):
 * a walled compound of little houses round a paved yard, its gate in the front wall on the village you visit, reaching half a tile
 * onto the grass either side (those tiles stay grassland). */
const WALLED_VILLAGE_PALETTE: Sprite['palette'] = {
  o: OUTLINE, g: '#a8a496', G: '#7e7a6e', h: '#9c6440', r: '#7a4a30', R: '#5a3420', b: '#5a6f92', B: '#43536f', w: '#c9b48e',
  W: '#a3906b', d: '#3b2b20', p: '#9a968a', P: '#7f7b70',
}
export const WALLED_VILLAGE: Record<'leftTop' | 'middleTop' | 'rightTop' | 'leftFront' | 'middleFront' | 'rightFront', Sprite> = {
  leftTop: {
    palette: WALLED_VILLAGE_PALETTE,
    rows: [
      '..........',
      '.....ooooo',
      '.....ogggg',
      '.....ogohh',
      '.....ogorr',
      '.....ogoRR',
      '.....ogowd',
      '.....ogoWd',
      '.....ogooo',
      '.....ogppp',
    ],
  },
  middleTop: {
    palette: WALLED_VILLAGE_PALETTE,
    rows: [
      '..........',
      'oooooooooo',
      'gggggggggg',
      'hhoppppobb',
      'rRoppppobb',
      'RRoppppoBB',
      'wwoppppoww',
      'WWoppppoWW',
      'oooppppooo',
      'ppppPPpppp',
    ],
  },
  rightTop: {
    palette: WALLED_VILLAGE_PALETTE,
    rows: [
      '..........',
      'ooooo.....',
      'ggggo.....',
      'bbogo.....',
      'bBogo.....',
      'BBogo.....',
      'dwogo.....',
      'dWogo.....',
      'ooogo.....',
      'pppgo.....',
    ],
  },
  leftFront: {
    palette: WALLED_VILLAGE_PALETTE,
    rows: [
      '.....ogohh',
      '.....ogorr',
      '.....ogoRR',
      '.....ogoww',
      '.....ogoWW',
      '.....ogooo',
      '.....ogggg',
      '.....oGGGG',
      '.....ooooo',
      '..........',
    ],
  },
  middleFront: {
    palette: WALLED_VILLAGE_PALETTE,
    rows: [
      'hhoppppohh',
      'rRopPPporr',
      'RRoppppoRR',
      'dwopPPpodw',
      'dWoppppodW',
      'oooppppooo',
      'gggppppggg',
      'GGGppppGGG',
      'ooopPPpooo',
      '...pppp...',
    ],
  },
  rightFront: {
    palette: WALLED_VILLAGE_PALETTE,
    rows: [
      'hhogo.....',
      'rRogo.....',
      'RRogo.....',
      'wwogo.....',
      'WWogo.....',
      'ooogo.....',
      'ggggo.....',
      'GGGGo.....',
      'ooooo.....',
      '..........',
    ],
  },
}

/** The same village razed (Shadow Dragon and the Blade of Light's Chapter 1): a burnt roof's beams over broken walls and rubble. */
const RUINED_VILLAGE_PALETTE: Sprite['palette'] = { k: '#2e2622', b: '#6b4a2a', w: '#c9bca4', a: '#8f8270', s: '#5f5548' }
export const RUINED_VILLAGE_TOP: Sprite = {
  palette: RUINED_VILLAGE_PALETTE,
  rows: [
    '..........',
    '..........',
    '...k......',
    '..kb...k..',
    '.kb.k.kb..',
    'kb...kb.k.',
    'w.....b..w',
    'wa.......w',
    'waw...a.ww',
    'wwa..awaww',
  ],
}
export const RUINED_VILLAGE_FRONT: Sprite = {
  palette: RUINED_VILLAGE_PALETTE,
  rows: [
    'wwa..awaww',
    'wa......aw',
    'w........w',
    'wa..s....w',
    'w..sas..aw',
    'wassaass.w',
    '.asaaasaa.',
    'aaksaaaksa',
    '.ssaassss.',
    '..........',
  ],
}

/** A door nothing opens (Gaiden's door-like walls, which no key or unit opens: it plays as a wall), iron-banded and handleless, so it
 * can't be taken for one that opens. */
export const SEALED_DOOR: Sprite = {
  palette: { o: '#2a2622', b: '#6e5a44', l: '#8c7558', i: '#3c3c40', h: '#8a8a90' },
  rows: [
    '..oooooo..',
    '.oblblbbo.',
    '.oblblbbo.',
    '.iihiihii.',
    '.oblblbbo.',
    '.oblblbbo.',
    '.iihiihii.',
    '.oblblbbo.',
    '.oblblbbo.',
    '.oooooooo.',
  ],
}

/**
 * A fort drawn whole with stairs up its front (Gaiden's small forts): the middle row is no castle's walls but the raised platform
 * the stairs climb to, steps down its sides and its floor in the middle (the user's call).
 */
export const STAIR_FORT_PIECES: Record<'d' | 'e' | 'f', Sprite> = {
  d: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      '.oSSSSSSSS',
      '.oDSDSDSDS',
      '.oSSSSSSSS',
      '.oDSDSDSDS',
      '.oSSSSSSSS',
      '.oDSDSDSDS',
      '.oSSSSSSSS',
      '.oDSDSDSDS',
      '.oSSSSSSSS',
      '.oDSDSDSDS',
    ],
  },
  e: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      'SSSSSSSSSS',
      'SDDDDDDDDS',
      'SDSSSSSSDS',
      'SDSSSSSSDS',
      'SDSSSSSSDS',
      'SDSSSSSSDS',
      'SDSSSSSSDS',
      'SDSSSSSSDS',
      'SDDDDDDDDS',
      'SSSSSSSSSS',
    ],
  },
  f: {
    palette: CASTLE_PIECE_PALETTE,
    rows: [
      'SSSSSSSSo.',
      'SDSDSDSDo.',
      'SSSSSSSSo.',
      'SDSDSDSDo.',
      'SSSSSSSSo.',
      'SDSDSDSDo.',
      'SSSSSSSSo.',
      'SDSDSDSDo.',
      'SSSSSSSSo.',
      'SDSDSDSDo.',
    ],
  },
}

/** A stone bridge's side under its deck (Gaiden's: a castle tile only fliers cross, drawn as the game draws it): the deck's edge, then
 * the dark under its arch. */
export const BRIDGE_SIDE: Sprite = {
  palette: { l: '#c8c8c0', s: '#9a9a92', d: '#6a6a64', k: '#1e1e24' },
  rows: [
    'llllllllll',
    'ssssssssss',
    'sdsssssdss',
    'ssssssssss',
    'sskkkkkkss',
    'skkkkkkkks',
    'skkkkkkkks',
    'kkkkkkkkkk',
    'kkkkkkkkkk',
    'kkkkkkkkkk',
  ],
}

/** A ship's mast seen from above (a tile only fliers cross): its yard across it with the sail furled on it, the mast's top over
 * them. */
export const MAST: Sprite = {
  palette: { o: '#2b1d10', b: '#8a6034', l: '#b4874a', s: '#ece2c8', S: '#c4b694' },
  rows: [
    '..........',
    '....oo....',
    '...obbo...',
    'oooobboooo',
    'osSsllsSso',
    'oSsSllSsSo',
    'oooobboooo',
    '...obbo...',
    '...obbo...',
    '....oo....',
  ],
}

/** A small stone fort seen from above (Gaiden's: walls only fliers cross round the fort tile and its stairs), by place: big stone
 * blocks in staggered courses, a capstone on each corner, the walls' inner faces in shadow (the user: its own design, not a
 * castle's towers). Its middle is the fort tile's own. */
const FORT_PALETTE: Sprite['palette'] = { o: '#2c2a30', L: '#dedcd2', M: '#b9b7ad', D: '#8a887f', S: '#5f5d57' }
export const FORT_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: FORT_PALETTE,
    rows: [
      'oooooooooo',
      'oLLLLLLLSM',
      'oLMMMMMMSM',
      'oLMMMMMMSM',
      'oLMMMMMMSD',
      'oLMMMMMMSL',
      'oLMMMMMMSM',
      'oLMMMMMMSM',
      'oSSSSSSSSM',
      'oDDDDDDDDD',
    ],
  },
  b: {
    palette: FORT_PALETTE,
    rows: [
      'oooooooooo',
      'DLMMMMDLMM',
      'DLMMMMDLMM',
      'DLMMMMDLMM',
      'DDDDDDDDDD',
      'LLLDLLLLLD',
      'MMMDLMMMMD',
      'MMMDLMMMMD',
      'MMMDLMMMMD',
      'DDDDDDDDDD',
    ],
  },
  c: {
    palette: FORT_PALETTE,
    rows: [
      'oooooooooo',
      'MLLLLLLLSo',
      'MLMMMMMMSo',
      'MLMMMMMMSo',
      'DLMMMMMMSo',
      'LLMMMMMMSo',
      'LLMMMMMMSo',
      'LLMMMMMMSo',
      'LSSSSSSSSo',
      'oDDDDDDDDo',
    ],
  },
  d: {
    palette: FORT_PALETTE,
    rows: [
      'oLLLDLLLLD',
      'oMMMDLMMMD',
      'oMMMDLMMMD',
      'oMMMDLMMMD',
      'oDDDDDDDDD',
      'oDLLLLLDLD',
      'oDLMMMMDLD',
      'oDLMMMMDLD',
      'oDLMMMMDLD',
      'oDDDDDDDDD',
    ],
  },
  e: {
    palette: FORT_PALETTE,
    rows: [
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
    ],
  },
  f: {
    palette: FORT_PALETTE,
    rows: [
      'SLDLLLLLDo',
      'SMDLMMMMDo',
      'SMDLMMMMDo',
      'SMDLMMMMDo',
      'SDDDDDDDDo',
      'SLLLLDLLLo',
      'SMMMMDLMMo',
      'SMMMMDLMMo',
      'SMMMMDLMMo',
      'SDDDDDDDDo',
    ],
  },
  g: {
    palette: FORT_PALETTE,
    rows: [
      'oLLLDLLLLD',
      'oLLLLLLLSM',
      'oLMMMMMMSM',
      'oLMMMMMMSM',
      'oLMMMMMMSD',
      'oLMMMMMMSL',
      'oLMMMMMMSM',
      'oLMMMMMMSM',
      'oSSSSSSSSM',
      'oooooooooo',
    ],
  },
  h: {
    palette: FORT_PALETTE,
    rows: [
      'SSSSSSSSSS',
      'DLMMMMDLMM',
      'DLMMMMDLMM',
      'DLMMMMDLMM',
      'DDDDDDDDDD',
      'LLLDLLLLLD',
      'MMMDLMMMMD',
      'MMMDLMMMMD',
      'MMMDLMMMMD',
      'oooooooooo',
    ],
  },
  i: {
    palette: FORT_PALETTE,
    rows: [
      'oLDLLLLLDo',
      'MLLLLLLLSo',
      'MLMMMMMMSo',
      'MLMMMMMMSo',
      'DLMMMMMMSo',
      'LLMMMMMMSo',
      'LLMMMMMMSo',
      'LLMMMMMMSo',
      'LSSSSSSSSo',
      'oooooooooo',
    ],
  },
}

/** A gate in a rampart that the chapter's script opens (Genealogy of the Holy War's passes: the user, a gate of its own, not the
 * rampart's bricks): wooden doors banded with iron between stone posts, by place in a gate two tiles wide or alone. */
const RAMPART_GATE_PALETTE: Sprite['palette'] = { o: '#2b2118', s: '#a8a296', S: '#6f6a60', w: '#9a6a3a', W: '#6e4a26', i: '#3a3634', h: '#d8b04a' }
export const RAMPART_GATE: Record<'left' | 'right' | 'alone' | 'middle' | 'top' | 'bottom' | 'deep', Sprite> = {
  left: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oooooooooo',
      'osSoWWWWWW',
      'osSowwwwwW',
      'osSowWwwwW',
      'osSoiiiiii',
      'osSowwwwwW',
      'osSowWwwhW',
      'osSoiiiiii',
      'osSowwwwwW',
      'oooooooooo',
    ],
  },
  right: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oooooooooo',
      'WWWWWWoSso',
      'WwwwwwoSso',
      'WwwwWwoSso',
      'iiiiiioSso',
      'WwwwwwoSso',
      'WhwwWwoSso',
      'iiiiiioSso',
      'WwwwwwoSso',
      'oooooooooo',
    ],
  },
  alone: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oooooooooo',
      'oSoWWWWoSo',
      'oSowwwWoSo',
      'oSowWwWoSo',
      'oSoiiiioSo',
      'oSowhwWoSo',
      'oSowwwWoSo',
      'oSoiiiioSo',
      'oSowwwWoSo',
      'oooooooooo',
    ],
  },
  // Between the halves of a gate three or more tiles wide.
  middle: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oooooooooo',
      'WWWWWWWWWW',
      'wwwwWwwwwW',
      'wWwwWwWwwW',
      'iiiiiiiiii',
      'wwwwWwwwwW',
      'wWwwWwwWwW',
      'iiiiiiiiii',
      'wwwwWwwwwW',
      'oooooooooo',
    ],
  },
  // A gate two tiles deep (Thracia 776's gatehouses, The Binding Blade's pass): its lintel over the doors' tops, then the doors.
  top: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oooooooooo',
      'osssssssSo',
      'oSSSSSSSSo',
      'oooooooooo',
      'oSoWWWWoSo',
      'oSowwwWoSo',
      'oSowWwWoSo',
      'oSoiiiioSo',
      'oSowwwWoSo',
      'oSowWwWoSo',
    ],
  },
  bottom: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oSowwwWoSo',
      'oSowhwWoSo',
      'oSoiiiioSo',
      'oSowwwWoSo',
      'oSowWwWoSo',
      'oSowwwWoSo',
      'oSoiiiioSo',
      'oSowwwWoSo',
      'oSowwwWoSo',
      'oooooooooo',
    ],
  },
  // Between the top and the bottom of a gate three or more tiles deep (Engage's Chapter 25: the user, its middle came out a lone
  // door): the doors running on between their posts.
  deep: {
    palette: RAMPART_GATE_PALETTE,
    rows: [
      'oSowWwWoSo',
      'oSowwwWoSo',
      'oSoiiiioSo',
      'oSowwwWoSo',
      'oSowWwWoSo',
      'oSowwwWoSo',
      'oSowwwWoSo',
      'oSoiiiioSo',
      'oSowwwWoSo',
      'oSowWwWoSo',
    ],
  },
}

/** A castle one tile tall on open ground (Shadow Dragon's and New Mystery's, its gate below its middle: the user, the castle came out
 * chopped): blue-roofed towers either side of a keep with its banner and gateway, by place along the row. */
const CASTLE_ROW_PALETTE: Sprite['palette'] = { o: '#2b2622', S: '#b8ad98', L: '#d9cfba', k: '#2a2420', r: '#c0392b', B: '#7ea6d8', b: '#4c74a8' }
export const CASTLE_ROW: Record<'left' | 'middle' | 'right', Sprite> = {
  left: {
    palette: CASTLE_ROW_PALETTE,
    rows: [
      '..oBbo....',
      '.oBBbbo...',
      'oBBBbbbo..',
      'BBBBbbbbo.',
      'oLLLLLLoLL',
      'oSSSSSSoSS',
      'oSSkkSSoSS',
      'oSSSSSSoSS',
      'oSSSSSSoSS',
      'oooooooooo',
    ],
  },
  middle: {
    palette: CASTLE_ROW_PALETTE,
    rows: [
      '.S.S.S.S..',
      'oLLLLLLLLo',
      'oSSSrrSSSo',
      'oSSSrSSSSo',
      'oSSSSSSSSo',
      'oSSooooSSo',
      'oSSokkoSSo',
      'oSSokkoSSo',
      'oSSokkoSSo',
      'oSSokkoSSo',
    ],
  },
  right: {
    palette: CASTLE_ROW_PALETTE,
    rows: [
      '....oBbo..',
      '...oBBbbo.',
      '..oBBBbbbo',
      'SoBBBBbbbb',
      'LLoLLLLLLo',
      'SSoSSSSSSo',
      'SSoSSkkSSo',
      'SSoSSSSSSo',
      'SSoSSSSSSo',
      'oooooooooo',
    ],
  },
}

/** A drawbridge raised (Shadow Dragon and the Blade of Light's, Mystery of the Emblem's): its two leaves stood up on the banks, the
 * river between, as the games draw it; a key lowers it. Its leaves at the top and bottom (a crossing north to south), or at the sides. */
const RAISED_BRIDGE_PALETTE: Sprite['palette'] = { o: '#2b1d10', p: '#a8783e', b: '#7a5328', c: '#cfcfd4' }
export const RAISED_BRIDGE: Record<'ns' | 'ew', Sprite> = {
  ns: {
    palette: RAISED_BRIDGE_PALETTE,
    rows: [
      'oooooooooo',
      'opbpbpbpbo',
      'oooooooooo',
      '.c......c.',
      '..........',
      '..........',
      '.c......c.',
      'oooooooooo',
      'opbpbpbpbo',
      'oooooooooo',
    ],
  },
  ew: {
    palette: RAISED_BRIDGE_PALETTE,
    rows: [
      'ooo....ooo',
      'opoc..cobo',
      'obo....opo',
      'opo....obo',
      'obo....opo',
      'opo....obo',
      'obo....opo',
      'opo....obo',
      'oboc..copo',
      'ooo....ooo',
    ],
  },
}

/** An altar no unit can step onto (Shadow Dragon and the Blade of Light's Chapter 24): a stone dais with steps, a blue cloth over its
 * top, drawn over the wall it plays as. */
export const ALTAR: Sprite = {
  palette: { o: '#26222c', B: '#9fb8ee', b: '#4a63c8', s: '#e6d8c8', S: '#a89888' },
  rows: [
    '..........',
    '.oooooooo.',
    '.oBBBBBBo.',
    '.obbbbbbo.',
    '.obbobbbo.',
    'oooooooooo',
    'osssssssso',
    'oSSSSSSSSo',
    'osssssssso',
    'oooooooooo',
  ],
}

/** A little stone table, a slab on two stout legs (Mystery of the Emblem's Book 2 Chapter 14: the carved stone before its throne, which
 * the game files as a wall; the user: not an altar). */
export const STONE_TABLE: Sprite = {
  palette: { o: '#2a2d36', H: '#eef1f4', T: '#c6ccd4', F: '#8d96a2' },
  rows: [
    '..........',
    '..........',
    'oooooooooo',
    'oHHHHHHHHo',
    'oTTTTTTTTo',
    'oTTTTTTTTo',
    'oooooooooo',
    '.oFo..oFo.',
    '.oFo..oFo.',
    '.ooo..ooo.',
  ],
}

/** An altar a block three tiles by three (Awakening's Premonition, Engage's Divine Paralogue 6): one dais over the block, two steps
 * of stone round a blue cloth and a gold emblem, each tile its piece by its place (the user: one picture, not nine altars). */
const ALTAR_PALETTE: Sprite['palette'] = {
  o: '#26222c', s: '#e6d8c8', S: '#a89888', B: '#9fb8ee', b: '#4a63c8', g: '#f0c850', G: '#a87c28',
}
export const ALTAR_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: ALTAR_PALETTE,
    rows: [
      'oooooooooo',
      'osssssssss',
      'osssssssss',
      'osssssssss',
      'osssoooooo',
      'osssosssss',
      'osssosssss',
      'osssosssss',
      'osssosssoo',
      'osssosssoB',
    ],
  },
  b: {
    palette: ALTAR_PALETTE,
    rows: [
      'oooooooooo',
      'ssssssssss',
      'ssssssssss',
      'ssssssssss',
      'oooooooooo',
      'ssssssssss',
      'ssssssssss',
      'ssssssssss',
      'oooooooooo',
      'BBBBBBBBBB',
    ],
  },
  c: {
    palette: ALTAR_PALETTE,
    rows: [
      'oooooooooo',
      'ssssssssso',
      'ssssssssSo',
      'sssssssSSo',
      'ooooooSSSo',
      'sssssoSSSo',
      'ssssSoSSSo',
      'sssSSoSSSo',
      'ooSSSoSSSo',
      'BoSSSoSSSo',
    ],
  },
  d: {
    palette: ALTAR_PALETTE,
    rows: [
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
      'osssosssoB',
    ],
  },
  e: {
    palette: ALTAR_PALETTE,
    rows: [
      'bbbbbbbbbb',
      'bbbbGGbbbb',
      'bbbGggGbbb',
      'bbGggggGbb',
      'bGggggggGb',
      'bGggggggGb',
      'bbGggggGbb',
      'bbbGggGbbb',
      'bbbbGGbbbb',
      'bbbbbbbbbb',
    ],
  },
  f: {
    palette: ALTAR_PALETTE,
    rows: [
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
      'BoSSSoSSSo',
    ],
  },
  g: {
    palette: ALTAR_PALETTE,
    rows: [
      'osssosssoB',
      'osssosssoo',
      'osssosssSS',
      'osssossSSS',
      'osssosSSSS',
      'osssoooooo',
      'osssSSSSSS',
      'ossSSSSSSS',
      'osSSSSSSSS',
      'oooooooooo',
    ],
  },
  h: {
    palette: ALTAR_PALETTE,
    rows: [
      'BBBBBBBBBB',
      'oooooooooo',
      'SSSSSSSSSS',
      'SSSSSSSSSS',
      'SSSSSSSSSS',
      'oooooooooo',
      'SSSSSSSSSS',
      'SSSSSSSSSS',
      'SSSSSSSSSS',
      'oooooooooo',
    ],
  },
  i: {
    palette: ALTAR_PALETTE,
    rows: [
      'BoSSSoSSSo',
      'ooSSSoSSSo',
      'SSSSSoSSSo',
      'SSSSSoSSSo',
      'SSSSSoSSSo',
      'ooooooSSSo',
      'SSSSSSSSSo',
      'SSSSSSSSSo',
      'SSSSSSSSSo',
      'oooooooooo',
    ],
  },
}

/** A doorway the chapter's script shuts (Mystery of the Emblem's Book 1 Endgame): its door standing open, for now. */
export const OPEN_DOOR: Sprite = {
  palette: { o: '#3a240f', b: '#9a6a35', l: '#c08a4a', k: '#15121a' },
  rows: [
    '..oooooo..',
    '.olbkkkko.',
    '.olbkkkko.',
    '.olbkkkko.',
    '.olbkkkko.',
    '.olbkkkko.',
    '.olbkkkko.',
    '.olbkkkko.',
    '.olbkkkko.',
    '.oooooooo.',
  ],
}

// Thracia 776's buildings entered by a gate (a gate in a block of outdoor walls on open ground), each drawn whole as the game draws
// it (the user's calls, the review of every map: its forts, halls and keeps, not blocks of wall). Their places as a castle's: a-c the
// top, d-f the middle, g-i the front, the gate in its middle (h) the building's door.

/** A wooden fort (Thracia 776's stockades): log walls between crenellated corner towers, a roof inside peeking over the wall, its
 * gate banded with iron. */
const WOOD_FORT_PALETTE: Sprite['palette'] = {
  o: OUTLINE, w: '#b4874f', W: '#8d6236', D: '#5f3f1f', k: '#24180f', y: '#d2b072', Y: '#a8844e', g: '#4a3320', G: '#7a5532', i: '#2e2a26',
}
export const WOOD_FORT_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      '.ooo..ooo.',
      '.owo..owo.',
      '.owoooowo.',
      '.owWDwWDo.',
      '.owWDwWDoo',
      '.owWkkWDow',
      '.owWkkWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
    ],
  },
  b: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..oyyyYo..',
      '.oyyyyYYo.',
      'oo.oo.oo.o',
      'oooooooooo',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
    ],
  },
  c: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      '.ooo..ooo.',
      '.owo..owo.',
      '.owoooowo.',
      '.oDWwDWwo.',
      'ooDWwDWwo.',
      'woDWkkWwo.',
      'woDWkkWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
    ],
  },
  d: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWkkWDow',
      '.owWkkWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
    ],
  },
  e: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWDwWDwWDw',
    ],
  },
  f: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWkkWwo.',
      'woDWkkWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
    ],
  },
  g: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWkkWDow',
      '.owWkkWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.owWDwWDow',
      '.ooooooooo',
    ],
  },
  h: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      'wWDwWDwWDw',
      'wWDwWDwWDw',
      'wWooooooDw',
      'wWoGgGgoDw',
      'wWoiiiioDw',
      'wWoGgGgoDw',
      'wWoGgGgoDw',
      'wWoiiiioDw',
      'wWoGgGgoDw',
      'oooooooooo',
    ],
  },
  i: {
    palette: WOOD_FORT_PALETTE,
    rows: [
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWkkWwo.',
      'woDWkkWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'woDWwDWwo.',
      'ooooooooo.',
    ],
  },
}

/** A timber hall (Thracia 776's halls): a tall gabled roof per tile over its plastered gable end, timber-framed, its door in the
 * middle. */
const HALL_PALETTE: Sprite['palette'] = {
  o: OUTLINE, r: '#6e4528', R: '#4f301b', l: '#946a40', p: '#e3d5b0', P: '#c3b28a', t: '#5a3a22', k: '#2e2a30', d: '#3e2a18', D: '#6a4a2a',
}
export const HALL_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: HALL_PALETTE,
    rows: [
      '....oo....',
      '...olRo...',
      '...olRo...',
      '..olrlRo..',
      '..olrlRo..',
      '.olrlrRRo.',
      '.olrlrlRo.',
      'olrlrlRRRo',
      'olrlrlrRRo',
      'olrlrlRlRo',
    ],
  },
  b: {
    palette: HALL_PALETTE,
    rows: [
      '....oo....',
      '...olRo...',
      '...olRo...',
      '..olrlRo..',
      '..olrlRo..',
      '.olrlrRRo.',
      '.olrlrlRo.',
      'olrlrlRRRo',
      'olrlrlrRRo',
      'olrlrlRlRo',
    ],
  },
  c: {
    palette: HALL_PALETTE,
    rows: [
      '....oo....',
      '...olRo...',
      '...olRo...',
      '..olrlRo..',
      '..olrlRo..',
      '.olrlrRRo.',
      '.olrlrlRo.',
      'olrlrlRRRo',
      'olrlrlrRRo',
      'olrlrlRlRo',
    ],
  },
  d: {
    palette: HALL_PALETTE,
    rows: [
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
    ],
  },
  e: {
    palette: HALL_PALETTE,
    rows: [
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
    ],
  },
  f: {
    palette: HALL_PALETTE,
    rows: [
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
      'olrlrlRlRo',
    ],
  },
  g: {
    palette: HALL_PALETTE,
    rows: [
      'olrrooRRRo',
      'olrottoRRo',
      'oropttPoRo',
      'ooppttPPoo',
      'otttttttto',
      'opkpttPkPo',
      'opkpttPkPo',
      'opppttPPPo',
      'opppttPPPo',
      'oooooooooo',
    ],
  },
  h: {
    palette: HALL_PALETTE,
    rows: [
      'olrrooRRRo',
      'olrottoRRo',
      'oropttPoRo',
      'ooppttPPoo',
      'otttttttto',
      'opooooooPo',
      'opoDdDdoPo',
      'opoDdDdoPo',
      'opoDdDdoPo',
      'oooooooooo',
    ],
  },
  i: {
    palette: HALL_PALETTE,
    rows: [
      'olrrooRRRo',
      'olrottoRRo',
      'oropttPoRo',
      'ooppttPPoo',
      'otttttttto',
      'opkpttPkPo',
      'opkpttPkPo',
      'opppttPPPo',
      'opppttPPPo',
      'oooooooooo',
    ],
  },
}

/** A stone keep (Thracia 776's): dark stone courses between crenellated corner towers, a tower rising behind the middle, its gate
 * under a portcullis. */
const KEEP_PALETTE: Sprite['palette'] = {
  o: OUTLINE, s: '#9c9284', S: '#7a7064', D: '#574f45', k: '#1e1a18', g: '#2a2220', G: '#5a5048',
}
export const KEEP_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: KEEP_PALETTE,
    rows: [
      '.ooo..ooo.',
      '.oso..oSo.',
      '.osooooSo.',
      '.osSSSSSo.',
      '.osDSSDSoo',
      '.osSkkSSoS',
      '.osSkkSSoD',
      '.osSSSSSoS',
      '.osDSSDSoS',
      '.osSSSSSoS',
    ],
  },
  b: {
    palette: KEEP_PALETTE,
    rows: [
      '..oo..oo..',
      '..ossSSo..',
      '..osSkSo..',
      '..osSkSo..',
      'oo.oo.oo.o',
      'oooooooooo',
      'SSSDSSSSDS',
      'SDSSSSDSSS',
      'SSSSDSSSSD',
      'DSSSSSSDSS',
    ],
  },
  c: {
    palette: KEEP_PALETTE,
    rows: [
      '.ooo..ooo.',
      '.oSo..oso.',
      '.oSooooso.',
      '.oSSSSSso.',
      'ooSDSSDso.',
      'SoSSkkSso.',
      'DoSSkkSso.',
      'SoSSSSSso.',
      'SoSDSSDso.',
      'SoSSSSSso.',
    ],
  },
  d: {
    palette: KEEP_PALETTE,
    rows: [
      '.osSSSSSoS',
      '.osDSSDSoS',
      '.osSkkSSoD',
      '.osSkkSSoS',
      '.osDSSDSoS',
      '.osSSSSSoS',
      '.osSSSSSoD',
      '.osDSSDSoS',
      '.osSSSSSoS',
      '.osSSSSSoS',
    ],
  },
  e: {
    palette: KEEP_PALETTE,
    rows: [
      'SSSDSSSSDS',
      'SDSSSSDSSS',
      'SSSSDSSSSD',
      'DSSSSSSDSS',
      'SSSDSSSSDS',
      'SDSSSSDSSS',
      'SSSSDSSSSD',
      'DSSSSSSDSS',
      'SSSDSSSSDS',
      'SDSSSSDSSS',
    ],
  },
  f: {
    palette: KEEP_PALETTE,
    rows: [
      'SoSSSSSso.',
      'SoSDSSDso.',
      'DoSSkkSso.',
      'SoSSkkSso.',
      'SoSDSSDso.',
      'SoSSSSSso.',
      'DoSSSSSso.',
      'SoSDSSDso.',
      'SoSSSSSso.',
      'SoSSSSSso.',
    ],
  },
  g: {
    palette: KEEP_PALETTE,
    rows: [
      '.osSSSSSoS',
      '.osDSSDSoS',
      '.osSkkSSoD',
      '.osSkkSSoS',
      '.osDSSDSoS',
      '.osSSSSSoS',
      '.osSSSSSoD',
      '.osDSSDSoS',
      '.osSSSSSoS',
      '.ooooooooo',
    ],
  },
  h: {
    palette: KEEP_PALETTE,
    rows: [
      'SSSDSSSSDS',
      'SDSSSSDSSS',
      'SSSooooSSD',
      'DSoggggoSS',
      'SSogGgGoDS',
      'SDoggggoSS',
      'SSogGgGoSS',
      'DSoggggoSD',
      'SSogGgGoSS',
      'oooooooooo',
    ],
  },
  i: {
    palette: KEEP_PALETTE,
    rows: [
      'SoSSSSSso.',
      'SoSDSSDso.',
      'DoSSkkSso.',
      'SoSSkkSso.',
      'SoSDSSDso.',
      'SoSSSSSso.',
      'DoSSSSSso.',
      'SoSDSSDso.',
      'SoSSSSSso.',
      'ooooooooo.',
    ],
  },
}

/** A house's front on the map's top edge, its roof off the map (Thracia 776's): the roof's eaves along its top, in the roof's colour
 * (a shop's its kind's, SHOP_ROOF), so the buildings there still part (the user: Chapter 20's three looked alike). */
export const EAVES: Sprite = {
  palette: TOWN_HOUSE_PALETTE,
  rows: ['rrrrrrrrrr', 'RRRRRRRRRR', 'oooooooooo', '..........', '..........', '..........', '..........', '..........', '..........', '..........'],
}
/** The same for a supply depot: its thatch over a front of wood on its stone footing (SUPPLY_DEPOT's colours). */
export const DEPOT_FRONT: Sprite['palette'] = { w: '#bf9358', s: '#a69d86', b: '#4a3a2a', d: '#3e2a18', n: '#6a4220', r: '#8a5a2e', R: '#6a4220' }

/** A supply depot (Thracia 776's Supply tile): a round storehouse of wood on a stone footing, its door under a conical roof. */
export const SUPPLY_DEPOT: Sprite = {
  palette: { o: OUTLINE, r: '#8a5a2e', R: '#6a4220', l: '#ad7a42', w: '#bf9358', W: '#8f6838', b: '#4a3a2a', s: '#d3cab4', S: '#a69d86', d: '#3e2a18' },
  rows: [
    '...oooo...',
    '..olrrRo..',
    '.olrrrRRo.',
    'oolrrrRRoo',
    '.owwwwWWo.',
    '.obbbbbbo.',
    '.owwddWWo.',
    '.owwddWWo.',
    '.ossddSSo.',
    '.oooooooo.',
  ],
}

/** A lever (Three Houses: pulled to open a way): its arm and knob on a stone footing. */
export const LEVER: Sprite = {
  palette: { o: OUTLINE, s: '#a8a296', S: '#7a756c', w: '#8a6238', y: '#e0b84a' },
  rows: [
    '..........',
    '.......oo.',
    '......oyyo',
    '.....owoo.',
    '....owo...',
    '...owo....',
    '.oooooooo.',
    '.ossssSSo.',
    '.oSSSSSSo.',
    '.oooooooo.',
  ],
}

/** A dagger battery (Fates' 暗器砲台, the game's "Launcher": a turret a unit on it fires, as its bow battery is a ballista): a
 * shuriken on its stand. */
export const LAUNCHER: Sprite = {
  palette: { o: '#2b2622', s: '#c8d0d8', S: '#7a828a', b: '#8a7a5a', B: '#5a4a32', r: '#b5452f' },
  rows: [
    '....oo....',
    '...osSo...',
    '...osSo...',
    '.ooosSooo.',
    'osssrrSSSo',
    'oSSSrrssso',
    '.ooosSooo.',
    '..oBsSBo..',
    '.oBBbbBBo.',
    '.oooooooo.',
  ],
}

/** A statue on its plinth over two tiles by two (Fates' walls standing alone in the open, which its art draws as statues: the user's
 * call), by place: a, b its top left and right, c, d its plinth's. */
const STATUE_PALETTE: Sprite['palette'] = { o: '#2b2622', l: '#c9c3b6', m: '#9d968a', d: '#6f695f', L: '#b5ad9c', M: '#8a8273', D: '#5e574c' }
export const STATUE: Record<'a' | 'b' | 'c' | 'd', Sprite> = {
  a: {
    palette: STATUE_PALETTE,
    rows: [
      '........oo',
      '.......oll',
      '.......olm',
      '........om',
      '.....ooool',
      '....ollllm',
      '...olllllm',
      '...ollllmm',
      '...olllmmm',
      '...ollmmmm',
    ],
  },
  b: {
    palette: STATUE_PALETTE,
    rows: [
      'oo........',
      'mmo.......',
      'mmo.......',
      'mo........',
      'mmoooo....',
      'mmmmmdo...',
      'mmmmmmdo..',
      'mmmmmmdo..',
      'mmmmmmdo..',
      'mmmmmddo..',
    ],
  },
  c: {
    palette: STATUE_PALETTE,
    rows: [
      '...ollmmmm',
      '....olmmmm',
      '....olmmmm',
      '..oooooooo',
      '..oLLLLLLL',
      '..oLMMMMMM',
      '.ooooooooo',
      '.oLLLLLLLL',
      '.oMMMMMMMM',
      '.ooooooooo',
    ],
  },
  d: {
    palette: STATUE_PALETTE,
    rows: [
      'mmmmmddo..',
      'mmmmmdo...',
      'mmmmddo...',
      'oooooooo..',
      'LLLLLLDo..',
      'MMMMMMDo..',
      'oooooooooo',
      'LLLLLLLLDo',
      'MMMMMMMMDo',
      'oooooooooo',
    ],
  },
}

/** A bridge's planks across the tile, one end broken off (Echoes' broken bridges, which the game counts as castle tiles: Avo 20). */
export const BRIDGE_PLANKS: Sprite = {
  palette: { o: '#3b2614', w: '#b08a52', W: '#8a6638', l: '#cfa96e' },
  rows: [
    'oooooooooo',
    'wwlwwwlwwo',
    'WWWWWWWWWo',
    'oooooooooo',
    'wlwwwwlwww',
    'WWWWWWWWWW',
    'oooooooooo',
    'wwwlwwwo..',
    'WWWWWWo...',
    'oooooo....',
  ],
}

/** A windmill over two tiles by two (Engage's: its sails crossed over its tower, the door at its foot), by place: a, b its top, c, d
 * its foot. */
const WINDMILL_PALETTE: Sprite['palette'] = { o: '#2b2118', s: '#e8e0cc', S: '#bfb59c', w: '#9a6a3a', W: '#6e4a26', r: '#a8452f', R: '#7e3020', k: '#3a2a1c', f: '#d8cfb8' }
export const WINDMILL: Record<'a' | 'b' | 'c' | 'd', Sprite> = {
  a: {
    palette: WINDMILL_PALETTE,
    rows: [
      'oo........',
      'osoo......',
      'osSso.....',
      '.oSSso....',
      '..oSSso...',
      '...oSSso.o',
      '....oSSoor',
      '.....oooRr',
      '......orRk',
      '.....oosoR',
    ],
  },
  b: {
    palette: WINDMILL_PALETTE,
    rows: [
      '........oo',
      '......oofo',
      '.....osSfo',
      '....osSSo.',
      '...osSSo..',
      'o.osSSo...',
      'roosSo....',
      'rRooo.....',
      'kRro......',
      'Rosoo.....',
    ],
  },
  c: {
    palette: WINDMILL_PALETTE,
    rows: [
      '....osSoow',
      '...osSSowW',
      '..osSSo.ow',
      '.osSso..ow',
      'ofSso...ow',
      'oSoo...oww',
      'oo.....owW',
      '......owwW',
      '......oooo',
      '..........',
    ],
  },
  d: {
    palette: WINDMILL_PALETTE,
    rows: [
      'woosSo....',
      'WwosSSo...',
      'Wwo.oSSso.',
      'Wwo..osSso',
      'kwo...oSfo',
      'kkwo...oSo',
      'kkWo....oo',
      'kkWwo.....',
      'oooooo....',
      '..........',
    ],
  },
}

/** A yurt over three tiles by two (Engage's nomads' tents: white felt banded in red, its crown and its door), by place: a-c its roof,
 * g-i its wall and door. */
const YURT_PALETTE: Sprite['palette'] = { o: '#2b2118', w: '#efe6d2', W: '#cfc3a8', r: '#b5452f', R: '#8a2f20', k: '#3a2a1c', y: '#d8b04a' }
export const YURT: Record<'a' | 'b' | 'c' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: YURT_PALETTE,
    rows: [
      '..........',
      '.......ooo',
      '.....ooRrw',
      '...ooRwwww',
      '..oRwwwwrR',
      '.oRwwwrRww',
      '.oWWWWWWWW',
      'oWwwwwwwww',
      'orrrrrrrrr',
      'oWwwwwwwww',
    ],
  },
  b: {
    palette: YURT_PALETTE,
    rows: [
      'oooooooooo',
      'RrwwwwwwrR',
      'wwwwrRwwww',
      'wrRwwwwwrR',
      'wwwwwyywww',
      'wwwwyooyww',
      'WWWWWWWWWW',
      'wwwwwwwwww',
      'rrrrrrrrrr',
      'wwwwwwwwww',
    ],
  },
  c: {
    palette: YURT_PALETTE,
    rows: [
      '..........',
      'ooo.......',
      'wrRoo.....',
      'wwwwRoo...',
      'wRrwwwRo..',
      'wwwRrwwRo.',
      'WWWWWWWWo.',
      'wwwwwwwwWo',
      'rrrrrrrrro',
      'wwwwwwwwWo',
    ],
  },
  g: {
    palette: YURT_PALETTE,
    rows: [
      'oWwwwwwwww',
      'oWwwRwwwwR',
      'oWwwRwwwwR',
      'oWwwwwwwww',
      'orrrrrrrrr',
      'oWwwwwwwww',
      'oWWWWWWWWW',
      '.ooooooooo',
      '..........',
      '..........',
    ],
  },
  h: {
    palette: YURT_PALETTE,
    rows: [
      'wwwwwwwwww',
      'wwwoooooww',
      'wwwokkkkow',
      'wwwokkkkow',
      'rrrokkkkor',
      'wwwokkkkow',
      'WWWokkkkoW',
      'oooooooooo',
      '..........',
      '..........',
    ],
  },
  i: {
    palette: YURT_PALETTE,
    rows: [
      'wwwwwwwwWo',
      'wwRwwwwRWo',
      'wwRwwwwRWo',
      'wwwwwwwwWo',
      'rrrrrrrrro',
      'wwwwwwwwWo',
      'WWWWWWWWWo',
      'ooooooooo.',
      '..........',
      '..........',
    ],
  },
}

/** Supplies to burn before they're set alight (Radiant Dawn's Part 3 Ch.3: the user's call, boxes heaped up; burning, the sacks
 * alight, SUPPLIES): two crates stacked. */
export const SUPPLY_BOXES: Sprite = {
  palette: { o: '#3a2a1a', w: '#c9a46a', W: '#9a7646', l: '#e0c08a', b: '#6e4a26' },
  rows: [
    '..........',
    '.oooooo...',
    '.olllwWo..',
    '.owbbwWo..',
    '.owwwwWoo.',
    'oooooooWo.',
    'olllwWolWo',
    'owbbwWowWo',
    'owwwwWowWo',
    'oooooooooo',
  ],
}

/** Supplies that work as a fort (Echoes' 補給, which the game names apart from its forts: the user's call, a supply tile, not a fort;
 * Gaiden's forts, which they remake, in the final pass): a grain sack tied with a red cord before a crate, in Echoes' warm orange, a
 * little green + on the sack (the user's: they heal). */
export const SUPPLY_CACHE: Sprite = {
  palette: { o: '#3b2614', w: '#c8783e', W: '#9a5428', l: '#e6a466', s: '#ecd09a', S: '#b8935c', t: '#a33a22', g: '#2f9e44' },
  rows: [
    '....oooooo',
    '.tt.ollllo',
    '..t.owwwwo',
    '.osooWWWWo',
    'ossgowwwwo',
    'osgggoWWWo',
    'ossgSowwwo',
    'osssSoooo.',
    'oSSSSo....',
    '.oooo.....',
  ],
}

/** An army's tent drawn whole (Radiant Dawn's camps: the user's review, tents with their door mats, not blocks), by place as a
 * house's pieces: its canvas sagging between three flagged poles along the top, seamed, a scalloped valance, and the entrance in
 * the front's middle. */
const TENT_PALETTE = { o: '#3d2f22', l: '#f3ead6', w: '#e4d7b8', W: '#c7b691', s: '#a8966e', r: '#b5452f', R: '#842f20', d: '#2e2219', p: '#6b4a2a', f: '#c8452c', F: '#e3b02e' }
/** A tent turned side-on, its door in its side (Radiant Dawn's Part 3 Ch.3, where the units come out of the tent's side: the
 * user): its ridge running up the map, its near end's canvas below, the door on the east or west side (`tentDoors`). */
export const TENT_SIDE: Record<'e' | 'w', Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite>> = {
  e: {
    a: {
      palette: TENT_PALETTE,
      rows: [
        '..........',
        '..........',
        '.ooooooooo',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRssssss',
      ],
    },
    b: {
      palette: TENT_PALETTE,
      rows: [
        '....pFF...',
        '....pfF...',
        'oooooooooo',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'sssslossss',
      ],
    },
    c: {
      palette: TENT_PALETTE,
      rows: [
        '..........',
        '..........',
        'ooooooooo.',
        'WWWWWWRRo.',
        'WWWWWWrro.',
        'WWWWWWRRo.',
        'WWWWWWrro.',
        'WWWWWWRRo.',
        'WWWWWWrro.',
        'ssssssRRo.',
      ],
    },
    d: {
      palette: TENT_PALETTE,
      rows: [
        '.orrwwwwww',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRwwwwww',
        '.orrssssss',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRwwwwww',
      ],
    },
    e: {
      palette: TENT_PALETTE,
      rows: [
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
        'sssslossss',
        'wwlllossWW',
        'wwlllossWW',
        'wwlllossWW',
      ],
    },
    f: {
      palette: TENT_PALETTE,
      rows: [
        'WWWwwwwwo.',
        'WWWwddddo.',
        'WWWwddddo.',
        'WWWwddddo.',
        'WWWwddddo.',
        'WWWwddddo.',
        'ssswddddo.',
        'WWWwddddo.',
        'WWWwwwwwo.',
        'WWWWWWRRo.',
      ],
    },
    g: {
      palette: TENT_PALETTE,
      rows: [
        '.orrwwwwww',
        '.oRRwwwwww',
        '.orrwwwwww',
        '.oRRwwwwoW',
        '.orrwwoWWW',
        '.oRRoWWWWW',
        '.ooWWWWWWW',
        '.ooooooooo',
        '..........',
        '..........',
      ],
    },
    h: {
      palette: TENT_PALETTE,
      rows: [
        'wwlllossWW',
        'wwoWppWoWW',
        'oWWWppWWWo',
        'WWWWppWWWW',
        'WWWWppWWWW',
        'WWWWppWWWW',
        'WWWWppWWWW',
        'oooooooooo',
        '..........',
        '..........',
      ],
    },
    i: {
      palette: TENT_PALETTE,
      rows: [
        'WWWWWWrro.',
        'WWWWWWRRo.',
        'WWWWWWrro.',
        'WoWWWWRRo.',
        'WWWoWWrro.',
        'WWWWWoRRo.',
        'WWWWWWWoo.',
        'ooooooooo.',
        '..........',
        '..........',
      ],
    },
  },
  w: {
    a: {
      palette: TENT_PALETTE,
      rows: [
        '..........',
        '..........',
        '.ooooooooo',
        '.oRRWWWWWW',
        '.orrWWWWWW',
        '.oRRWWWWWW',
        '.orrWWWWWW',
        '.oRRWWWWWW',
        '.orrWWWWWW',
        '.oRRssssss',
      ],
    },
    b: {
      palette: TENT_PALETTE,
      rows: [
        '...FFp....',
        '...Ffp....',
        'oooooooooo',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'ssssolssss',
      ],
    },
    c: {
      palette: TENT_PALETTE,
      rows: [
        '..........',
        '..........',
        'ooooooooo.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'ssssssRRo.',
      ],
    },
    d: {
      palette: TENT_PALETTE,
      rows: [
        '.owwwwwWWW',
        '.oddddwWWW',
        '.oddddwWWW',
        '.oddddwWWW',
        '.oddddwWWW',
        '.oddddwWWW',
        '.oddddwsss',
        '.oddddwWWW',
        '.owwwwwWWW',
        '.oRRWWWWWW',
      ],
    },
    e: {
      palette: TENT_PALETTE,
      rows: [
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
        'ssssolssss',
        'WWssolllww',
        'WWssolllww',
        'WWssolllww',
      ],
    },
    f: {
      palette: TENT_PALETTE,
      rows: [
        'wwwwwwrro.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'wwwwwwRRo.',
        'ssssssrro.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'wwwwwwRRo.',
      ],
    },
    g: {
      palette: TENT_PALETTE,
      rows: [
        '.orrWWWWWW',
        '.oRRWWWWWW',
        '.orrWWWWWW',
        '.oRRWWWWoW',
        '.orrWWoWWW',
        '.oRRoWWWWW',
        '.ooWWWWWWW',
        '.ooooooooo',
        '..........',
        '..........',
      ],
    },
    h: {
      palette: TENT_PALETTE,
      rows: [
        'WWssolllww',
        'WWoWppWoww',
        'oWWWppWWWo',
        'WWWWppWWWW',
        'WWWWppWWWW',
        'WWWWppWWWW',
        'WWWWppWWWW',
        'oooooooooo',
        '..........',
        '..........',
      ],
    },
    i: {
      palette: TENT_PALETTE,
      rows: [
        'wwwwwwrro.',
        'wwwwwwRRo.',
        'wwwwwwrro.',
        'WowwwwRRo.',
        'WWWowwrro.',
        'WWWWWoRRo.',
        'WWWWWWWoo.',
        'ooooooooo.',
        '..........',
        '..........',
      ],
    },
  },
}
export const TENT_PIECES: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i', Sprite> = {
  a: {
    palette: TENT_PALETTE,
    rows: [
      '.p........',
      '.p........',
      'oo........',
      'olo.......',
      'owloo.....',
      'owwllooooo',
      'owwwwlllll',
      'owwwwwwsww',
      'owwwwwwsww',
      'owwwwwwsww',
    ],
  },
  b: {
    palette: TENT_PALETTE,
    rows: [
      '....pF....',
      '....pfF...',
      '....oo....',
      '...ollo...',
      '.oolwwloo.',
      'ollwwwwllo',
      'lwwwwwwwwl',
      'wwwwwwwwww',
      'wwwwwwwwww',
      'wwwwwwwwww',
    ],
  },
  c: {
    palette: TENT_PALETTE,
    rows: [
      '........p.',
      '........p.',
      '........oo',
      '.......olo',
      '.....oolwo',
      'ooooollwwo',
      'lllllwwwwo',
      'wswwwwwwwo',
      'wswwwwwwwo',
      'wswwwwwwwo',
    ],
  },
  d: {
    palette: TENT_PALETTE,
    rows: [
      'owwwwwwsww',
      'owwwwwwsww',
      'oWWWWWWsWW',
      'oWWWWWWsWW',
      'oWWWWWWsWW',
      'oWWWWWWsWW',
      'oWWWWWWsWW',
      'oooooooooo',
      'orRrRrRrRr',
      'oRoRoRoRoR',
    ],
  },
  e: {
    palette: TENT_PALETTE,
    rows: [
      'wwwwwwwwww',
      'wwwwwwwwww',
      'WWWWWWWWWW',
      'WWWWWWWWWW',
      'WWWWWWWWWW',
      'WWWWWWWWWW',
      'WWWWWWWWWW',
      'oooooooooo',
      'RrRrRrRrRr',
      'oRoRoRoRoR',
    ],
  },
  f: {
    palette: TENT_PALETTE,
    rows: [
      'wswwwwwwwo',
      'wswwwwwwwo',
      'WsWWWWWWWo',
      'WsWWWWWWWo',
      'WsWWWWWWWo',
      'WsWWWWWWWo',
      'WsWWWWWWWo',
      'oooooooooo',
      'RrRrRrRrRo',
      'oRoRoRoRoo',
    ],
  },
  g: {
    palette: TENT_PALETTE,
    rows: [
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oWWWWsWWWW',
      'oooooooooo',
      '..........',
    ],
  },
  h: {
    palette: TENT_PALETTE,
    rows: [
      'sWWwwwwwwW',
      'sWwddddddw',
      'sWwddddddw',
      'sWdddddddd',
      'swdddddddd',
      'swdddddddd',
      'sWdddddddd',
      'sWdddddddd',
      'oooooooooo',
      '..........',
    ],
  },
  i: {
    palette: TENT_PALETTE,
    rows: [
      'WsWWWWsWWo',
      'WsWWWWsWWo',
      'WsWWWWsWWo',
      'WsWWWWsWWo',
      'wsWWWWsWWo',
      'wsWWWWsWWo',
      'WsWWWWsWWo',
      'WsWWWWsWWo',
      'oooooooooo',
      '..........',
    ],
  },
}

/** Sandbags laid as a barricade (Radiant Dawn's, which no unit crosses): three staggered courses of sacks, joining tile to tile. */
export const SANDBAG_WALL: Sprite = {
  palette: { o: '#4a3b24', s: '#cdb37c', S: '#a08758', l: '#e3cf9c' },
  rows: [
    '..........',
    'oooooooooo',
    'ollssoollo',
    'osSSSoosSo',
    'oooooooooo',
    'lssoollsso',
    'SSSoosSSSo',
    'oooooooooo',
    'ollssoollo',
    'osSSSoosSo',
  ],
}

/** A pillar no unit enters, seen from above (the Tower of Guidance's, a hall's): a round column's top on its square base. */
export const PILLAR_TOP: Sprite = {
  palette: { o: '#2c2a28', b: '#7d776d', B: '#5e5a52', c: '#b8b1a3', C: '#958e80', l: '#d9d3c6' },
  rows: [
    'oooooooooo',
    'obbbbbbbBo',
    'obbooooBBo',
    'obolcccoBo',
    'obolcccoBo',
    'obocccCoBo',
    'obocCCCoBo',
    'obBooooBBo',
    'oBBBBBBBBo',
    'oooooooooo',
  ],
}

/** A great pillar no unit enters seen from above, two tiles by two (Echoes' thick pillars, 太柱, in blocks: the user's review), as
 * PILLAR_TOP drawn large: a round column's top on its square base; `quarter` its piece (a top left, b top right, c bottom left,
 * d bottom right). */
export function bigPillarPiece(quarter: 'a' | 'b' | 'c' | 'd'): Sprite {
  const [ox, oy] = { a: [0, 0], b: [10, 0], c: [0, 10], d: [10, 10] }[quarter]
  const rows = Array.from({ length: 10 }, (_, j) =>
    Array.from({ length: 10 }, (_, i) => {
      const [x, y] = [ox + i, oy + j]
      if (x === 0 || x === 19 || y === 0 || y === 19) return 'o'
      const [dx, dy] = [x - 9.5, y - 9.5]
      const d = Math.hypot(dx, dy)
      if (d < 6.6) return dx + dy < -5 ? 'l' : dx + dy > 2.5 ? 'C' : 'c'
      if (d < 7.8) return 'o'
      return x >= 17 || y >= 17 ? 'B' : 'b'
    }).join(''))
  return { palette: PILLAR_TOP.palette, rows }
}

/** A beach umbrella seen from above, two tiles by two (Awakening's Summer and Harvest Scrambles): its canopy in white and yellow
 * segments, a dark rim, its finial in the middle. */
const UMBRELLA_PALETTE = { o: '#3a2c20', w: '#f4f0e4', W: '#d8d2c0', y: '#efb93a', Y: '#c99328', k: '#5a3a20' }
export const UMBRELLA: Record<'a' | 'b' | 'c' | 'd', Sprite> = {
  a: {
    palette: UMBRELLA_PALETTE,
    rows: [
      '.........o',
      '......oooy',
      '....ooyyyy',
      '...oyyyyyy',
      '..owyyyyyy',
      '..owwyyyyy',
      '.owwwwyyyy',
      '.owwwwwyyy',
      '.owwwwwwyy',
      'owwwwwwwwk',
    ],
  },
  b: {
    palette: UMBRELLA_PALETTE,
    rows: [
      'o.........',
      'wooo......',
      'wwwwoo....',
      'wwwwwwo...',
      'wwwwwyyo..',
      'wwwwyyyo..',
      'wwwyyyyyo.',
      'wwyyyyyYo.',
      'wyyyyyYYo.',
      'kyyyyYYYYo',
    ],
  },
  c: {
    palette: UMBRELLA_PALETTE,
    rows: [
      'oyyyyyyyyk',
      '.oyyyyyyyw',
      '.oyyyyyyww',
      '.oyyyyywww',
      '..oyyywwww',
      '..oyywwwwW',
      '...owwwwWW',
      '....oowWWW',
      '......oooW',
      '.........o',
    ],
  },
  d: {
    palette: UMBRELLA_PALETTE,
    rows: [
      'kwwwWWWWWo',
      'yywWWWWWo.',
      'yyYWWWWWo.',
      'yYYYWWWWo.',
      'YYYYYWWo..',
      'YYYYYYWo..',
      'YYYYYYo...',
      'YYYYoo....',
      'Yooo......',
      'o.........',
    ],
  },
}

/** A palm tree seen from above, two tiles by two (the Summer Scramble's beach): its fronds radiating from the crown. */
const PALM_PALETTE = { o: '#1d3a1c', g: '#4f9a3c', G: '#2f6f2a', l: '#8ccf5a', b: '#6b4a26' }
export const PALM: Record<'a' | 'b' | 'c' | 'd', Sprite> = {
  a: {
    palette: PALM_PALETTE,
    rows: [
      '......o...',
      '.....ogo.o',
      '....oggo.o',
      '....oglooG',
      '..o.oGlgog',
      '.ogooglGog',
      'ollGooGlgG',
      'ogGlgoglGg',
      '.oggllgGbb',
      '..oGgglgbb',
    ],
  },
  b: {
    palette: PALM_PALETTE,
    rows: [
      'ooo.......',
      'gGlo......',
      'Glgo......',
      'ggo.oooo..',
      'lGooGgglo.',
      'logGllGgo.',
      'ggGlgGoo..',
      'gllgoooo..',
      'bbgGggGgo.',
      'bbGllllgGo',
    ],
  },
  c: {
    palette: PALM_PALETTE,
    rows: [
      '...ooGggbb',
      '.oogGgglbb',
      'olllllGggl',
      'ogGggGgglg',
      '.ooooogGlg',
      '....ooGlgo',
      '...ogGlgoo',
      '...olggo.o',
      '....ooo..o',
      '..........',
    ],
  },
  d: {
    palette: PALM_PALETTE,
    rows: [
      'bbggGggllo',
      'bblGgooogo',
      'glGlgGo.o.',
      'glgglggo..',
      'GlgoglGo..',
      'glGooGggo.',
      'glgooglo..',
      'Glgo.oo...',
      'ggo.......',
      'oo........',
    ],
  },
}

/** A parasol over two tiles (the Harvest Scramble's): its red canopy over the top one, its pole on the one below. */
const PARASOL_PALETTE = { o: '#3a2c20', r: '#d8443a', R: '#a8302a', w: '#f2e6d6', k: '#4a3020', s: '#3a3a3a' }
export const PARASOL: Record<'a' | 'b', Sprite> = {
  a: {
    palette: PARASOL_PALETTE,
    rows: [
      '..........',
      '...oooo...',
      '..orrwro..',
      '.orwrrwRo.',
      '.orrwkwRo.',
      '.orwrrwRo.',
      '..oRRwRo..',
      '...oooo...',
      '....kk....',
      '....kk....',
    ],
  },
  b: {
    palette: PARASOL_PALETTE,
    rows: [
      '....kk....',
      '....kk....',
      '....kk....',
      '....kk....',
      '...kkkk...',
      '..........',
      '..........',
      '..........',
      '..........',
      '..........',
    ],
  },
}

/** A great dragon statue seen from above, five tiles by five on its plinth (Fates' Birthright 24: the user, the statue in its hall):
 * drawn head up, its wings spread on their bones, its tail curled below; a-e its top row, left to right, to u-y its bottom. The map
 * turns it upside down, its head at the bottom, as the game's faces (the user, 2026-11-27). */
const DRAGON_STATUE_PALETTE = { o: '#2a2a2e', s: '#9a9c9e', L: '#c4c6c8', d: '#6e7073', w: '#86888b', D: '#5a5c60', e: '#d8b04a', p: '#3a3d42', q: '#57595c', Q: '#4e5054' }
export const DRAGON_STATUE: Record<'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g' | 'h' | 'i' | 'j' | 'k' | 'l' | 'm' | 'n' | 'o' | 'p' | 'q' | 'r' | 's' | 't' | 'u' | 'v' | 'w' | 'x' | 'y', Sprite> = {
  a: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..........',
      '..........',
      '..pppppppp',
      '..pQQqqqqq',
      '..pQQqqqqq',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
      '..poqQQQQQ',
      '..poooQQQQ',
    ],
  },
  b: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..........',
      '..........',
      'ppppppppop',
      'QQQQQqqqqo',
      'QQQQQqqqqo',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
    ],
  },
  c: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..........',
      '..........',
      'pppppppppp',
      'QQQooooqqq',
      'QQoLsssoqq',
      'ooLLssssoo',
      'qoLLssssoQ',
      'qoLessesoQ',
      'qoLLssssoQ',
      'oLLLssssdo',
    ],
  },
  d: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..........',
      '..........',
      'popppppppp',
      'oQQQQqqqqq',
      'oQQQQqqqqq',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
    ],
  },
  e: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..........',
      '..........',
      'pppppppp..',
      'QQQQQqqp..',
      'QQQQQqqp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
      'qqqqqQop..',
      'qqqqooop..',
    ],
  },
  f: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..pQowoqqq',
      '..pQowwooq',
      '..pQQowwwo',
      '..pQQowwdw',
      '..pQQowdww',
      '..pqqQowww',
      '..pqqQowww',
      '..pqqowwww',
      '..pqqowwww',
      '..pqowwwwd',
    ],
  },
  g: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'ooQQQqqqqq',
      'wwoQQqqqqq',
      'wwwooQQQQQ',
      'wwdwDooQQQ',
      'wdwwwwDoQQ',
      'dwwwwwwDoo',
      'wwwwwwdwwD',
    ],
  },
  h: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'oLLLssssdo',
      'ooLLssssoo',
      'QQoLsssoqq',
      'QQoLsssoqq',
      'QQoLsssoqq',
      'qoLLssssoQ',
      'qoLLssssoQ',
      'qoLLssssoQ',
      'qoLLssssoQ',
      'oLLLssssdo',
    ],
  },
  i: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqoo',
      'QQQQQqqoww',
      'qqqqqoowww',
      'qqqooDwwww',
      'qqoDwwwwwd',
      'ooDwwwwwdw',
      'Dwwwwwwdww',
    ],
  },
  j: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQowoqp..',
      'Qoowwoqp..',
      'owwwoqqp..',
      'wwwdoqqp..',
      'wwdwoqqp..',
      'wdwoqQQp..',
      'dwwoqQQp..',
      'wwwwoQQp..',
      'wwwwoQQp..',
      'wwwwdoQp..',
    ],
  },
  k: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..powwwwdw',
      '..powwwdww',
      '..oDDDDDDD',
      '..poodwwww',
      '..pQQowwww',
      '..pqqQowww',
      '..pqqQQowd',
      '..pqqQQodw',
      '..pqqQodww',
      '..pqqQowww',
    ],
  },
  l: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'wwwwwdwwww',
      'wwwDDDDDDD',
      'DDDdwwwwwL',
      'wwdwwwwwLD',
      'wdwwwwwDDL',
      'dwwwwwDdLL',
      'wwwwDDdwss',
      'wwwDwdwwss',
      'wDDwdwwwss',
      'Dwwdwwwwss',
    ],
  },
  m: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'DDLLssssDD',
      'DDDLsssDDD',
      'DDLLssssDD',
      'LLLLssssdd',
      'LLLLssssdd',
      'LLLLssssdd',
      'ssssssssdd',
      'ssssssssdd',
      'ssssssssdd',
      'ssssssssdd',
    ],
  },
  n: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'wwwwwwdwww',
      'DDDDDDDwww',
      'dwwwdwwDDD',
      'Ddwdwwwwww',
      'dDDwwwwwwd',
      'ddwDwwwwdw',
      'ddwwDDwdww',
      'ddwwwwDwww',
      'ddwwwdwDDw',
      'ddwwdwwwwD',
    ],
  },
  o: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'wwwdwwop..',
      'wwdwwwop..',
      'DDDDDDDo..',
      'dwwwwoop..',
      'wwwwoqqp..',
      'wwwoqQQp..',
      'wwoqqQQp..',
      'wwoqqQQp..',
      'wwdoqQQp..',
      'wdwoqQQp..',
    ],
  },
  p: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..pQQowwDD',
      '..pQQowDww',
      '..pQoooooo',
      '..pQoqqqqq',
      '..pQQqqqqq',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
    ],
  },
  q: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'wwdwwwwwos',
      'wdwoooooqo',
      'oooQQqqqqo',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
    ],
  },
  r: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'ssssssssdd',
      'ssssssssdd',
      'dddddddddd',
      'oddddddddo',
      'Qoddddddoq',
      'qqoddddoQQ',
      'qqqoddoQQQ',
      'qqqqowoQQQ',
      'qqqqodoQQQ',
      'qqqqowoQQQ',
    ],
  },
  s: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'dowdwwwwww',
      'oQooooowwd',
      'oQQQQqqooo',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
    ],
  },
  t: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'DDwwoqqp..',
      'wwDwoqqp..',
      'ooooooqp..',
      'QQQQQoqp..',
      'QQQQQqqp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
    ],
  },
  u: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      '..pQQqqqqq',
      '..pQQqqqqq',
      '..pQQqqqqq',
      '..pQQqqqqq',
      '..pQQqqqqq',
      '..pqqQQQQQ',
      '..pqqQQQQQ',
      '..pppppppp',
      '..........',
      '..........',
    ],
  },
  v: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'qqqqqQQQQQ',
      'qqqqqQQQQQ',
      'pppppppppp',
      '..........',
      '..........',
    ],
  },
  w: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQQowoqqq',
      'QQQQowwoqq',
      'QQQQowwwoq',
      'QQQQQowdwo',
      'QQQQQqowww',
      'qqqqqQQoww',
      'qqqqqQQQoo',
      'pppppppppp',
      '..........',
      '..........',
    ],
  },
  x: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQQQqqqqq',
      'QQQoQqqqqq',
      'ooooQqqqqq',
      'ooooqQQQQQ',
      'qqqqqQQQQQ',
      'pppppppppp',
      '..........',
      '..........',
    ],
  },
  y: {
    palette: DRAGON_STATUE_PALETTE,
    rows: [
      'QQQQQqqp..',
      'QQQQQqqp..',
      'QQQQQqqp..',
      'QQQQQqqp..',
      'QQQQQqqp..',
      'qqqqqQQp..',
      'qqqqqQQp..',
      'pppppppp..',
      '..........',
      '..........',
    ],
  },
}

/** A wooden shack, two tiles by two (Engage's desert junk: the user, shacks): its plank roof over the top row, its front and door below. */
const SHACK_PALETTE = { o: '#3a2a1c', r: '#9a7a52', R: '#7a5c3a', l: '#b8966a', w: '#c9a878', W: '#a58658', d: '#3a2a1c', k: '#5a4028' }
export const SHACK: Record<'a' | 'b' | 'c' | 'd', Sprite> = {
  a: {
    palette: SHACK_PALETTE,
    rows: [
      '..........',
      '..oooooooo',
      '.orlrRrlrR',
      '.orlrRrlrR',
      '.orlrRrlrR',
      '.orlrRrlrR',
      'oorlrRrlrR',
      'orlrRrlrRr',
      'orlrRrlrRr',
      'oooooooooo',
    ],
  },
  b: {
    palette: SHACK_PALETTE,
    rows: [
      '..........',
      'oooooooo..',
      'rlrRrlrRo.',
      'rlrRrlrRo.',
      'rlrRrlrRo.',
      'rlrRrlrRo.',
      'rlrRrlrRoo',
      'lrRrlrRrlo',
      'lrRrlrRrlo',
      'oooooooooo',
    ],
  },
  c: {
    palette: SHACK_PALETTE,
    rows: [
      '.okWwWwWwW',
      '.okWwWwWwd',
      '.okWwWwWwd',
      '.okWwWwWwd',
      '.okWwWwWwd',
      '.okWwWwWwd',
      '.okWwWwWwd',
      '.ooooooooo',
      '..........',
      '..........',
    ],
  },
  d: {
    palette: SHACK_PALETTE,
    rows: [
      'wWwWwWwko.',
      'dWwWwWwko.',
      'kkdwWwWko.',
      'kkdwWwWko.',
      'kkdwWwWko.',
      'kkdwWwWko.',
      'kkdwWwWko.',
      'ooooooooo.',
      '..........',
      '..........',
    ],
  },
}

/** A palisade no one but fliers cross (Engage's 防柵: the user, not a ruin on a black ground): two rows of sharpened stakes, a log
 * lashed across them, on the ground round it. */
export const PALISADE: Sprite = {
  palette: { o: '#2a1a0e', w: '#7a4f2c', l: '#a8743f', t: '#d9c39a' },
  rows: [
    '.t...t....',
    'olo.olo.t.',
    'olwoolwolo',
    'olwoolwolw',
    'oooooooooo',
    'llllllllll',
    'oooooooooo',
    'olwoolwolw',
    'olwoolwolw',
    'oooooooooo',
  ],
}

/** A stone coffin no unit enters, seen from above (Engage's 石棺, one to a tile: the user, not a drop into the dark): its lid's
 * border round a gold emblem, narrower at its foot. */
export const COFFIN: Sprite = {
  palette: SARCOPHAGUS_PALETTE,
  rows: [
    '...oooo...',
    '..oLLLLo..',
    '.oLLLLLLo.',
    '.oLssssLo.',
    '.oLsggsLo.',
    '.oLsggsLo.',
    '.oLssssLo.',
    '..oLLLLo..',
    '..oSSSSo..',
    '...oooo...',
  ],
}

/** A statue on its plinth on one tile (Engage's 石像 standing alone: the user, statues, not a block of wall). */
export const STATUE_SMALL: Sprite = {
  palette: STATUE_PALETTE,
  rows: [
    '....oo....',
    '...ollo...',
    '...olmo...',
    '..ollmmo..',
    '.olllmmdo.',
    '..ollmdo..',
    '..olmmdo..',
    '.oooooooo.',
    '.oLLLLLDo.',
    '.oooooooo.',
  ],
}

/** A brazier put out (Engage's 篝火消: the user, its dark stand read as a pillar): the torch on its post, its bowl's coals cold. */
export const TORCH_UNLIT: Sprite = {
  palette: { o: '#3a2a1a', d: '#5a4a3a', k: '#2a221c', w: '#8b5a2b' },
  rows: [
    '..........',
    '..........',
    '...ddd....',
    '..dkkkd...',
    '...ddd....',
    '...owo....',
    '....w.....',
    '....w.....',
    '....w.....',
    '...ooo....',
  ],
}

/** Every sprite defined after ALL_SPRITES, for the same checks. */
export const LATER_SPRITES = {
  ...Object.fromEntries(Object.entries(RAMPART_GATE).map(([k, v]) => [`RAMPART_GATE_${k}`, v])),
  ...Object.fromEntries(Object.entries(WOOD_FORT_PIECES).map(([k, v]) => [`WOOD_FORT_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(HALL_PIECES).map(([k, v]) => [`HALL_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(KEEP_PIECES).map(([k, v]) => [`KEEP_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(FORT_PIECES).map(([k, v]) => [`FORT_PIECE_${k}`, v])),
  SUPPLY_DEPOT, LEVER, LAUNCHER, BRIDGE_PLANKS, SUPPLY_BOXES,
  ...Object.fromEntries(FLOOR_PATTERNS.heal.map((v, i) => [`FLOOR_PATTERN_heal${i}`, v])),
  ...Object.fromEntries(FLOOR_PATTERNS.ward.map((v, i) => [`FLOOR_PATTERN_ward${i}`, v])),
  ...Object.fromEntries(Object.entries(STATUE).map(([k, v]) => [`STATUE_${k}`, v])),
  ...Object.fromEntries(Object.entries(WINDMILL).map(([k, v]) => [`WINDMILL_${k}`, v])),
  ...Object.fromEntries(Object.entries(YURT).map(([k, v]) => [`YURT_${k}`, v])),
  ...Object.fromEntries(Object.entries(TENT_PIECES).map(([k, v]) => [`TENT_PIECE_${k}`, v])),
  SANDBAG_WALL, PILLAR_TOP, ROCK_PEAK,
  ...Object.fromEntries(Object.entries(UMBRELLA).map(([k, v]) => [`UMBRELLA_${k}`, v])),
  ...Object.fromEntries(Object.entries(PALM).map(([k, v]) => [`PALM_${k}`, v])),
  ...Object.fromEntries(Object.entries(PARASOL).map(([k, v]) => [`PARASOL_${k}`, v])),
  ...Object.fromEntries(Object.entries(DRAGON_STATUE).map(([k, v]) => [`DRAGON_STATUE_${k}`, v])),
  ...Object.fromEntries(Object.entries(SHACK).map(([k, v]) => [`SHACK_${k}`, v])),
  ...Object.fromEntries(Object.entries(HOUSE_DOOR).map(([k, v]) => [`HOUSE_DOOR_${k}`, v])),
  ...Object.fromEntries(Object.entries(WALLED_VILLAGE).map(([k, v]) => [`WALLED_VILLAGE_${k}`, v])),
  ...Object.fromEntries(Object.entries(ALTAR_PIECES).map(([k, v]) => [`ALTAR_PIECE_${k}`, v])),
  ...Object.fromEntries(Object.entries(TENT_SIDE.e).map(([k, v]) => [`TENT_SIDE_e${k}`, v])),
  ...Object.fromEntries(Object.entries(TENT_SIDE.w).map(([k, v]) => [`TENT_SIDE_w${k}`, v])),
  ...Object.fromEntries(Object.entries(SHOP_SIGN).map(([k, v]) => [`SHOP_SIGN_${k}`, v])),
  ...Object.fromEntries(Object.entries(ARENA_PIECES).map(([k, v]) => [`ARENA_PIECE_${k}`, v])),
  STAIRS_DOWN, SMALL_SHOP,
  ...Object.fromEntries(Object.entries(SMALL_SHOP_SIGN).map(([k, v]) => [`SMALL_SHOP_SIGN_${k}`, v])),
  STONE_PILE, CORAL, SUPPLY_CACHE, SUPPLY_CRATES, SUPPLY_CRATE_PIECE: supplyMarked(cratePiece(false, false, false, false), 5, 5),
  ...Object.fromEntries((['a', 'b', 'c', 'd'] as const).map((q) => [`BIG_PILLAR_${q}`, bigPillarPiece(q)])),
  PALISADE, COFFIN, STATUE_SMALL, TORCH_UNLIT,
}
