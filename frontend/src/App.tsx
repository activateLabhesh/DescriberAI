import { FormEvent, useState, useTransition } from 'react'
import { useMutation } from '@tanstack/react-query'
import { askQuestion, type ChatResponse, type UploadResponse, uploadDocument } from './lib/api'

type ChatTurn = {
  id: string
  question: string
  response: ChatResponse
}

const questions = [
  'Summarize the core argument in this document.',
  'What are the main findings and which pages support them?',
  'Explain the most important concept in simple terms.',
]

export default function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [document, setDocument] = useState<UploadResponse | null>(null)
  const [question, setQuestion] = useState('')
  const [chat, setChat] = useState<ChatTurn[]>([])
  const [isPending, startTransition] = useTransition()

  const uploadMutation = useMutation<UploadResponse, Error, File>({
    mutationFn: uploadDocument,
    onSuccess: (data) => {
      setDocument(data)
      setChat([])
    },
  })

  const chatMutation = useMutation<ChatResponse, Error, { documentId: string; nextQuestion: string }>({
    mutationFn: ({ documentId, nextQuestion }: { documentId: string; nextQuestion: string }) =>
      askQuestion(documentId, nextQuestion),
    onSuccess: (response, variables) => {
      startTransition(() => {
        setChat((current) => [
          {
            id: `${Date.now()}-${current.length}`,
            question: variables.nextQuestion,
            response,
          },
          ...current,
        ])
      })
      setQuestion('')
    },
  })

  function handleUpload(event: FormEvent) {
    event.preventDefault()
    if (!selectedFile) {
      return
    }
    uploadMutation.mutate(selectedFile)
  }

  function handleAsk(event: FormEvent) {
    event.preventDefault()
    if (!document || !question.trim()) {
      return
    }
    chatMutation.mutate({ documentId: document.document_id, nextQuestion: question.trim() })
  }

  return (
    <main className="min-h-screen bg-ink px-4 py-6 text-slate-100 sm:px-6 lg:px-10">
      <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[1.05fr,1.35fr]">
        <section className="relative overflow-hidden rounded-[32px] border border-white/10 bg-[radial-gradient(circle_at_top_left,_rgba(191,91,61,0.25),_transparent_35%),linear-gradient(180deg,_rgba(15,23,42,0.95),_rgba(12,23,40,1))] p-6 shadow-panel sm:p-8">
          <div className="absolute inset-0 bg-[linear-gradient(120deg,transparent_0%,rgba(245,239,226,0.08)_45%,transparent_85%)]" />
          <div className="relative space-y-8">
            <div className="space-y-3">
              <p className="text-xs uppercase tracking-[0.35em] text-parchment/60">Stage 1 MVP</p>
              <h1 className="max-w-xl font-display text-4xl leading-tight text-parchment sm:text-5xl">
                Ask better questions than a PDF was ever designed to answer.
              </h1>
              <p className="max-w-lg text-sm leading-7 text-slate-300 sm:text-base">
                Upload one research paper, build embeddings once, retrieve the right passages, and answer with page-aware citations.
              </p>
            </div>

            <form onSubmit={handleUpload} className="space-y-4 rounded-[28px] border border-white/10 bg-white/5 p-5 backdrop-blur">
              <label className="block text-sm font-medium text-parchment">Choose a PDF</label>
              <input
                type="file"
                accept="application/pdf"
                onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                className="block w-full rounded-2xl border border-dashed border-white/20 bg-black/10 px-4 py-6 text-sm text-slate-200 file:mr-4 file:rounded-full file:border-0 file:bg-ember file:px-4 file:py-2 file:text-sm file:font-medium file:text-white hover:file:bg-[#cf6a49]"
              />
              <button
                type="submit"
                disabled={!selectedFile || uploadMutation.isPending}
                className="rounded-full bg-parchment px-5 py-3 text-sm font-semibold text-ink transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                {uploadMutation.isPending ? 'Indexing document...' : 'Upload and index'}
              </button>
              {uploadMutation.error ? <p className="text-sm text-red-300">{uploadMutation.error.message}</p> : null}
            </form>

            <div className="grid gap-3 sm:grid-cols-3">
              {questions.map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setQuestion(item)}
                  className="rounded-[22px] border border-white/10 bg-white/5 p-4 text-left text-sm leading-6 text-slate-200 transition hover:border-parchment/40 hover:bg-white/10"
                >
                  {item}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className="rounded-[32px] bg-parchment p-5 text-ink shadow-panel sm:p-7">
          <div className="flex flex-col gap-5">
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/10 pb-5">
              <div>
                <p className="text-xs uppercase tracking-[0.3em] text-brass">Research Console</p>
                <h2 className="mt-2 font-display text-3xl">Document chat</h2>
              </div>
              <div className="min-w-[220px] rounded-[24px] border border-ink/10 bg-white/50 px-4 py-3 text-sm">
                {document ? (
                  <div className="space-y-1">
                    <p className="font-semibold">Document ready</p>
                    <p>ID: {document.document_id}</p>
                    <p>Pages: {document.pages}</p>
                    <p>Chunks: {document.chunks}</p>
                  </div>
                ) : (
                  <p className="text-ink/70">Upload a PDF to unlock chat.</p>
                )}
              </div>
            </div>

            <form onSubmit={handleAsk} className="space-y-3">
              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about the paper, methods, findings, definitions, or evidence..."
                rows={4}
                className="w-full rounded-[24px] border border-ink/10 bg-white px-4 py-4 text-sm leading-7 text-ink outline-none transition focus:border-ember"
              />
              <div className="flex items-center gap-3">
                <button
                  type="submit"
                  disabled={!document || !question.trim() || chatMutation.isPending}
                  className="rounded-full bg-ink px-5 py-3 text-sm font-semibold text-parchment transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {chatMutation.isPending ? 'Searching and answering...' : 'Ask question'}
                </button>
                {(chatMutation.error || uploadMutation.data?.status === 'failed') ? (
                  <p className="text-sm text-red-700">{chatMutation.error?.message ?? 'Document processing failed.'}</p>
                ) : null}
              </div>
            </form>

            <div className="space-y-4">
              {chatMutation.isPending || isPending ? (
                <div className="rounded-[24px] border border-dashed border-ink/20 bg-white/60 p-4 text-sm text-ink/70">
                  Retrieving relevant chunks and composing the answer.
                </div>
              ) : null}

              {chat.length === 0 ? (
                <div className="rounded-[24px] border border-dashed border-ink/20 bg-white/60 p-6 text-sm leading-7 text-ink/70">
                  Your answers will appear here with citation excerpts so you can inspect where the model grounded its response.
                </div>
              ) : null}

              {chat.map((turn) => (
                <article key={turn.id} className="rounded-[28px] border border-ink/10 bg-white p-5">
                  <p className="text-xs uppercase tracking-[0.25em] text-brass">Question</p>
                  <p className="mt-2 text-sm leading-7">{turn.question}</p>
                  <p className="mt-5 text-xs uppercase tracking-[0.25em] text-brass">Answer</p>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-7">{turn.response.answer}</p>
                  <div className="mt-5 grid gap-3 sm:grid-cols-2">
                    {turn.response.citations.map((citation) => (
                      <div key={`${turn.id}-${citation.page}-${citation.chunk}`} className="rounded-[22px] bg-parchment px-4 py-3 ring-1 ring-ink/10">
                        <p className="text-xs uppercase tracking-[0.2em] text-brass">
                          Page {citation.page} . Chunk {citation.chunk}
                        </p>
                        {citation.section ? <p className="mt-1 text-xs text-ink/60">{citation.section}</p> : null}
                        <p className="mt-2 text-sm leading-6 text-ink/80">{citation.excerpt}</p>
                      </div>
                    ))}
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}
