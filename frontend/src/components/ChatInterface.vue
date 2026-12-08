<script setup>
import { nextTick, ref, watch } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import {
  Send,
  BookOpen,
  Sparkles,
  Clock,
  ChevronDown,
  ChevronUp,
  Loader2,
  AlertTriangle,
  Orbit,
  Copy,
  Check,
  Brain,
} from 'lucide-vue-next'
import VectorBrain3D from './VectorBrain3D.vue'
import api from '../services/api'

marked.setOptions({
  gfm: true,
  breaks: true,
})

const props = defineProps({
  documents: {
    type: Array,
    required: true,
  },
  allDocs: {
    type: Boolean,
    required: true,
  },
  selectedFilenames: {
    type: Array,
    required: true,
  },
  groqApiKey: {
    type: String,
    default: '',
  },
  messages: {
    type: Array,
    required: true,
  },
})

const emit = defineEmits(['update:messages'])

const questionInput = ref('')
const isStreaming = ref(false)
const scrollArea = ref(null)
const expandedSourceKey = ref(null)
const copiedIndex = ref(null)
const deepMode = ref(false)

const samplePrompts = [
  'Summarize the key concepts across all uploaded documents.',
  'Compare the main topics covered in each PDF.',
  'List important formulas, definitions, or facts with page citations.',
]

function renderMarkdown(rawText) {
  if (!rawText) return ''
  // Render GitHub-Flavored Markdown to HTML
  let html = marked.parse(rawText)
  // Style inline [Source: filename, p. N] citations as subtle pills
  html = html.replace(
    /\[Source:\s*([^\]]+)\]/g,
    '<span class="inline-cite">Source: $1</span>'
  )
  // Wrap tables in a scrollable container for clean responsive layout
  html = html
    .replace(/<table>/g, '<div class="table-scroll"><table>')
    .replace(/<\/table>/g, '</table></div>')

  return DOMPurify.sanitize(html, {
    ADD_ATTR: ['class'],
  })
}

async function copyMessage(idx, text) {
  try {
    await navigator.clipboard.writeText(text)
    copiedIndex.value = idx
    setTimeout(() => {
      if (copiedIndex.value === idx) copiedIndex.value = null
    }, 1800)
  } catch {
    // Fallback ignored
  }
}

async function scrollToBottom() {
  await nextTick()
  if (scrollArea.value) {
    scrollArea.value.scrollTop = scrollArea.value.scrollHeight
  }
}

watch(
  () => props.messages.length,
  () => scrollToBottom()
)

function toggleSource(msgIndex, sourceId) {
  const key = `${msgIndex}-${sourceId}`
  expandedSourceKey.value = expandedSourceKey.value === key ? null : key
}

async function sendMessage(customQuestion = null) {
  const text = (customQuestion ?? questionInput.value).trim()
  if (!text || isStreaming.value) return

  if (!customQuestion) {
    questionInput.value = ''
  }

  // Build recent conversation memory (last 6 completed messages)
  const history = props.messages
    .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.content && !m.streaming)
    .slice(-6)
    .map((m) => ({ role: m.role, content: m.content }))

  // Keep a local working copy so fast multi-token chunks never overwrite each other
  const workingMessages = [
    ...props.messages,
    { role: 'user', content: text },
    {
      role: 'assistant',
      content: '',
      sources: [],
      streaming: true,
      mode: null,
      retrievalMs: null,
      firstTokenMs: null,
      totalMs: null,
      searchedFiles: null,
      matchedFiles: null,
      strategy: null,
      error: '',
    },
  ]
  const assistantIndex = workingMessages.length - 1

  const syncMessages = () => {
    emit('update:messages', [...workingMessages])
  }

  syncMessages()
  isStreaming.value = true
  await scrollToBottom()

  try {
    await api.streamChat(
      {
        question: text,
        allDocs: props.allDocs,
        filenames: props.selectedFilenames,
        topK: deepMode.value ? 20 : 12,
        deepMode: deepMode.value,
        history,
        groqApiKey: props.groqApiKey,
      },
      {
        onSources(event) {
          workingMessages[assistantIndex] = {
            ...workingMessages[assistantIndex],
            sources: event.sources || [],
            retrievalMs: event.retrieval_ms,
            searchedFiles: event.searched_files,
            matchedFiles: event.matched_files,
            strategy: event.strategy,
          }
          syncMessages()
          scrollToBottom()
        },
        onToken(token) {
          workingMessages[assistantIndex] = {
            ...workingMessages[assistantIndex],
            content: workingMessages[assistantIndex].content + token,
          }
          syncMessages()
          scrollToBottom()
        },
        onDone(event) {
          workingMessages[assistantIndex] = {
            ...workingMessages[assistantIndex],
            streaming: false,
            mode: event.mode,
            firstTokenMs: event.first_token_ms,
            totalMs: event.total_ms,
          }
          syncMessages()
        },
        onError(detail) {
          workingMessages[assistantIndex] = {
            ...workingMessages[assistantIndex],
            streaming: false,
            error: detail || 'Error generating response',
          }
          syncMessages()
        },
      }
    )
  } catch (err) {
    workingMessages[assistantIndex] = {
      ...workingMessages[assistantIndex],
      streaming: false,
      error: err.message || 'Request failed',
    }
    syncMessages()
  } finally {
    isStreaming.value = false
    await scrollToBottom()
  }
}

function handleKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    sendMessage()
  }
}
</script>

<template>
  <section class="chat-panel">
    <div ref="scrollArea" class="chat-feed">
      <div v-if="messages.length === 0" class="welcome-state">
        <div class="welcome-3d-wrap">
          <VectorBrain3D
            theme="light"
            height="205px"
            :node-count="Math.max(5, documents.length + 3)"
          />
          <span class="welcome-3d-hint">
            <Orbit :size="12" />
            Drag to rotate 3D Vector-Brain
          </span>
        </div>
        <h3>Ask questions across your study library</h3>
        <p v-if="documents.length === 0">
          Upload one or more PDF files in the left panel. Each page is parsed with
          <strong>Docling</strong>, embedded into <strong>384-dim vectors</strong>, and indexed in
          <strong>PostgreSQL pgvector</strong>.
        </p>
        <p v-else>
          Searching across
          <strong>
            {{ allDocs ? `all ${documents.length} uploaded documents` : `${selectedFilenames.length} selected documents` }}
          </strong>
          with cosine similarity + Groq streaming.
        </p>

        <div v-if="documents.length > 0" class="starter-list">
          <button
            v-for="prompt in samplePrompts"
            :key="prompt"
            type="button"
            class="starter-chip"
            @click="sendMessage(prompt)"
          >
            {{ prompt }}
          </button>
        </div>
      </div>

      <div v-else class="messages-column">
        <template v-for="(msg, idx) in messages" :key="idx">
          <!-- ChatGPT-style right-aligned user bubble -->
          <div v-if="msg.role === 'user'" class="user-row">
            <div class="user-bubble">
              {{ msg.content }}
            </div>
          </div>

          <!-- ChatGPT-style assistant turn with AI avatar + rich Markdown -->
          <div v-else class="assistant-row">
            <div class="ai-avatar" :class="{ pulsing: msg.streaming }">
              <Sparkles :size="15" />
            </div>

            <div class="assistant-card" :class="{ 'is-streaming': msg.streaming }">
              <div class="assistant-body">
                <div v-if="msg.streaming && !msg.content" class="thinking-row">
                  <Loader2 :size="15" class="spin" />
                  <span>Searching pgvector &amp; streaming answer...</span>
                </div>

                <div v-else class="markdown-wrap">
                  <div
                    class="markdown-body"
                    v-html="renderMarkdown(msg.content)"
                  ></div>
                  <span v-if="msg.streaming" class="stream-dot" aria-hidden="true"></span>
                </div>

                <div v-if="msg.error" class="msg-error">
                  <AlertTriangle :size="14" />
                  <span>{{ msg.error }}</span>
                </div>
              </div>

              <div v-if="msg.sources && msg.sources.length > 0" class="citations-section">
                <div class="citations-label">Retrieved Sources</div>
                <div class="citations-row">
                  <button
                    v-for="src in msg.sources"
                    :key="src.id"
                    type="button"
                    class="source-chip"
                    :class="{ expanded: expandedSourceKey === `${idx}-${src.id}` }"
                    @click="toggleSource(idx, src.id)"
                  >
                    <BookOpen :size="12" />
                    <span>{{ src.filename }}, p. {{ src.page_number }}</span>
                    <span class="sim-tag">{{ Math.round(src.similarity * 100) }}%</span>
                    <ChevronUp v-if="expandedSourceKey === `${idx}-${src.id}`" :size="12" />
                    <ChevronDown v-else :size="12" />
                  </button>
                </div>

                <div
                  v-for="src in msg.sources"
                  v-show="expandedSourceKey === `${idx}-${src.id}`"
                  :key="`detail-${src.id}`"
                  class="source-preview"
                >
                  <div class="source-preview-header">
                    <strong>{{ src.filename }} — Page {{ src.page_number }}</strong>
                    <span>Cosine similarity: {{ src.similarity.toFixed(3) }}</span>
                  </div>
                  <p>{{ src.content }}</p>
                </div>
              </div>

              <div v-if="!msg.streaming && (msg.totalMs || msg.retrievalMs || msg.content)" class="metrics-bar">
                <div class="metrics-left">
                  <span v-if="msg.searchedFiles" class="metric-item coverage-pill">
                    <Brain :size="12" />
                    {{ msg.matchedFiles || 0 }} / {{ msg.searchedFiles }} files cited
                  </span>
                  <span v-if="msg.retrievalMs" class="metric-item">
                    <Clock :size="12" />
                    Retrieval: {{ msg.retrievalMs }} ms
                  </span>
                  <span v-if="msg.firstTokenMs" class="metric-item">
                    First token: {{ msg.firstTokenMs }} ms
                  </span>
                  <span v-if="msg.totalMs" class="metric-item">
                    Total: {{ msg.totalMs }} ms
                  </span>
                  <span v-if="msg.mode === 'extractive'" class="mode-badge">
                    Extractive Preview (no GROQ_API_KEY)
                  </span>
                </div>

                <button
                  v-if="msg.content"
                  type="button"
                  class="copy-btn"
                  @click="copyMessage(idx, msg.content)"
                >
                  <Check v-if="copiedIndex === idx" :size="13" />
                  <Copy v-else :size="13" />
                  <span>{{ copiedIndex === idx ? 'Copied' : 'Copy' }}</span>
                </button>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <form class="composer" @submit.prevent="sendMessage()">
      <button
        type="button"
        class="deep-toggle"
        :class="{ active: deepMode }"
        :title="deepMode ? 'Deep Multi-Doc Mode ON (scans 100 candidates, synthesizes up to 20 chunks across many PDFs)' : 'Switch to Deep Multi-Doc Mode for 100+ file synthesis'"
        @click="deepMode = !deepMode"
      >
        <Brain :size="15" />
        <span>{{ deepMode ? 'Deep 100+' : 'Smart' }}</span>
      </button>
      <input
        v-model="questionInput"
        type="text"
        class="composer-input"
        :disabled="isStreaming"
        :placeholder="deepMode ? 'Deep search across 100+ files...' : 'Message Vector-Brain Notebook...'"
        @keydown="handleKeydown"
      />
      <button
        type="submit"
        class="send-btn"
        :disabled="isStreaming || !questionInput.trim()"
      >
        <Loader2 v-if="isStreaming" :size="16" class="spin" />
        <Send v-else :size="15" />
        <span>Send</span>
      </button>
    </form>
  </section>
