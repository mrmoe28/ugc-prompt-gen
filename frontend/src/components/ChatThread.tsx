import React from 'react'
import PromptCards from './PromptCards'

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
  prompts?: any[]
}

interface ChatThreadProps {
  messages: Message[]
}

export default function ChatThread({ messages }: ChatThreadProps) {
  return (
    <div className="space-y-6">
      {messages.map((msg) => (
        <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
          <div
            className={`max-w-2xl ${
              msg.role === 'user'
                ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white rounded-3xl rounded-tr-sm px-6 py-3 shadow-lg shadow-blue-500/20'
                : 'bg-transparent'
            }`}
          >
            {msg.role === 'user' ? (
              <p className="text-base leading-relaxed">{msg.content}</p>
            ) : (
              <>
                <div className="mb-6">
                  <p className="text-sm font-medium text-gray-300 mb-2">Assistant Response</p>
                  <p className="text-gray-300 leading-relaxed">{msg.content}</p>
                </div>
                
                {msg.prompts && msg.prompts.length > 0 && (
                  <div className="mt-6">
                    <p className="text-sm font-semibold text-blue-300 mb-4">Generated Prompts ({msg.prompts.length})</p>
                    <PromptCards prompts={msg.prompts} />
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
