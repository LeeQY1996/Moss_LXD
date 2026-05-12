export function serverNum(name) {
  const m = name?.match(/-(\w+)$/)
  return m ? parseInt(m[1]) || 999 : 999
}

export function sortServers(servers) {
  return [...servers].sort((a, b) => serverNum(a.name) - serverNum(b.name))
}

export function sortContainers(containers) {
  return [...containers].sort((a, b) => {
    const sa = serverNum(a.server_name || a.server?.name)
    const sb = serverNum(b.server_name || b.server?.name)
    if (sa !== sb) return sa - sb
    return (a.id || 0) - (b.id || 0)
  })
}