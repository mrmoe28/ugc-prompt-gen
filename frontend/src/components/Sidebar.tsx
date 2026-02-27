import React, { useState } from 'react'

interface ChatSession {
  id: string
  title: string
  createdAt: number
  messages: any[]
}

interface SidebarProps {
  sessions: ChatSession[]
  currentSessionId: string | null
  onSelectSession: (id: string) => void
  onNewSession: () => void
  onDeleteSession: (id: string) => void
  onOpenSettings?: () => void
}

export default function Sidebar({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  onOpenSettings,
}: SidebarProps) {
  const [hoveredSessionId, setHoveredSessionId] = useState<string | null>(null)
  const [expandedSections, setExpandedSections] = useState({
    recent: true,
    templates: false,
    libraries: false,
  })

  function toggleSection(section: keyof typeof expandedSections) {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section],
    }))
  }

  const recentSessions = [...sessions].sort((a, b) => b.createdAt - a.createdAt).slice(0, 10)

  return (
    <div className="w-64 bg-gray-950 border-r border-gray-800 flex flex-col h-screen">
      {/* Logo/Header */}
      <div className="p-4 border-b border-gray-800">
        <h1 className="text-lg font-bold text-white truncate">UGC Studio</h1>
        <p className="text-xs text-gray-500">Creative Prompt Generator</p>
      </div>

      {/* New Chat Button */}
      <button
        onClick={onNewSession}
        className="m-4 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition flex items-center justify-center gap-2"
      >
        + New Chat
      </button>

      {/* Scrollable Section */}
      <div className="flex-1 overflow-y-auto px-3 space-y-4">
        {/* Recent Sessions */}
        <div>
          <button
            onClick={() => toggleSection('recent')}
            className="w-full text-left text-xs font-semibold text-gray-400 uppercase tracking-wider hover:text-white transition py-2 flex items-center justify-between"
          >
            Recent
            <span className="text-lg">{expandedSections.recent ? '▼' : '▶'}</span>
          </button>
          {expandedSections.recent && (
            <div className="space-y-1">
              {recentSessions.length === 0 ? (
                <p className="text-xs text-gray-600 py-2">No chats yet</p>
              ) : (
                recentSessions.map(session => (
                  <div
                    key={session.id}
                    onMouseEnter={() => setHoveredSessionId(session.id)}
                    onMouseLeave={() => setHoveredSessionId(null)}
                    className={`group relative px-3 py-2 rounded-lg cursor-pointer transition ${
                      currentSessionId === session.id
                        ? 'bg-gray-800 text-white'
                        : 'text-gray-300 hover:bg-gray-800/50'
                    }`}
                    onClick={() => onSelectSession(session.id)}
                  >
                    <p className="text-sm truncate">{session.title}</p>
                    <p className="text-xs text-gray-600">
                      {new Date(session.createdAt).toLocaleDateString()}
                    </p>
                    {hoveredSessionId === session.id && (
                      <button
                        onClick={e => {
                          e.stopPropagation()
                          onDeleteSession(session.id)
                        }}
                        className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded hover:bg-red-500/20 text-red-400 hover:text-red-300 transition"
                        title="Delete"
                      >
                        🗑️
                      </button>
                    )}
                  </div>
                ))
              )}
            </div>
          )}
        </div>

        {/* Quick Templates */}
        <div>
          <button
            onClick={() => toggleSection('templates')}
            className="w-full text-left text-xs font-semibold text-gray-400 uppercase tracking-wider hover:text-white transition py-2 flex items-center justify-between"
          >
            Quick Start
            <span className="text-lg">{expandedSections.templates ? '▼' : '▶'}</span>
          </button>
          {expandedSections.templates && (
            <div className="space-y-1">
              {[
                'Home testimonials',
                'Product reviews',
                'Service showcases',
                'Lifestyle content',
                'Tutorial scripts',
              ].map(template => (
                <button
                  key={template}
                  className="w-full text-left text-sm text-gray-400 hover:text-blue-400 px-3 py-2 rounded hover:bg-gray-800/50 transition truncate"
                >
                  {template}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Libraries Preview */}
        <div>
          <button
            onClick={() => toggleSection('libraries')}
            className="w-full text-left text-xs font-semibold text-gray-400 uppercase tracking-wider hover:text-white transition py-2 flex items-center justify-between"
          >
            Libraries
            <span className="text-lg">{expandedSections.libraries ? '▼' : '▶'}</span>
          </button>
          {expandedSections.libraries && (
            <div className="space-y-1">
              {[
                'Personas',
                'Tones & Styles',
                'Settings',
                'Actions',
                'Effects',
              ].map(lib => (
                <button
                  key={lib}
                  className="w-full text-left text-sm text-gray-400 hover:text-blue-400 px-3 py-2 rounded hover:bg-gray-800/50 transition truncate"
                >
                  {lib}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="border-t border-gray-800 p-4 space-y-2">
        <button className="w-full text-left text-sm text-gray-400 hover:text-white px-3 py-2 rounded hover:bg-gray-800 transition">
          📚 Learn
        </button>
        <button 
          onClick={onOpenSettings}
          className="w-full text-left text-sm text-gray-400 hover:text-white px-3 py-2 rounded hover:bg-gray-800 transition"
        >
          ⚙️ Settings
        </button>
      </div>
    </div>
  )
}
