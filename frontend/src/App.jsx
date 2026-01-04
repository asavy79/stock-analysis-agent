import { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const WS_URL = API_URL.replace('http', 'ws')

function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState(null)
  const [toolProgress, setToolProgress] = useState(null)
  const [useWebSocket, setUseWebSocket] = useState(true)
  const wsRef = useRef(null)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, toolProgress])

  // Initialize session and WebSocket connection
  useEffect(() => {
    const initializeSession = async () => {
      if (!sessionId) {
        try {
          const response = await axios.get(`${API_URL}/api/session`)
          setSessionId(response.data.session_id)
        } catch (error) {
          console.error('Error getting session:', error)
        }
      }
    }

    initializeSession()
  }, [sessionId])

  // Connect WebSocket when session is available
  useEffect(() => {
    if (sessionId && useWebSocket) {
      const connectWebSocket = () => {
        try {
          const ws = new WebSocket(`${WS_URL}/api/ws/${sessionId}`)

          ws.onopen = () => {
            console.log('WebSocket connected')
            wsRef.current = ws
          }

          ws.onmessage = (event) => {
            const data = JSON.parse(event.data)

            console.log(data)

            if (data.type === 'tool_start') {
              setToolProgress({
                tool: data.tool,
                message: data.message,
                status: 'running'
              })
            } else if (data.type === 'tool_end') {
              setToolProgress({
                tool: data.tool,
                message: data.message,
                status: 'completed'
              })
              // Clear after a moment
              setTimeout(() => setToolProgress(null), 1000)
            } else if (data.type === 'tool_error') {
              setToolProgress({
                tool: data.tool,
                message: data.message,
                status: 'error'
              })
              setTimeout(() => setToolProgress(null), 2000)
            } else if (data.type === 'final_response') {
              setLoading(false)
              setToolProgress(null)
              setMessages(prev => [...prev, {
                role: 'assistant',
                content: data.data.analysis
              }])
            } else if (data.type === 'error') {
              setLoading(false)
              setToolProgress(null)
              setMessages(prev => [...prev, {
                role: 'assistant',
                content: `❌ **Error:** ${data.message}`
              }])
            }
          }

          ws.onerror = (error) => {
            console.error('WebSocket error:', error)
            setUseWebSocket(false) // Fall back to HTTP
          }

          ws.onclose = () => {
            console.log('WebSocket disconnected')
            wsRef.current = null
            // Try to reconnect after a delay
            setTimeout(() => {
              if (sessionId && useWebSocket) {
                connectWebSocket()
              }
            }, 3000)
          }
        } catch (error) {
          console.error('Error connecting WebSocket:', error)
          setUseWebSocket(false)
        }
      }

      connectWebSocket()

      return () => {
        if (wsRef.current) {
          wsRef.current.close()
        }
      }
    }
  }, [sessionId, useWebSocket])

  const sendMessage = async (e) => {
    e.preventDefault()
    if (!input.trim() || loading) return

    const userMessage = input.trim()
    setInput('')
    setLoading(true)
    setToolProgress(null)

    // Add user message to chat
    setMessages(prev => [...prev, { role: 'user', content: userMessage }])

    // Try WebSocket first, fall back to HTTP
    if (useWebSocket && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify({
          type: 'chat',
          message: userMessage
        }))
        // Response will come via WebSocket onmessage handler
      } catch (error) {
        console.error('Error sending via WebSocket:', error)
        // Fall back to HTTP
        await sendMessageHTTP(userMessage)
      }
    } else {
      // Use HTTP fallback
      await sendMessageHTTP(userMessage)
    }
  }

  const sendMessageHTTP = async (userMessage) => {
    try {
      const response = await axios.post(`${API_URL}/api/chat`, {
        message: userMessage,
        session_id: sessionId
      })

      // Update session ID if it's a new session
      if (!sessionId && response.data.session_id) {
        setSessionId(response.data.session_id)
      }

      // Add assistant response to chat
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.data.analysis
      }])
    } catch (error) {
      console.error('Error sending message:', error)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `❌ **Error:** ${error.response?.data?.detail || error.message || 'Failed to get response. Please try again.'}`
      }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <div className="chat-container">
        <div className="chat-header">
          <h1>📊 Stock Analysis Chat</h1>
          <p>Ask me anything about stocks!</p>
        </div>

        <div className="messages-container">
          {messages.length === 0 && (
            <div className="welcome-message">
              <p>👋 Welcome! I'm your stock analysis assistant.</p>
              <p>Try asking:</p>
              <ul>
                <li>"How is AAPL doing?"</li>
                <li>"Compare AAPL, MSFT, and GOOGL"</li>
                <li>"Is TSLA overvalued?"</li>
                <li>"What's the dividend yield for KO?"</li>
              </ul>
            </div>
          )}

          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              {msg.role === 'user' ? (
                <div className="message-content user-content">
                  {msg.content}
                </div>
              ) : (
                <div className="message-content assistant-content">
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="message assistant">
              <div className="message-content assistant-content">
                {toolProgress ? (
                  <div className="tool-progress">
                    <div className="loading-indicator">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <p className={toolProgress.status === 'error' ? 'error-text' : ''}>
                      {toolProgress.message}
                    </p>
                  </div>
                ) : (
                  <>
                    <div className="loading-indicator">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <p>Analyzing...</p>
                  </>
                )}
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={sendMessage} className="input-form">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about a stock..."
            disabled={loading}
            className="chat-input"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="send-button"
          >
            Send
          </button>
        </form>
      </div>
    </div>
  )
}

export default App

