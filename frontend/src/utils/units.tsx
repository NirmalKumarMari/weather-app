import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { Unit } from './weather'

// °C / °F preference shared by every component, remembered between visits.
const UnitCtx = createContext<{ unit: Unit; toggle: () => void }>({ unit: 'C', toggle: () => {} })

export function UnitProvider({ children }: { children: ReactNode }) {
  const [unit, setUnit] = useState<Unit>(() => {
    try {
      return localStorage.getItem('unit') === 'F' ? 'F' : 'C'
    } catch {
      return 'C'
    }
  })
  useEffect(() => {
    try {
      localStorage.setItem('unit', unit)
    } catch {
      /* storage may be blocked; the toggle still works for this visit */
    }
  }, [unit])
  return <UnitCtx.Provider value={{ unit, toggle: () => setUnit((u) => (u === 'C' ? 'F' : 'C')) }}>{children}</UnitCtx.Provider>
}

export const useUnit = () => useContext(UnitCtx)
