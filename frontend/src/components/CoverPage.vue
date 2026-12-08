<script setup>
import {
  BookMarked,
  Sparkles,
  FileText,
  Database,
  Zap,
  ArrowRight,
  Cpu,
  Orbit,
  Layers,
  LogIn,
} from 'lucide-vue-next'
import VectorBrain3D from './VectorBrain3D.vue'

defineProps({
  health: {
    type: Object,
    default: () => ({
      database_connected: false,
      groq_configured: false,
      groq_model: '',
    }),
  },
})

const emit = defineEmits(['go-login', 'demo-login'])
</script>

<template>
  <div class="cover-page">
    <!-- Animated ambient floating background -->
    <div class="bg-canvas" aria-hidden="true">
      <div class="bg-grid"></div>
      <div class="orb orb-1"></div>
      <div class="orb orb-2"></div>
      <div class="orb orb-3"></div>
      <div class="stars-layer">
        <span class="sparkle s1"></span>
        <span class="sparkle s2"></span>
        <span class="sparkle s3"></span>
        <span class="sparkle s4"></span>
        <span class="sparkle s5"></span>
        <span class="sparkle s6"></span>
      </div>
    </div>

    <div class="cover-shell">
      <!-- Top Navbar -->
      <header class="cover-nav">
        <div class="nav-brand">
          <div class="nav-logo">
            <BookMarked :size="18" />
          </div>
          <div>
            <span class="nav-title">Vector-Brain Notebook</span>
            <span class="nav-tag">LITE</span>
          </div>
        </div>

        <div class="nav-actions">
          <span class="nav-status" :class="health.database_connected ? 'ok' : 'off'">
            <Database :size="12" />
            {{ health.database_connected ? 'pgvector Ready' : 'DB Connecting' }}
          </span>
          <span class="nav-status" :class="health.groq_configured ? 'ok' : 'neutral'">
            <Cpu :size="12" />
            {{ health.groq_configured ? 'Groq Ready' : 'Groq Optional' }}
          </span>
          <button type="button" class="nav-signin-btn" @click="emit('go-login', 'signin')">
            <LogIn :size="14" />
            <span>Sign In</span>
          </button>
          <button type="button" class="nav-cta-btn" @click="emit('go-login', 'signup')">
            <span>Get Started</span>
            <ArrowRight :size="14" />
          </button>
        </div>
      </header>

      <!-- Main Hero Grid -->
      <main class="hero-grid">
        <section class="hero-copy">
          <div class="hero-badge">
            <span class="badge-dot"></span>
            <span>MULTI-DOCUMENT RESEARCH AI • 3D VECTOR-BRAIN</span>
          </div>

          <h1 class="hero-title">
            Your Second Brain for
            <span class="gradient-text">Multi-PDF Research</span>
          </h1>

          <p class="hero-subtitle">
            Upload multiple textbooks, papers, and study notes. Parse every page with
            <strong>Docling</strong>, index <strong>384-dim semantic vectors</strong> in
            <strong>PostgreSQL pgvector</strong>, and stream cited answers across all your
            documents with <strong>Groq</strong>.
          </p>

          <div class="hero-cta-row">
            <button type="button" class="cta-primary" @click="emit('go-login', 'signin')">
              <span>Sign In to Workspace</span>
              <ArrowRight :size="17" />
            </button>
            <button type="button" class="cta-secondary" @click="emit('demo-login')">
              <Sparkles :size="16" />
              <span>Launch Demo</span>
            </button>
          </div>

          <div class="stack-row">
            <span class="stack-chip">Vue.js 3</span>
            <span class="stack-chip">Three.js 3D</span>
            <span class="stack-chip">FastAPI</span>
            <span class="stack-chip">Docling + OCR</span>
            <span class="stack-chip">pgvector 384-dim</span>
            <span class="stack-chip">Groq API</span>
          </div>
        </section>

        <!-- Full Interactive 3D Model Showcase -->
        <section class="hero-visual">
          <div class="stage-3d">
            <div class="stage-glow" aria-hidden="true"></div>

            <VectorBrain3D theme="dark" height="390px" :node-count="8" />

            <div class="hud-card hud-top-left">
              <div class="fc-icon pdf">
                <FileText :size="15" />
              </div>
              <div class="fc-body">
                <div class="fc-title">Physics_Textbook.pdf</div>
                <div class="fc-sub">245 pages • 384-dim indexed</div>
              </div>
            </div>

            <div class="hud-card hud-top-right">
              <div class="fc-icon speed">
                <Zap :size="14" />
              </div>
              <div class="fc-body">
                <div class="fc-title">Groq Streaming</div>
                <div class="fc-sub">HNSW Cosine &lt; 1s</div>
              </div>
            </div>

            <div class="hud-card hud-bottom-left">
              <div class="fc-icon cite">
                <Sparkles :size="14" />
              </div>
              <div class="fc-body">
                <div class="fc-title">Source: Chemistry_Basics.pdf, p. 18</div>
                <div class="fc-sub">Cosine similarity: 0.942</div>
              </div>
            </div>

            <div class="drag-hint">
              <Orbit :size="13" />
              <span>Interactive 3D Core • Drag to rotate</span>
            </div>
          </div>
        </section>
      </main>

      <!-- Bottom Floating Feature Strip -->
      <section class="feature-strip">
        <div class="feature-card f1">
          <div class="feat-icon blue">
            <Layers :size="18" />
          </div>
          <div>
            <h3>Multi-PDF Docling + OCR</h3>
            <p>Extract clean Markdown &amp; page numbers from digital or scanned study PDFs.</p>
          </div>
        </div>

        <div class="feature-card f2">
          <div class="feat-icon indigo">
            <Database :size="18" />
          </div>
          <div>
            <h3>384-dim pgvector Search</h3>
            <p>Cosine similarity across all uploaded documents with HNSW indexing.</p>
          </div>
        </div>

        <div class="feature-card f3">
          <div class="feat-icon cyan">
            <Zap :size="18" />
          </div>
          <div>
            <h3>Cited Streaming Answers</h3>
            <p>Groq token-by-token streaming with clickable page-level source chips.</p>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.cover-page {
  position: relative;
  min-height: 100vh;
  width: 100%;
  overflow-x: hidden;
  display: flex;
  justify-content: center;
  background: radial-gradient(circle at 18% 12%, #172554 0%, #0f172a 52%, #050814 100%);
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
  background-image: radial-gradient(rgba(148, 163, 184, 0.16) 1px, transparent 1px);
  background-size: 28px 28px;
  mask-image: radial-gradient(circle at center, black 35%, transparent 90%);
}

.orb {
  position: absolute;
  border-radius: 999px;
  filter: blur(80px);
  opacity: 0.45;
  animation: floatOrb 15s ease-in-out infinite;
}

.orb-1 {
  width: 480px;
  height: 480px;
  top: -140px;
  left: -100px;
  background: radial-gradient(circle, #3b82f6, #1d4ed8);
}

.orb-2 {
  width: 440px;
  height: 440px;
  bottom: -150px;
  right: -80px;
  background: radial-gradient(circle, #8b5cf6, #4f46e5);
  animation-delay: -5s;
  animation-duration: 19s;
}

.orb-3 {
  width: 320px;
  height: 320px;
  top: 40%;
  left: 44%;
  background: radial-gradient(circle, #06b6d4, #0284c7);
  opacity: 0.25;
  animation-delay: -9s;
  animation-duration: 21s;
}

.sparkle {
  position: absolute;
  width: 4px;
  height: 4px;
  border-radius: 999px;
  background: #93c5fd;
  box-shadow: 0 0 12px #38bdf8;
  animation: floatSlow 5s ease-in-out infinite, pulseSoft 3s ease-in-out infinite;
}

.s1 { top: 14%; left: 10%; }
.s2 { top: 26%; left: 48%; animation-delay: -1.4s; background: #a5b4fc; }
.s3 { top: 72%; left: 16%; animation-delay: -2.6s; }
.s4 { top: 82%; left: 54%; animation-delay: -0.9s; background: #67e8f9; }
.s5 { top: 20%; right: 12%; animation-delay: -3.2s; }
.s6 { top: 68%; right: 8%; animation-delay: -1.9s; background: #c4b5fd; }

.cover-shell {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 1240px;
  padding: 20px 26px 28px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 28px;
  animation: fadeUp 0.55s ease-out both;
}

/* Top Navbar */
.cover-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 16px;
  border-radius: 16px;
  background: rgba(15, 23, 42, 0.58);
  border: 1px solid rgba(148, 163, 184, 0.2);
  backdrop-filter: blur(14px);
}

.nav-brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.nav-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(135deg, var(--brand-blue) 0%, var(--brand-indigo) 100%);
  color: #ffffff;
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.36);
}

.nav-title {
  font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
  font-weight: 800;
  font-size: 0.98rem;
  color: #ffffff;
  margin-right: 7px;
}

.nav-tag {
  padding: 2px 7px;
  border-radius: 999px;
  background: rgba(56, 189, 248, 0.16);
  border: 1px solid rgba(56, 189, 248, 0.35);
  color: #7dd3fc;
  font-size: 0.65rem;
  font-weight: 800;
  letter-spacing: 0.06em;
  vertical-align: middle;
}

.nav-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.nav-status {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 600;
}

.nav-status.ok {
  background: rgba(34, 197, 94, 0.16);
  border: 1px solid rgba(34, 197, 94, 0.32);
  color: #86efac;
}

.nav-status.off {
  background: rgba(239, 68, 68, 0.16);
  border: 1px solid rgba(239, 68, 68, 0.32);
  color: #fca5a5;
}

.nav-status.neutral {
  background: rgba(148, 163, 184, 0.16);
  border: 1px solid rgba(148, 163, 184, 0.25);
  color: #cbd5e1;
}

.nav-signin-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.3);
  background: rgba(255, 255, 255, 0.06);
  color: #f8fafc;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.16s ease;
}

.nav-signin-btn:hover {
  background: rgba(255, 255, 255, 0.14);
  border-color: rgba(148, 163, 184, 0.55);
}

.nav-cta-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 15px;
  border-radius: 10px;
  border: none;
  background: linear-gradient(135deg, #2563eb 0%, #4f46e5 100%);
  color: #ffffff;
  font-size: 0.82rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.35);
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.nav-cta-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 22px rgba(37, 99, 235, 0.45);
}

/* Main Hero Grid */
.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr);
  gap: 40px;
  align-items: center;
  flex: 1;
}

