import React, { useState, useEffect, useRef } from 'react'
import api from '../api'
import Sidebar from '../components/Sidebar'
import ChatMessage from '../components/ChatMessage'
import MessageInput from '../components/MessageInput'
import SettingsPanel from '../components/SettingsPanel'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: number
  prompts?: any[]
  settings?: {
    count: number
    temperature: number
    useLLMPolish: boolean
  }
}

interface ChatSession {
  id: string
  title: string
  createdAt: number
  messages: Message[]
}

interface ChatProps {
  onOpenSettings?: () => void
}

export default function Chat({ onOpenSettings }: ChatProps) {
  const [sessions, setSessions] = useState<ChatSession[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  const [settings, setSettings] = useState({
    count: 10,
    temperature: 0.7,
    useLLMPolish: true,
  })
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Load sessions from localStorage
  useEffect(() => {
    const saved = localStorage.getItem('chat-sessions')
    if (saved) {
      const parsed = JSON.parse(saved)
      setSessions(parsed)
      if (parsed.length > 0 && !currentSessionId) {
        const latest = parsed[parsed.length - 1]
        setCurrentSessionId(latest.id)
        setMessages(latest.messages)
      }
    } else {
      createNewSession()
    }
  }, [])

  // Save sessions to localStorage whenever they change
  useEffect(() => {
    if (sessions.length > 0) {
      localStorage.setItem('chat-sessions', JSON.stringify(sessions))
    }
  }, [sessions])

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function createNewSession() {
    const id = Date.now().toString()
    const session: ChatSession = {
      id,
      title: 'New Chat',
      createdAt: Date.now(),
      messages: [],
    }
    setSessions(prev => [...prev, session])
    setCurrentSessionId(id)
    setMessages([])
  }

  function deleteSession(id: string) {
    const updated = sessions.filter(s => s.id !== id)
    setSessions(updated)
    if (currentSessionId === id) {
      if (updated.length > 0) {
        setCurrentSessionId(updated[updated.length - 1].id)
        setMessages(updated[updated.length - 1].messages)
      } else {
        createNewSession()
      }
    }
  }

  async function handleSendMessage(content: string) {
    if (!content.trim() || !currentSessionId) return

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: Date.now(),
      settings: { ...settings },
    }
    const updatedMessages = [...messages, userMessage]
    setMessages(updatedMessages)
    setLoading(true)

    try {
      // Send to backend chat endpoint
      const response = await api.post('/api/chat/', {
        message: content,
        count: settings.count,
        temperature: settings.temperature,
        use_llm_polish: settings.useLLMPolish,
      })

      // Add assistant response with prompts
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.data.response_text || 'Generated prompts below:',
        timestamp: Date.now(),
        prompts: response.data.prompts || [],
      }

      const finalMessages = [...updatedMessages, assistantMessage]
      setMessages(finalMessages)

      setSessions(prev =>
        prev.map(s =>
          s.id === currentSessionId
            ? {
                ...s,
                title: s.title === 'New Chat' ? content.substring(0, 50) : s.title,
                messages: finalMessages,
              }
            : s
        )
      )
    } catch (error) {
      console.error('Error sending message:', error)
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, something went wrong. Please try again.',
        timestamp: Date.now(),
      }
      const finalMessages = [...updatedMessages, errorMessage]
      setMessages(finalMessages)
      setSessions(prev =>
        prev.map(s =>
          s.id === currentSessionId
            ? { ...s, messages: finalMessages }
            : s
        )
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex h-screen bg-gradient-to-br from-slate-900 via-gray-900 to-black">
      {/* Sidebar */}
      <Sidebar
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSelectSession={(id) => {
          setCurrentSessionId(id)
          const session = sessions.find(s => s.id === id)
          if (session) setMessages(session.messages)
        }}
        onNewSession={createNewSession}
        onDeleteSession={deleteSession}
        onOpenSettings={onOpenSettings}
      />

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="border-b border-gray-800 bg-gray-900/50 px-6 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold text-white">
            {sessions.find(s => s.id === currentSessionId)?.title || 'UGC Creative Studio'}
          </h1>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setShowSettings(!showSettings)}
              className="p-2 hover:bg-gray-800 rounded-lg text-gray-300 hover:text-white transition"
              title="Settings"
            >
              ⚙️
            </button>
          </div>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex items-center justify-center">
              <div className="text-center">
                <div className="text-4xl mb-4">✨</div>
                <h2 className="text-2xl font-bold text-white mb-2">Welcome to UGC Creative Studio</h2>
                <p className="text-gray-400 max-w-md">
                  Describe your UGC prompt idea in natural language. I'll automatically map it to templates
                  and generate authentic, ready-to-use prompts.
                </p>
              </div>
            </div>
          ) : (
            <>
              {messages.map(msg => (
                <ChatMessage
                  key={msg.id}
                  message={msg}
                  prompts={msg.prompts}
                />
              ))}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input Area */}
        <div className="border-t border-gray-800 bg-gray-900/50 p-4">
          <MessageInput
            onSend={handleSendMessage}
            disabled={loading}
            placeholder="Describe your UGC prompt idea... e.g., 'Create 20 authentic homeowner testimonials about insurance'"
          />
        </div>
      </div>

      {/* Settings Panel */}
      {showSettings && (
        <SettingsPanel
          settings={settings}
          onSettingsChange={setSettings}
          onClose={() => setShowSettings(false)}
        />
      )}
    </div>
  )
}
