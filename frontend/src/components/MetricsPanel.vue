<template>
  <div class="panel fade-card metrics-panel">
    <div class="panel-header">
      <div>
        <h2>模型評估</h2>
        <p class="section-lede small">即時計算 ROC、AP、校準與混淆矩陣。</p>
      </div>
      <button class="pill-btn compact" @click="$emit('refresh')" :disabled="loading">
        {{ loading ? '計算中...' : '重新整理' }}
      </button>
    </div>
    <div v-if="loading" class="muted">計算中...</div>
    <div v-else-if="!metrics" class="muted">資料不足，無法計算。</div>
    <div v-else class="metrics-grid">
      <div class="metric-card" v-for="item in metricList" :key="item.label">
        <p class="label">{{ item.label }}</p>
        <p class="value">{{ formatValue(item.value) }}</p>
      </div>
    </div>
    <div v-if="confusion" class="confusion-grid">
      <div>
        <strong>TP</strong>
        <span>{{ confusion.tp }}</span>
      </div>
      <div>
        <strong>FP</strong>
        <span>{{ confusion.fp }}</span>
      </div>
      <div>
        <strong>FN</strong>
        <span>{{ confusion.fn }}</span>
      </div>
      <div>
        <strong>TN</strong>
        <span>{{ confusion.tn }}</span>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  props: {
    metrics: {
      type: Object,
      default: null
    },
    confusion: {
      type: Object,
      default: null
    },
    loading: {
      type: Boolean,
      default: false
    }
  },
  computed: {
    metricList () {
      if (!this.metrics) return []
      return [
        { label: 'ROC AUC', value: this.metrics.roc_auc },
        { label: 'Avg Precision', value: this.metrics.avg_precision },
        { label: 'Accuracy', value: this.metrics.accuracy },
        { label: 'F1 Score', value: this.metrics.f1 },
        { label: 'Brier Score', value: this.metrics.brier },
        { label: 'ECE', value: this.metrics.ece },
        { label: 'Positive Rate', value: this.metrics.positive_rate }
      ]
    }
  },
  methods: {
    formatValue (val) {
      if (val === null || val === undefined) return '--'
      if (typeof val === 'number') {
        return val.toFixed(val < 1 ? 3 : 2)
      }
      return val
    }
  }
}
</script>

<style scoped>
.metrics-panel {
  min-height: 320px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.panel-header .section-lede.small {
  margin-top: 4px;
  color: #4a5568;
  font-size: 0.85rem;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px;
}

.metric-card {
  background: rgba(255, 255, 255, 0.85);
  border-radius: 16px;
  padding: 12px;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

.metric-card .label {
  text-transform: uppercase;
  font-size: 0.75rem;
  color: #4f6f96;
}

.metric-card .value {
  font-size: 1.4rem;
  color: #1f3b57;
  margin: 4px 0 0;
}

.confusion-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(50px, 1fr));
  gap: 12px;
  margin-top: 8px;
}

.confusion-grid div {
  text-align: center;
  background: rgba(190, 230, 255, 0.4);
  border-radius: 12px;
  padding: 8px;
}
</style>
