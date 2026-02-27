interface Settings {
  count: number
  temperature: number
  useLLMPolish: boolean
}

interface SettingsPanelProps {
  settings: Settings
  onSettingsChange: (settings: Settings) => void
  onClose: () => void
}

export default function SettingsPanel({
  settings,
  onSettingsChange,
  onClose,
}: SettingsPanelProps) {
  return (
    <div className="w-72 bg-gray-950 border-l border-gray-800 flex flex-col h-screen overflow-y-auto">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-800 sticky top-0 bg-gray-950">
        <h2 className="text-lg font-bold text-white">Settings</h2>
        <button
          onClick={onClose}
          title="Close settings panel"
          className="text-gray-400 hover:text-white transition text-xl"
        >
          ✕
        </button>
      </div>

      <div className="p-4 space-y-6">
        {/* Count Setting */}
        <div>
          <label className="block text-sm font-semibold text-white mb-2">
            Number of Prompts
          </label>
          <div className="flex items-center gap-3">
            <input
              type="range"
              min="1"
              max="100"
              value={settings.count}
              onChange={e =>
                onSettingsChange({ ...settings, count: Number(e.target.value) })
              }
              title="Number of prompts to generate"
              className="flex-1"
            />
            <span className="text-sm font-mono bg-gray-800 px-3 py-1 rounded text-blue-400">
              {settings.count}
            </span>
          </div>
          <p className="text-xs text-gray-500 mt-1">Generate up to 100 prompts per request</p>
        </div>

        {/* Temperature Setting */}
        <div>
          <label className="block text-sm font-semibold text-white mb-2">
            Temperature: {settings.temperature.toFixed(1)}
          </label>
          <input
            type="range"
            min="0"
            max="2"
            step="0.1"
            value={settings.temperature}
            onChange={e =>
              onSettingsChange({ ...settings, temperature: Number(e.target.value) })
            }
            className="w-full"
          />
          <div className="flex justify-between text-xs text-gray-500 mt-2">
            <span>Deterministic</span>
            <span>Creative</span>
          </div>
          <p className="text-xs text-gray-500 mt-3">
            Lower values (0.0-0.7) produce more predictable results. Higher values (0.7-2.0)
            produce more creative variations.
          </p>
        </div>

        {/* LLM Polish Toggle */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-sm font-semibold text-white">Use AI Polish</label>
            <button
              onClick={() =>
                onSettingsChange({
                  ...settings,
                  useLLMPolish: !settings.useLLMPolish,
                })
              }
              className={`relative w-12 h-6 rounded-full transition ${
                settings.useLLMPolish ? 'bg-blue-600' : 'bg-gray-700'
              }`}
            >
              <div
                className={`absolute top-1 left-1 w-4 h-4 bg-white rounded-full transition transform ${
                  settings.useLLMPolish ? 'translate-x-6' : ''
                }`}
              />
            </button>
          </div>
          <p className="text-xs text-gray-500">
            {settings.useLLMPolish
              ? 'AI will rewrite prompts for natural, authentic feel'
              : 'Use library items directly without AI processing'}
          </p>
        </div>

        {/* Info Section */}
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-white mb-2">💡 Tips</h3>
          <ul className="text-xs text-gray-400 space-y-2">
            <li>✓ Use natural language to describe your prompts</li>
            <li>✓ Example: "Create 20 authentic homeowner testimonials"</li>
            <li>✓ The AI will infer libraries and templates automatically</li>
            <li>✓ AI Polish makes prompts sound more natural</li>
          </ul>
        </div>

        {/* Quick Actions */}
        <div className="space-y-2">
          <button className="w-full px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-sm transition">
            Export Settings
          </button>
          <button className="w-full px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-sm transition">
            Reset to Default
          </button>
        </div>
      </div>
    </div>
  )
}