</template>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  background: var(--bg-card);
  padding: 18px 22px;
}

.chat-feed {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  padding-right: 4px;
}

.messages-column {
  width: 100%;
  max-width: 820px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 6px 0 16px;
}

.welcome-state {
  margin: auto;
  max-width: 560px;
  width: 100%;
  text-align: center;
  padding: 14px 20px 24px;
  animation: fadeUp 0.45s ease-out both;
}

.welcome-3d-wrap {
  position: relative;
  margin: 0 auto 10px;
  max-width: 380px;
  border-radius: 20px;
  background: radial-gradient(circle at center, rgba(37, 99, 235, 0.08) 0%, rgba(238, 242, 255, 0.35) 68%, transparent 100%);
}

.welcome-3d-hint {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: -6px;
  margin-bottom: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--brand-blue-soft);
  border: 1px solid var(--brand-blue-border);
  color: var(--brand-blue);
  font-size: 0.7rem;
  font-weight: 600;
}

.welcome-state h3 {
  margin: 0 0 8px;
  font-size: 1.15rem;
  color: var(--text-primary);
}

.welcome-state p {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.55;
  color: var(--text-secondary);
}

.starter-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 18px;
}

.starter-chip {
  text-align: left;
  padding: 11px 14px;
  border-radius: 12px;
  border: 1px solid var(--border-color);
  background: var(--bg-subtle);
  color: var(--text-primary);
  font-size: 0.84rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
}

