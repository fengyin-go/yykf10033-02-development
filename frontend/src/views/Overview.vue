<template>
  <section class="page">
    <header class="page-head">
      <div>
        <h2>运营概览</h2>
        <p class="page-desc">汇总各业务模块的关键指标，先看总量再看异常。</p>
      </div>
    </header>
    <div class="stat-row">
      <article v-for="card in cards" :key="card.label" class="stat-card">
        <span class="stat-label">{{ card.label }}</span>
        <strong class="stat-value">{{ card.value }}</strong>
      </article>
    </div>
    <table class="data-table">
      <thead>
        <tr><th>业务模块</th><th>今日新增</th><th>待处理</th><th>异常量</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in moduleRows" :key="row.name">
          <td>{{ row.name }}</td>
          <td>{{ row.created }}</td>
          <td>{{ row.pending }}</td>
          <td>{{ row.abnormal }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { fetchJson } from '@/api/client'

type Overview = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

const cards = ref<Overview['cards']>([])
const moduleRows = ref<Overview['modules']>([])

onMounted(async () => {
  try {
    const payload = await fetchJson<Overview>('/api/overview')
    cards.value = payload.cards
    moduleRows.value = payload.modules
  } catch {
    cards.value = [{"label": "业务模块", "value": 0}, {"label": "今日新增", "value": 0}]
    moduleRows.value = [{"name": "贷款申请", "created": 0, "pending": 0, "abnormal": 0}, {"name": "风险评估", "created": 0, "pending": 0, "abnormal": 0}, {"name": "审批流程", "created": 0, "pending": 0, "abnormal": 0}, {"name": "合同签订", "created": 0, "pending": 0, "abnormal": 0}, {"name": "放款管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "还款记录", "created": 0, "pending": 0, "abnormal": 0}, {"name": "催收管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "抵押物管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "客户档案", "created": 0, "pending": 0, "abnormal": 0}, {"name": "授信额度", "created": 0, "pending": 0, "abnormal": 0}, {"name": "贷后检查", "created": 0, "pending": 0, "abnormal": 0}, {"name": "费用管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "担保管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "渠道管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "产品配置", "created": 0, "pending": 0, "abnormal": 0}, {"name": "提前还款", "created": 0, "pending": 0, "abnormal": 0}, {"name": "罚息管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "黑名单管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "报表统计", "created": 0, "pending": 0, "abnormal": 0}, {"name": "内审稽核", "created": 0, "pending": 0, "abnormal": 0}]
  }
})
</script>
