<script setup>
import { onMounted, ref } from 'vue'
import { api } from './api'
import ChatView from './views/ChatView.vue'
import VisionDiagnosisView from './views/VisionDiagnosisView.vue'
import WorkflowView from './views/WorkflowView.vue'
import CaseUploadView from './views/CaseUploadView.vue'

const tabs = [
  { key: 'chat', label: '知识问答' },
  { key: 'vision', label: '图片诊断' },
  { key: 'workflow', label: '标准作业' },
  { key: 'cases', label: '案例沉淀' }
]

const active = ref('chat')
const health = ref(null)

async function loadHealth() {
  try {
    health.value = await api.health()
  } catch (error) {
    health.value = { status: 'error', message: error.message }
  }
}

onMounted(loadHealth)
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">
        <strong>RAGSYS</strong>
        <span>设备检修知识检索与作业辅助系统</span>
      </div>
      <button v-for="tab in tabs" :key="tab.key" :class="{ active: active === tab.key }" @click="active = tab.key">
        {{ tab.label }}
      </button>
    </aside>

    <main class="content">
      <header class="topbar">
        <div>
          <h1>{{ tabs.find((tab) => tab.key === active)?.label }}</h1>
          <p>本地 llama.cpp + FastAPI + SQLite/ChromaDB 的检修辅助演示系统</p>
        </div>
        <div class="status">
          <span>知识块 {{ health?.knowledge_chunks ?? '-' }}</span>
          <span :class="{ ok: health?.llm_service }">LLM {{ health?.llm_service ? '在线' : '离线' }}</span>
          <span :class="{ ok: health?.embedding_service }">Embedding {{ health?.embedding_service ? '在线' : '离线' }}</span>
        </div>
      </header>

      <ChatView v-if="active === 'chat'" />
      <VisionDiagnosisView v-if="active === 'vision'" />
      <WorkflowView v-if="active === 'workflow'" />
      <CaseUploadView v-if="active === 'cases'" @changed="loadHealth" />
    </main>
  </div>
</template>

