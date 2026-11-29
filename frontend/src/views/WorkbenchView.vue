<template>
  <section class="page" :data-module="meta.key">
    <header class="page-head">
      <div>
        <h2>{{ meta.name }}</h2>
        <p class="page-desc">{{ meta.desc }}</p>
        <p v-if="meta.key === 'contract'" class="page-desc">
          结清合同可查看
          <RouterLink to="/release">解押办理清单</RouterLink>
          ，逐件核验解除证明、交付回执并完成收尾。
        </p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="open-create" type="button" @click="openCreate">
          登记{{ meta.entity }}
        </button>
        <button class="btn" data-testid="export" type="button" @click="exportRows">
          导出{{ meta.name }}清单
        </button>
      </div>
    </header>

    <div class="stat-row">
      <article v-for="item in stats" :key="item.label" class="stat-card">
        <span class="stat-label">{{ item.label }}</span>
        <strong class="stat-value">{{ item.value }}</strong>
      </article>
    </div>

    <p class="status-legend">
      <span v-for="item in statusSummary" :key="item.status" class="legend-item">
        {{ item.status }}：{{ item.count }}
      </span>
    </p>

    <form class="filter-bar" @submit.prevent="reload">
      <label v-for="field in filterFields" :key="field" class="filter-item">
        <span>{{ field }}</span>
        <input v-model="filters[field]" :data-testid="`filter-${field}`" :placeholder="`按${field}检索`" />
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
      <button class="btn ghost" data-testid="reset" type="button" @click="resetFilters">重置条件</button>
    </form>

    <table class="data-table">
      <thead>
        <tr>
          <th v-for="column in meta.fields" :key="column">{{ column }}</th>
          <th>当前状态</th>
          <th>可执行动作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="String(row.id)" :data-testid="`row-${row.id}`" :data-status="String(row.status)">
          <td v-for="column in meta.fields" :key="column">{{ row[column] ?? '—' }}</td>
          <td>{{ row.status }}</td>
          <td class="row-actions">
            <button
              v-for="action in meta.actions"
              :key="action"
              class="link"
              type="button"
              :data-testid="`action-${row.id}-${action}`"
              @click="runAction(action, row)"
            >
              {{ action }}
            </button>
            <button
              v-if="meta.key === 'collateral' && row.status === '已登记' && row.本轮登记 !== false"
              class="link"
              type="button"
              :data-testid="`register-cert-${row.id}`"
              @click="openCertificate(row)"
            >
              登记关联证明
            </button>
            <button
              v-if="meta.key === 'contract' && row.status === '已结清'"
              class="link"
              type="button"
              :data-testid="`contract-task-${row.id}`"
              @click="openTask(row)"
            >
              收尾待办
            </button>
            <RouterLink
              v-if="meta.key === 'contract' && row.status === '已结清'"
              class="link"
              :to="`/release/${row.id}`"
              :data-testid="`contract-release-${row.id}`"
            >
              解押看板
            </RouterLink>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="meta.fields.length + 2" class="empty-state">
            暂无{{ meta.name }}数据，可先登记{{ meta.entity }}
          </td>
        </tr>
      </tbody>
    </table>

    <div v-if="showCreate" class="modal-backdrop" data-testid="create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记{{ meta.entity }}</h3>
        <label v-for="field in meta.fields" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input v-model="createValues[field]" :data-testid="`create-${field}`" required />
        </label>
        <template v-if="meta.key === 'collateral'">
          <label class="create-field">
            <span>证明编号（选填，登记后进入待核验）</span>
            <input v-model="certificateValues.certificate_no" data-testid="create-证明编号" />
          </label>
          <label class="create-field">
            <span>证明类型</span>
            <input v-model="certificateValues.certificate_type" data-testid="create-证明类型" />
          </label>
        </template>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCreate = false">取消</button>
          <button class="btn primary" data-testid="submit-create" type="submit" :disabled="creating">
            {{ creating ? '提交中…' : '确认登记' }}
          </button>
        </div>
      </form>
    </div>

    <div v-if="certificateTarget" class="modal-backdrop" data-testid="cert-modal">
      <form class="modal" @submit.prevent="submitCertificate">
        <h3>登记关联证明 · {{ certificateTarget.抵押物类型 }}</h3>
        <p class="muted">
          押品 {{ certificateTarget.押品编号 || `#${certificateTarget.id}` }} ·
          本轮登记批次 {{ certificateTarget.登记批次 || '——' }}，旧登记的解除证明不能替代。
        </p>
        <label class="create-field">
          <span>证明编号</span>
          <input v-model="certificateValues.certificate_no" data-testid="cert-no" required />
        </label>
        <label class="create-field">
          <span>证明类型</span>
          <input v-model="certificateValues.certificate_type" data-testid="cert-type" required />
        </label>
        <label class="create-field">
          <span>登记批次</span>
          <input v-model="certificateValues.batch" data-testid="cert-batch" required />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="certificateTarget = null">取消</button>
          <button class="btn primary" type="submit" :disabled="creating" data-testid="submit-cert">
            {{ creating ? '提交中…' : '登记并等待核验' }}
          </button>
        </div>
        <p v-if="certificateError" class="error-text" data-testid="cert-error">{{ certificateError }}</p>
      </form>
    </div>

    <ReleaseTaskModal
      v-if="taskContractId"
      :contract-id="taskContractId"
      @close="taskContractId = null"
      @changed="reload"
    />

    <!-- 跨模块联动展示 -->
    <section v-if="crossFlowData.tips.length" class="cross-module-section">
      <h3>跨模块联动</h3>
      <div class="cross-module-hint">
        <p v-for="tip in crossFlowData.tips" :key="tip.id" class="flow-tip">
          <span class="flow-arrow">{{ crossFlowData.fromLabel }}</span>
          <span class="flow-label">{{ tip.label }}</span>
          <span class="flow-count">已触发{{ tip.count }}条关联数据</span>
        </p>
      </div>
      <div class="cross-module-grid">
        <article
          v-for="target in crossFlowData.targets"
          :key="target.key"
          class="cross-card"
          :class="{ active: target.count > 0 }"
        >
          <span class="cross-name">{{ target.name }}</span>
          <strong class="cross-value">{{ target.count }}条</strong>
          <small class="cross-desc">{{ target.desc }}</small>
        </article>
      </div>
    </section>

    <footer class="page-foot">
      <span>共 {{ total }} 条{{ meta.name }}记录</span>
      <span v-if="errorMessage" class="error-text">{{ errorMessage }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  createEntry,
  downloadEntries,
  listEntries,
  moduleMeta,
  runAction as applyAction,
  loadOverview,
} from '@/api/backend-service'
import { registerCertificate } from '@/api/release'
import ReleaseTaskModal from '@/components/ReleaseTaskModal.vue'
import type { EntryRow } from '@/data/types'

