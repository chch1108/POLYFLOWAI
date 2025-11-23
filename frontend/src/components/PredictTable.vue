<template>
  <div class="table-card">
    <div class="table-header">
      <h3>層別預測</h3>
      <p>依據後端隨層幾何特徵回傳的失敗機率，點擊列可取得細部建議與疊圖。</p>
    </div>
    <div class="table-wrapper">
      <table>
        <thead>
          <tr>
            <th>層</th>
            <th>檔名</th>
            <th>失敗概率</th>
            <th>不確定性</th>
            <th>狀態</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in displayRows"
            :key="row.sequence"
            :class="[{ active: isSelected(row) }, row.riskLevel]"
            @click="$emit('select', row)"
          >
            <td>{{ row.layer }}</td>
            <td>{{ row.filename }}</td>
            <td>{{ (row.prob * 100).toFixed(1) }}%</td>
            <td>{{ row.uncertainty }}</td>
            <td><span class="badge" :class="row.riskLevel">{{ labelMap[row.riskLevel] || '未知' }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script>
export default {
  props: {
    rows: {
      type: Array,
      default: () => []
    },
    selectedLayer: {
      type: [Number, String],
      default: null
    },
    selectedSequence: {
      type: [Number, String],
      default: null
    }
  },
  emits: ['select'],
  data () {
    return {
      labelMap: {
        high: '高風險',
        medium: '注意',
        low: '穩定'
      }
    }
  },
  computed: {
    displayRows () {
      return (this.rows || []).map((row, idx) => {
        const numericProb = typeof row.prob === 'number' ? row.prob : Number(row.prob) || 0
        const riskLevel = row.riskLevel || (numericProb >= 0.7 ? 'high' : numericProb >= 0.4 ? 'medium' : 'low')
        const uncertaintyValue = row.uncertainty ?? this.calcEntropy(numericProb)
        const sequence = row.sequence ?? idx + 1
        return {
          ...row,
          prob: numericProb,
          riskLevel,
          sequence,
          uncertainty: Number((uncertaintyValue || 0).toFixed(3))
        }
      })
    }
  },
  methods: {
    calcEntropy (prob) {
      const p = Math.min(Math.max(prob, 1e-6), 1 - 1e-6)
      return -(p * Math.log(p) + (1 - p) * Math.log(1 - p))
    },
    isSelected (row) {
      const key = this.selectedSequence ?? this.selectedLayer
      if (key === null || key === undefined) return false
      return (row.sequence ?? row.layer) === key
    }
  }
}
</script>

<style scoped>
.table-card {
  background: rgba(255, 255, 255, 0.85);
  border-radius: 24px;
  padding: 20px;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.6), 0 15px 30px rgba(15, 23, 42, 0.08);
}

.table-header h3 {
  margin: 0;
  color: #1f3b57;
}

.table-header p {
  margin: 6px 0 14px;
  color: #4a5568;
}

.table-wrapper {
  max-height: 320px;
  overflow: auto;
  border-radius: 18px;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: rgba(190, 230, 255, 0.4);
}

th,
td {
  text-align: left;
  padding: 12px 14px;
  font-size: 0.95rem;
}

tbody tr {
  cursor: pointer;
  transition: background 0.3s ease;
}

tbody tr:nth-child(even) {
  background: rgba(255, 255, 255, 0.8);
}

tbody tr:nth-child(odd) {
  background: rgba(255, 248, 222, 0.5);
}

tbody tr.active {
  box-shadow: inset 0 0 0 2px rgba(14, 116, 175, 0.3);
}

tbody tr.high:hover {
  background: rgba(248, 113, 113, 0.15);
}

tbody tr.medium:hover {
  background: rgba(251, 191, 36, 0.2);
}

tbody tr.low:hover {
  background: rgba(34, 197, 94, 0.15);
}

.badge {
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 0.85rem;
  font-weight: 600;
}

.badge.high {
  background: rgba(248, 113, 113, 0.2);
  color: #b91c1c;
}

.badge.medium {
  background: rgba(251, 191, 36, 0.2);
  color: #92400e;
}

.badge.low {
  background: rgba(34, 197, 94, 0.2);
  color: #166534;
}
</style>
