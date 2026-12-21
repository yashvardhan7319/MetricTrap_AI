export const online = window.location.protocol === 'http:' || window.location.protocol === 'https:'

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, headers: { Accept: 'application/json', ...init?.headers } })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail = body.detail
    if (typeof detail === 'string') throw new Error(detail)
    if (Array.isArray(detail)) {
      throw new Error(detail.map((item: { loc: string[]; msg: string }) => item.loc.join('.') + ': ' + item.msg).join('; '))
    }
    throw new Error('Request failed (HTTP ' + response.status + '). Check the local server.')
  }
  return response.json() as Promise<T>
}
