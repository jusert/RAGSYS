<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const workflow = ref(null)
const error = ref('')

onMounted(async () => {
  try {
    workflow.value = await api.workflow()
  } catch (err) {
    error.value = err.message
  }
})
</script>

<template>
  <section class="panel">
    <p v-if="error" class="error">{{ error }}</p>
    <template v-if="workflow">
      <h2>{{ workflow.title }}</h2>
      <p class="muted">{{ workflow.description }}</p>
      <ol class="steps">
        <li v-for="step in workflow.steps" :key="step.step_no">
          <strong>{{ step.step_title }}</strong>
          <p>{{ step.step_content }}</p>
          <small>工具：{{ step.required_tools }} | 检查项：{{ step.check_item }} | 安全：{{ step.safety_notice }}</small>
        </li>
      </ol>
    </template>
  </section>
</template>