.hero-copy {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  align-self: flex-start;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(59, 130, 246, 0.16);
  border: 1px solid rgba(96, 165, 250, 0.36);
  color: #bfdbfe;
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  box-shadow: 0 0 20px rgba(56, 189, 248, 0.16);
}

.badge-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: #38bdf8;
  box-shadow: 0 0 12px #38bdf8;
  animation: pulseSoft 2s ease-in-out infinite;
}

.hero-title {
  margin: 0;
  font-size: clamp(2.25rem, 4.2vw, 3.55rem);
  font-weight: 800;
  line-height: 1.08;
  letter-spacing: -0.03em;
  color: #ffffff;
}

.gradient-text {
  display: block;
  background: linear-gradient(120deg, #60a5fa 0%, #38bdf8 40%, #c084fc 80%, #60a5fa 100%);
  background-size: 220% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: shimmerGrad 6s linear infinite;
}

.hero-subtitle {
  margin: 0;
  max-width: 540px;
  font-size: 1rem;
  line-height: 1.66;
  color: #cbd5e1;
}

.hero-subtitle strong {
  color: #ffffff;
  font-weight: 600;
}

.hero-cta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 4px;
}

.cta-primary {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 13px 24px;
  border: none;
  border-radius: 13px;
  background: linear-gradient(135deg, #2563eb 0%, #4f46e5 100%);
  color: #ffffff;
  font-size: 0.94rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 12px 28px rgba(37, 99, 235, 0.38);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.cta-primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 16px 34px rgba(37, 99, 235, 0.48);
}

.cta-secondary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 13px 20px;
  border-radius: 13px;
  border: 1px solid rgba(96, 165, 250, 0.4);
  background: rgba(59, 130, 246, 0.14);
  color: #dbeafe;
  font-size: 0.92rem;
  font-weight: 700;
  cursor: pointer;
  backdrop-filter: blur(10px);
  transition: all 0.18s ease;
}

