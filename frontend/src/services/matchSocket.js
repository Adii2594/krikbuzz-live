// Plain JavaScript (no React): connects, reconnects and replays missed balls.
const FATAL_CODES = [1008, 4400, 4404]

export function createMatchSocket({ baseUrl, matchId, onStatus, onBall }) {
  let socket = null
  let timer = null
  let attempts = 0
  let lastSeq = null
  let wanted = false

  function open() {
    const query = new URLSearchParams({ matchId })
    if (lastSeq !== null) query.set('since', lastSeq)
    const current = new WebSocket(`${baseUrl}/ws?${query}`)
    socket = current

    current.onmessage = (event) => {
      if (current !== socket) return
      const message = JSON.parse(event.data)
      if (message.type === 'ready') {
        attempts = 0
        // Also covers a server whose database was reset.
        if (lastSeq === null || message.since < lastSeq) lastSeq = message.since
        onStatus('Connected')
      } else if (message.type === 'ball' && message.seq > lastSeq) {
        if (message.seq !== lastSeq + 1) return current.close() // gap: replay it
        lastSeq = message.seq
        onBall(message)
      }
    }

    current.onclose = (event) => {
      if (current !== socket || !wanted) return
      if (FATAL_CODES.includes(event.code)) return onStatus('Disconnected')
      onStatus('Reconnecting')
      const delay = Math.min(1000 * 2 ** attempts++, 10000)
      timer = setTimeout(open, delay)
    }
  }

  return {
    connect() {
      if (wanted) return
      wanted = true
      onStatus('Reconnecting')
      open()
    },
    disconnect() {
      wanted = false
      clearTimeout(timer)
      socket?.close()
      socket = null
      onStatus('Disconnected')
    },
  }
}
