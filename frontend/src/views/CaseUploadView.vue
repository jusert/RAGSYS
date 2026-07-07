<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'

const emit = defineEmits(['changed'])
const form = reactive({
  title: '',
  equipment_type: '摩托车发动机',
  equipment_model: '通用',
  fault_description: '',
  cause_analysis: '',
  repair_solution: '',
  result: ''
})
const cases = ref([])
const error = ref('')

async function load() {
  cases.value = (await api.cases()).items
}

async function submit() {
  error.value = ''
  try {
    await api.createCase(form)
    Object.assign(form, { title: '', fault_description: '', cause_analysis: '', repair_solution: '', result: '', equipment_type: '摩托车发动机', equipment_model: '通用' })
    await load()
    emit('changed')
  } catch (err) {
    error.value = err.message
  }
}

async function approve(id) {
  await api.approveCase(id)
  await load()
  emit('changed')
}

async function reject(id) {
  await api.rejectCase(id)
  await load()
  emit('changed')
}

onMounted(load)
</script>

<template>
  <section class="grid">
    <form class="panel" @submit.prevent="submit">
      <label>案例标题</label>
      <input v-model="form.title" required />
      <label>故障现象</label>
      <textarea v-model="form.fault_description" rows="3" required />
      <label>原因分析</label>
      <textarea v-model="form.cause_analysis" rows="3" required />
      <label>维修方案</label>
      <textarea v-model="form.repair_solution" rows="3" required />
      <label>处理结果</label>
      <textarea v-model="form.result" rows="2" />
      <button class="primary">提交案例</button>
      <p v-if="error" class="error">{{ error }}</p>
    </form>
    <div class="panel">
      <h2>案例审核</h2>
      <ul class="case-list">
        <li v-for="item in cases" :key="item.id">
          <strong>{{ item.title }}</strong>
          <span>{{ item.status }}</span>
          <p>{{ item.fault_description }}</p>
          <button v-if="item.status === 'pending'" @click="approve(item.id)">通过并入库</button>
          <button v-if="item.status === 'pending'" class="secondary" @click="reject(item.id)">驳回</button>
        </li>
      </ul>
    </div>
  </section>
</template>

