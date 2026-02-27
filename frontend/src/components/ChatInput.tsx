import React, { useState, useRef, useEffect } from 'react'

interface ChatInputProps {
  onSend: (message: string) => void
  disabled: boolean
  count: number
  temperature: number
  useLLMPolish: boolean
  onCountChange: (count: number) => void
  onTemperatureChange: (temp: number) => void
  onToggleLLMPolish: () => void
  isLoading: boolean
}

export default function ChatInput({
  onSend,
  disabled,
  count,
  temperature,
  useLLMPolish,
  onCountChange,
  onTemperatureChange,
  onToggleLLMPolish,
  isLoading,
}: ChatInputProps) {
  const [message, setMessage] = useState('')
  const [showSettings, setShowSettings] = useState(false)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 150) + 'px'
    }
  }, [message])

  const handleSend = () => {
    if (message.trim() && !disabled) {
      onSend(message)
      setMessage('')
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto'
      }
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !disabled) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="space-y-4">
      {/* Settings Row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          {/* Count Slider */}
          <div className="flex items-center gap-3">
            <label htmlFor="count-slider" className="text-xs font-medium text-gray-400 whitespace-nowrap">Prompts:</label>
            <div className="flex items-center gap-2">
              <input
                id="count-slider"
                type="range"
                min="1"
                max="100"
                value={count}
                onChange={(e) => onCountChange(parseInt(e.target.value))}
                className="w-24 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-blue-500"
                title="Number of prompts to generate"
              />
              <span className="text-sm font-mono bg-gray-800/50 px-2 py-1 rounded text-blue-400 w-10 text-center">
                {count}
              </span>
            </div>
          </div>

          {/* Temperature Slider */}
          <div className="flex items-center gap-3">
            <label htmlFor="temp-slider" className="text-xs font-medium text-gray-400 whitespace-nowrap">Temp:</label>
            <input
              id="temp-slider"
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={temperature}
              onChange={(e) => onTemperatureChange(parseFloat(e.target.value))}
              className="w-20 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-500"
              title="Temperature setting"
            />
            <span className="text-sm font-mono bg-gray-800/50 px-2 py-1 rounded text-purple-400 w-8 text-center">
              {temperature.toFixed(1)}
            </span>
          </div>
        </div>

        {/* AI Polish Toggle */}
        <button
          onClick={onToggleLLMPolish}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
            useLLMPolish
              ? 'bg-green-600/30 border border-green-500/50 text-green-300'
              : 'bg-gray-700/30 border border-gray-600/50 text-gray-400'
          }`}
        >
          {useLLMPolish ? '✨ AI Polish ON' : 'AI Polish OFF'}
        </button>
      </div>

      {/* Input Area */}
      <div className="flex gap-3">
        <div className="flex-1 relative">
          <textarea
            ref={textareaRef}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe your UGC prompt idea... (Shift+Enter for new line, Enter to send)"
            className="w-full bg-gray-800/50 border border-gray-700/50 hover:border-gray-600/50 focus:border-blue-500/50 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 resize-none transition"
            rows={3}
            disabled={disabled}
          />
        </div>

        <div className="flex flex-col gap-2">
          <button
            onClick={handleSend}
            disabled={disabled || !message.trim()}
            className="flex-1 px-6 py-3 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-500 hover:to-blue-600 disabled:from-gray-600 disabled:to-gray-700 text-white rounded-xl font-semibold transition hover:shadow-lg hover:shadow-blue-500/20 disabled:opacity-50 flex items-center justify-center gap-2 min-h-12"
          >
            {isLoading ? (
              <>
                <span className="animate-spin">⟳</span>
                <span className="text-sm">Generating...</span>
              </>
            ) : (
              <>
                <span>Send</span>
                <span>→</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Placeholder Tips */}
      <div className="text-xs text-gray-500 flex flex-wrap gap-4">
        <span>💡 Try: "homeowner testimonials about insurance"</span>
        <span>|</span>
        <span>🎬 Example: "20 product reviews with skepticism"</span>
      </div>
    </div>
  )
}
