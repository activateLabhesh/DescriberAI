export type UploadResponse = {
  document_id: string
  pages: number
  chunks: number
  status: string
}

export type Citation = {
  page: number
  chunk: number
  section?: string | null
  excerpt: string
}

export type ChatResponse = {
  answer: string
  citations: Citation[]
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function unwrap<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(payload.detail ?? 'Request failed')
  }
  return response.json() as Promise<T>
}

export async function uploadDocument(file: File): Promise<UploadResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_BASE_URL}/upload`, {
    method: 'POST',
    body: formData,
  })

  return unwrap<UploadResponse>(response)
}

export async function askQuestion(documentId: string, question: string): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ document_id: documentId, question }),
  })

  return unwrap<ChatResponse>(response)
}