.starter-chip:hover {
  background: var(--brand-blue-soft);
  border-color: var(--brand-blue-border);
  color: var(--brand-blue);
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}

/* ChatGPT-style User Row */
.user-row {
  display: flex;
  justify-content: flex-end;
  animation: fadeUp 0.24s ease-out both;
}

.user-bubble {
  max-width: 78%;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  color: var(--text-primary);
  font-weight: 500;
  font-size: 0.93rem;
  line-height: 1.55;
  padding: 11px 16px;
  border-radius: 18px 18px 4px 18px;
}

/* ChatGPT-style Assistant Row */
.assistant-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  animation: fadeUp 0.28s ease-out both;
}

.ai-avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  margin-top: 2px;
  border-radius: 999px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.26);
}

.ai-avatar.pulsing {
  animation: pulseSoft 1.5s ease-in-out infinite;
}

.assistant-card {
  flex: 1;
  min-width: 0;
  background: #ffffff;
  border: 1px solid var(--border-color);
  border-radius: 16px;
  padding: 16px 20px;
  box-shadow: var(--shadow-sm);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.assistant-card.is-streaming {
  border-color: var(--brand-blue-border);
  animation: borderGlow 2.2s ease-in-out infinite;
}

.assistant-body {
  font-size: 0.93rem;
  line-height: 1.7;
  color: var(--text-primary);
}

/* ChatGPT-style Markdown Typography */
.markdown-body :deep(> *:first-child) {
  margin-top: 0;
}

.markdown-body :deep(> *:last-child) {
  margin-bottom: 0;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4) {
  font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
  color: #0f172a;
  font-weight: 700;
  line-height: 1.35;
  margin: 1.15em 0 0.5em;
}

.markdown-body :deep(h1) { font-size: 1.25rem; }
.markdown-body :deep(h2) { font-size: 1.1rem; }
.markdown-body :deep(h3) { font-size: 1rem; }

.markdown-body :deep(p) {
  margin: 0.65em 0;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin: 0.6em 0;
  padding-left: 1.45em;
}

.markdown-body :deep(li) {
  margin: 0.32em 0;
}

.markdown-body :deep(strong) {
  color: #0f172a;
  font-weight: 700;
}

.markdown-body :deep(blockquote) {
  margin: 0.8em 0;
  padding: 8px 14px;
  border-left: 3px solid var(--brand-blue);
  background: var(--bg-subtle);
  border-radius: 0 8px 8px 0;
  color: var(--text-secondary);
}

.markdown-body :deep(code) {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.84em;
  background: #f1f5f9;
  color: #0f172a;
  padding: 2px 6px;
  border-radius: 5px;
}

.markdown-body :deep(pre) {
  margin: 0.85em 0;
  padding: 13px 15px;
  border-radius: 10px;
  background: #0f172a;
  color: #e2e8f0;
  overflow-x: auto;
  line-height: 1.55;
}

.markdown-body :deep(pre code) {
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: 0.83rem;
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--border-color);
  margin: 1em 0;
}

