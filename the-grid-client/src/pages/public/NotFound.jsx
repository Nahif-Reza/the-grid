import { Link } from 'react-router'

export default function NotFound() {
  return (
    <>
      <title>Page not found | The Grid</title>
      <h1>Page not found</h1>
      <p>This page doesn't exist, or it has moved.</p>
      <Link className="button" to="/">Go to the home page</Link>
    </>
  )
}