// 跨模块联动关系映射
const CROSS_FLOW_MAP: Record<string, { label: string; targets: Array<{ key: string; name: string; desc: string }> }> = {
  application: {
    label: '受理申请后自动创建风评草稿',
    targets: [{ key: 'risk_assess', name: '风险评估', desc: '受理后自动生成风险评估草稿' }],
  },
  risk_assess: {
    label: '复核通过后自动创建审批流程',
    targets: [{ key: 'approval', name: '审批流程', desc: '风评通过后创建审批流程' }],
  },
  approval: {
    label: '审批通过后触发合同和抵押物关联',
    targets: [
      { key: 'contract', name: '合同签订', desc: '审批通过后自动创建合同' },
      { key: 'collateral', name: '抵押物管理', desc: '审批通过后关联抵押物' },
    ],
  },
  contract: {
    label: '合同生效后生成还款计划',
    targets: [{ key: 'repayment', name: '还款记录', desc: '合同生效后生成12期还款计划' }],
  },
  repayment: {
    label: '逾期后触发催收管理',
    targets: [{ key: 'collection', name: '催收管理', desc: '还款逾期自动创建催收单' }],
  },
  review_report: {
    label: '审核通过后联动报表逾期率',
    targets: [{ key: 'report', name: '报表统计', desc: '贷后检查联动逾期率更新' }],
  },
}

