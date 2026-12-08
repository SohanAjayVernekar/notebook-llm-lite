<script setup>
import { ref, watch } from 'vue'
import {
  BookMarked,
  Sparkles,
  Database,
  ArrowRight,
  ArrowLeft,
  Mail,
  Lock,
  User,
  Eye,
  EyeOff,
  CheckCircle2,
  Cpu,
} from 'lucide-vue-next'
import VectorBrain3D from './VectorBrain3D.vue'

const props = defineProps({
  initialMode: {
    type: String,
    default: 'signin', // 'signin' | 'signup'
  },
  health: {
    type: Object,
    default: () => ({
      database_connected: false,
      groq_configured: false,
      groq_model: '',
    }),
  },
})

const emit = defineEmits(['login', 'back'])

const mode = ref(props.initialMode)
const name = ref('')
const email = ref('')
const password = ref('')
const showPassword = ref(false)
const errorMsg = ref('')

watch(
  () => props.initialMode,
  (next) => {
    mode.value = next
    errorMsg.value = ''
  }
)

function deriveName(emailStr) {
  const local = emailStr.split('@')[0] || 'Researcher'
  return local
    .replace(/[._-]+/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

function handleSubmit() {
  errorMsg.value = ''
  const trimmedEmail = email.value.trim()
  const trimmedName = name.value.trim()

  if (mode.value === 'signup' && !trimmedName) {
    errorMsg.value = 'Please enter your display name.'
    return
  }
  if (!trimmedEmail || !trimmedEmail.includes('@')) {
    errorMsg.value = 'Please enter a valid email address.'
    return
  }
  if (password.value.length < 4) {
    errorMsg.value = 'Password must be at least 4 characters.'
    return
  }

  emit('login', {
    name: mode.value === 'signup' ? trimmedName : deriveName(trimmedEmail),
    email: trimmedEmail,
    role: 'Researcher',
  })
}

function handleDemoLogin() {
  emit('login', {
    name: 'Alex Rivera',
    email: 'researcher@vectorbrain.ai',
    role: 'Demo Workspace',
  })
}
</script>

<template>
  <div class="login-page">
    <!-- Animated ambient floating background -->
    <div class="bg-canvas" aria-hidden="true">
      <div class="bg-grid"></div>
      <div class="orb orb-1"></div>
      <div class="orb orb-2"></div>
      <div class="orb orb-3"></div>
    </div>

    <button type="button" class="back-btn" @click="emit('back')">
      <ArrowLeft :size="15" />
      <span>Back to Cover</span>
    </button>

    <div class="login-wrapper">
      <!-- Compact floating 3D crest above the login card -->
      <div class="mini-3d-crest">
        <VectorBrain3D theme="dark" height="145px" :node-count="6" />
      </div>

      <div class="login-card-wrap">
        <div class="login-card">
          <div class="login-brand">
            <div class="login-logo">
              <BookMarked :size="20" />
            </div>
            <div>
              <h1>Vector-Brain Notebook</h1>
              <p>{{ mode === 'signin' ? 'Sign in to open your study workspace' : 'Create your personal research notebook' }}</p>
            </div>
          </div>

          <div class="mode-tabs" role="tablist">
            <button
              type="button"
              role="tab"
              class="mode-tab"
              :class="{ active: mode === 'signin' }"
              @click="mode = 'signin'; errorMsg = ''"
            >
              Sign In
            </button>
            <button
              type="button"
              role="tab"
              class="mode-tab"
              :class="{ active: mode === 'signup' }"
              @click="mode = 'signup'; errorMsg = ''"
            >
              Create Account
            </button>
          </div>

          <form class="login-form" @submit.prevent="handleSubmit">
            <div v-if="mode === 'signup'" class="field-group">
              <label for="login-name">Full Name</label>
              <div class="input-wrap">
                <User :size="16" class="input-icon" />
                <input
                  id="login-name"
                  v-model="name"
                  type="text"
                  placeholder="Dr. Ada Lovelace"
                  autocomplete="name"
                />
              </div>
            </div>

            <div class="field-group">
              <label for="login-email">Email Address</label>
              <div class="input-wrap">
                <Mail :size="16" class="input-icon" />
                <input
                  id="login-email"
                  v-model="email"
                  type="email"
                  placeholder="you@university.edu"
                  autocomplete="email"
                />
              </div>
            </div>

            <div class="field-group">
              <label for="login-password">Password</label>
              <div class="input-wrap">
                <Lock :size="16" class="input-icon" />
                <input
                  id="login-password"
                  v-model="password"
                  :type="showPassword ? 'text' : 'password'"
                  placeholder="••••••••"
                  autocomplete="current-password"
                />
                <button
                  type="button"
                  class="eye-btn"
                  :aria-label="showPassword ? 'Hide password' : 'Show password'"
                  @click="showPassword = !showPassword"
                >
                  <EyeOff v-if="showPassword" :size="15" />
                  <Eye v-else :size="15" />
                </button>
              </div>
            </div>

            <p v-if="errorMsg" class="login-error">{{ errorMsg }}</p>

            <button type="submit" class="primary-btn">
              <span>{{ mode === 'signin' ? 'Enter Notebook' : 'Create Workspace' }}</span>
              <ArrowRight :size="16" />
            </button>
          </form>

          <div class="divider">
            <span>or</span>
          </div>

          <button type="button" class="demo-btn" @click="handleDemoLogin">
            <Sparkles :size="15" />
            <span>Continue as Demo Researcher</span>
          </button>

          <div class="system-footer">
            <span class="sys-badge" :class="health.database_connected ? 'ok' : 'off'">
              <Database :size="12" />
              {{ health.database_connected ? 'pgvector Connected' : 'Connecting DB...' }}
            </span>
            <span class="sys-badge" :class="health.groq_configured ? 'ok' : 'neutral'">
              <Cpu :size="12" />
              {{ health.groq_configured ? 'Groq Ready' : 'Groq Key Optional' }}
            </span>
            <span class="sys-badge ok">
              <CheckCircle2 :size="12" />
              Local Session
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  width: 100%;
  overflow-x: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 64px 20px 32px;
  background: radial-gradient(circle at 50% 10%, #1e1b4b 0%, #0f172a 55%, #050814 100%);
  color: #f8fafc;
}

.bg-canvas {
  position: fixed;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
  z-index: 0;
}

.bg-grid {
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(148, 163, 184, 0.14) 1px, transparent 1px);
  background-size: 26px 26px;
  mask-image: radial-gradient(circle at center, black 30%, transparent 85%);
}

.orb {
  position: absolute;
  border-radius: 999px;
  filter: blur(82px);
  opacity: 0.42;
  animation: floatOrb 16s ease-in-out infinite;
}

.orb-1 {
  width: 400px;
  height: 400px;
  top: -120px;
  right: -80px;
  background: radial-gradient(circle, #3b82f6, #1d4ed8);
}

.orb-2 {
  width: 380px;
  height: 380px;
  bottom: -130px;
  left: -80px;
  background: radial-gradient(circle, #8b5cf6, #4f46e5);
  animation-delay: -6s;
}

.orb-3 {
  width: 260px;
  height: 260px;
  top: 32%;
  left: 50%;
  transform: translateX(-50%);
  background: radial-gradient(circle, #06b6d4, #0284c7);
  opacity: 0.25;
  animation-delay: -10s;
}

.back-btn {
  position: fixed;
  top: 20px;
  left: 22px;
  z-index: 5;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: rgba(15, 23, 42, 0.65);
  backdrop-filter: blur(12px);
  color: #e2e8f0;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.16s ease;
}

.back-btn:hover {
  background: rgba(30, 41, 59, 0.9);
  border-color: rgba(96, 165, 250, 0.55);
  color: #ffffff;
  transform: translateX(-2px);
}

.login-wrapper {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 435px;
  display: flex;
  flex-direction: column;
  align-items: center;
  animation: fadeUp 0.5s ease-out both;
}

.mini-3d-crest {
  width: 240px;
  margin-bottom: -18px;
  z-index: 2;
  filter: drop-shadow(0 12px 24px rgba(56, 189, 248, 0.28));
}

.login-card-wrap {
  width: 100%;
  padding: 2px;
  border-radius: 22px;
  background: linear-gradient(135deg, rgba(96, 165, 250, 0.8), rgba(168, 85, 247, 0.6), rgba(34, 211, 238, 0.75));
  background-size: 220% 220%;
  animation: shimmerGrad 7s ease infinite;
  box-shadow: 0 32px 72px rgba(0, 0, 0, 0.48);
}

.login-card {
  width: 100%;
  padding: 30px 26px 22px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.97);
  color: var(--text-primary);
  backdrop-filter: blur(20px);
}

.login-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.login-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: 13px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.34);
}

.login-brand h1 {
  margin: 0;
  font-size: 1.18rem;
  font-weight: 800;
  color: var(--text-primary);
}

.login-brand p {
  margin: 2px 0 0;
  font-size: 0.79rem;
  color: var(--text-muted);
}

.mode-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  padding: 4px;
  border-radius: 11px;
  background: #f1f5f9;
  margin-bottom: 18px;
}

