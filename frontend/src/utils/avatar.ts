export const AVATAR_COLORS = [
  '#7c3aed',
  '#22c55e',
  '#3b82f6',
  '#06b6d4',
  '#ec4899',
  '#f59e0b',
  '#6366f1',
  '#10b981',
  '#4c719e',
]

export function getInitials(name: string): string {
  const cleaned = (name || '').trim()
  if (!cleaned) return '?'
  const parts = cleaned.split(/\s+/)
  if (parts.length >= 2) {
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
  }
  return cleaned.slice(0, 2).toUpperCase()
}
