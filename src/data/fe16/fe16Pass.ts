/**
 * Three Houses' Expansion Pass, paid DLC, off until "Show the Expansion Pass" is ticked (the user's call, 2026-11-26: any paid DLC is off
 * by default): Cindered Shadows (its maps' ids end in -cs), the three paralogues it adds (Black Market Scheme, A Cursed Relic, The
 * Secret Merchant), the auxiliary battles it adds (81 to 85) and the Abyss's Pagan Altar, whose shop lines say so.
 */
export const FE16_PASS_MAPS = new Set(['fe16-p93', 'fe16-p94', 'fe16-p97', 'fe16-a81', 'fe16-a82', 'fe16-a83', 'fe16-a84', 'fe16-a85'])

/** A map the Expansion Pass brings: Cindered Shadows' or one of the others above. */
export const fe16PassMap = (mapId: string) => mapId.endsWith('-cs') || FE16_PASS_MAPS.has(mapId)

/** A source the Expansion Pass gives: on one of its maps, or a line that says so (the Pagan Altar's stock, its recruits, quests and
 * gifts). */
export const fe16PassSource = (s: { mapId: string; text: string }) => fe16PassMap(s.mapId) || s.text.includes('the Expansion Pass')
