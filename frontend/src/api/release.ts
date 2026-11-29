/** 解押办理数据层：结清合同解押看板、客户领取视角与办理动作。 */
import { request } from './client'

export type CertificateView = {
  id: number
  证明编号: string
  证明类型: string
  登记批次: string
  核验状态: string
  核验意见: string
  提交时间: string
  交付状态: string
  签收时间: string
  签收人: string
  是否本轮: boolean
  [key: string]: string | number | boolean | undefined | null
}

export type ReleaseItem = {
  collateral_id: number
  押品编号: string
  抵押物类型: string
  评估价值: string
  登记批次: string
  登记日期: string
  关联合同: string
  collateral_status: string
  release_confirmed: boolean
  解押日期: string
  certificate: CertificateView | null
  certificate_status: string
  certificate_pending: boolean
  certificate_verified: boolean
  certificate_rejected: boolean
  receipt_status: string
  receipt_delivered: boolean
  签收时间: string
  签收人: string
  签收次数: number
  重复签收次数: number
  deliverable: boolean
  blocked_reasons: string[]
  historical_certificates: CertificateView[]
}

export type VerifiedRecord = {
  collateral_id: number
  押品编号: string
  抵押物类型: string
  登记批次: string
  证明编号: string
  证明类型: string
  核验状态: string
  核验意见: string
  押品是否解除: boolean
  回执状态: string
}

export type ReleaseBoard = {
  contract: {
    id: number
    合同编号: string
    关联申请: string
    借款金额: number
    status: string
    合同状态: string
    收尾状态: string
    收尾待办: string
  }
  release_case: {
    解押办理编号: string
    客户: string
    合同结清: boolean
    押品件数: number
  }
  items: ReleaseItem[]
  pending_certificates: ReleaseItem[]
  deliverable_receipts: ReleaseItem[]
  delivered_receipts: ReleaseItem[]
  historical_certificates: CertificateView[]
  verified_records: VerifiedRecord[]
  summary: {
    押品总数: number
    已解除押品数: number
    待核证明数: number
    可交付回执数: number
    已交付回执数: number
    收尾状态: string
  }
  can_close: boolean
  blocked_reasons: string[]
  settled: boolean
}

export type ReleaseContractRow = {
  contract_id: number
  合同编号: string
  关联申请: string
  客户: string
  解押办理编号: string
  合同结清: boolean
  押品总数: number
  已解除押品数: number
  待核证明数: number
  可交付回执数: number
  已交付回执数: number
  收尾状态: string
  can_close: boolean
  blocked_reasons: string[]
}

export type ReleasePickup = {
  contract: ReleaseBoard['contract']
  release_case: ReleaseBoard['release_case']
  settled: boolean
  available_receipts: ReleaseItem[]
  unavailable_receipts: ReleaseItem[]
  delivered_receipts: ReleaseItem[]
  verified_records: VerifiedRecord[]
  notice: string
}

export type ReleaseActionResult = {
  ok: boolean
  message: string
  reasons?: string[]
  verified_records?: VerifiedRecord[]
  board?: ReleaseBoard
  duplicate?: boolean
  counted_once?: boolean
  items?: ReleaseItem[]
  delivered_receipts?: ReleaseItem[]
  pending_certificates?: ReleaseItem[]
  certificate?: CertificateView
  item?: ReleaseItem
}

async function readJson<T>(response: Response, fallback: string): Promise<T> {
  if (!response.ok) {
    let detail = fallback
    try {
      const payload = (await response.json()) as { detail?: string }
      if (payload?.detail) detail = payload.detail
    } catch {
      /* 保留默认说明 */
    }
    throw new Error(detail)
  }
  return (await response.json()) as T
}

export async function listReleaseContracts(): Promise<ReleaseContractRow[]> {
  const response = await request('/api/release/contracts')
  const payload = await readJson<{ items: ReleaseContractRow[] }>(response, '解押办理清单读取失败')
  return payload.items
}

export async function loadReleaseBoard(contractId: number): Promise<ReleaseBoard> {
  const response = await request(`/api/release/contracts/${contractId}`)
  return await readJson<ReleaseBoard>(response, '解押看板读取失败')
}

export async function loadReleasePickup(contractId: number): Promise<ReleasePickup> {
  const response = await request(`/api/release/contracts/${contractId}/pickup`)
  return await readJson<ReleasePickup>(response, '可领取回执读取失败')
}

export async function registerCertificate(
  collateralId: number,
  payload: { certificate_no: string; certificate_type?: string; batch?: string; submitter?: string },
): Promise<ReleaseActionResult> {
  const response = await request(`/api/release/collaterals/${collateralId}/certificates`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
  return await readJson<ReleaseActionResult>(response, '解除证明登记失败')
}

export async function verifyCertificate(
  certificateId: number,
  approved = true,
  remark = '',
): Promise<ReleaseActionResult> {
  const response = await request(`/api/release/certificates/${certificateId}/verify`, {
    method: 'POST',
    body: JSON.stringify({ approved, remark }),
  })
  return await readJson<ReleaseActionResult>(response, '解除证明核验失败')
}

export async function deliverReceipt(
  collateralId: number,
  signer?: string,
): Promise<ReleaseActionResult> {
  const response = await request(`/api/release/collaterals/${collateralId}/receipt`, {
    method: 'POST',
    body: JSON.stringify({ signer }),
  })
  return await readJson<ReleaseActionResult>(response, '解押回执交付失败')
}

export async function closeContract(
  contractId: number,
  operator?: string,
): Promise<ReleaseActionResult> {
  const response = await request(`/api/release/contracts/${contractId}/close`, {
    method: 'POST',
    body: JSON.stringify({ operator }),
  })
  return await readJson<ReleaseActionResult>(response, '合同收尾失败')
}
