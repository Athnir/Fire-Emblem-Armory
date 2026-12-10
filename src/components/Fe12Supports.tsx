import { FE12_SUPPORTS } from '../data/fe12/fe12Supports'
import { DsSupports } from './DsSupports'

/** New Mystery of the Emblem's supports (scripts/build-fe12-supports.py). */
export function Fe12Supports() {
  return <DsSupports data={FE12_SUPPORTS} />
}