.cta-secondary:hover {
  background: rgba(59, 130, 246, 0.26);
  transform: translateY(-2px);
}

.stack-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 6px;
}

.stack-chip {
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 600;
  color: #cbd5e1;
  background: rgba(15, 23, 42, 0.62);
  border: 1px solid rgba(148, 163, 184, 0.24);
  transition: transform 0.18s ease, border-color 0.18s ease, color 0.18s ease;
}

.stack-chip:hover {
  transform: translateY(-2px);
  border-color: rgba(96, 165, 250, 0.55);
  color: #ffffff;
}

/* 3D Showcase Stage */
.stage-3d {
  position: relative;
  border-radius: 26px;
  background: radial-gradient(circle at center, rgba(37, 99, 235, 0.18) 0%, rgba(15, 23, 42, 0.52) 72%);
  border: 1px solid rgba(148, 163, 184, 0.24);
  backdrop-filter: blur(14px);
  overflow: hidden;
  box-shadow: 0 28px 64px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.12);
}

.stage-glow {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 50% 50%, rgba(56, 189, 248, 0.2), transparent 60%);
  pointer-events: none;
}

.hud-card {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 9px 13px;
  border-radius: 13px;
  background: rgba(15, 23, 42, 0.76);
  border: 1px solid rgba(148, 163, 184, 0.28);
  backdrop-filter: blur(12px);
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
  pointer-events: none;
  z-index: 2;
}

