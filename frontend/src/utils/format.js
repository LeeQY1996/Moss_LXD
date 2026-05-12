export function formatBytes(bytes, decimals = 2) {
  if (!bytes || bytes === 0) return '0 B'
  const k = 1024
  const dm = decimals < 0 ? 0 : decimals
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i]
}

export function bytesToGB(bytes) {
  return parseFloat((bytes / (1024 * 1024 * 1024)).toFixed(2))
}

export function bytesToGB1(bytes) {
  return (bytes / (1024 * 1024 * 1024)).toFixed(1)
}

export function gbToBytes(gb) {
  return Math.round(gb * 1024 * 1024 * 1024)
}

export function formatDateTime(date) {
  return date
    ? new Date(date).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' })
    : '-'
}

export function formatTime(date) {
  return date
    ? new Date(date).toLocaleTimeString('zh-CN', {
        timeZone: 'Asia/Shanghai',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    : ''
}
