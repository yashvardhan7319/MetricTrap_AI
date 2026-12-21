import { useEffect, useState } from 'react'
import { listExperiments } from '../services/experiments'
import type { RunRecord } from '../types/config'

export function useExperimentHistory(offset: number) {
  const [rows, setRows] = useState<RunRecord[]>([])
  const [loaded, setLoaded] = useState(false)
  const [connectionError, setConnectionError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setLoaded(false)
    setConnectionError('')
    setRows([])
    async function refresh() {
      try {
        const records = await listExperiments(offset, controller.signal)
        if (controller.signal.aborted) return
        setRows(records)
        setLoaded(true)
        setConnectionError('')
      } catch (error) {
        if (!controller.signal.aborted) setConnectionError(String(error))
      }
      if (!controller.signal.aborted) timer = setTimeout(refresh, 1500)
    }
    void refresh()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [offset])

  return { rows, setRows, loaded, connectionError }
}
