import React from 'react'

interface PromptCardProps {
  prompt: {
    index: number
    prompt_text: string
    variables?: Record<string, string>
  }
}

export default function PromptCard({ prompt }: PromptCardProps) {
  const [copied, setCopied] = React.useState(false)

  function handleCopy() {
    navigator.clipboard.writeText(prompt.prompt_text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="bg-gray-800 border border-gray-700 rounded-lg p-4 hover:border-blue-500/50 transition">
      <div className="flex items-start justify-between mb-2">
        <span className="text-xs font-mono text-gray-500">#{prompt.index + 1}</span>
        <button
          onClick={handleCopy}
          className={`text-xs px-2 py-1 rounded transition ${
            copied
              ? 'bg-green-500/20 text-green-400'
              : 'bg-blue-500/20 text-blue-300 hover:bg-blue-500/30'
          }`}
        >
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>
      <p className="text-gray-100 text-sm leading-relaxed">{prompt.prompt_text}</p>
      {prompt.variables && Object.keys(prompt.variables).length > 0 && (
        <div className="mt-3 pt-3 border-t border-gray-700">
          <div className="text-xs text-gray-500 font-semibold mb-2">Variables:</div>
          <div className="space-y-1">
            {Object.entries(prompt.variables).map(([key, value]) => (
              <div key={key} className="text-xs text-gray-400">
                <span className="text-gray-500">{key}:</span> {value}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
