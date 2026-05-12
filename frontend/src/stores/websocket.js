import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getToken } from '@/utils/storage'

export const useWebsocketStore = defineStore('websocket', () => {
  const connected = ref(false)
  let ws = null
  let pingTimer = null
  let reconnectTimer = null
  let reconnectAttempts = 0
  const maxReconnectAttempts = 10
  const subscribers = new Map()

  function connect(token) {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
      return
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const url = `${protocol}//${host}/ws`

    ws = new WebSocket(url)

    ws.onopen = () => {
      ws.send(JSON.stringify({ type: 'auth', token: `Bearer ${token || getToken()}` }))
    }

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data)
        if (msg.type === 'auth_success') {
          connected.value = true
          reconnectAttempts = 0
          startPing()
        } else if (msg.type === 'pong') {
          // heartbeat response
        } else if (msg.type === 'auth_failed') {
          disconnect()
        } else {
          const callbacks = subscribers.get(msg.type)
          if (callbacks) {
            callbacks.forEach((cb) => cb(msg.data || msg))
          }
        }
      } catch (e) {
        // ignore parse errors
      }
    }

    ws.onclose = () => {
      connected.value = false
      stopPing()
      scheduleReconnect(token)
    }

    ws.onerror = () => {
      connected.value = false
    }
  }

  function disconnect() {
    connected.value = false
    stopPing()
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (ws) {
      ws.close()
      ws = null
    }
  }

  function startPing() {
    stopPing()
    pingTimer = setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'ping' }))
      }
    }, 30000)
  }

  function stopPing() {
    if (pingTimer) {
      clearInterval(pingTimer)
      pingTimer = null
    }
  }

  function scheduleReconnect(token) {
    if (reconnectAttempts >= maxReconnectAttempts) return
    const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 30000)
    reconnectAttempts++
    reconnectTimer = setTimeout(() => connect(token), delay)
  }

  function subscribe(event, callback) {
    if (!subscribers.has(event)) {
      subscribers.set(event, new Set())
    }
    subscribers.get(event).add(callback)
  }

  function unsubscribe(event, callback) {
    const callbacks = subscribers.get(event)
    if (callbacks) {
      callbacks.delete(callback)
    }
  }

  return {
    connected,
    connect,
    disconnect,
    subscribe,
    unsubscribe
  }
})