.hud-top-left {
  top: 16px;
  left: 16px;
  animation: floatSlow 5.2s ease-in-out infinite;
}

.hud-top-right {
  top: 16px;
  right: 16px;
  animation: floatMedium 6s ease-in-out infinite;
  animation-delay: -1.6s;
}

.hud-bottom-left {
  bottom: 16px;
  left: 16px;
  animation: floatSlow 6.6s ease-in-out infinite;
  animation-delay: -2.8s;
}

.drag-hint {
  position: absolute;
  bottom: 16px;
  right: 16px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 11px;
  border-radius: 999px;
  background: rgba(30, 41, 59, 0.76);
  border: 1px solid rgba(96, 165, 250, 0.32);
  color: #bae6fd;
  font-size: 0.7rem;
  font-weight: 600;
  pointer-events: none;
  z-index: 2;
}

.fc-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border-radius: 8px;
  flex-shrink: 0;
}

.fc-icon.pdf { background: rgba(239, 68, 68, 0.22); color: #fca5a5; }
.fc-icon.cite { background: rgba(59, 130, 246, 0.25); color: #93c5fd; }
.fc-icon.speed { background: rgba(16, 185, 129, 0.22); color: #6ee7b7; }

.fc-title {
  font-size: 0.77rem;
  font-weight: 700;
  color: #f8fafc;
}

.fc-sub {
  font-size: 0.69rem;
  color: #94a3b8;
  margin-top: 2px;
}

/* Bottom Feature Strip */
.feature-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.feature-card {
  display: flex;
  align-items: flex-start;
  gap: 13px;
  padding: 16px 18px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.055);
  border: 1px solid rgba(148, 163, 184, 0.18);
  backdrop-filter: blur(12px);
  transition: transform 0.22s ease, border-color 0.22s ease, background-color 0.22s ease;
}

.feature-card:hover {
  transform: translateY(-4px);
  border-color: rgba(96, 165, 250, 0.45);
  background: rgba(255, 255, 255, 0.09);
}

.feat-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border-radius: 11px;
  flex-shrink: 0;
}

.feat-icon.blue { background: rgba(59, 130, 246, 0.22); color: #93c5fd; }
.feat-icon.indigo { background: rgba(99, 102, 241, 0.22); color: #c7d2fe; }
.feat-icon.cyan { background: rgba(6, 182, 212, 0.22); color: #67e8f9; }

.feature-card h3 {
  margin: 0 0 4px;
  font-size: 0.9rem;
  font-weight: 700;
  color: #ffffff;
}

.feature-card p {
  margin: 0;
  font-size: 0.78rem;
  line-height: 1.5;
  color: #94a3b8;
}

@media (max-width: 960px) {
  .nav-status {
    display: none;
  }

  .hero-grid {
    grid-template-columns: 1fr;
    gap: 28px;
  }

  .hud-top-right,
  .hud-bottom-left {
    display: none;
  }

  .feature-strip {
    grid-template-columns: 1fr;
  }
}
</style>
