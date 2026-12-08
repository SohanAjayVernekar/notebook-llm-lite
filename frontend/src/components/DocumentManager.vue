<script setup>
import { computed, ref } from 'vue'
import {
  FileText,
  PlusCircle,
  Trash2,
  Loader2,
  CheckSquare,
  Square,
  AlertCircle,
  UploadCloud,
  Search,
  X,
} from 'lucide-vue-next'
import api from '../services/api'

const props = defineProps({
  documents: {
    type: Array,
    required: true,
  },
  selectedFilenames: {
    type: Array,
    required: true,
  },
  allDocs: {
    type: Boolean,
    required: true,
  },
})

const emit = defineEmits(['update:documents', 'toggle-file', 'set-all-docs'])

const fileInput = ref(null)
const isDragging = ref(false)
const uploadingFiles = ref([])
const uploadError = ref('')
const searchQuery = ref('')
const batchTotal = ref(0)
const batchDone = ref(0)

const filteredDocuments = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return props.documents
  return props.documents.filter((d) => d.filename.toLowerCase().includes(q))
})

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return '0.0 MB'
  const mb = bytes / (1024 * 1024)
  if (mb < 0.1) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`
  }
  return `${mb.toFixed(1)} MB`
}

function openFilePicker() {
  fileInput.value?.click()
}

function handleFileChange(event) {
  const files = Array.from(event.target.files || [])
  if (files.length) {
    uploadFiles(files)
  }
  event.target.value = ''
}

function handleDrop(event) {
  isDragging.value = false
  const files = Array.from(event.dataTransfer?.files || [])
  if (files.length) {
    uploadFiles(files)
  }
}

async function uploadFiles(files) {
  uploadError.value = ''
  const pdfs = files.filter((f) => f.name.toLowerCase().endsWith('.pdf'))
  if (pdfs.length !== files.length) {
    uploadError.value = 'Only PDF files are supported.'
  }
  if (!pdfs.length) return

  batchTotal.value += pdfs.length
  const queue = [...pdfs]
  const concurrency = Math.min(3, queue.length)

  async function worker() {
    while (queue.length > 0) {
      const file = queue.shift()
      if (!file) break
      uploadingFiles.value.push(file.name)
      try {
        const formData = new FormData()
        formData.append('file', file)
        const res = await api.uploadDocument(formData)
        emit('update:documents', res.documents || [])
      } catch (err) {
        uploadError.value = err.message || `Failed to upload ${file.name}`
      } finally {
        uploadingFiles.value = uploadingFiles.value.filter((name) => name !== file.name)
        batchDone.value += 1
      }
    }
  }

  await Promise.all(Array.from({ length: concurrency }, () => worker()))

  if (uploadingFiles.value.length === 0) {
    batchTotal.value = 0
    batchDone.value = 0
  }
}

async function handleDelete(doc) {
  uploadError.value = ''
  try {
    const res = await api.deleteDocument(doc.id)
    emit('update:documents', res.documents || [])
  } catch (err) {
    uploadError.value = err.message || `Failed to remove ${doc.filename}`
  }
}

function isSelected(filename) {
  return props.allDocs || props.selectedFilenames.includes(filename)
}
</script>

<template>
  <aside
    class="doc-manager"
    :class="{ 'is-dragging': isDragging }"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="handleDrop"
  >
    <div class="doc-header">
      <div class="doc-title-row">
        <h2>Uploaded Documents</h2>
        <span class="count-badge">{{ documents.length }}</span>
      </div>
      <div v-if="documents.length > 0" class="scope-row">
        <button
          type="button"
          class="scope-pill"
          :class="{ active: allDocs }"
          @click="emit('set-all-docs', true)"
        >
          Query All ({{ documents.length }})
        </button>
        <span v-if="!allDocs" class="scope-hint">
          {{ selectedFilenames.length }} selected
        </span>
      </div>

      <div v-if="documents.length > 2" class="search-box">
        <Search :size="14" class="search-icon" />
        <input
          v-model="searchQuery"
          type="text"
          class="search-input"
          :placeholder="`Filter ${documents.length} PDFs...`"
        />
        <button
          v-if="searchQuery"
          type="button"
          class="clear-search-btn"
          aria-label="Clear filter"
          @click="searchQuery = ''"
        >
          <X :size="13" />
        </button>
      </div>
    </div>

    <div v-if="batchTotal > 1" class="batch-bar">
      <div class="batch-text">
        <span>Indexing batch: {{ batchDone }} / {{ batchTotal }} PDFs</span>
        <span>{{ Math.round((batchDone / batchTotal) * 100) }}%</span>
      </div>
      <div class="batch-track">
        <div
          class="batch-fill"
          :style="{ width: `${Math.round((batchDone / batchTotal) * 100)}%` }"
        ></div>
      </div>
    </div>

    <div v-if="uploadError" class="error-banner">
      <AlertCircle :size="15" />
      <span>{{ uploadError }}</span>
    </div>

    <div class="doc-list">
      <div v-if="documents.length === 0 && uploadingFiles.length === 0" class="empty-docs">
        <UploadCloud :size="28" class="empty-icon" />
        <p class="empty-title">No PDFs uploaded yet</p>
        <p class="empty-sub">Drop multiple study PDFs here or click below to index with Docling + pgvector.</p>
      </div>

      <div
        v-for="doc in filteredDocuments"
        :key="doc.id"
        class="doc-card"
        :class="{ selected: isSelected(doc.filename) }"
      >
        <button
          type="button"
          class="select-btn"
          :title="allDocs ? 'Click to filter to this document' : 'Toggle document in search scope'"
          @click="emit('toggle-file', doc.filename)"
        >
          <CheckSquare v-if="isSelected(doc.filename)" :size="16" class="check-icon active" />
          <Square v-else :size="16" class="check-icon" />
        </button>

        <div class="pdf-badge">
          <FileText :size="18" />
        </div>

        <div class="doc-meta">
          <div class="doc-name" :title="doc.filename">{{ doc.filename }}</div>
          <div class="doc-stats">
            {{ doc.page_count }} {{ doc.page_count === 1 ? 'page' : 'pages' }} •
            {{ formatBytes(doc.file_size_bytes) }}
            <span class="chunk-dot">• {{ doc.chunk_count }} chunks</span>
          </div>
        </div>

        <button
          type="button"
          class="delete-btn"
          title="Delete document"
          @click="handleDelete(doc)"
        >
          <Trash2 :size="15" />
        </button>
      </div>

      <div v-for="name in uploadingFiles" :key="name" class="doc-card uploading">
        <Loader2 :size="18" class="spin upload-spinner" />
        <div class="doc-meta">
          <div class="doc-name">{{ name }}</div>
          <div class="doc-stats">Parsing with Docling &amp; embedding (384-dim)...</div>
        </div>
      </div>
    </div>

    <input
      ref="fileInput"
      type="file"
      accept=".pdf,application/pdf"
      multiple
      hidden
      @change="handleFileChange"
    />

    <button type="button" class="add-docs-btn" @click="openFilePicker">
      <PlusCircle :size="20" class="add-icon" />
      <span>Add More Documents</span>
    </button>
  </aside>
</template>

<style scoped>
.doc-manager {
  display: flex;
  flex-direction: column;
  background: var(--bg-subtle);
  border-right: 1px solid var(--border-color);
  padding: 18px 16px;
  height: 100%;
  min-height: 0;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.doc-manager.is-dragging {
  background: var(--brand-blue-soft);
  border-right-color: var(--brand-blue);
}

.doc-header {
  margin-bottom: 12px;
}

.doc-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.doc-title-row h2 {
  margin: 0;
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-primary);
}

.count-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 22px;
  padding: 0 8px;
  border-radius: 999px;
  background: #e2e8f0;
  color: var(--text-primary);
  font-size: 0.75rem;
  font-weight: 700;
}

.scope-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}

.scope-pill {
  border: 1px solid var(--border-strong);
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 0.74rem;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.scope-pill.active {
  background: var(--brand-blue-soft);
  border-color: var(--brand-blue-border);
  color: var(--brand-blue);
}

.scope-hint {
  font-size: 0.74rem;
  color: var(--text-muted);
}

.search-box {
  position: relative;
  display: flex;
  align-items: center;
  margin-top: 10px;
}

.search-icon {
  position: absolute;
  left: 10px;
  color: #94a3b8;
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding: 7px 28px 7px 30px;
  border-radius: 9px;
  border: 1px solid var(--border-color);
  background: #ffffff;
  font-size: 0.79rem;
  color: var(--text-primary);
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.search-input:focus {
  border-color: var(--brand-blue);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

.clear-search-btn {
  position: absolute;
  right: 6px;
  border: none;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  padding: 2px;
  display: inline-flex;
  align-items: center;
}

.clear-search-btn:hover {
  color: var(--text-primary);
}

.batch-bar {
  margin-bottom: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--brand-blue-soft);
  border: 1px solid var(--brand-blue-border);
}

.batch-text {
  display: flex;
  justify-content: space-between;
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--brand-blue);
  margin-bottom: 5px;
}

.batch-track {
  width: 100%;
  height: 5px;
  border-radius: 999px;
  background: rgba(37, 99, 235, 0.15);
  overflow: hidden;
}

.batch-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--brand-blue), var(--brand-indigo));
  transition: width 0.25s ease;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  margin-bottom: 10px;
  border-radius: 8px;
  background: var(--danger-bg);
  color: var(--danger-red);
  font-size: 0.78rem;
  font-weight: 500;
}

.doc-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-right: 2px;
}

.empty-docs {
  text-align: center;
  padding: 28px 14px;
  border: 1px dashed var(--border-strong);
  border-radius: 12px;
  background: var(--bg-card);
  color: var(--text-muted);
}

.empty-icon {
  color: var(--brand-blue);
  margin-bottom: 6px;
  animation: floatSlow 4.2s ease-in-out infinite;
}

.empty-title {
  margin: 0 0 4px;
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-primary);
}

.empty-sub {
  margin: 0;
  font-size: 0.78rem;
  line-height: 1.45;
}

.doc-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 12px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  box-shadow: var(--shadow-sm);
  transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}

.doc-card:hover {
  transform: translateY(-2px);
  border-color: var(--brand-blue-border);
  box-shadow: 0 8px 18px rgba(37, 99, 235, 0.08);
}

.doc-card.selected {
  border-color: #cbd5e1;
}

.doc-card.uploading {
  background: var(--brand-blue-soft);
  border-color: var(--brand-blue-border);
}

.select-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
}

.check-icon {
  color: #94a3b8;
}

.check-icon.active {
  color: var(--brand-blue);
}

.pdf-badge {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  border-radius: 8px;
  background: #fee2e2;
  color: #dc2626;
}

.doc-meta {
  flex: 1;
  min-width: 0;
}

.doc-name {
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.doc-stats {
  font-size: 0.73rem;
  color: var(--text-muted);
  margin-top: 2px;
}

.chunk-dot {
  color: #94a3b8;
}

.delete-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: #94a3b8;
  padding: 5px;
  border-radius: 6px;
  cursor: pointer;
  transition: color 0.15s ease, background-color 0.15s ease;
}

.delete-btn:hover {
  color: var(--danger-red);
  background: var(--danger-bg);
}

.add-docs-btn {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 14px 12px;
  border: 1.5px dashed var(--border-strong);
  border-radius: 10px;
  background: var(--bg-card);
  color: var(--text-secondary);
  font-size: 0.83rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.add-docs-btn:hover {
  border-color: var(--brand-blue);
  color: var(--brand-blue);
  background: var(--brand-blue-soft);
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.1);
}

.add-icon {
  color: var(--brand-blue);
}

.upload-spinner {
  color: var(--brand-blue);
  flex-shrink: 0;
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