/* Clean ChatGPT-style Responsive Tables */
.markdown-body :deep(.table-scroll) {
  width: 100%;
  overflow-x: auto;
  margin: 0.9em 0;
  border: 1px solid var(--border-color);
  border-radius: 10px;
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.86rem;
  line-height: 1.55;
  text-align: left;
}

.markdown-body :deep(thead) {
  background: #f8fafc;
}

.markdown-body :deep(th) {
  padding: 10px 13px;
  font-weight: 700;
  color: #0f172a;
  border-bottom: 1px solid var(--border-color);
}

.markdown-body :deep(td) {
  padding: 10px 13px;
  color: #1e293b;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: top;
}

.markdown-body :deep(tbody tr:last-child td) {
  border-bottom: none;
}

.markdown-body :deep(tbody tr:nth-child(even)) {
  background: #fafcff;
}

/* Inline citation pills inside prose */
.markdown-body :deep(.inline-cite) {
  display: inline-block;
  margin: 0 2px;
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--brand-blue-soft);
  border: 1px solid var(--brand-blue-border);
  color: var(--brand-blue);
  font-size: 0.74rem;
  font-weight: 600;
  vertical-align: baseline;
}

.stream-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 999px;
  background: var(--brand-blue);
  animation: pulseSoft 0.9s ease-in-out infinite;
}

.thinking-row {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-muted);
  font-size: 0.86rem;
}

.msg-error {
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--danger-bg);
  color: var(--danger-red);
  font-size: 0.8rem;
}

.citations-section {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
}

.citations-label {
  font-size: 0.71rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: 7px;
}

.citations-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.source-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  border-radius: 8px;
  border: 1px solid var(--brand-blue-border);
  background: var(--brand-blue-soft);
  color: var(--brand-blue);
  font-size: 0.74rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.source-chip:hover,
.source-chip.expanded {
  background: #dbeafe;
}

.sim-tag {
  background: rgba(37, 99, 235, 0.12);
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 0.69rem;
}

.source-preview {
  margin-top: 8px;
  padding: 11px 13px;
  border-radius: 10px;
  background: var(--bg-subtle);
  border: 1px solid var(--border-color);
  font-size: 0.81rem;
  color: var(--text-secondary);
}

.source-preview-header {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 6px;
  color: var(--text-primary);
  font-size: 0.77rem;
}

.source-preview p {
  margin: 0;
  white-space: pre-wrap;
  line-height: 1.55;
}

.metrics-bar {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 0.72rem;
  color: var(--text-muted);
}

.metrics-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.metric-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.coverage-pill {
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--brand-blue-soft);
  color: var(--brand-blue);
  font-weight: 600;
}

.deep-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 0 12px;
  border-radius: 13px;
  border: 1px solid var(--border-strong);
  background: #f8fafc;
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.16s ease;
}

.deep-toggle:hover {
  border-color: var(--brand-blue);
  color: var(--brand-blue);
}

.deep-toggle.active {
  background: linear-gradient(135deg, #eff6ff 0%, #eef2ff 100%);
  border-color: var(--brand-blue);
  color: var(--brand-blue);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

.mode-badge {
  padding: 2px 7px;
  border-radius: 999px;
  background: #fef3c7;
  color: #92400e;
  font-weight: 600;
}

.copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 9px;
  border-radius: 7px;
  border: 1px solid var(--border-color);
  background: #ffffff;
  color: var(--text-secondary);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.copy-btn:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
  border-color: var(--border-strong);
}

.composer {
  width: 100%;
  max-width: 820px;
  margin: 12px auto 0;
  display: flex;
  gap: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
}

.composer-input {
  flex: 1;
  padding: 12px 16px;
  border-radius: 13px;
  border: 1px solid var(--border-strong);
  background: #f8fafc;
  font-size: 0.91rem;
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, background-color 0.15s ease;
}

.composer-input:focus {
  background: #ffffff;
  border-color: var(--brand-blue);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

.send-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 20px;
  border: none;
  border-radius: 13px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 6px 14px rgba(37, 99, 235, 0.22);
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.send-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 9px 18px rgba(37, 99, 235, 0.3);
}

.send-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>
