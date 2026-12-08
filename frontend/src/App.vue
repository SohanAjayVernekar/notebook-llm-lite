<script setup>
import { computed, onMounted, ref } from 'vue'
import { Database, Cpu, KeyRound, RotateCcw, BookMarked, LogOut } from 'lucide-vue-next'
import CoverPage from './components/CoverPage.vue'
import LoginPage from './components/LoginPage.vue'
import DocumentManager from './components/DocumentManager.vue'
import ChatInterface from './components/ChatInterface.vue'
import api from './services/api'

function loadSavedUser() {
  try {
    const raw = localStorage.getItem('notebook_llm_lite_user')
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

// Auth & page navigation state ('cover' | 'login' | 'workspace')
const currentUser = ref(loadSavedUser())
const currentView = ref(currentUser.value ? 'workspace' : 'cover')
const loginMode = ref('signin')

const userInitials = computed(() => {
  const n = currentUser.value?.name || 'U'
  return n
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || '')
    .join('')
})

function openLogin(mode = 'signin') {
  loginMode.value = mode
  currentView.value = 'login'
}

function handleLogin(user) {
  currentUser.value = user
  localStorage.setItem('notebook_llm_lite_user', JSON.stringify(user))
  currentView.value = 'workspace'
  refreshAppState()
}

function handleDemoLogin() {
  handleLogin({
    name: 'Alex Rivera',
    email: 'researcher@vectorbrain.ai',
    role: 'Demo Workspace',
  })
}

function handleLogout() {
  currentUser.value = null
  localStorage.removeItem('notebook_llm_lite_user')
  showSettings.value = false
  currentView.value = 'cover'
}

// State for multiple documents
const documents = ref([])
const selectedFilenames = ref([])
const allDocs = ref(true)
const messages = ref([])
const health = ref({
  database_connected: false,
  groq_configured: false,
  groq_model: 'openai/gpt-oss-20b',
  embedding_dimensions: 384,
})

const groqApiKey = ref(localStorage.getItem('notebook_llm_lite_groq_key') || '')
const showSettings = ref(false)
const keyDraft = ref(groqApiKey.value)

async function refreshAppState() {
  try {
    const [docs, healthData] = await Promise.all([api.listDocuments(), api.fetchHealth()])
    documents.value = docs
    health.value = healthData
  } catch (err) {
    console.error('Failed to load initial state:', err)
  }
}

function handleDocumentsUpdate(nextDocs) {
  documents.value = nextDocs
  const validNames = new Set(nextDocs.map((d) => d.filename))
  selectedFilenames.value = selectedFilenames.value.filter((name) => validNames.has(name))
  if (selectedFilenames.value.length === 0) {
    allDocs.value = true
  }
  api.fetchHealth().then((h) => { health.value = h }).catch(() => {})
}

function handleToggleFile(filename) {
  if (allDocs.value) {
    allDocs.value = false
    selectedFilenames.value = [filename]
    return
  }
  if (selectedFilenames.value.includes(filename)) {
    selectedFilenames.value = selectedFilenames.value.filter((f) => f !== filename)
    if (selectedFilenames.value.length === 0) {
      allDocs.value = true
    }
  } else {
    selectedFilenames.value = [...selectedFilenames.value, filename]
  }
}

function handleSetAllDocs(flag) {
  allDocs.value = flag
  if (flag) {
    selectedFilenames.value = []
  }
}

function saveApiKey() {
  groqApiKey.value = keyDraft.value.trim()
  if (groqApiKey.value) {
    localStorage.setItem('notebook_llm_lite_groq_key', groqApiKey.value)
  } else {
    localStorage.removeItem('notebook_llm_lite_groq_key')
  }
  showSettings.value = false
}

function clearChat() {
  messages.value = []
}

onMounted(() => {
  refreshAppState()
})
</script>

<template>
  <Transition name="page-fade" mode="out-in">
    <CoverPage
      v-if="currentView === 'cover'"
      key="cover"
      :health="health"
      @go-login="openLogin"
      @demo-login="handleDemoLogin"
    />

    <LoginPage
      v-else-if="currentView === 'login'"
      key="login"
      :initial-mode="loginMode"
      :health="health"
      @login="handleLogin"
      @back="currentView = 'cover'"
    />

    <div v-else key="workspace" class="app-shell">
      <div class="workspace-bg" aria-hidden="true">
        <div class="ws-orb ws-orb-1"></div>
        <div class="ws-orb ws-orb-2"></div>
      </div>

      <div class="notebook-frame">
        <header class="notebook-header">
          <div class="brand">
            <div class="brand-icon">
              <BookMarked :size="18" />
            </div>
            <div>
              <h1>Vector-Brain Notebook (Vue.js 3)</h1>
              <p class="subtitle">Multi-Document Research AI • Docling + pgvector (384-dim) + Groq</p>
            </div>
          </div>

          <div class="header-actions">
            <span
              class="status-pill"
              :class="health.database_connected ? 'ok' : 'warn'"
              title="PostgreSQL pgvector connection"
            >
              <Database :size="13" />
              {{ health.database_connected ? 'pgvector Ready' : 'DB Offline' }}
            </span>

            <button
              type="button"
              class="status-pill clickable"
              :class="(health.groq_configured || groqApiKey) ? 'ok' : 'neutral'"
              @click="showSettings = !showSettings"
            >
              <Cpu :size="13" />
              <span>{{ (health.groq_configured || groqApiKey) ? health.groq_model : 'Set Groq Key' }}</span>
              <KeyRound :size="12" />
            </button>

            <button
              v-if="messages.length > 0"
              type="button"
              class="icon-btn"
              title="Clear chat history"
              @click="clearChat"
            >
              <RotateCcw :size="15" />
            </button>

            <div class="user-pill" :title="currentUser.email">
              <span class="user-avatar">{{ userInitials }}</span>
              <span class="user-name">{{ currentUser.name }}</span>
            </div>

            <button
              type="button"
              class="icon-btn logout-btn"
              title="Sign out to Cover Page"
              @click="handleLogout"
            >
              <LogOut :size="15" />
            </button>
          </div>
        </header>

        <div v-if="showSettings" class="settings-bar">
          <label class="settings-label" for="groq-key-input">Groq API Key (optional override for browser session):</label>
          <input
            id="groq-key-input"
            v-model="keyDraft"
            type="password"
            class="settings-input"
            placeholder="gsk_..."
          />
          <button type="button" class="save-key-btn" @click="saveApiKey">Save</button>
          <button type="button" class="cancel-key-btn" @click="showSettings = false">Close</button>
        </div>

        <main class="notebook-grid">
          <DocumentManager
            :documents="documents"
            :selected-filenames="selectedFilenames"
            :all-docs="allDocs"
            @update:documents="handleDocumentsUpdate"
            @toggle-file="handleToggleFile"
            @set-all-docs="handleSetAllDocs"
          />

          <ChatInterface
            :documents="documents"
            :all-docs="allDocs"
            :selected-filenames="selectedFilenames"
            :groq-api-key="groqApiKey"
            :messages="messages"
            @update:messages="messages = $event"
          />
        </main>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.app-shell {
  position: relative;
  height: 100vh;
  padding: 18px 22px;
  display: flex;
  justify-content: center;
  align-items: stretch;
  overflow: hidden;
  background: linear-gradient(135deg, #e8f0fe 0%, #f1f5f9 50%, #eef2ff 100%);
}

.workspace-bg {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  overflow: hidden;
}

.ws-orb {
  position: absolute;
  border-radius: 999px;
  filter: blur(80px);
  opacity: 0.35;
  animation: floatOrb 18s ease-in-out infinite;
}

.ws-orb-1 {
  width: 360px;
  height: 360px;
  top: -100px;
  left: -80px;
  background: radial-gradient(circle, #60a5fa, #93c5fd);
}

.ws-orb-2 {
  width: 340px;
  height: 340px;
  bottom: -100px;
  right: -60px;
  background: radial-gradient(circle, #818cf8, #a5b4fc);
  animation-delay: -7s;
}

.notebook-frame {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 1340px;
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(14px);
  border: 1px solid rgba(255, 255, 255, 0.85);
  border-radius: 18px;
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.notebook-frame::before {
  content: '';
  display: block;
  height: 3px;
  width: 100%;
  background: linear-gradient(90deg, #2563eb, #06b6d4, #6366f1, #2563eb);
  background-size: 200% 100%;
  animation: shimmerGrad 5s linear infinite;
}

.notebook-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 20px;
  background: rgba(248, 250, 253, 0.92);
  border-bottom: 1px solid var(--border-color);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  box-shadow: 0 6px 14px rgba(37, 99, 235, 0.28);
}

.brand h1 {
  margin: 0;
  font-size: 1.06rem;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: -0.01em;
}

.subtitle {
  margin: 2px 0 0;
  font-size: 0.76rem;
  color: var(--text-muted);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
  border: 1px solid transparent;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.status-pill.ok {
  background: var(--success-bg);
  border-color: #bbf7d0;
  color: var(--success-green);
}

.status-pill.warn {
  background: var(--danger-bg);
  border-color: #fecaca;
  color: var(--danger-red);
}

.status-pill.neutral {
  background: #ffffff;
  border-color: var(--border-strong);
  color: var(--text-secondary);
}

.status-pill.clickable {
  cursor: pointer;
}

.status-pill.clickable:hover {
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}

.user-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 3px 10px 3px 4px;
  border-radius: 999px;
  background: #ffffff;
  border: 1px solid var(--border-color);
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--text-primary);
}

.user-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 999px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  font-size: 0.68rem;
  font-weight: 700;
}

.user-name {
  max-width: 120px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 9px;
  border: 1px solid var(--border-color);
  background: #ffffff;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.icon-btn:hover {
  background: var(--bg-page);
  color: var(--text-primary);
  transform: translateY(-1px);
}

.logout-btn:hover {
  background: var(--danger-bg);
  border-color: #fecaca;
  color: var(--danger-red);
}

.settings-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 20px;
  background: #eff6ff;
  border-bottom: 1px solid var(--brand-blue-border);
  animation: fadeUp 0.2s ease-out;
}

.settings-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-primary);
}

.settings-input {
  flex: 1;
  max-width: 320px;
  padding: 6px 10px;
  border-radius: 8px;
  border: 1px solid var(--border-strong);
  font-size: 0.82rem;
}

.save-key-btn {
  padding: 6px 14px;
  border-radius: 8px;
  border: none;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.cancel-key-btn {
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--border-strong);
  background: #ffffff;
  color: var(--text-secondary);
  font-size: 0.8rem;
  cursor: pointer;
}

.notebook-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 336px minmax(0, 1fr);
}

@media (max-width: 860px) {
  .app-shell {
    padding: 0;
  }
  .notebook-frame {
    border-radius: 0;
  }
  .user-name {
    display: none;
  }
  .notebook-grid {
    grid-template-columns: 1fr;
    grid-template-rows: 280px 1fr;
  }
}
</style>
