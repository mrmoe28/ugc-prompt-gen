import React, {useState, useEffect} from 'react'
import api from '../api'

export default function Templates(){
  const [templates, setTemplates] = useState<any[]>([])
  const [name, setName] = useState('')
  const [body, setBody] = useState('')
  useEffect(()=>{ fetchTemplates() }, [])
  async function fetchTemplates(){
    const r = await api.get('/api/templates/')
    setTemplates(r.data)
  }
  async function create(){
    await api.post('/api/templates/', {name, body})
    setName(''); setBody(''); fetchTemplates()
  }
  return (
    <div>
      <h2 className="text-xl mb-2">Templates</h2>
      <div className="mb-4">
        <input value={name} onChange={e=>setName(e.target.value)} placeholder="name" className="border p-2 mr-2" />
        <input value={body} onChange={e=>setBody(e.target.value)} placeholder="body" className="border p-2 mr-2 w-96" />
        <button onClick={create} className="bg-blue-600 text-white px-3 py-1 rounded">Create</button>
      </div>
      <div className="space-y-2">
        {templates.map(t=> (
          <div key={t.id} className="p-2 border rounded bg-white">
            <div className="font-medium">{t.name}</div>
            <div className="text-sm text-gray-600">{t.body}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
