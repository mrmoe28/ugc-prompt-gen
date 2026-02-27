import React, { useState } from 'react'
import ChatInterface from './ChatInterface'
import Settings from './Settings'

export default function App() {
  const [currentPage, setCurrentPage] = useState<'chat' | 'settings'>('chat')

  return (
    <>
      {currentPage === 'chat' ? (
        <ChatInterface onOpenSettings={() => setCurrentPage('settings')} />
      ) : (
        <Settings onClose={() => setCurrentPage('chat')} />
      )}
    </>
  )
}
