<template>
  <div class="app-shell">
    <section class="hero-card float">
      <div class="hero-text">
        <p class="eyebrow">PolyFlowAI Orchestrator</p>
        <h1>基於多代理自我強化架構之 DLP 樹脂回流智能分析與最佳化系統</h1>
        <p class="lede">
          從模型健康檢查、資料策展、批次推論，到風險熱圖、參數建議與修正版生成——
          所有後端 AI agent 的洞察都能即時呈現，讓製程工程師即刻洞察層別風險。
        </p>
        <div class="hero-actions">
          <button class="pill-btn" @click="checkHealth" :disabled="healthLoading">
            {{ healthLoading ? '檢查中...' : '檢查 API 狀態' }}
          </button>
          <button class="pill-btn ghost" @click="trainModel" :disabled="training">
            {{ training ? '訓練中...' : '重新訓練模型' }}
          </button>
        </div>
        <div class="status-pills">
          <span class="status-pill" :class="healthStatus?.ok ? 'ok' : ''">
            <strong>API</strong>
            <em>{{ healthStatus?.message || '尚未檢查' }}</em>
          </span>
          <span class="status-pill">
            <strong>模型</strong>
            <em>{{ trainStatus || '尚未訓練' }}</em>
          </span>
          <span class="status-pill" v-if="decoratedResults.length">
            <strong>高風險層</strong>
            <em>
              Layer {{ highestRisk?.layer }}
              · {{ highestRisk?.filename || '未知檔案' }}
              · {{ ((highestRisk?.prob || 0) * 100).toFixed(1) }}%
            </em>
          </span>
        </div>
      </div>
      <div class="hero-visual">
        <div class="orb orb-one"></div>
        <div class="orb orb-two"></div>
        <div class="orb orb-three"></div>
      </div>
    </section>

    <section class="panel-grid analytics-grid">
      <CoverageDashboard
        :points="coveragePoints"
        :summary="coverageSummary"
        :loading="coverageLoading"
        @refresh="loadCoverage"
      />
      <ActiveLearningPanel
        :candidates="activeCandidates"
        :loading="activeLoading"
        @refresh="loadActiveLearning"
      />
      <MetricsPanel
        :metrics="metricsData"
        :confusion="metricsConfusion"
        :loading="metricsLoading"
        @refresh="loadMetrics"
      />
    </section>

    <section class="panel-grid">
      <div class="panel wide fade-card">
        <h2>批次影像推論</h2>
        <p class="section-lede">上傳切層 ZIP，後端自動計算幾何特徵並回傳 LayerAI 預測。</p>
        <UploadPanel @predicted="handlePredicted" />
      </div>
      <div class="panel fade-card">
        <ManualPredictor @predicted="handleManualPrediction" :latest-prob="manualPrediction" />
      </div>
    </section>

    <section v-if="decoratedResults.length" class="results-section fade-card">
      <div class="insights-grid">
        <div class="insight-card" v-for="card in insightCards" :key="card.title">
          <p class="label">{{ card.title }}</p>
          <p class="value">{{ card.value }}</p>
          <small>{{ card.desc }}</small>
        </div>
      </div>
      <PredictTable
        :rows="decoratedResults"
        :selected-layer="selectedLayer"
        :selected-sequence="selectedSequence"
        @select="selectLayer"
      />
      <div class="result-detail-grid">
        <div class="panel fade-card mini-panel">
          <h3>風險熱圖</h3>
          <Heatmap :probs="probs" :positions="layerPositions" :labels="layerLabels" />
        </div>
        <div class="panel fade-card mini-panel advice-panel">
          <div class="advice-header">
            <div>
              <h3>Layer 建議</h3>
              <p class="section-lede small">點擊表格列即可更新疊圖與建議，動畫展現取得結果。</p>
            </div>
            <button class="pill-btn compact" v-if="selectedLayer" @click="refreshSelected">
              重新擷取
            </button>
          </div>
          <div class="selection-meta" v-if="selectedLayer">
            <p>層號：{{ selectedLayer }}</p>
            <p v-if="selectedFilename">檔案：{{ selectedFilename }}</p>
          </div>
          <div class="overlay-box" :class="{ loading: overlayLoading }">
            <div v-if="overlayLoading" class="skeleton shimmer"></div>
            <img v-else-if="overlayUrl" :src="overlayUrl" alt="overlay" />
            <p v-else class="muted">等待選擇層後顯示疊圖</p>
          </div>
          <div class="suggestion-box">
            <strong>建議內容</strong>
            <p v-if="suggestionLoading" class="muted">產生建議中...</p>
            <p v-else-if="suggestionText" class="suggestion-text">{{ suggestionText }}</p>
            <p v-else class="muted">尚未取得建議。</p>
          </div>
        </div>
      </div>
    </section>

    <section class="panel-grid">
      <SynthPreview @generated="handleSynthGenerated" />
      <FeedbackModal @submitted="handleFeedbackSubmitted" />
    </section>

    <div v-if="toastMessage" class="toast">{{ toastMessage }}</div>
  </div>
