import { FE16_FORGE } from '../data/fe16/fe16Forge'
import type { ChapterWeapon } from './ChapterWeapons'
import { useReach } from './Reach'

/** The chapter the blacksmith opens (the quest "Forge the Way", Chapter 5's month: Fire Emblem Wiki). */
const SMITHY_OPENS = 'fe16-5'
const CELL = 'py-1 pr-2 sm:pr-3'
const STATS = ['mt', 'hit', 'crit', 'wt', 'uses'] as const
const LABEL = { mt: 'Mt', hit: 'Hit', crit: 'Crit', wt: 'Wt', uses: 'Uses' } as const

const signed = (n: number) => (n > 0 ? `+${n}` : n < 0 ? `−${-n}` : '±0')

/** Three Houses' blacksmith for one weapon (fixed_shopdata.bin section 4's recipes and section 0's repair): what it can be forged into,
 * for what gold, material and professor level, with the new weapon's numbers against this one's; and what a repair takes. Under the
 * spoiler block it says nothing before the blacksmith opens; a weapon only foes carry has none. */
export function Fe16Forge({ weapon: w }: { weapon: ChapterWeapon }) {
  const reach = useReach()
  const entry = FE16_FORGE[w.name]
  if (!entry || w.foeOnly || !reach.has(SMITHY_OPENS)) return null
  const base = { mt: w.mt ?? 0, hit: w.hit ?? 0, crit: w.crit ?? 0, wt: w.wt ?? 0, uses: w.uses ?? 0 }
  return (
    <div className="flex flex-col gap-2">
      <h3 className="font-semibold text-neutral-100">Blacksmith</h3>
      {entry.forge && (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-neutral-700 text-left text-neutral-400">
                <th className={CELL}>Forged into</th>
                {STATS.map((k) => (
                  <th key={k} className={CELL}>
                    {LABEL[k]}
                  </th>
                ))}
                <th className={CELL}>Cost</th>
                <th className={CELL}>Professor level</th>
              </tr>
            </thead>
            <tbody>
              {entry.forge.map((r) => (
                <tr key={r.into} className="border-b border-neutral-800 text-neutral-300">
                  <td className={CELL}>{r.into}</td>
                  {STATS.map((k) => (
                    <td key={k} className={CELL}>
                      {r[k]} <span className="text-neutral-500">({signed(r[k] - base[k])})</span>
                    </td>
                  ))}
                  <td className={CELL}>
                    {r.price.toLocaleString()} gold, {r.amount} {r.material}
                  </td>
                  <td className={CELL}>{r.level}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {entry.repair && (
        <p className="text-sm text-neutral-300">
          <span className="text-neutral-500">Repair: </span>
          {entry.repair.amount} {entry.repair.material} and gold
        </p>
      )}
    </div>
  )
}
