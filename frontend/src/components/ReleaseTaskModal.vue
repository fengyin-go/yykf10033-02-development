<template>
  <div class="modal-backdrop" data-testid="release-task-modal">
    <div class="modal release-task-modal">
      <header class="release-modal-head">
        <h3>合同收尾待办 · {{ board?.contract?.合同编号 || `合同 ${contractId}` }}</h3>
        <button class="btn ghost" type="button" data-testid="close-task-modal" @click="$emit('close')">关闭</button>
      </header>

      <p v-if="errorMessage" class="error-text" data-testid="task-error">{{ errorMessage }}</p>

      <template v-if="board">
        <p class="muted" data-testid="task-summary">
          {{ board.summary.收尾状态 }} · 押品 {{ board.summary.押品总数 }} 件 ·
          已解除 {{ board.summary.已解除押品数 }} · 待核证明 {{ board.summary.待核证明数 }} ·
          可交付回执 {{ board.summary.可交付回执数 }} · 已交付 {{ board.summary.已交付回执数 }}
        </p>
        <p data-testid="task-do-summary" class="release-do-summary">{{ board.contract.收尾待办 || '尚无待办摘要' }}</p>

        <article
          v-for="item in board.items"
          :key="`task-${item.collateral_id}`"
          class="release-ticket"
          :data-testid="`task-item-${item.押品编号}`"
        >
          <header>
            <strong>{{ item.抵押物类型 }}</strong>
            <span class="muted">{{ item.押品编号 }} · {{ item.登记批次 }}</span>
          </header>
          <dl class="release-dl">
            <dt>解除证明</dt>
            <dd>{{ item.certificate?.证明编号 || '未提交' }}</dd>
            <dt>核验</dt>
            <dd>{{ item.certificate_status }}</dd>
            <dt>押品</dt>
            <dd>{{ item.release_confirmed ? '已解除' : '抵押中' }}</dd>
            <dt>回执</dt>
            <dd>{{ item.receipt_delivered ? `已由${item.签收人}领走` : item.deliverable ? '可交付' : '未交付' }}</dd>
          </dl>
          <div class="page-actions">
            <button
              v-if="item.certificate_pending"
              class="btn primary"
              type="button"
              :disabled="busy"
              :data-testid="`task-verify-${item.collateral_id}`"
              @click="verify(item.certificate!.id)"
            >
              核验通过
            </button>
            <button
              v-if="item.deliverable"
              class="btn primary"
              type="button"
              :disabled="busy"
              :data-testid="`task-deliver-${item.collateral_id}`"
              @click="deliver(item.collateral_id)"
            >
              确认客户领走回执
            </button>
            <span v-if="!item.certificate_pending && !item.deliverable" class="muted">—</span>
          </div>
        </article>

        <p v-if="board.blocked_reasons.length" class="release-blockers" data-testid="task-blockers">
          尚不能收尾：{{ board.blocked_reasons.join('；') }}
        </p>

        <div class="page-actions">
          <button
            class="btn primary"
            type="button"
            :disabled="busy || !board.can_close"
            data-testid="task-close-contract"
            @click="close"
          >
            完成合同收尾
          </button>
        </div>

        <section v-if="failure" class="failure" data-testid="task-failure">
          <p class="error-text" data-testid="task-failure-message">{{ failure.message }}</p>
          <ul class="failure-reasons">
            <li v-for="(reason, index) in failure.reasons" :key="`task-reason-${index}`">
              {{ reason }}
            </li>
          </ul>
          <ul v-if="failure.verified_records.length" class="release-verified-list" data-testid="task-failure-verified">
            <li v-for="record in failure.verified_records" :key="`task-v-${record.collateral_id}`">
              {{ record.抵押物类型 }}（{{ record.押品编号 }}） · {{ record.证明编号 }} · {{ record.核验状态 }}
            </li>
          </ul>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import {
  closeContract,
  deliverReceipt,
  loadReleaseBoard,
  verifyCertificate,
  type ReleaseBoard,
  type VerifiedRecord,
} from '@/api/release'

const props = defineProps<{ contractId: number }>()
const emit = defineEmits<{ close: []; changed: [] }>()

const board = ref<ReleaseBoard | null>(null)
const errorMessage = ref('')
const busy = ref(false)
const failure = ref<{ message: string; reasons: string[]; verified_records: VerifiedRecord[] } | null>(null)

async function reload() {
  try {
    board.value = await loadReleaseBoard(props.contractId)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '收尾待办读取失败'
  }
}

async function apply(action: () => Promise<{ board?: ReleaseBoard; ok: boolean; message: string; reasons?: string[]; verified_records?: VerifiedRecord[] }>) {
  busy.value = true
  failure.value = null
  try {
    const result = await action()
    if (result.board) board.value = result.board
    if (!result.ok) {
      failure.value = {
        message: result.message,
        reasons: result.reasons ?? [result.message],
        verified_records: result.verified_records ?? [],
      }
    }
    await reload()
    emit('changed')
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '收尾办理失败'
  } finally {
    busy.value = false
  }
}

function verify(certificateId: number) {
  void apply(() => verifyCertificate(certificateId, true))
}

function deliver(collateralId: number) {
  void apply(() => deliverReceipt(collateralId, board.value?.release_case.客户))
}

function close() {
  void apply(() => closeContract(props.contractId, '合同经办'))
}

onMounted(reload)
</script>
