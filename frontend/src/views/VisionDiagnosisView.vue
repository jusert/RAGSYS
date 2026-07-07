<script setup>
import { ref } from 'vue'
import { api } from '../api'

const file = ref(null)
const loading = ref(false)
const error = ref('')
const result = ref(null)

async function diagnose() {
  if (!file.value) return
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await api.diagnose(file.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="grid">
    <div class="panel">
      <label>故障图片</label>
      <input type="file" accept="image/*" @change="file = $event.target.files[0]" />
      <button class="primary" :disabled="!file || loading" @click="diagnose">{{ loading ? '诊断中...' : '上传并诊断' }}</button>
      <p v-if="error" class="error">{{ error }}</p>
    </div>
    <div class="panel">
      <h2>图片识别</h2>
      <pre>{{ result?.recognition || '等待上传图片。' }}</pre>
      <h2>检修建议</h2>
      <pre>{{ result?.advice || '诊断完成后显示建议。' }}</pre>
    </div>
  </section>
</template>