</template>

<script>
import axios from 'axios'
import UploadPanel from './components/UploadPanel.vue'
import PredictTable from './components/PredictTable.vue'
import Heatmap from './components/Heatmap.vue'
import ManualPredictor from './components/ManualPredictor.vue'
import CoverageDashboard from './components/CoverageDashboard.vue'
import ActiveLearningPanel from './components/ActiveLearningPanel.vue'
import SynthPreview from './components/SynthPreview.vue'
import FeedbackModal from './components/FeedbackModal.vue'
import MetricsPanel from './components/MetricsPanel.vue'

export default {
  components: { UploadPanel, PredictTable, Heatmap, ManualPredictor, CoverageDashboard, ActiveLearningPanel, SynthPreview, FeedbackModal, MetricsPanel },
  data () {
    return {
      healthStatus: null,
      healthLoading: false,
      trainStatus: null,
      training: false,
      decoratedResults: [],
      probs: [],
      layerPositions: [],
      layerLabels: [],
      selectedLayer: null,
      selectedSequence: null,
      selectedFilename: '',
      overlayUrl: '',
      overlayLoading: false,
      suggestionText: '',
      suggestionLoading: false,
      processParams: null,
      manualPrediction: null,
      coveragePoints: [],
      coverageSummary: null,
      coverageLoading: false,
      activeCandidates: [],
      activeLoading: false,
      metricsData: null,
      metricsConfusion: null,
      metricsLoading: false,
      toastMessage: '',
      toastTimer: null
    }
  },
  computed: {
    highestRisk () {
      if (!this.decoratedResults.length) return null
      return this.decoratedResults.reduce((max, cur) => (cur.prob > (max?.prob || 0) ? cur : max), this.decoratedResults[0])
    },
    insightCards () {
      if (!this.decoratedResults.length) {
        return [
          { title: '平均風險', value: '--', desc: '等待推論完成' },
          { title: '最大熵值', value: '--', desc: '尚無資料' },
          { title: '層數', value: '0', desc: '未載入' }
        ]
      }
      const avg = this.decoratedResults.reduce((sum, r) => sum + r.prob, 0) / this.decoratedResults.length
      const maxEntropy = this.decoratedResults.reduce((max, r) => Math.max(max, r.uncertainty), 0)
      return [
        { title: '平均風險', value: (avg * 100).toFixed(1) + '%', desc: '所有層的平均失敗概率' },
        { title: '最高熵', value: maxEntropy.toFixed(3), desc: '不確定性 (entropy)' },
        { title: '層數', value: String(this.decoratedResults.length), desc: '批次切層總數' }
      ]
    }
  },
  methods: {
    async checkHealth () {
      this.healthLoading = true
      try {
        const res = await axios.get('http://localhost:8000/api/health')
        this.healthStatus = { ok: true, message: res.data.status || '已連線' }
      } catch (error) {
        this.healthStatus = { ok: false, message: error.response?.data?.detail || '無法連線' }
      } finally {
        this.healthLoading = false
      }
    },
    async trainModel () {
      this.training = true
      try {
        const res = await axios.post('http://localhost:8000/api/train')
        this.trainStatus = res.data.status === 'trained' ? '完成訓練' : '回應異常'
      } catch (error) {
        this.trainStatus = '訓練失敗'
        console.error(error)
      } finally {
        this.training = false
      }
    },
    handlePredicted (payload) {
      this.processParams = payload.processParams || null
      const rows = payload.results || []
      this.decoratedResults = rows.map((r, idx) => {
        const prob = typeof r.prob === 'number' ? r.prob : Number(r.prob) || 0
        const riskLevel = prob >= 0.7 ? 'high' : prob >= 0.4 ? 'medium' : 'low'
        const uncertainty = this.calcEntropy(prob)
        const sequence = r.sequence ?? idx + 1
        return { ...r, prob, riskLevel, uncertainty, sequence }
      })
      this.probs = this.decoratedResults.map(r => r.prob)
      this.layerPositions = this.decoratedResults.map((r, idx) => r.sequence ?? idx + 1)
      this.layerLabels = this.decoratedResults.map(r => r.layer)
      if (this.decoratedResults.length) {
        this.selectLayer(this.decoratedResults[0])
      } else {
        this.selectedLayer = null
        this.selectedSequence = null
        this.selectedFilename = ''
        this.overlayUrl = ''
        this.suggestionText = ''
      }
    },
    handleManualPrediction (prob) {
      this.manualPrediction = prob
    },
    selectLayer (row) {
      if (!row) return
      this.selectedLayer = row.layer
      this.selectedSequence = row.sequence ?? row.layer
      this.selectedFilename = row.filename || ''
      this.overlayLoading = true
      this.overlayUrl = ''
      if (row.overlay) {
        this.overlayUrl = `data:image/png;base64,${row.overlay}`
        this.overlayLoading = false
      } else {
        this.fetchOverlay(this.selectedSequence)
      }
      this.fetchSuggestion(row.layer)
    },
    refreshSelected () {
      const activeKey = this.selectedSequence ?? this.selectedLayer
      const row = this.decoratedResults.find(r => (r.sequence ?? r.layer) === activeKey)
      if (row) {
        this.selectLayer(row)
      }
    },
    calcEntropy (p) {
      const wrapped = Math.min(Math.max(p, 1e-6), 1 - 1e-6)
      const value = -(wrapped * Math.log(wrapped) + (1 - wrapped) * Math.log(1 - wrapped))
      return Number(value.toFixed(3))
    },
    async fetchOverlay (sequence) {
      this.overlayLoading = true
      this.overlayUrl = ''
      try {
        const res = await axios.get(`http://localhost:8000/api/overlay/${sequence}`, { responseType: 'arraybuffer' })
        const base64 = btoa(
          new Uint8Array(res.data).reduce((data, byte) => data + String.fromCharCode(byte), '')
        )
        this.overlayUrl = `data:image/png;base64,${base64}`
      } catch (error) {
        console.error(error)
      } finally {
        this.overlayLoading = false
      }
    },
    async fetchSuggestion (layer) {
      this.suggestionLoading = true
      this.suggestionText = ''
      try {
        const combinedParams = {
          ...(this.processParams || {})
        }
        if (this.selectedFilename) {
          combinedParams.filename = this.selectedFilename
        }
        const payload = {
          layer,
          params: combinedParams
        }
        const res = await axios.post('http://localhost:8000/api/generate-suggestions', payload)
        this.suggestionText = res.data?.llm_text || '尚無建議'
      } catch (error) {
        console.error(error)
        this.suggestionText = '建議取得失敗，請稍後再試。'
      } finally {
        this.suggestionLoading = false
      }
    },
    async loadCoverage () {
      this.coverageLoading = true
      try {
        const res = await axios.get('http://localhost:8000/api/coverage-map')
        this.coveragePoints = res.data?.points || []
        this.coverageSummary = res.data?.summary || null
      } catch (error) {
        console.error(error)
      } finally {
        this.coverageLoading = false
      }
    },
    async loadActiveLearning () {
      this.activeLoading = true
      try {
        const res = await axios.get('http://localhost:8000/api/active-learning?limit=6')
        this.activeCandidates = res.data?.candidates || []
      } catch (error) {
        console.error(error)
      } finally {
        this.activeLoading = false
      }
    },
    async loadMetrics () {
      this.metricsLoading = true
      try {
        const res = await axios.get('http://localhost:8000/api/evaluation-metrics')
        this.metricsData = res.data?.metrics || null
        this.metricsConfusion = res.data?.confusion || null
      } catch (error) {
        console.error(error)
      } finally {
        this.metricsLoading = false
      }
    },
    handleSynthGenerated () {
      this.showToast('已生成修正版建議')
    },
    handleFeedbackSubmitted () {
      this.showToast('已記錄實驗回饋')
    },
    showToast (message) {
      this.toastMessage = message
      if (this.toastTimer) {
        clearTimeout(this.toastTimer)
      }
      this.toastTimer = setTimeout(() => {
        this.toastMessage = ''
        this.toastTimer = null
      }, 3200)
    }
  },
  mounted () {
    this.checkHealth()
    this.loadCoverage()
    this.loadActiveLearning()
    this.loadMetrics()
  },
  beforeUnmount () {
    if (this.toastTimer) {
      clearTimeout(this.toastTimer)
    }
  }
}
</script>

