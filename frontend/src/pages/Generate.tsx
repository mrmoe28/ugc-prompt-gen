import React, {useState, useEffect} from 'react'
import api from '../api'

export default function Generate(){
  const [templates, setTemplates] = useState<any[]>([])
  const [libs, setLibs] = useState<any[]>([])
  const [templateId, setTemplateId] = useState<number|undefined>()
  const [mode, setMode] = useState<'mix'|'llm'>('mix')
  const [count, setCount] = useState(10)
  const [mappings, setMappings] = useState<any>({})
  const [results, setResults] = useState<any[]>([])

  useEffect(()=>{ fetchData() }, [])
  async function fetchData(){
    const [t, l] = await Promise.all([api.get('/api/templates/'), api.get('/api/libraries/')])
    setTemplates(t.data); setLibs(l.data)
  }

  function handleMap(placeholder: string, libname: string){
    setMappings({...mappings, [placeholder]: {library: libname}})
  }

  async function generate(){
    if(!templateId) return alert('select template')
    const payload = { template_id: templateId, count, mode, placeholders: mappings }
    const r = await api.post('/api/generate/', payload)
    setResults(r.data.prompts)
  }

  function exportJSON(){
    const data = JSON.stringify(results, null, 2)
    const blob = new Blob([data], {type:'application/json'})
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a'); a.href=url; a.download='prompts.json'; a.click()
  }

  function exportCSV(){
    const header = ['index','prompt','variables']
    const rows = results.map(r=> [r.index, '"'+r.prompt_text.replace(/"/g,'""')+'"', '"'+JSON.stringify(r.variables).replace(/"/g,'""')+'"'].join(','))
    const csv = [header.join(','), ...rows].join('\n')
    const blob = new Blob([csv], {type:'text/csv'})
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a'); a.href=url; a.download='prompts.csv'; a.click()
  }

  return (
    <div>
      <h2 className="text-xl mb-2">Generate</h2>
      <div className="mb-4 p-4 bg-white border rounded">
        <div className="mb-2">
          <label className="mr-2">Template</label>
          <select onChange={e=>setTemplateId(Number(e.target.value))} className="border p-1">
            <option value="">--select--</option>
            {templates.map(t=> <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        </div>
        <div className="mb-2">
          <label className="mr-2">Mode</label>
          <select value={mode} onChange={e=>setMode(e.target.value as any)} className="border p-1">
            <option value="mix">mix</option>
            <option value="llm">llm</option>
          </select>
        </div>
        <div className="mb-2">
          <label className="mr-2">Count</label>
          <input type="number" value={count} onChange={e=>setCount(Number(e.target.value))} min={1} max={500} className="border p-1 w-20" />
        </div>
        <div className="mb-2">
          <label className="mr-2">Placeholder mappings (populate as needed)</label>
        </div>
        <div className="mb-2 grid grid-cols-3 gap-2">
          {/* simple mapping UI: show all libs as options for keys from selected template body */}
          {/** detect placeholders from template body if selected */}
        </div>
        <div className="mt-2">
          <button onClick={generate} className="bg-green-600 text-white px-3 py-1 rounded mr-2">Generate</button>
          <button onClick={exportJSON} className="bg-gray-700 text-white px-3 py-1 rounded mr-2">Export JSON</button>
          <button onClick={exportCSV} className="bg-gray-700 text-white px-3 py-1 rounded">Export CSV</button>
        </div>
      </div>

      <div className="space-y-2">
        {results.map(r=> (
          <div key={r.index} className="p-2 bg-white border rounded">
            <div className="font-medium">{r.prompt_text}</div>
            <pre className="text-sm text-gray-600">{JSON.stringify(r.variables,null,2)}</pre>
            <div className="mt-2">
              <button onClick={()=>navigator.clipboard.writeText(r.prompt_text)} className="text-sm text-blue-600">Copy</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
