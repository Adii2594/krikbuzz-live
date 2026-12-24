import { useEffect, useState } from 'react'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'

export default function useMatchSocket(matchId) {
  const [status, setStatus] = useState('connecting')

  useEffect(() => {
    let active = true
    const socket = new WebSocket(`${WS_URL}/ws/matches/${matchId}`)
    socket.onopen = () => active && setStatus('connected')
    socket.onclose = () => active && setStatus('disconnected')

    return () => {
      active = false
      socket.close()
    }
  }, [matchId])

  return status
}