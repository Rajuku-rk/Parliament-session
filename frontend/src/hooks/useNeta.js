import { api } from '../utils/api'
import { useAsync } from './useAsync'

export function useNeta(id) {
  return useAsync(() => api.getNeta(id), [id], { skip: !id })
}

/** Lazily loads one profile tab's data — tabs you never open never fetch. */
export function useNetaSection(id, section, { enabled = true } = {}) {
  const loaders = {
    attendance: api.getAttendance,
    criminal: api.getCriminalCases,
    assets: api.getAssets,
    mplads: api.getMplads,
    promises: api.getPromises,
    media: api.getMedia,
    elections: api.getElections,
  }

  return useAsync(() => loaders[section](id), [id, section], { skip: !id || !enabled })
}

export function useFilterOptions() {
  const states = useAsync(() => api.getStates(), [])
  const parties = useAsync(() => api.getParties(), [])
  return {
    states: states.data || [],
    parties: parties.data || [],
    loading: states.loading || parties.loading,
  }
}
