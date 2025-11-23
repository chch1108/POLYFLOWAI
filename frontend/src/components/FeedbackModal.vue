<template>
  <div class="panel fade-card feedback-panel">
    <div class="panel-header">
      <div>
        <h2>實驗回饋紀錄</h2>
        <p class="section-lede small">記錄實驗結果，讓 Data Curator 自動更新資料庫。</p>
      </div>
    </div>
    <form @submit.prevent="submit">
      <div class="form-grid">
        <label>模型 ID
          <input type="text" v-model="form.model_id" required>
        </label>
        <label>檔名
          <input type="text" v-model="form.filename">
        </label>
        <label>層號
          <input type="number" v-model.number="form.layer">
        </label>
        <label>操作員
          <input type="text" v-model="form.operator">
        </label>
        <label>結果
          <select v-model.number="form.outcome" required>
            <option :value="0">成功 (0)</option>
            <option :value="1">失敗 (1)</option>
          </select>
        </label>
      </div>
      <label>備註 / 參數調整
        <textarea v-model="form.notes" rows="3" placeholder="可描述操作流程、異常狀況..."></textarea>
      </label>
      <button class="pill-btn" type="submit" :disabled="loading">
        {{ loading ? '送出中...' : '紀錄回饋' }}
      </button>
    </form>
    <p class="muted" v-if="message">{{ message }}</p>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  emits: ['submitted'],
  data () {
    return {
      loading: false,
      message: '',
      form: {
        model_id: 'rf-baseline',
        filename: '',
        layer: null,
        operator: '',
        outcome: 0,
        notes: ''
      }
    }
  },
  methods: {
    async submit () {
      this.loading = true
      this.message = ''
      try {
        const payload = {
          ...this.form,
          params: {}
        }
        const res = await axios.post('http://localhost:8000/api/feedback', payload)
        this.message = `已紀錄，共 ${res.data.total} 筆`
        this.$emit('submitted', res.data)
      } catch (error) {
        console.error(error)
        this.message = error.response?.data?.detail || error.message
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.feedback-panel {
  min-height: 360px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 12px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 0.9rem;
  color: #1f3b57;
}

input,
select,
textarea {
  border-radius: 12px;
  border: 1px solid rgba(148, 163, 184, 0.4);
  padding: 10px 12px;
  font-size: 0.95rem;
}

.section-lede.small {
  margin-top: 4px;
  color: #4a5568;
  font-size: 0.85rem;
}
</style>
