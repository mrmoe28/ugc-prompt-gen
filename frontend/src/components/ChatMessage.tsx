import React from 'react'
import PromptCard from './PromptCard'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: number
}

interface ChatMessageProps {
  message: Message
  prompts?: any[]
}

export default function ChatMessage({ message, prompts }: ChatMessageProps) {
  const isUser = message.role === 'user'
  const timeStr = new Date(message.timestamp).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  })

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-2xl ${isUser ? 'mr-0 ml-12' : 'mr-12 ml-0'}`}>
        {/* Message bubble */}
        <div
          className={`rounded-lg px-4 py-3 ${
            isUser
              ? 'bg-blue-600 text-white'
              : 'bg-gray-800 text-gray-100 border border-gray-700'
          }`}
        >
          <p className="text-sm leading-relaxed">{message.content}</p>
          <span className={`text-xs mt-2 block ${isUser ? 'text-blue-200' : 'text-gray-500'}`}>
            {timeStr}
          </span>
        </div>

        {/* Prompts grid */}
        {prompts && prompts.length > 0 && (
          <div className="mt-4 space-y-2">
            {prompts.map((prompt, idx) => (
              <PromptCard key={idx} prompt={prompt} />
            ))}
            {prompts.length > 5 && (
              <div className="text-xs text-gray-500 text-center py-2">
                Showing {prompts.length} prompts
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
