import React, { useState } from 'react'

interface Prompt {
  index: number
  prompt_text: string
  variables?: Record<string, string>
}

interface PromptCardsProps {
  prompts: Prompt[]
}

export default function PromptCards({ prompts }: PromptCardsProps) {
  const [expandedId, setExpandedId] = useState<number | null>(null)
  const [copiedId, setCopiedId] = useState<number | null>(null)
  const [favorites, setFavorites] = useState<Set<number>>(new Set())

  const toggleExpand = (id: number) => {
    setExpandedId(expandedId === id ? null : id)
  }

  const copyPrompt = (text: string, id: number) => {
    navigator.clipboard.writeText(text)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 2000)
  }

  const toggleFavorite = (id: number) => {
    const updated = new Set(favorites)
    if (updated.has(id)) {
      updated.delete(id)
    } else {
      updated.add(id)
    }
    setFavorites(updated)
  }

  return (
    <div className="grid grid-cols-1 gap-3 max-w-4xl">
      {prompts.map((prompt) => (
        <div
          key={prompt.index}
          className="group bg-gradient-to-br from-gray-800/60 to-gray-900/40 border border-gray-700/50 hover:border-blue-500/30 rounded-2xl p-4 backdrop-blur-sm transition hover:shadow-lg hover:shadow-blue-500/10"
        >
          {/* Header */}
          <div className="flex items-start justify-between mb-3">
            <span className="text-xs font-mono text-gray-500 bg-gray-900/50 px-2 py-1 rounded">
              #{prompt.index + 1}
            </span>
            <div className="flex gap-2">
              <button
                onClick={() => toggleFavorite(prompt.index)}
                className="p-1.5 rounded-lg hover:bg-yellow-500/20 text-gray-400 hover:text-yellow-400 transition"
                title="Favorite"
              >
                {favorites.has(prompt.index) ? '⭐' : '☆'}
              </button>
              <button
                onClick={() => copyPrompt(prompt.prompt_text, prompt.index)}
                className="p-1.5 rounded-lg hover:bg-blue-500/20 text-gray-400 hover:text-blue-400 transition"
                title="Copy"
              >
                {copiedId === prompt.index ? '✓' : '📋'}
              </button>
              <button
                onClick={() => toggleExpand(prompt.index)}
                className="p-1.5 rounded-lg hover:bg-purple-500/20 text-gray-400 hover:text-purple-400 transition"
                title="Details"
              >
                {expandedId === prompt.index ? '▼' : '▶'}
              </button>
            </div>
          </div>

          {/* Prompt Text */}
          <p className="text-sm leading-relaxed text-gray-200 mb-3 line-clamp-3 group-hover:line-clamp-none transition">
            {prompt.prompt_text}
          </p>

          {/* Expanded Details */}
          {expandedId === prompt.index && prompt.variables && Object.keys(prompt.variables).length > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-700/30">
              <p className="text-xs font-semibold text-gray-400 mb-2">Variables Used:</p>
              <div className="space-y-2">
                {Object.entries(prompt.variables).map(([key, value]) => (
                  <div key={key} className="text-xs">
                    <span className="text-gray-500">{key}:</span>
                    <span className="text-gray-300 ml-2 font-mono">{value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Footer Actions */}
          <div className="flex gap-2 mt-3 opacity-0 group-hover:opacity-100 transition">
            <button className="text-xs px-3 py-1.5 rounded-lg bg-gray-700/50 hover:bg-gray-600/50 text-gray-300 hover:text-white transition">
              Regenerate
            </button>
            <button className="text-xs px-3 py-1.5 rounded-lg bg-gray-700/50 hover:bg-gray-600/50 text-gray-300 hover:text-white transition">
              Refine
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}
