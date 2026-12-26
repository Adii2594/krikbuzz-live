import { useCallback, useEffect, useRef, useState } from 'react'
import { createMatchSocket } from '../services/matchSocket.js'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'

export default function useMatchSocket(matchId) {
  const [status, setStatus] = useState('Disconnected')
  const [balls, setBalls] = useState([])
  const client = useRef(null)

  useEffect(() => {
    setBalls([])
    client.current = createMatchSocket({
      baseUrl: WS_URL,
      matchId,
      onStatus: setStatus,
      onBall: (message) => setBalls((old) => [...old, message].slice(-50)),
    })
    client.current.connect()
    return () => client.current.disconnect()
  }, [matchId])

  const connect = useCallback(() => client.current?.connect(), [])
  const disconnect = useCallback(() => client.current?.disconnect(), [])

  return { status, balls, lastSeq: balls.at(-1)?.seq ?? null, connect, disconnect }
}
