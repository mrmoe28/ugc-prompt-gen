import React, {useState, useEffect} from 'react'
import api from '../api'

export default function Libraries(){
  const [libs, setLibs] = useState<any[]>([])
  const [name, setName] = useState('')
  const [desc, setDesc] = useState('')
  useEffect(()=>{ fetchLibs() }, [])
  async function fetchLibs(){
    const r = await api.get('/api/libraries/')
    setLibs(r.data)
  }
  async function create(){
    await api.post('/api/libraries/', {name, description: desc})
    setName(''); setDesc(''); fetchLibs()
  }
  return (
    <div>
      <h2 className="text-xl mb-2">Libraries</h2>
      <div className="mb-4">
        <input value={name} onChange={e=>setName(e.target.value)} placeholder="name" className="border p-2 mr-2" />
        <input value={desc} onChange={e=>setDesc(e.target.value)} placeholder="desc" className="border p-2 mr-2" />
        <button onClick={create} className="bg-blue-600 text-white px-3 py-1 rounded">Create</button>
      </div>
      <div className="space-y-2">
        {libs.map(l=> (
          <div key={l.id} className="p-2 border rounded bg-white">
            <div className="font-medium">{l.name}</div>
            <div className="text-sm text-gray-600">{l.description}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
