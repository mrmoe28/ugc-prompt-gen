import React, { useState, useEffect, useRef } from 'react'
import api from '../api'
import ChatSidebar from '../components/ChatSidebar'
import ChatThread from '../components/ChatThread'
import ChatInput from '../components/ChatInput'
import PromptCards from '../components/PromptCards'

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
  prompts?: any[]
}

interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
  messages: Message[]
  message_count?: number
}

interface Props {
  onOpenSettings?: () => void
}

export default function ChatInterface({ onOpenSettings }: Props) {
  const [conversations, setConversations] = useState<any[]>([])
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [count, setCount] = useState(10)
  const [temperature, setTemperature] = useState(0.7)
  const [useLLMPolish, setUseLLMPolish] = useState(true)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Load conversations on mount
  useEffect(() => {
    loadConversations()
  }, [])

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function loadConversations() {
    try {
      const r = await api.get('/api/chat/conversations')
      setConversations(r.data)
      if (r.data.length > 0) {
        loadConversation(r.data[0].id)
      } else {
        createNewConversation()
      }
    } catch (e) {
      console.error('Failed to load conversations:', e)
    }
  }

  async function loadConversation(id: number) {
    try {
      const r = await api.get(`/api/chat/conversations/${id}`)
      setCurrentConversation(r.data)
      setMessages(r.data.messages)
    } catch (e) {
      console.error('Failed to load conversation:', e)
    }
  }

  async function createNewConversation() {
    try {
      const r = await api.post('/api/chat/conversations', { title: 'New Chat' })
      const newConv = { ...r.data, messages: [], message_count: 0 }
      setConversations([newConv, ...conversations])
      setCurrentConversation(newConv)
      setMessages([])
    } catch (e) {
      console.error('Failed to create conversation:', e)
    }
  }

  async function handleSendMessage(text: string) {
    if (!text.trim() || !currentConversation) return
    
    setLoading(true)
    try {
      const r = await api.post(
        `/api/chat/conversations/${currentConversation.id}/message`,
        {
          message: text,
          count,
          temperature,
          use_llm_polish: useLLMPolish,
        }
      )

      // Add user and assistant messages
      const newMessages = [
        ...messages,
        {
          id: Date.now(),
          role: 'user' as const,
          content: text,
          created_at: new Date().toISOString(),
        },
        {
          id: Date.now() + 1,
          role: 'assistant' as const,
          content: r.data.response_text,
          created_at: new Date().toISOString(),
          prompts: r.data.prompts,
        },
      ]
      
      setMessages(newMessages)
      
      // Update conversation title if needed
      if (currentConversation.title === 'New Chat') {
        const updatedConv = {
          ...currentConversation,
          title: text.substring(0, 50),
        }
        setCurrentConversation(updatedConv)
        setConversations(
          conversations.map(c => c.id === updatedConv.id ? updatedConv : c)
        )
      }
    } catch (e: any) {
      console.error('Error sending message:', e)
      // Show error message
    } finally {
      setLoading(false)
    }
  }

  async function deleteConversation(id: number) {
    try {
      await api.delete(`/api/chat/conversations/${id}`)
      const updated = conversations.filter(c => c.id !== id)
      setConversations(updated)
      if (currentConversation?.id === id) {
        if (updated.length > 0) {
          loadConversation(updated[0].id)
        } else {
          createNewConversation()
        }
      }
    } catch (e) {
      console.error('Failed to delete conversation:', e)
    }
  }

  return (
    <div className="flex h-screen bg-[#0B0F14] text-white overflow-hidden">
      {/* Sidebar */}
      {sidebarOpen && (
        <ChatSidebar
          conversations={conversations}
          currentConversationId={currentConversation?.id}
          onSelectConversation={(id) => loadConversation(id)}
          onNewConversation={createNewConversation}
          onDeleteConversation={deleteConversation}
          onCloseSidebar={() => setSidebarOpen(false)}
        />
      )}

      {/* Mobile toggle */}
      {!sidebarOpen && (
        <button
          onClick={() => setSidebarOpen(true)}
          className="absolute top-4 left-4 z-50 p-2 hover:bg-gray-700/50 rounded-lg transition"
        >
          ☰
        </button>
      )}

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="border-b border-gray-800 bg-gradient-to-r from-gray-900/50 to-gray-800/30 px-6 py-4 flex items-center justify-between backdrop-blur-sm">
          <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
            {currentConversation?.title || 'UGC Chat Studio'}
          </h1>
          <div className="flex items-center gap-3">
            <button
              onClick={onOpenSettings}
              className="p-2 hover:bg-gray-700/50 rounded-lg transition"
              title="Settings & Local Models"
            >
              ⚙️
            </button>
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="hidden sm:inline p-2 hover:bg-gray-700/30 rounded-lg transition"
              title="Toggle sidebar"
            >
              ☰
            </button>
          </div>
        </div>

        {/* Chat Thread */}
        <div className="flex-1 overflow-y-auto px-6 py-6">
          {messages.length === 0 ? (
            <div className="h-full flex items-center justify-center">
              <div className="text-center max-w-md">
                <div className="text-5xl mb-6">✨</div>
                <h2 className="text-3xl font-bold mb-4">Welcome to UGC Chat Studio</h2>
                <p className="text-gray-400 text-lg leading-relaxed">
                  Describe your UGC prompt idea in natural language. I'll automatically map it to your library items, 
                  select the best template, and generate authentic, ready-to-use prompts.
                </p>
              </div>
            </div>
          ) : (
            <>
              <ChatThread messages={messages} />
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input Area */}
        <div className="border-t border-gray-800 bg-gradient-to-r from-gray-900/30 to-gray-800/20 p-6 backdrop-blur-sm">
          <ChatInput
            onSend={handleSendMessage}
            disabled={loading}
            count={count}
            temperature={temperature}
            useLLMPolish={useLLMPolish}
            onCountChange={setCount}
            onTemperatureChange={setTemperature}
            onToggleLLMPolish={() => setUseLLMPolish(!useLLMPolish)}
            isLoading={loading}
          />
        </div>
      </div>
    </div>
  )
}
