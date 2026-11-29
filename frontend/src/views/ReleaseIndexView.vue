<template>
  <section class="page release-index">
    <header class="page-head">
      <div>
        <h2>解押办理</h2>
        <p class="page-desc">结清合同进入收尾：先看哪些押品已具备交付条件，再逐件核验证明、交付回执。</p>
      </div>
      <div class="page-actions">
        <button class="btn" type="button" data-testid="release-refresh" @click="reload">刷新清单</button>
      </div>
    </header>

    <div class="stat-row">
      <article class="stat-card">
        <span class="stat-label">结清合同</span>
        <strong class="stat-value">{{ rows.length }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">待核证明</span>
        <strong class="stat-value">{{ sum('待核证明数') }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">可交付回执</span>
        <strong class="stat-value">{{ sum('可交付回执数') }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">已交付回执</span>
        <strong class="stat-value">{{ sum('已交付回执数') }}</strong>
      </article>
    </div>

    <table class="data-table">
      <thead>
        <tr>
          <th>合同编号</th>
          <th>解押办理编号</th>
          <th>客户</th>
          <th>押品</th>
          <th>已解除</th>
          <th>待核证明</th>
          <th>可交付回执</th>
          <th>已交付回执</th>
          <th>收尾状态</th>
          <th>办理</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="row in rows"
          :key="row.contract_id"
          :data-testid="`release-row-${row.合同编号}`"
          :data-status="row.收尾状态"
        >
          <td>{{ row.合同编号 }}</td>
          <td>{{ row.解押办理编号 }}</td>
          <td>{{ row.客户 }}</td>
          <td>{{ row.押品总数 }} 件</td>
          <td>{{ row.已解除押品数 }}</td>
          <td>{{ row.待核证明数 }}</td>
          <td>{{ row.可交付回执数 }}</td>
          <td>{{ row.已交付回执数 }}</td>
          <td>
            <span class="release-badge" :class="badgeClass(row.收尾状态)">{{ row.收尾状态 }}</span>
          </td>
          <td class="row-actions">
            <button
              class="link"
              type="button"
              :data-testid="`open-release-${row.合同编号}`"
              @click="openBoard(row.contract_id)"
            >
              打开解押看板
            </button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td colspan="10" class="empty-state">暂无已结清合同待解押收尾</td>
        </tr>
      </tbody>
    </table>

    <p v-if="errorMessage" class="error-text release-error" data-testid="release-index-error">{{ errorMessage }}</p>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { listReleaseContracts, type ReleaseContractRow } from '@/api/release'

const router = useRouter()
const rows = ref<ReleaseContractRow[]>([])
const errorMessage = ref('')

function sum(field: '待核证明数' | '可交付回执数' | '已交付回执数'): number {
  return rows.value.reduce((total, row) => total + Number(row[field] || 0), 0)
}

function badgeClass(status: string): string {
  if (status === '已收尾') return 'done'
  if (status === '待收尾') return 'ready'
  if (status === '办理中') return 'active'
  return 'idle'
}

async function reload() {
  errorMessage.value = ''
  try {
    rows.value = await listReleaseContracts()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '解押办理清单读取失败'
  }
}

function openBoard(contractId: number) {
  void router.push(`/release/${contractId}`)
}

onMounted(reload)
</script>
