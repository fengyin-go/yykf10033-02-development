<template>
  <section class="page release-board" :data-contract-id="contractId">
    <header class="page-head">
      <div>
        <p class="release-back">
          <RouterLink to="/release">← 返回解押办理清单</RouterLink>
        </p>
        <h2>解押看板 · {{ board?.contract?.合同编号 || `合同 ${contractId}` }}</h2>
        <p v-if="board" class="page-desc">
          解押办理 {{ board.release_case.解押办理编号 }} · 客户 {{ board.release_case.客户 }} ·
          合同{{ board.settled ? '已结清' : '未结清' }}
        </p>
      </div>
      <div class="page-actions">
        <button class="btn" type="button" data-testid="release-reload" @click="reload">刷新</button>
        <button
          class="btn primary"
          type="button"
          data-testid="close-contract"
          :disabled="busy || !board?.can_close"
          @click="onClose"
        >
          {{ board?.contract?.收尾状态 === '已收尾' ? '已完成收尾' : '完成合同收尾' }}
        </button>
      </div>
    </header>

    <p v-if="errorMessage" class="error-text" data-testid="release-error">{{ errorMessage }}</p>

    <template v-if="board">
      <div class="stat-row release-stats">
        <article class="stat-card">
          <span class="stat-label">押品件数</span>
          <strong class="stat-value" data-testid="stat-total">{{ board.summary.押品总数 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">已确认解除</span>
          <strong class="stat-value" data-testid="stat-released">{{ board.summary.已解除押品数 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">待核证明</span>
          <strong class="stat-value" data-testid="stat-pending">{{ board.summary.待核证明数 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">可交付回执</span>
          <strong class="stat-value" data-testid="stat-deliverable">{{ board.summary.可交付回执数 }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">已交付回执</span>
          <strong class="stat-value" data-testid="stat-delivered">{{ board.summary.已交付回执数 }}</strong>
        </article>
      </div>

      <section class="release-banner" :class="{ blocked: !board.can_close }" data-testid="release-status">
        <strong>收尾状态：{{ board.summary.收尾状态 }}</strong>
        <span v-if="board.can_close">两件押品均已解除，可以完成收尾。</span>
        <span v-else>尚不能收尾：{{ board.blocked_reasons.join('；') }}</span>
      </section>

      <div class="release-columns">
        <section class="release-card" data-testid="pending-certificates">
          <h3>待核证明 <span class="count">{{ board.pending_certificates.length }}</span></h3>
          <p v-if="!board.pending_certificates.length" class="muted">本轮没有待核验的解除证明</p>
          <article
            v-for="item in board.pending_certificates"
            :key="`pending-${item.collateral_id}`"
            class="release-ticket"
            :data-testid="`pending-cert-${item.collateral_id}`"
          >
            <header>
              <strong>{{ item.抵押物类型 }}</strong>
              <span class="muted">{{ item.押品编号 }} · {{ item.登记批次 }}</span>
            </header>
            <dl class="release-dl">
              <dt>证明编号</dt><dd>{{ item.certificate?.证明编号 }}</dd>
              <dt>证明类型</dt><dd>{{ item.certificate?.证明类型 }}</dd>
              <dt>提交时间</dt><dd>{{ item.certificate?.提交时间 }}</dd>
              <dt>核验状态</dt><dd>{{ item.certificate?.核验状态 }}</dd>
            </dl>
            <div class="page-actions">
              <button
                class="btn primary"
                type="button"
                :disabled="busy"
                :data-testid="`verify-cert-${item.certificate?.id}`"
                @click="onVerify(item.certificate!.id, true)"
              >
                核验通过
              </button>
              <button
                class="btn"
                type="button"
                :disabled="busy"
                :data-testid="`reject-cert-${item.certificate?.id}`"
                @click="onVerify(item.certificate!.id, false)"
              >
                退回补交
              </button>
            </div>
          </article>
        </section>

        <section class="release-card" data-testid="deliverable-receipts">
          <h3>可交付回执 <span class="count">{{ board.deliverable_receipts.length }}</span></h3>
          <p v-if="!board.deliverable_receipts.length" class="muted">此刻没有具备交付条件的回执</p>
          <article
            v-for="item in board.deliverable_receipts"
            :key="`deliver-${item.collateral_id}`"
            class="release-ticket ready"
            :data-testid="`deliverable-${item.collateral_id}`"
          >
            <header>
              <strong>{{ item.抵押物类型 }}</strong>
              <span class="muted">{{ item.押品编号 }}</span>
            </header>
            <p class="muted">
              解除证明 {{ item.certificate?.证明编号 }} 已核验，押品已确认解除，客户可以领取回执。
            </p>
            <button
              class="btn primary"
              type="button"
              :disabled="busy"
              :data-testid="`deliver-receipt-${item.collateral_id}`"
              @click="onDeliver(item.collateral_id)"
            >
              交付回执并签收
            </button>
          </article>
        </section>
      </div>

      <section class="release-card" data-testid="release-items">
        <h3>本轮押品核查</h3>
        <table class="data-table">
          <thead>
            <tr>
              <th>押品</th>
              <th>登记批次</th>
              <th>解除证明</th>
              <th>核验状态</th>
              <th>押品状态</th>
              <th>回执</th>
              <th>签收</th>
              <th>办理</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in board.items"
              :key="item.collateral_id"
              :data-testid="`release-item-${item.押品编号}`"
              :data-collateral-id="item.collateral_id"
            >
              <td>
                <strong>{{ item.抵押物类型 }}</strong>
                <small class="muted">{{ item.押品编号 }}</small>
              </td>
              <td>{{ item.登记批次 }}</td>
              <td>
                <template v-if="item.certificate">{{ item.certificate.证明编号 }}</template>
                <span v-else class="muted">未提交</span>
                <div v-if="item.historical_certificates.length" class="history-hint">
                  <span
                    v-for="hist in item.historical_certificates"
                    :key="`hist-${hist.id}`"
                    class="history-tag"
                  >
                    旧证明 {{ hist.证明编号 }}（{{ hist.登记批次 }}）不可用
                  </span>
                </div>
              </td>
              <td>
                <span class="release-badge" :class="certBadge(item.certificate_status)">
                  {{ item.certificate_status }}
                </span>
              </td>
              <td>
                <span class="release-badge" :class="item.release_confirmed ? 'done' : 'idle'">
                  {{ item.release_confirmed ? '已解除' : '抵押中' }}
                </span>
              </td>
              <td>
                <span class="release-badge" :class="item.receipt_delivered ? 'done' : item.deliverable ? 'ready' : 'idle'">
                  {{ item.receipt_delivered ? '已交付' : item.deliverable ? '可交付' : '未交付' }}
                </span>
              </td>
              <td>
                <template v-if="item.receipt_delivered">
                  {{ item.签收人 }} · {{ item.签收时间 }}
                  <small v-if="item.重复签收次数" class="muted">（重复签收 {{ item.重复签收次数 }} 次，不重复计数）</small>
                </template>
                <span v-else class="muted">—</span>
              </td>
              <td class="row-actions">
                <button
                  v-if="(!item.certificate || item.certificate_rejected) && !item.release_confirmed"
                  class="link"
                  type="button"
                  :data-testid="`register-cert-${item.collateral_id}`"
                  @click="openRegister(item)"
                >
                  {{ item.certificate_rejected ? '补交解除证明' : '登记解除证明' }}
                </button>
                <button
                  v-else-if="item.deliverable"
                  class="link"
                  type="button"
                  :data-testid="`deliver-inline-${item.collateral_id}`"
                  @click="onDeliver(item.collateral_id)"
                >
                  交付回执
                </button>
                <span v-else class="muted">—</span>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="board.blocked_reasons.length" class="release-blockers" data-testid="release-blockers">
          尚不能收尾：{{ board.blocked_reasons.join('；') }}
        </p>
      </section>

      <section class="release-card" data-testid="delivered-receipts">
        <h3>已交付回执 <span class="count">{{ board.delivered_receipts.length }}</span></h3>
        <p v-if="!board.delivered_receipts.length" class="muted">还没有回执被客户领走</p>
        <ul v-else class="release-receipt-list">
          <li
            v-for="item in board.delivered_receipts"
            :key="`delivered-${item.collateral_id}`"
            :data-testid="`delivered-${item.collateral_id}`"
          >
            {{ item.抵押物类型 }} · {{ item.certificate?.证明编号 }} · {{ item.签收人 }} {{ item.签收时间 }}
          </li>
        </ul>
      </section>

      <section class="release-card" data-testid="verified-records">
        <h3>已核验记录 <span class="count">{{ board.verified_records.length }}</span></h3>
        <p v-if="!board.verified_records.length" class="muted">暂无核验通过的解除证明</p>
        <ul v-else class="release-verified-list">
          <li
            v-for="record in board.verified_records"
            :key="`verified-${record.collateral_id}`"
            :data-testid="`verified-${record.collateral_id}`"
          >
            {{ record.抵押物类型 }}（{{ record.押品编号 }}） · 证明 {{ record.证明编号 }} ·
            {{ record.核验状态 }} · 押品{{ record.押品是否解除 ? '已解除' : '未解除' }} ·
            回执{{ record.回执状态 }}
          </li>
        </ul>
      </section>

      <section class="release-card" data-testid="pickup-panel">
        <h3>客户领取视角</h3>
        <p class="muted" data-testid="pickup-notice">{{ pickup?.notice || '按当前办理进度显示客户实际能领走的回执' }}</p>
        <p data-testid="pickup-available">
          此刻可领：
          <template v-if="pickup?.available_receipts.length">
            {{ pickup.available_receipts.map((item) => item.抵押物类型).join('、') }}
          </template>
          <span v-else class="muted">暂无可领取回执</span>
        </p>
        <p data-testid="pickup-unavailable">
          暂不能领：
          <template v-if="pickup?.unavailable_receipts.length">
            <span
              v-for="item in pickup.unavailable_receipts"
              :key="`unavail-${item.collateral_id}`"
              class="pickup-blocked"
            >
              {{ item.抵押物类型 }}（{{ item.blocked_reasons.join('；') }}）
            </span>
          </template>
          <span v-else class="muted">无</span>
        </p>
        <p data-testid="pickup-delivered">
          已领走：
          <template v-if="pickup?.delivered_receipts.length">
            {{ pickup.delivered_receipts.map((item) => item.抵押物类型).join('、') }}
          </template>
          <span v-else class="muted">无</span>
        </p>
      </section>

      <section v-if="failure" class="release-card failure" data-testid="release-failure">
        <h3>本次请求办不成</h3>
        <p class="error-text" data-testid="failure-message">{{ failure.message }}</p>
        <ul class="failure-reasons">
          <li v-for="(reason, index) in failure.reasons" :key="`reason-${index}`" data-testid="failure-reason">
            {{ reason }}
          </li>
        </ul>
        <h4>已经核验的记录</h4>
        <ul v-if="failure.verified_records.length" class="release-verified-list">
          <li
            v-for="record in failure.verified_records"
            :key="`fail-verified-${record.collateral_id}`"
            data-testid="failure-verified-record"
          >
            {{ record.抵押物类型 }}（{{ record.押品编号 }}） · 证明 {{ record.证明编号 }} ·
            {{ record.核验状态 }} · 回执{{ record.回执状态 }}
          </li>
        </ul>
        <p v-else class="muted">尚无核验通过的记录</p>
      </section>
    </template>

    <div v-if="registering" class="modal-backdrop" data-testid="register-cert-modal">
      <form class="modal" @submit.prevent="submitRegister">
        <h3>登记解除证明 · {{ registering.抵押物类型 }}</h3>
        <p class="muted">必须对应该押品本轮登记批次 {{ registering.登记批次 }}，旧登记证明不能替代。</p>
        <label class="create-field">
          <span>证明编号</span>
          <input v-model="registerForm.certificate_no" data-testid="cert-no-input" required />
        </label>
        <label class="create-field">
          <span>证明类型</span>
          <input v-model="registerForm.certificate_type" data-testid="cert-type-input" required />
        </label>
        <label class="create-field">
          <span>登记批次</span>
          <input v-model="registerForm.batch" data-testid="cert-batch-input" required />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="registering = null">取消</button>
          <button class="btn primary" type="submit" :disabled="busy" data-testid="submit-cert">
            {{ busy ? '提交中…' : '登记并等待核验' }}
          </button>
        </div>
        <p v-if="registerError" class="error-text" data-testid="register-error">{{ registerError }}</p>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import {
  closeContract,
  deliverReceipt,
  loadReleaseBoard,
  loadReleasePickup,
  registerCertificate,
  verifyCertificate,
  type ReleaseBoard,
  type ReleaseItem,
  type ReleasePickup,
  type VerifiedRecord,
} from '@/api/release'

type FailureState = {
  message: string
  reasons: string[]
  verified_records: VerifiedRecord[]
}

const route = useRoute()
const contractId = Number(route.params.contractId)
const board = ref<ReleaseBoard | null>(null)
const pickup = ref<ReleasePickup | null>(null)
const errorMessage = ref('')
const failure = ref<FailureState | null>(null)
const busy = ref(false)
const registering = ref<ReleaseItem | null>(null)
const registerError = ref('')
const registerForm = ref({ certificate_no: '', certificate_type: '', batch: '' })

function certBadge(status: string): string {
  if (status === '已核验') return 'done'
  if (status === '待核验') return 'active'
  if (status === '已退回') return 'blocked'
  return 'idle'
}

async function reload() {
  errorMessage.value = ''
  try {
    const [nextBoard, nextPickup] = await Promise.all([
      loadReleaseBoard(contractId),
      loadReleasePickup(contractId),
    ])
    board.value = nextBoard
    pickup.value = nextPickup
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '解押看板读取失败'
  }
}

function applyResult(result: { board?: ReleaseBoard }) {
  if (result.board) board.value = result.board
}

async function refreshAfterAction() {
  await reload()
}

async function onVerify(certificateId: number, approved: boolean) {
  busy.value = true
  failure.value = null
  try {
    const result = await verifyCertificate(certificateId, approved)
    applyResult(result)
    if (!result.ok) {
      failure.value = {
        message: result.message,
        reasons: result.reasons ?? [result.message],
        verified_records: result.verified_records ?? [],
      }
    }
    await refreshAfterAction()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '证明核验失败'
  } finally {
    busy.value = false
  }
}

async function onDeliver(collateralId: number) {
  busy.value = true
  failure.value = null
  try {
    const result = await deliverReceipt(collateralId, board.value?.release_case.客户)
    applyResult(result)
    if (!result.ok) {
      failure.value = {
        message: result.message,
        reasons: result.reasons ?? [result.message],
        verified_records: result.verified_records ?? [],
      }
    }
    await refreshAfterAction()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '回执交付失败'
  } finally {
    busy.value = false
  }
}

async function onClose() {
  busy.value = true
  failure.value = null
  try {
    const result = await closeContract(contractId, '合同经办')
    applyResult(result)
    if (!result.ok) {
      failure.value = {
        message: result.message,
        reasons: result.reasons ?? [result.message],
        verified_records: result.verified_records ?? [],
      }
    }
    await refreshAfterAction()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '合同收尾失败'
  } finally {
    busy.value = false
  }
}

function openRegister(item: ReleaseItem) {
  registering.value = item
  registerError.value = ''
  registerForm.value = {
    certificate_no: '',
    certificate_type: `${item.抵押物类型}解除抵押证明`,
    batch: item.登记批次,
  }
}

async function submitRegister() {
  if (!registering.value) return
  busy.value = true
  registerError.value = ''
  try {
    const result = await registerCertificate(registering.value.collateral_id, registerForm.value)
    applyResult(result)
    if (!result.ok) {
      registerError.value = result.message
      failure.value = {
        message: result.message,
        reasons: result.reasons ?? [result.message],
        verified_records: result.verified_records ?? [],
      }
      return
    }
    registering.value = null
    await refreshAfterAction()
  } catch (error) {
    registerError.value = error instanceof Error ? error.message : '解除证明登记失败'
  } finally {
    busy.value = false
  }
}

watch(() => route.params.contractId, () => void reload())
onMounted(reload)
</script>