<style scoped>
:global(body) {
  font-family: 'Inter', 'Noto Sans TC', system-ui, -apple-system, BlinkMacSystemFont;
  background: linear-gradient(135deg, #e9f6ff 0%, #fff9df 100%);
  min-height: 100vh;
  margin: 0;
}

.app-shell {
  padding: 32px;
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.hero-card {
  background: rgba(255, 255, 255, 0.8);
  border-radius: 24px;
  padding: 32px;
  display: flex;
  justify-content: space-between;
  overflow: hidden;
  position: relative;
}

.float {
  animation: float 6s ease-in-out infinite;
}

.hero-text {
  max-width: 540px;
  z-index: 2;
}

.hero-visual {
  position: relative;
  width: 280px;
  height: 220px;
}

.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(0);
  opacity: 0.8;
  animation: pulse 6s ease-in-out infinite;
}

.orb-one {
  width: 240px;
  height: 240px;
  background: radial-gradient(circle, #bfe7ff 0%, #93c5fd 80%);
  top: -40px;
  right: 0;
}

.orb-two {
  width: 180px;
  height: 180px;
  background: radial-gradient(circle, #fff1b8 0%, #ffd97a 80%);
  bottom: 0;
  left: 20px;
  animation-delay: 1s;
}

.orb-three {
  width: 120px;
  height: 120px;
  background: radial-gradient(circle, #fff0d1 0%, #ffc661 90%);
  top: 40px;
  left: 100px;
  animation-delay: 2s;
}

.eyebrow {
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #4f6f96;
  font-size: 0.9rem;
  margin-bottom: 8px;
}

.hero-card h1 {
  font-size: clamp(1.9rem, 3vw, 2.6rem);
  margin: 0;
  color: #223a5e;
}

.lede {
  color: #4a5568;
  margin: 12px 0 24px;
  line-height: 1.6;
}

.hero-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

:global(.pill-btn) {
  border: none;
  border-radius: 999px;
  padding: 12px 24px;
  background: linear-gradient(120deg, #7ec9ff, #ffe69d);
  color: #063a64;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

:global(.pill-btn.ghost) {
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(14, 116, 175, 0.2);
}

:global(.pill-btn.compact) {
  padding: 8px 16px;
  font-size: 0.85rem;
}

:global(.pill-btn:disabled) {
  opacity: 0.6;
  cursor: not-allowed;
}

:global(.pill-btn:not(:disabled):hover) {
  transform: translateY(-2px);
  box-shadow: 0 10px 25px rgba(14, 116, 175, 0.2);
}

.status-pills {
  margin-top: 24px;
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.status-pill {
  background: rgba(255, 255, 255, 0.9);
  border-radius: 999px;
  padding: 10px 18px;
  display: inline-flex;
  gap: 8px;
  align-items: center;
  font-size: 0.9rem;
  color: #4a5568;
  border: 1px solid rgba(148, 163, 184, 0.4);
}

.status-pill.ok {
  border-color: rgba(34, 197, 94, 0.7);
}

.panel-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 24px;
}

.analytics-grid {
  align-items: stretch;
}

.panel {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 24px;
  padding: 24px;
  box-shadow: 0 18px 35px rgba(15, 23, 42, 0.08);
}

.panel.wide {
  grid-column: span 2;
}

.mini-panel {
  min-height: 320px;
}

.section-lede {
  margin-top: -8px;
  color: #586b8e;
}

.section-lede.small {
  margin-top: 4px;
  font-size: 0.85rem;
}

.fade-card {
  animation: fadeInUp 0.7s ease forwards;
}

.insights-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.insight-card {
  background: linear-gradient(120deg, rgba(177, 218, 255, 0.35), rgba(255, 243, 193, 0.6));
  border-radius: 20px;
  padding: 18px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.insight-card .label {
  text-transform: uppercase;
  color: #4f6f96;
  font-size: 0.8rem;
  letter-spacing: 0.05em;
}

.insight-card .value {
  font-size: 1.5rem;
  color: #1f3b57;
  margin: 8px 0;
}

.insight-card small {
  color: #4f6f96;
}

.results-section {
  padding: 24px;
}

.result-detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 24px;
  margin-top: 24px;
}

.selection-meta {
  background: rgba(255, 255, 255, 0.7);
  border-radius: 14px;
  padding: 12px 16px;
  border: 1px solid rgba(148, 163, 184, 0.25);
  margin: 12px 0;
  color: #1f3b57;
}

.selection-meta p {
  margin: 0;
  font-size: 0.9rem;
}

.selection-meta p + p {
  margin-top: 4px;
}

.overlay-box {
  height: 240px;
  background: rgba(233, 246, 255, 0.6);
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  position: relative;
}

.overlay-box img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.overlay-box.loading {
  background: rgba(255, 255, 255, 0.5);
}

.skeleton {
  width: 80%;
  height: 70%;
  border-radius: 16px;
  background: #e1ecf4;
}

.shimmer {
  animation: shimmer 1.4s linear infinite;
  background: linear-gradient(90deg, rgba(225, 236, 244, 0.7), rgba(255, 247, 217, 0.9), rgba(225, 236, 244, 0.7));
  background-size: 200% 100%;
}

.suggestion-box {
  margin-top: 18px;
  background: rgba(255, 255, 255, 0.7);
  border-radius: 18px;
  padding: 16px;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

.suggestion-text {
  white-space: pre-wrap;
  color: #1f3b57;
  line-height: 1.6;
}

.muted {
  color: #64748b;
  text-align: center;
}

.advice-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.toast {
  position: fixed;
  bottom: 24px;
  right: 24px;
  background: rgba(15, 118, 110, 0.9);
  color: white;
  padding: 12px 18px;
  border-radius: 999px;
  box-shadow: 0 10px 25px rgba(15, 23, 42, 0.2);
  animation: fadeInUp 0.4s ease;
}

@keyframes float {
  0% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-6px);
  }
  100% {
    transform: translateY(0);
  }
}

@keyframes pulse {
  0%,
  100% {
    transform: scale(1);
    opacity: 0.6;
  }
  50% {
    transform: scale(1.08);
    opacity: 0.9;
  }
}

@keyframes shimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 768px) {
  .hero-card {
    flex-direction: column;
    gap: 24px;
  }
  .panel.wide {
    grid-column: span 1;
  }
  .hero-visual {
    align-self: center;
  }
}
</style>