.mode-tab {
  border: none;
  background: transparent;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.18s ease;
}

.mode-tab.active {
  background: #ffffff;
  color: var(--brand-blue);
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.field-group {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-group label {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.input-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 12px;
  color: #94a3b8;
  pointer-events: none;
}

.input-wrap input {
  width: 100%;
  padding: 10px 36px 10px 38px;
  border-radius: 10px;
  border: 1px solid var(--border-strong);
  background: #f8fafc;
  font-size: 0.88rem;
  color: var(--text-primary);
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, background-color 0.15s ease;
}

.input-wrap input:focus {
  background: #ffffff;
  border-color: var(--brand-blue);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
}

.eye-btn {
  position: absolute;
  right: 8px;
  border: none;
  background: transparent;
  color: #94a3b8;
  padding: 4px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
}

.eye-btn:hover {
  color: var(--text-primary);
}

.login-error {
  margin: 0;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--danger-bg);
  color: var(--danger-red);
  font-size: 0.78rem;
  font-weight: 600;
}

.primary-btn {
  margin-top: 2px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  padding: 11px 16px;
  border: none;
  border-radius: 11px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  font-size: 0.9rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.3);
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.primary-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 12px 26px rgba(37, 99, 235, 0.4);
}

.divider {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 16px 0 12px;
  color: #94a3b8;
  font-size: 0.75rem;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--border-color);
}

.demo-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  width: 100%;
  padding: 10px 14px;
  border-radius: 11px;
  border: 1px solid var(--brand-blue-border);
  background: var(--brand-blue-soft);
  color: var(--brand-blue);
  font-size: 0.84rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.16s ease;
}

.demo-btn:hover {
  background: #dbeafe;
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.14);
}

.system-footer {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--border-color);
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: center;
}

.sys-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 600;
}

.sys-badge.ok {
  background: var(--success-bg);
  color: var(--success-green);
}

.sys-badge.off {
  background: var(--danger-bg);
  color: var(--danger-red);
}

.sys-badge.neutral {
  background: #f1f5f9;
  color: var(--text-secondary);
}
</style>
