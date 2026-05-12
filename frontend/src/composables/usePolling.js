import { onMounted, onUnmounted, ref } from 'vue'

export function usePolling(callback, interval = 5000, immediate = true) {
  const timer = ref(null)
  const running = ref(false)

  function start() {
    if (running.value) return
    running.value = true
    if (immediate) callback()
    timer.value = setInterval(callback, interval)
  }

  function stop() {
    running.value = false
    if (timer.value) {
      clearInterval(timer.value)
      timer.value = null
    }
  }

  onMounted(() => start())
  onUnmounted(() => stop())

  return { start, stop, running }
}
