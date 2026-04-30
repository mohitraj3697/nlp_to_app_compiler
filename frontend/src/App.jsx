import { useState } from 'react'
import axios from 'axios'
import { Bot, Loader2, CheckCircle, AlertTriangle, Code2, Copy, Check } from 'lucide-react'
import './index.css'

function App() {
  const [prompt, setPrompt] = useState('Build a CRM with login, contacts, dashboard, role-based access, and premium plan')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('full') // full, schema, design, intent
  const [copied, setCopied] = useState(false)

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const buildFullOutput = (res) => ({
    pipeline_summary: {
      status: res.success ? 'success' : 'failed',
      stages_completed: ['intent_extraction', 'system_design', 'schema_generation', 'validation']
    },
    stage_1_intent: res.intent,
    stage_2_system_design: res.design,
    stage_3_final_schema: res.schema
  })

  const generateApp = async () => {
    if (!prompt.trim()) return
    
    setLoading(true)
    setError(null)
    setResult(null)
    
    try {
      const response = await axios.post(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/generate`, {
        prompt: prompt
      })
      
      if (response.data) {
        setResult(response.data)
        if (!response.data.success) {
          setError(response.data.errors || 'Validation failed during generation.')
        }
      }
    } catch (err) {
      setError(err.message || 'An error occurred while connecting to the compiler API.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <header>
        <h1>AI Software Compiler</h1>
        <p>Natural Language → Structured Config → Executable App</p>
      </header>

      <div className="glass-panel input-section">
        <label style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Bot size={20} className="text-accent" /> 
          Describe your application
        </label>
        <textarea 
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="e.g., Build a CRM with login, contacts, dashboard..."
          disabled={loading}
        />
        <button onClick={generateApp} disabled={loading || !prompt.trim()}>
          {loading ? (
            <>
              <Loader2 size={18} className="loader" />
              Compiling Architecture...
            </>
          ) : (
            <>
              <Code2 size={18} />
              Generate Application Schema
            </>
          )}
        </button>
      </div>

      {error && (
        <div className="status-indicator error">
          <AlertTriangle size={24} color="var(--error)" />
          <div>
            <h4 style={{ color: 'var(--error)' }}>Generation Failed</h4>
            <p style={{ fontSize: '0.9rem', marginTop: '4px' }}>{error}</p>
          </div>
        </div>
      )}

      {result && result.success && (
        <div className="status-indicator success" style={{ marginBottom: '24px' }}>
          <CheckCircle size={24} color="var(--success)" />
          <div>
            <h4 style={{ color: 'var(--success)' }}>Compilation Successful</h4>
            <p style={{ fontSize: '0.9rem', marginTop: '4px' }}>
              Your application architecture has been validated and generated.
            </p>
          </div>
        </div>
      )}

      {result && (
        <div className="glass-panel output-section">
          <div className="output-tabs-row">
            <div className="output-tabs">
              <button
                className={`tab ${activeTab === 'full' ? 'active' : ''}`}
                onClick={() => setActiveTab('full')}
              >
                ✦ Full Output
              </button>
              <button
                className={`tab ${activeTab === 'schema' ? 'active' : ''}`}
                onClick={() => setActiveTab('schema')}
              >
                Final Schema
              </button>
              <button
                className={`tab ${activeTab === 'design' ? 'active' : ''}`}
                onClick={() => setActiveTab('design')}
              >
                System Design
              </button>
              <button
                className={`tab ${activeTab === 'intent' ? 'active' : ''}`}
                onClick={() => setActiveTab('intent')}
              >
                Intent Extraction
              </button>
            </div>
            <button
              className="copy-btn"
              onClick={() => {
                const data =
                  activeTab === 'full' ? buildFullOutput(result)
                  : activeTab === 'schema' ? result.schema
                  : activeTab === 'design' ? result.design
                  : result.intent
                copyToClipboard(JSON.stringify(data, null, 2))
              }}
            >
              {copied ? <><Check size={14} /> Copied!</> : <><Copy size={14} /> Copy JSON</>}
            </button>
          </div>

          <div className="output-content">
            {activeTab === 'full' && (
              <pre>{JSON.stringify(buildFullOutput(result), null, 2)}</pre>
            )}
            {activeTab === 'schema' && (
              <pre>{JSON.stringify(result.schema, null, 2)}</pre>
            )}
            {activeTab === 'design' && (
              <pre>{JSON.stringify(result.design, null, 2)}</pre>
            )}
            {activeTab === 'intent' && (
              <pre>{JSON.stringify(result.intent, null, 2)}</pre>
            )}
          </div>
        </div>
      )}

      <footer>
        by mohit
      </footer>
    </div>
  )
}

export default App
