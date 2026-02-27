import React, { useState, useEffect } from 'react'
import axios from 'axios'
import api from '../api'

interface LLMConfig {
  provider: string
  ollama_base_url?: string
  ollama_model?: string
  lm_studio_base_url?: string
  lm_studio_model?: string
  openai_base_url?: string
  openai_model?: string
  temperature?: number
  max_tokens?: number
}

interface SettingsProps {
  onClose?: () => void
}

export default function Settings({ onClose }: SettingsProps) {
  const [config, setConfig] = useState<LLMConfig>({
    provider: 'ollama',
    temperature: 0.8,
    max_tokens: 400,
  })
  const [loading, setLoading] = useState(false)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState<string>('')
  const [testError, setTestError] = useState<string>('')
  const [saveStatus, setSaveStatus] = useState<string>('')
  const [availableModels, setAvailableModels] = useState<string[]>([])
  const [detectingModels, setDetectingModels] = useState(false)
  const [apiKey, setApiKey] = useState<string>(localStorage.getItem('ugc_api_key') || 'ugc-dev-key-change-me')
  const [usage, setUsage] = useState<any>(null)
  const [subscription, setSubscription] = useState<any>(null)

  useEffect(() => {
    fetchConfig()
  }, [])

  async function fetchConfig() {
    try {
      const r = await api.get('/api/settings')
      setConfig(r.data)
      const u = await api.get('/api/billing/usage')
      setUsage(u.data)
      const sub = await api.get('/api/billing/subscription')
      setSubscription(sub.data)
    } catch (e) {
      console.warn('Failed to fetch config:', e)
    }
  }

  async function testLLM() {
    setTesting(true)
    setTestResult('')
    setTestError('')
    try {
      const r = await api.post('/api/test-llm', {
        prompt: 'Say hello in one sentence',
        config: config,
      })
      const response = r.data.response || r.data || 'Success'
      setTestResult(`✓ Success! Response: ${String(response).slice(0, 200)}...`)
    } catch (e: any) {
      setTestError(`✗ Failed: ${e.response?.data?.error || e.message}`)
    } finally {
      setTesting(false)
    }
  }

  async function saveSettings() {
    setLoading(true)
    setSaveStatus('')
    try {
      await api.post('/api/settings', config)
      setSaveStatus('✓ Settings saved successfully')
      const u = await api.get('/api/billing/usage')
      setUsage(u.data)
      const sub = await api.get('/api/billing/subscription')
      setSubscription(sub.data)
      setTimeout(() => setSaveStatus(''), 3000)
    } catch (e: any) {
      setSaveStatus(`✗ Failed to save: ${e.message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleConfigChange = (key: string, value: any) => {
    setConfig((prev) => ({ ...prev, [key]: value }))
  }

  function saveApiKey() {
    localStorage.setItem('ugc_api_key', apiKey.trim())
    setSaveStatus('✓ API key saved')
    setTimeout(() => setSaveStatus(''), 2000)
    fetchConfig()
  }

  async function detectLMStudioModels() {
    setDetectingModels(true)
    setAvailableModels([])
    try {
      const baseUrl = config.lm_studio_base_url || 'http://localhost:1234/v1'
      const response = await axios.get(`${baseUrl}/models`)
      const models = response.data.data?.map((m: any) => m.id) || []
      setAvailableModels(models)
      if (models.length === 0) {
        setTestError('No models found. Ensure LM Studio is running and has models downloaded.')
      }
    } catch (e: any) {
      setTestError(`Failed to detect models: ${e.message}`)
    } finally {
      setDetectingModels(false)
    }
  }

  async function detectOllamaModels() {
    setDetectingModels(true)
    setAvailableModels([])
    try {
      const baseUrl = config.ollama_base_url || 'http://localhost:11434'
      const response = await axios.get(`${baseUrl}/api/tags`)
      const models = response.data.models?.map((m: any) => m.name) || []
      setAvailableModels(models)
      if (models.length === 0) {
        setTestError('No models found. Ensure Ollama is running and has models pulled.')
      }
    } catch (e: any) {
      setTestError(`Failed to detect models: ${e.message}`)
    } finally {
      setDetectingModels(false)
    }
  }

  async function startUpgrade(plan: 'pro' | 'team') {
    try {
      const origin = window.location.origin
      const r = await api.post('/api/billing/stripe/checkout-session', {
        plan,
        success_url: `${origin}/settings?checkout=success`,
        cancel_url: `${origin}/settings?checkout=cancel`,
      })
      if (r.data?.url) {
        window.location.href = r.data.url
      }
    } catch (e: any) {
      setSaveStatus(`✗ Failed to start checkout: ${e.response?.data?.detail || e.message}`)
    }
  }

  async function openBillingPortal() {
    try {
      const origin = window.location.origin
      const r = await api.post('/api/billing/stripe/portal-session', {
        return_url: `${origin}/settings`,
      })
      if (r.data?.url) {
        window.location.href = r.data.url
      }
    } catch (e: any) {
      setSaveStatus(`✗ Failed to open portal: ${e.response?.data?.detail || e.message}`)
    }
  }

  async function cancelSubscription() {
    try {
      await api.post('/api/billing/stripe/cancel')
      setSaveStatus('✓ Subscription will cancel at period end')
      const sub = await api.get('/api/billing/subscription')
      setSubscription(sub.data)
    } catch (e: any) {
      setSaveStatus(`✗ Failed to cancel subscription: ${e.response?.data?.detail || e.message}`)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-900 to-gray-800 text-white p-6">
      <div className="max-w-3xl mx-auto">
        {/* Header with Back Button */}
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold mb-2">Settings</h1>
            <p className="text-gray-400">Configure your LLM provider and generation parameters</p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="px-6 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-semibold transition"
            >
              ← Back to Chat
            </button>
          )}
        </div>

        {/* Save Status */}
        {saveStatus && (
          <div
            className={`mb-6 p-4 rounded-lg ${
              saveStatus.includes('✓')
                ? 'bg-green-900/30 border border-green-600 text-green-300'
                : 'bg-red-900/30 border border-red-600 text-red-300'
            }`}
          >
            {saveStatus}
          </div>
        )}

        <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4">Workspace API Key</h2>
          <div className="flex gap-3">
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white"
              placeholder="ugc_xxx..."
            />
            <button
              onClick={saveApiKey}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg"
            >
              Save Key
            </button>
          </div>
          <p className="text-xs text-gray-400 mt-2">All API calls include this key via `X-API-Key`.</p>
        </div>

        {usage && (
          <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-8">
            <h2 className="text-xl font-semibold mb-2">Plan Usage</h2>
            <p className="text-gray-300 text-sm mb-2">Plan: {usage.plan}</p>
            <p className="text-gray-400 text-sm">Requests: {usage.requests_used} / {usage.request_limit}</p>
            <p className="text-gray-400 text-sm">Prompts: {usage.prompts_used} / {usage.prompt_limit}</p>
          </div>
        )}

        <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-2">Subscription</h2>
          <p className="text-gray-300 text-sm mb-1">Current plan: {subscription?.plan || usage?.plan || 'free'}</p>
          <p className="text-gray-400 text-sm mb-4">Status: {subscription?.subscription_status || 'inactive'}</p>
          <div className="flex gap-3">
            <button
              onClick={() => startUpgrade('pro')}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg"
            >
              Upgrade to Pro
            </button>
            <button
              onClick={() => startUpgrade('team')}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg"
            >
              Upgrade to Team
            </button>
            <button
              onClick={openBillingPortal}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg"
            >
              Manage Billing
            </button>
            <button
              onClick={cancelSubscription}
              className="px-4 py-2 bg-red-700 hover:bg-red-600 text-white rounded-lg"
              disabled={!subscription?.stripe_subscription_id}
              title={subscription?.stripe_subscription_id ? 'Cancel at period end' : 'No active subscription'}
            >
              Cancel Subscription
            </button>
          </div>
        </div>

        {/* LLM Provider Selection */}
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <span className="text-blue-400">⚙️</span> LLM Provider
          </h2>

          <div className="grid grid-cols-3 gap-4 mb-6">
            {['ollama', 'lm-studio', 'openai-compatible'].map((provider) => (
              <button
                key={provider}
                onClick={() => handleConfigChange('provider', provider)}
                className={`p-4 rounded-lg border-2 transition text-left ${
                  config.provider === provider
                    ? 'border-blue-500 bg-blue-900/30'
                    : 'border-gray-600 bg-gray-800/50 hover:border-gray-500'
                }`}
              >
                <div className="font-semibold capitalize">
                  {provider === 'lm-studio' ? 'LM Studio' : provider === 'openai-compatible' ? 'OpenAI Compatible' : 'Ollama'}
                </div>
                <div className="text-xs text-gray-400 mt-1">
                  {provider === 'ollama' && 'Local model runner'}
                  {provider === 'lm-studio' && 'Local LM Studio server'}
                  {provider === 'openai-compatible' && 'OpenAI-compatible API'}
                </div>
              </button>
            ))}
          </div>

          {/* Provider-specific configuration */}
          {config.provider === 'ollama' && (
            <div className="space-y-4 bg-gray-900/50 p-4 rounded-lg">
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-300">Base URL</label>
                <input
                  type="text"
                  value={config.ollama_base_url || 'http://localhost:11434'}
                  onChange={(e) => handleConfigChange('ollama_base_url', e.target.value)}
                  className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                  placeholder="http://localhost:11434"
                />
                <p className="text-xs text-gray-500 mt-1">Default Ollama endpoint</p>
              </div>
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-300">Model</label>
                <div className="flex gap-2">
                  {availableModels.length > 0 ? (
                    <select
                      value={config.ollama_model || ''}
                      onChange={(e) => handleConfigChange('ollama_model', e.target.value)}
                      className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                    >
                      <option value="">Select a model...</option>
                      {availableModels.map((model) => (
                        <option key={model} value={model}>
                          {model}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="text"
                      value={config.ollama_model || 'llama3.1:8b'}
                      onChange={(e) => handleConfigChange('ollama_model', e.target.value)}
                      className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                      placeholder="llama3.1:8b"
                    />
                  )}
                  <button
                    onClick={detectOllamaModels}
                    disabled={detectingModels}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-lg font-medium transition whitespace-nowrap"
                  >
                    {detectingModels ? '🔍' : '🔄 Auto-detect'}
                  </button>
                </div>
                <p className="text-xs text-gray-500 mt-1">Click "Auto-detect" to list your Ollama models, or enter manually (e.g., llama3.1:8b, mistral:7b)</p>
              </div>
            </div>
          )}

          {config.provider === 'lm-studio' && (
            <div className="space-y-4 bg-gray-900/50 p-4 rounded-lg">
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-300">Base URL</label>
                <input
                  type="text"
                  value={config.lm_studio_base_url || 'http://localhost:1234/v1'}
                  onChange={(e) => handleConfigChange('lm_studio_base_url', e.target.value)}
                  className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                  placeholder="http://localhost:1234/v1"
                />
                <p className="text-xs text-gray-500 mt-1">LM Studio API endpoint (usually http://localhost:1234/v1)</p>
              </div>
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-300">Model</label>
                <div className="flex gap-2">
                  {availableModels.length > 0 ? (
                    <select
                      value={config.lm_studio_model || ''}
                      onChange={(e) => handleConfigChange('lm_studio_model', e.target.value)}
                      className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                    >
                      <option value="">Select a model...</option>
                      {availableModels.map((model) => (
                        <option key={model} value={model}>
                          {model}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="text"
                      value={config.lm_studio_model || ''}
                      onChange={(e) => handleConfigChange('lm_studio_model', e.target.value)}
                      className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                      placeholder="e.g., mistralai/Mistral-7B-Instruct"
                    />
                  )}
                  <button
                    onClick={detectLMStudioModels}
                    disabled={detectingModels}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-lg font-medium transition whitespace-nowrap"
                  >
                    {detectingModels ? '🔍' : '🔄 Auto-detect'}
                  </button>
                </div>
                <p className="text-xs text-gray-500 mt-1">Click "Auto-detect" to list your LM Studio models, or enter the model name shown in LM Studio's Downloads tab</p>
              </div>
            </div>
          )}

          {config.provider === 'openai-compatible' && (
            <div className="space-y-4 bg-gray-900/50 p-4 rounded-lg">
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-300">Base URL</label>
                <input
                  type="text"
                  value={config.openai_base_url || 'http://localhost:8000/v1'}
                  onChange={(e) => handleConfigChange('openai_base_url', e.target.value)}
                  className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                  placeholder="http://localhost:8000/v1"
                />
                <p className="text-xs text-gray-500 mt-1">OpenAI-compatible API endpoint</p>
              </div>
              <div>
                <label className="block text-sm font-medium mb-2 text-gray-300">Model</label>
                <input
                  type="text"
                  value={config.openai_model || 'gpt-3.5-turbo'}
                  onChange={(e) => handleConfigChange('openai_model', e.target.value)}
                  className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                  placeholder="gpt-3.5-turbo"
                />
                <p className="text-xs text-gray-500 mt-1">Model name for this endpoint</p>
              </div>
            </div>
          )}
        </div>

        {/* Generation Parameters */}
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <span className="text-green-400">📊</span> Generation Parameters
          </h2>

          <div className="grid grid-cols-2 gap-6">
            {/* Temperature */}
            <div>
              <label className="block text-sm font-medium mb-2 text-gray-300">
                Temperature: <span className="text-blue-400">{(config.temperature || 0.8).toFixed(2)}</span>
              </label>
              <input
                type="range"
                min="0"
                max="2"
                step="0.1"
                value={config.temperature || 0.8}
                onChange={(e) => handleConfigChange('temperature', parseFloat(e.target.value))}
                className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-blue-500"
              />
              <div className="flex justify-between text-xs text-gray-500 mt-2">
                <span>Deterministic</span>
                <span>Creative</span>
              </div>
              <p className="text-xs text-gray-400 mt-3">
                Lower (0.0-0.7): predictable, factual. Higher (0.7-2.0): creative, varied.
              </p>
            </div>

            {/* Max Tokens */}
            <div>
              <label className="block text-sm font-medium mb-2 text-gray-300">
                Max Tokens: <span className="text-blue-400">{config.max_tokens || 400}</span>
              </label>
              <input
                type="range"
                min="50"
                max="2000"
                step="50"
                value={config.max_tokens || 400}
                onChange={(e) => handleConfigChange('max_tokens', parseInt(e.target.value))}
                className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-blue-500"
              />
              <p className="text-xs text-gray-400 mt-4">Maximum length of generated responses</p>
            </div>
          </div>
        </div>

        {/* Connection Test */}
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <span className="text-purple-400">🧪</span> Test Connection
          </h2>
          <p className="text-gray-400 text-sm mb-4">
            Click the button below to test your LLM configuration
          </p>
          <button
            onClick={testLLM}
            disabled={testing}
            className="px-6 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 text-white rounded-lg font-medium transition"
          >
            {testing ? '🔄 Testing...' : '🧪 Test LLM Connection'}
          </button>

          {testResult && (
            <div className="mt-4 p-4 bg-green-900/30 border border-green-600 rounded-lg text-green-300 text-sm">
              {testResult}
            </div>
          )}

          {testError && (
            <div className="mt-4 p-4 bg-red-900/30 border border-red-600 rounded-lg text-red-300 text-sm">
              {testError}
            </div>
          )}
        </div>

        {/* Save Button */}
        <div className="flex gap-4">
          <button
            onClick={saveSettings}
            disabled={loading}
            className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-lg font-semibold transition"
          >
            {loading ? '💾 Saving...' : '💾 Save Settings'}
          </button>
          <button
            onClick={fetchConfig}
            className="flex-1 px-6 py-3 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-semibold transition"
          >
            🔄 Reload
          </button>
        </div>

        {/* Info Box */}
        <div className="mt-8 bg-blue-900/20 border border-blue-700 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-blue-300 mb-2">💡 Quick Start</h3>
          <ul className="text-xs text-blue-200 space-y-1">
            <li>• <strong>Ollama:</strong> Install from ollama.ai and run `ollama serve`</li>
            <li>• <strong>LM Studio:</strong> Download from lm-studio.ai and ensure API server is running on port 1234</li>
            <li>• <strong>Test first</strong> to verify your connection before generating</li>
          </ul>
        </div>
      </div>
    </div>
  )
}
