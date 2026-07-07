<script setup>
import { ref } from 'vue'
import { api } from '../api'

const question = ref('发动机启动困难，火花塞正常，可能是什么原因？')
const equipmentModel = ref('通用')
const loading = ref(false)
const error = ref('')
const result = ref(null)

async function ask() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await api.chat({ question: question.value, equipment_model: equipmentModel.value })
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
      <label>设备型号</label>
      <input v-model="equipmentModel" />
      <label>故障描述</label>
      <textarea v-model="question" rows="6" />
      <button class="primary" :disabled="loading" @click="ask">{{ loading ? '生成中...' : '检索并生成建议' }}</button>
      <p v-if="error" class="error">{{ error }}</p>
    </div>
    <div class="panel">
      <h2>检修建议</h2>
      <pre v-if="result?.answer">{{ result.answer }}</pre>
      <p v-else class="muted">提交问题后显示基于手册和案例的回答。</p>
      <h2>参考来源</h2>
      <ul class="sources">
        <li v-for="item in result?.sources || []" :key="item.id || item.content">
          <strong>{{ item.title }}</strong>
          <span>第 {{ item.page || '-' }} 页</span>
          <p>{{ item.content }}</p>
        </li>
      </ul>
    </div>
  </section>
</template>

