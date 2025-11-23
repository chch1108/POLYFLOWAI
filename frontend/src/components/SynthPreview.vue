<template>
  <div class="panel fade-card synth-panel">
    <div class="panel-header">
      <div>
        <h2>修正版生成</h2>
        <p class="section-lede small">上傳單張切層影像，使用啟發式幾何修補模擬修正效果。</p>
      </div>
    </div>
    <label class="dropzone" @dragover.prevent @drop.prevent="onDrop">
      <input type="file" accept=".png,.jpg,.jpeg,.bmp" hidden @change="onFileChange">
      <div>
        <p v-if="fileName">{{ fileName }}</p>
        <p v-else>點擊或拖曳影像檔</p>
        <small>支援 PNG / JPG，僅用於本地推論。</small>
      </div>
    </label>
    <div class="control-row">
      <label>模式
        <select v-model="mode">
          <option value="widen">加寬薄弱區</option>
          <option value="erode">縮減突起</option>
        </select>
      </label>
      <label>強度
        <input type="number" min="0.5" max="2.5" step="0.1" v-model.number="factor">
      </label>
      <button class="pill-btn compact" @click="generate" :disabled="loading">
        {{ loading ? '生成中...' : '產生修正版' }}
      </button>
    </div>
    <div v-if="resultHistory.length" class="result-gallery">
      <div class="result-card" v-for="(item, idx) in resultHistory" :key="idx">
        <img :src="item.image" alt="synthetic preview">
        <p>{{ item.summary }}</p>
        <small>Δ wait: {{ item.suggested_params.wait_time_delta?.toFixed(2) ?? 0 }} / Δ lift: {{ item.suggested_params.lift_speed_delta?.toFixed(1) ?? 0 }}</small>
      </div>
    </div>
    <p v-else class="muted">尚未生成預覽。</p>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  emits: ['generated'],
  data () {
    return {
      file: null,
      fileName: '',
      mode: 'widen',
      factor: 1.2,
      loading: false,
      resultHistory: []
    }
  },
  methods: {
    onDrop (event) {
      const file = event.dataTransfer.files[0]
      if (file) this.setFile(file)
    },
    onFileChange (event) {
      const file = event.target.files[0]
      if (file) this.setFile(file)
    },
    setFile (file) {
      this.file = file
      this.fileName = file.name
    },
    async generate () {
      if (!this.file) {
        alert('請選擇影像檔')
        return
      }
      this.loading = true
      const form = new FormData()
      form.append('file', this.file)
      form.append('mode', this.mode)
      form.append('factor', this.factor)
      try {
        const res = await axios.post('http://localhost:8000/api/synthesize', form, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        const image = `data:image/png;base64,${res.data.image}`
        const payload = {
          image,
          summary: res.data.summary,
          suggested_params: res.data.suggested_params
        }
        this.resultHistory = [payload, ...this.resultHistory].slice(0, 3)
        this.$emit('generated', payload)
      } catch (error) {
        console.error(error)
        alert('生成失敗：' + (error.response?.data?.detail || error.message))
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.synth-panel {
  min-height: 360px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dropzone {
  border: 2px dashed rgba(99, 102, 241, 0.4);
  border-radius: 20px;
  padding: 16px;
  text-align: center;
  background: rgba(190, 230, 255, 0.35);
  cursor: pointer;
}

.control-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  align-items: center;
}

.control-row label {
  display: flex;
  flex-direction: column;
  font-size: 0.85rem;
  color: #1f3b57;
}

.control-row input,
.control-row select {
  border-radius: 12px;
  border: 1px solid rgba(148, 163, 184, 0.4);
  padding: 8px 10px;
}

.result-gallery {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.result-card {
  flex: 1 1 150px;
  min-width: 150px;
  background: rgba(255, 255, 255, 0.8);
  border-radius: 16px;
  padding: 8px;
  border: 1px solid rgba(148, 163, 184, 0.25);
}

.result-card img {
  width: 100%;
  border-radius: 12px;
  object-fit: cover;
}

.section-lede.small {
  margin-top: 4px;
  color: #4a5568;
  font-size: 0.85rem;
}
</style>
