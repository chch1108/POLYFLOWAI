<template>
  <div class="panel fade-card coverage-panel">
    <div class="panel-header">
      <div>
        <h2>資料覆蓋地圖</h2>
        <p class="section-lede small">PCA 降維後的樣本分布，可快速找出稀疏區域。</p>
      </div>
      <button class="pill-btn compact" @click="$emit('refresh')" :disabled="loading">
        {{ loading ? '更新中...' : '刷新' }}
      </button>
    </div>
    <div v-if="loading" class="muted">載入覆蓋狀態...</div>
    <div v-else-if="!points.length" class="muted">尚未匯入資料</div>
    <div v-else ref="chart" class="coverage-chart"></div>
    <div class="summary-grid" v-if="summary?.clusters?.length">
      <div class="summary-card" v-for="cluster in summary.clusters" :key="cluster.cluster">
        <p class="label">Cluster {{ cluster.cluster }}</p>
        <p class="value">{{ cluster.count }} 筆</p>
        <p class="coverage" :class="cluster.coverage">{{ cluster.coverage === 'dense' ? '覆蓋良好' : '稀疏待補' }}</p>
        <small>Fail Ratio: {{ (cluster.fail_ratio * 100).toFixed(1) }}%</small>
      </div>
    </div>
    <p class="section-lede small" v-if="summary?.recommendation">{{ summary.recommendation }}</p>
  </div>
</template>

<script>
import Plotly from 'plotly.js-dist-min'

export default {
  props: {
    points: {
      type: Array,
      default: () => []
    },
    summary: {
      type: Object,
      default: () => null
    },
    loading: {
      type: Boolean,
      default: false
    }
  },
  mounted () {
    this.draw()
  },
  watch: {
    points: {
      deep: true,
      handler () {
        this.draw()
      }
    }
  },
  methods: {
    draw () {
      if (!this.$refs.chart || !this.points.length) return
      const grouped = {}
      this.points.forEach(pt => {
        if (!grouped[pt.cluster]) {
          grouped[pt.cluster] = { x: [], y: [], text: [], colors: pt.cluster }
        }
        grouped[pt.cluster].x.push(pt.x)
        grouped[pt.cluster].y.push(pt.y)
        grouped[pt.cluster].text.push(`Layer ${pt.layer} · Label ${pt.label}`)
      })
      const traces = Object.keys(grouped).map(clusterId => ({
        x: grouped[clusterId].x,
        y: grouped[clusterId].y,
        text: grouped[clusterId].text,
        mode: 'markers',
        type: 'scatter',
        name: `Cluster ${clusterId}`,
        marker: {
          size: 10,
          opacity: 0.8
        }
      }))
      const layout = {
        margin: { t: 10, r: 10, l: 30, b: 30 },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        xaxis: { title: 'Component 1' },
        yaxis: { title: 'Component 2' },
        legend: { orientation: 'h' },
        height: 320
      }
      Plotly.react(this.$refs.chart, traces, layout, { displayModeBar: false, responsive: true })
    }
  }
}
</script>

<style scoped>
.coverage-panel {
  min-height: 400px;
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

.coverage-chart {
  width: 100%;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 12px;
}

.summary-card {
  background: rgba(255, 255, 255, 0.8);
  border-radius: 16px;
  padding: 12px;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

.summary-card .label {
  font-size: 0.8rem;
  text-transform: uppercase;
  color: #4f6f96;
}

.summary-card .value {
  font-size: 1.3rem;
  margin: 4px 0;
  color: #1f3b57;
}

.summary-card .coverage {
  font-weight: 600;
}

.summary-card .coverage.dense {
  color: #15803d;
}

.summary-card .coverage.sparse {
  color: #b45309;
}

.section-lede.small {
  margin-top: 4px;
  color: #4a5568;
  font-size: 0.85rem;
}
</style>
