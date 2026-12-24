import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <main className="p-6">
      <h1 className="text-2xl font-bold">Page not found</h1>
      <Link to="/" className="text-emerald-400 underline">Go home</Link>
    </main>
  )
}