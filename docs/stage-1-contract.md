## Stage 1 Contract

This document locks the Stage 1 MVP product contract so the next implementation phases build on stable decisions instead of changing behavior midstream.

### Locked Decisions

- Active document policy: soft replace.
- Chat streaming transport: chunked plain-text HTTP response.
- Client settings persistence: browser local storage.

### Stage 1 Scope

- One active PDF document at a time.
- Upload, index, and chat against the active document.
- Retrieval must stay grounded in document content only.
- Every answer must include citations with supporting snippets.
- Unsupported requests must return a document-bounded fallback instead of hallucinated content.

### Document Lifecycle

- Uploading a new PDF replaces the current active document.
- Replacement is soft:
  - the frontend should clearly communicate that a new upload will replace the active document.
  - the backend should swap active storage/index state without introducing multi-document UX in Stage 1.
- Follow-up chat remains available until a replacement upload completes.

### Upload Contract

- Supported type: PDF only.
- Maximum upload size: 50 MB.
- Upload flow stages for the UI:
  - `uploading`
  - `extracting_text`
  - `cleaning_document`
  - `chunking`
  - `generating_embeddings`
  - `building_index`
  - `indexed`
  - `failed`

### Chat Contract

- The assistant must answer only from retrieved document context.
- If the answer is unavailable from context, the canonical fallback is:

`I couldn't find that information in the uploaded document.`

- Citations should include:
  - page number
  - chunk number
  - section name when available
  - supporting excerpt

### Streaming Contract

- Streaming transport for Stage 1 is chunked plain text, not SSE.
- Reserved backend route for implementation phase:
  - `POST /chat/stream`
- Expected behavior:
  - partial answer text is streamed incrementally
  - final citation payload is returned after answer completion or as a terminal structured chunk
  - fallback responses stream exactly as the non-streaming endpoint would return them

### Settings Contract

Settings are persisted locally in the browser and are not server-side user preferences in Stage 1.

Persisted settings model:

```json
{
  "provider": "gemini",
  "temperature": 0.1,
  "retrievedChunks": 5,
  "theme": "system",
  "replaceBehavior": "soft",
  "streamingTransport": "chunked-plain"
}
```

### API Surface

Current active endpoints:

- `POST /upload`
- `POST /chat`
- `GET /documents/{document_id}`
- `GET /health`

Reserved next endpoints for Stage 1 completion:

- `GET /documents/active`
- `DELETE /documents/active`
- `POST /chat/stream`

### Non-Goals For Stage 1

- Multi-document comparison
- User accounts
- Server-side settings persistence
- Multi-session workspace management
- Background job orchestration beyond what is needed for the single-document MVP

### Acceptance Gate For Phase 1+

Future implementation work should preserve this contract unless explicitly changed by the user.
