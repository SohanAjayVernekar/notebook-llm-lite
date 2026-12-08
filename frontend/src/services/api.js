const API_BASE = '/api'

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`)
  if (!res.ok) {
    throw new Error('Failed to check backend health')
  }
  return res.json()
}

export async function listDocuments() {
  const res = await fetch(`${API_BASE}/documents`)
  if (!res.ok) {
    throw new Error('Failed to load documents')
  }
  const data = await res.json()
  return data.documents || []
}

export async function uploadDocument(formData) {
  const res = await fetch(`${API_BASE}/documents/upload`, {
    method: 'POST',
    body: formData,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.detail || 'Upload failed')
  }
  return data
}

export async function deleteDocument(fileId) {
  const res = await fetch(`${API_BASE}/documents/${fileId}`, {
    method: 'DELETE',
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.detail || 'Delete failed')
  }
  return data
}

export async function streamChat(
  { question, allDocs = true, filenames = null, topK = 12, deepMode = false, history = [], groqApiKey = '' },
  { onSources, onToken, onDone, onError }
) {
  const headers = {
    'Content-Type': 'application/json',
  }
  if (groqApiKey && groqApiKey.trim()) {
    headers['X-Groq-Api-Key'] = groqApiKey.trim()
  }

  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      question,
      allDocs,
      filenames: allDocs ? null : filenames,
      topK,
      deepMode,
      history,
    }),
  })

  if (!response.ok) {
    const err = await response.json().catch(() => ({}))
    throw new Error(err.detail || `Chat request failed (${response.status})`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''

    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed) continue
      const event = JSON.parse(trimmed)
      if (event.type === 'sources') {
        onSources?.(event)
      } else if (event.type === 'token') {
        onToken?.(event.content)
      } else if (event.type === 'done') {
        onDone?.(event)
      } else if (event.type === 'error') {
        onError?.(event.detail)
      }
    }
  }

  if (buffer.trim()) {
    const event = JSON.parse(buffer.trim())
    if (event.type === 'done') onDone?.(event)
    if (event.type === 'error') onError?.(event.detail)
  }
}

export default {
  fetchHealth,
  listDocuments,
  uploadDocument,
  deleteDocument,
  streamChat,
}