const props = defineProps<{ moduleKey: string }>()
const meta = moduleMeta(props.moduleKey)
const rows = ref<EntryRow[]>([])
const total = ref(0)
const errorMessage = ref('')
const filters = ref<Record<string, string>>({})
const filterFields = meta.fields.slice(0, 3)
const showCreate = ref(false)
const creating = ref(false)
const createValues = ref<Record<string, string>>({})
const certificateTarget = ref<EntryRow | null>(null)
const certificateValues = ref({ certificate_no: '', certificate_type: '', batch: '' })
const certificateError = ref('')
const taskContractId = ref<number | null>(null)
const stats = computed(() => [
  { label: meta.metrics[0], value: total.value },
  { label: meta.metrics[1], value: rows.value.filter((row) => row.status === meta.statuses[1]).length },
  {
    label: meta.metrics[2],
    value: rows.value.filter((row) => row.status === meta.statuses[meta.statuses.length - 1]).length,
  },
])
const statusSummary = computed(() =>
  meta.statuses.map((status) => ({
    status,
    count: rows.value.filter((row) => String(row.status) === status).length,
  })),
)

// 跨模块联动数据
const crossFlowData = computed(() => {
  const flow = CROSS_FLOW_MAP[props.moduleKey]
  if (!flow) return { tips: [], targets: [], fromLabel: '' }
  const fromLabel = `${meta.name} → ${flow.label}`
  return {
    fromLabel,
    tips: [
      {
        id: 1,
        label: flow.label,
        count: rows.value.filter((row) => {
          const triggers: Record<string, string> = {
            application: '受理中',
            risk_assess: '已复核',
            approval: '已通过',
            contract: '已生效',
            repayment: '逾期中',
            review_report: '已审核',
          }
          return row.status === (triggers[props.moduleKey] || '')
        }).length,
      },
    ],
    targets: flow.targets.map((t) => ({
      ...t,
      count: 0, // 实际数量需通过API查询
    })),
  }
})

function resetFilters() {
  filters.value = {}
  void reload()
}

async function exportRows() {
  errorMessage.value = ''
  try {
    await downloadEntries(meta.key, filters.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '导出失败'
  }
}

function openCreate() {
  createValues.value = Object.fromEntries(meta.fields.map((field) => [field, '']))
  certificateValues.value = { certificate_no: '', certificate_type: '', batch: '' }
  errorMessage.value = ''
  showCreate.value = true
}

function openCertificate(row: EntryRow) {
  certificateTarget.value = row
  certificateError.value = ''
  certificateValues.value = {
    certificate_no: '',
    certificate_type: `${row.抵押物类型 || '抵押物'}解除抵押证明`,
    batch: String(row.登记批次 || ''),
  }
}

async function submitCertificate() {
  if (!certificateTarget.value) return
  creating.value = true
  certificateError.value = ''
  try {
    const result = await registerCertificate(Number(certificateTarget.value.id), certificateValues.value)
    if (!result.ok) throw new Error(result.message)
    certificateTarget.value = null
    await reload()
  } catch (error) {
    certificateError.value = error instanceof Error ? error.message : '解除证明登记失败'
  } finally {
    creating.value = false
  }
}

function openTask(row: EntryRow) {
  taskContractId.value = Number(row.id)
}

async function submitCreate() {
  creating.value = true
  errorMessage.value = ''
  try {
    const values: Record<string, string> = { ...createValues.value }
    if (meta.key === 'collateral') {
      if (certificateValues.value.certificate_no) {
        values['证明编号'] = certificateValues.value.certificate_no
      }
      if (certificateValues.value.certificate_type) {
        values['证明类型'] = certificateValues.value.certificate_type
      }
    }
    const result = await createEntry(meta.key, values)
    if (!result.ok) throw new Error(result.message)
    showCreate.value = false
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '登记失败'
  } finally {
    creating.value = false
  }
}

async function runAction(action: string, row: EntryRow) {
  errorMessage.value = ''
  try {
    const result = await applyAction(meta.key, Number(row.id), action)
    if (!result.ok) throw new Error(result.message)
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  }
}

async function reload() {
  errorMessage.value = ''
  try {
    const payload = await listEntries(meta.key, filters.value)
    rows.value = payload.items
    total.value = payload.total
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '业务列表读取失败'
  }
}

onMounted(reload)
</script>
