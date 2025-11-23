<template>
  <div class="manual-panel">
    <div class="manual-header">
      <h2>即時參數推論</h2>
      <p class="section-lede small">輸入單筆製程參數後直接觸發 /predict-samples，取得 AI 評分。</p>
    </div>
    <div class="field-grid">
      <label v-for="field in fields" :key="field.key">
        <span>{{ field.label }}</span>
        <input
          type="number"
          :step="field.step || 1"
          v-model.number="form[field.key]"
        />
      </label>
    </div>
    <button class="primary-btn" @click="runPrediction" :disabled="loading">
      {{ loading ? '預測中...' : '立即計算' }}
    </button>
    <div class="result-card" v-if="prob !== null">
      <p>預測失敗概率</p>
      <div class="progress">
        <div class="bar" :style="{ width: (prob * 100).toFixed(1) + '%' }"></div>
      </div>
      <strong>{{ (prob * 100).toFixed(1) }}%</strong>
    </div>
    <p v-else class="hint">尚未進行推論。</p>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  emits: ['predicted'],
  props: {
    latestProb: {
      type: Number,
      default: null
    }
  },
  data () {
    return {
      loading: false,
      prob: this.latestProb,
      fields: [
        { key: 'viscosity', label: '材料黏度 (cps)' },
        { key: 'lift_height', label: '抬升高度 (μm)' },
        { key: 'lift_speed', label: '抬升速度 (μm/s)' },
        { key: 'wait_time', label: '等待時間 (s)', step: 0.1 },
        { key: 'down_speed', label: '下降速度 (μm/s)' },
        { key: 'area', label: '面積 (mm²)' },
        { key: 'perimeter', label: '周長 (mm)' },
        { key: 'hydraulic', label: '水力直徑 (mm)' }
      ],
      form: {
        viscosity: 150,
        lift_height: 1500,
        lift_speed: 700,
        wait_time: 0.5,
        down_speed: 4000,
        area: 2000,
        perimeter: 400,
        hydraulic: 10
      }
    }
  },
  watch: {
    latestProb (value) {
      this.prob = value
    }
  },
  methods: {
    async runPrediction () {
      this.loading = true
      try {
        const sample = {
          '材料黏度 (cps)': this.form.viscosity,
          '抬升高度(μm)': this.form.lift_height,
          '抬升速度(μm/s)': this.form.lift_speed,
          '等待時間(s)': this.form.wait_time,
          '下降速度((μm)/s)': this.form.down_speed,
          '面積(mm?)': this.form.area,
          '周長(mm)': this.form.perimeter,
          '水力直徑(mm)': this.form.hydraulic
        }
        const res = await axios.post('http://localhost:8000/api/predict-samples', { samples: [sample] })
        this.prob = res.data?.probs?.[0] ?? null
        this.$emit('predicted', this.prob)
      } catch (error) {
        console.error(error)
        const detail = error.response?.data?.detail
        const message = typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : error.message
        alert('推論失敗：' + message)
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.manual-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.manual-header h2 {
  margin: 0;
  color: #1f3b57;
}

.manual-header .section-lede {
  margin: 6px 0 0;
  color: #4a5568;
  font-size: 0.85rem;
}

.field-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px;
}

.field-grid label {
  color: #4f6f96;
  font-size: 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-grid input {
  border-radius: 12px;
  border: 1px solid rgba(148, 163, 184, 0.4);
  padding: 10px 12px;
  font-size: 0.9rem;
}

.primary-btn {
  align-self: flex-start;
  background: linear-gradient(120deg, #7ec9ff, #ffe69d);
  border: none;
  border-radius: 999px;
  padding: 10px 24px;
  font-weight: 600;
  color: #063a64;
  cursor: pointer;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.primary-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.primary-btn:not(:disabled):hover {
  transform: translateY(-2px);
  box-shadow: 0 12px 30px rgba(14, 116, 175, 0.3);
}

.result-card {
  background: rgba(233, 246, 255, 0.6);
  border-radius: 16px;
  padding: 16px;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

.progress {
  background: rgba(255, 255, 255, 0.7);
  border-radius: 999px;
  height: 12px;
  overflow: hidden;
  margin: 8px 0;
}

.bar {
  height: 100%;
  background: linear-gradient(120deg, #7ec9ff, #ffe69d);
  transition: width 0.5s ease;
}

.hint {
  color: #94a3b8;
  font-size: 0.9rem;
}
</style>
