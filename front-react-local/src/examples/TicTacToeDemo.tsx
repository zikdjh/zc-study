import { useState } from 'react'

function Square() {
  const [value, setValue] = useState<string | null>(null)

  return (
    <button type="button" onClick={() => setValue((current) => current ?? 'X')}>
      {value}
    </button>
  )
}

export function TicTacToeDemo() {
  return (
    <div aria-label="井字棋示例">
      {[0, 1, 2].map((row) => (
        <div key={row}>
          <Square />
          <Square />
          <Square />
        </div>
      ))}
    </div>
  )
}
