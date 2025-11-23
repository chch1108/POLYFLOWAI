<template>
  <div class="panel fade-card active-panel">
    <div class="panel-header">
      <div>
        <h2>Active Learning 推薦</h2>
        <p class="section-lede small">根據熵值與成本估算，挑出最有資訊量的實驗。</p>
      </div>
      <button class="pill-btn compact" @click="$emit('refresh')" :disabled="loading">
        {{ loading ? '載入中...' : '更新' }}
      </button>
    </div>
    <div v-if="loading" class="muted">搜尋最有價值的候選實驗...</div>
    <div v-else-if="!candidates.length" class="muted">暫無建議，請先上傳資料或訓練模型。</div>
    <div class="candidate-list" v-else>
      <article class="candidate-card" v-for="item in candidates" :key="item.id">
        <header>
          <strong>#{{ item.id }}</strong>
          <span class="badge">{{ strategyLabel(item.strategy) }}</span>
        </header>
        <p class="metric">
          失敗概率 <strong>{{ (item.prob * 100).toFixed(1) }}%</strong>
          · 不確定性 <strong>{{ item.uncertainty.toFixed(3) }}</strong>
        </p>
        <p class="metric">
          成本 <strong>{{ item.cost.toFixed(2) }}</strong>
          · 凈資訊比 <strong>{{ item.expected_gain.toFixed(3) }}</strong>
        </p>
        <div class="param-grid">
          <span v-for="(value, key) in truncatedParams(item.params)" :key="key">
            {{ key }}: {{ value }}
          </span>
        </div>
      </article>
    </div>
  </div>
</template>

<script>
export default {
  props: {
    candidates: {
      type: Array,
      default: () => []
    },
    loading: {
      type: Boolean,
      default: false
    }
  },
  methods: {
    strategyLabel (strategy) {
      const map = {
        uncertainty: 'Entropy',
        margin: 'Margin',
        'expected-change': 'Expected Δ'
      }
      return map[strategy] || strategy
    },
    truncatedParams (params = {}) {
      const entries = Object.entries(params).slice(0, 4)
      return Object.fromEntries(entries.map(([k, v]) => [k, Number(v).toFixed(1)]))
    }
  }
}
</script>

<style scoped>
.active-panel {
  min-height: 360px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
}

.panel-header button {
  white-space: nowrap;
}

.candidate-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 320px;
  overflow: auto;
  padding-right: 6px;
}

.candidate-card {
  background: rgba(255, 255, 255, 0.85);
  border-radius: 16px;
  padding: 12px 14px;
  border: 1px solid rgba(148, 163, 184, 0.3);
}

.candidate-card header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.badge {
  background: rgba(190, 230, 255, 0.7);
  border-radius: 999px;
  padding: 2px 10px;
  font-size: 0.8rem;
  color: #1d4e89;
}

.metric {
  margin: 4px 0;
  color: #1f3b57;
}

.param-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
  font-size: 0.85rem;
  color: #475569;
}

.section-lede.small {
  margin-top: 4px;
  color: #4a5568;
  font-size: 0.85rem;
}
</style>
