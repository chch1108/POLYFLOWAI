<template>
  <div class="upload-panel">
    <div class="upload-header">
      <h3>Layer ZIP 上傳</h3>
      <p>支援直接拖曳或挑選 ZIP，並輸入製程參數後送至後端預測。</p>
    </div>
    <label class="dropzone" @dragover.prevent @drop.prevent="onDrop">
      <input type="file" accept=".zip" @change="onFileChange" hidden />
      <div>
        <p class="filename" v-if="fileName">{{ fileName }}</p>
        <p v-else>點擊或拖曳 ZIP 檔案</p>
        <small>僅用於本地推論，不會儲存。</small>
      </div>
    </label>
    <div class="param-grid">
      <label v-for="field in paramFields" :key="field.key">
        <span>{{ field.label }}</span>
        <input
          :type="field.step ? 'number' : 'number'"
          v-model.number="form[field.key]"
          :step="field.step || 1"
        />
      </label>
    </div>
    <button class="primary-btn" @click="upload" :disabled="loading">
      {{ loading ? '推論中...' : '送出預測' }}
    </button>
    <p class="helper" v-if="loading">請稍候，後端正在解析影像幾何與推論。</p>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  emits: ['predicted'],
  data () {
    return {
      file: null,
      fileName: '',
      loading: false,
      form: {
        viscosity: 150,
        lift_height: 1500,
        lift_speed: 700,
        wait_time: 0.5,
        down_speed: 4000
      },
      paramFields: [
        { key: 'viscosity', label: '材料黏度 (cps)' },
        { key: 'lift_height', label: '抬升高度 (μm)' },
        { key: 'lift_speed', label: '抬升速度 (μm/s)' },
        { key: 'wait_time', label: '等待時間 (s)', step: 0.1 },
        { key: 'down_speed', label: '下降速度 (μm/s)' }
      ]
    }
  },
  methods: {
    onDrop (event) {
      const file = event.dataTransfer.files[0]
      if (file) {
        this.file = file
        this.fileName = file.name
      }
    },
    onFileChange (event) {
      const file = event.target.files[0]
      if (file) {
        this.file = file
        this.fileName = file.name
      }
    },
    async upload () {
      if (!this.file) {
        alert('請選擇 ZIP 檔案')
        return
      }
      this.loading = true
      const form = new FormData()
      form.append('file', this.file)
      Object.entries(this.form).forEach(([key, value]) => {
        form.append(key, value)
      })
      try {
        const res = await axios.post('http://localhost:8000/api/predict-zip', form, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        const processParams = {
          '材料黏度 (cps)': this.form.viscosity,
          '抬升高度(μm)': this.form.lift_height,
          '抬升速度(μm/s)': this.form.lift_speed,
          '等待時間(s)': this.form.wait_time,
          '下降速度((μm)/s)': this.form.down_speed
        }
        this.$emit('predicted', { ...res.data, processParams })
      } catch (error) {
        console.error(error)
        alert('Predict error: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.upload-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.upload-header h3 {
  margin: 0;
  color: #1f3b57;
}

.upload-header p {
  margin: 4px 0 0;
  color: #4a5568;
}

.dropzone {
  border: 2px dashed rgba(99, 102, 241, 0.4);
  border-radius: 20px;
  padding: 24px;
  text-align: center;
  background: rgba(190, 230, 255, 0.35);
  cursor: pointer;
  transition: border 0.3s ease, transform 0.3s ease;
}

.dropzone:hover {
  border-color: rgba(248, 196, 113, 0.9);
  transform: translateY(-2px);
}

.dropzone p {
  margin: 0;
  font-weight: 600;
  color: #123557;
}

.dropzone .filename {
  font-size: 1rem;
}

.dropzone small {
  display: block;
  margin-top: 4px;
  color: #64748b;
}

.param-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 12px;
}

.param-grid label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 0.85rem;
  color: #4f6f96;
}

.param-grid input {
  border-radius: 12px;
  border: 1px solid rgba(148, 163, 184, 0.4);
  padding: 10px 12px;
  font-size: 0.95rem;
  background: rgba(255, 255, 255, 0.9);
}

.primary-btn {
  align-self: flex-start;
  background: linear-gradient(120deg, #7ec9ff, #ffe69d);
  border: none;
  border-radius: 999px;
  padding: 12px 26px;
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

.helper {
  color: #4a5568;
  font-size: 0.9rem;
}
</style>
