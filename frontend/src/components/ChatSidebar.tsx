import React, { useState } from 'react'

interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
  message_count?: number
}

interface ChatSidebarProps {
  conversations: Conversation[]
  currentConversationId?: number
  onSelectConversation: (id: number) => void
  onNewConversation: () => void
  onDeleteConversation: (id: number) => void
  onCloseSidebar: () => void
}

export default function ChatSidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  onCloseSidebar,
}: ChatSidebarProps) {
  const [hoveredId, setHoveredId] = useState<number | null>(null)

  return (
    <div className="w-64 bg-gradient-to-b from-gray-900 to-gray-950 border-r border-gray-800 flex flex-col h-screen">
      {/* Header */}
      <div className="p-6 border-b border-gray-800">
        <div className="flex items-center justify-between mb-4">
          <h1 className="text-lg font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
            UGC Studio
          </h1>
          <button
            onClick={onCloseSidebar}
            className="sm:hidden p-1 hover:bg-gray-700/50 rounded text-gray-400 hover:text-white transition"
          >
            ✕
          </button>
        </div>
        <p className="text-xs text-gray-500">Creative Prompt Generator</p>
      </div>

      {/* New Chat Button */}
      <button
        onClick={onNewConversation}
        className="m-4 px-4 py-3 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-500 hover:to-blue-600 text-white rounded-xl font-semibold transition hover:shadow-lg hover:shadow-blue-500/20 flex items-center justify-center gap-2"
      >
        + New Chat
      </button>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto px-3 space-y-2">
        {conversations.length === 0 ? (
          <p className="text-center text-gray-500 text-sm py-8">No conversations yet</p>
        ) : (
          conversations.map((conv) => (
            <div
              key={conv.id}
              onMouseEnter={() => setHoveredId(conv.id)}
              onMouseLeave={() => setHoveredId(null)}
              onClick={() => onSelectConversation(conv.id)}
              className={`group relative px-4 py-3 rounded-lg cursor-pointer transition ${
                currentConversationId === conv.id
                  ? 'bg-gradient-to-r from-blue-600/30 to-purple-600/20 border border-blue-500/30 text-white'
                  : 'hover:bg-gray-800/50 text-gray-300'
              }`}
            >
              <p className="text-sm font-medium truncate">{conv.title}</p>
              <p className="text-xs text-gray-500 mt-1">
                {new Date(conv.created_at).toLocaleDateString()}
              </p>
              {hoveredId === conv.id && (
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    onDeleteConversation(conv.id)
                  }}
                  className="absolute right-3 top-3 p-1 rounded hover:bg-red-500/20 text-red-400 hover:text-red-300 transition opacity-0 group-hover:opacity-100"
                  title="Delete"
                >
                  🗑️
                </button>
              )}
            </div>
          ))
        )}
      </div>

      {/* Footer */}
      <div className="border-t border-gray-800 p-4 space-y-2">
        <button className="w-full text-left text-sm text-gray-400 hover:text-white px-3 py-2 rounded hover:bg-gray-800/50 transition">
          📚 Docs
        </button>
        <button className="w-full text-left text-sm text-gray-400 hover:text-white px-3 py-2 rounded hover:bg-gray-800/50 transition">
          🆘 Help
        </button>
      </div>
    </div>
  )
}
