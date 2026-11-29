"""解押办理路由：结清合同解押看板、证明登记核验、回执交付与收尾。

固定路径必须注册在通用资源路由 /api/{module} 之前，由 app.main 统一挂载。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import release

router = APIRouter(prefix="/api/release", tags=["解押办理"])


class CertificatePayload(BaseModel):
    certificate_no: str
    certificate_type: str | None = None
    batch: str | None = None
    submitter: str | None = None


class VerifyPayload(BaseModel):
    approved: bool = True
    remark: str | None = None


class DeliverPayload(BaseModel):
    signer: str | None = None


class ClosePayload(BaseModel):
    operator: str | None = None


@router.get("/contracts")
def list_release_contracts() -> dict[str, Any]:
    """结清合同解押办理清单。"""
    return {"items": release.list_settled_contracts()}


@router.get("/contracts/{contract_id}")
def get_release_board(contract_id: int) -> dict[str, Any]:
    """合同解押看板：待核证明、可交付回执、已交付回执与核验记录。"""
    board = release.get_board(contract_id)
    if board is None:
        raise HTTPException(status_code=404, detail=f"合同 {contract_id} 不存在或已归档")
    return board


@router.get("/contracts/{contract_id}/pickup")
def get_release_pickup(contract_id: int) -> dict[str, Any]:
    """客户领取视角：此刻实际能领走的回执，以及不能交付的原因。"""
    pickup = release.get_pickup(contract_id)
    if pickup is None:
        raise HTTPException(status_code=404, detail=f"合同 {contract_id} 不存在或已归档")
    return pickup


@router.post("/collaterals/{collateral_id}/certificates")
def register_certificate(collateral_id: int, payload: CertificatePayload) -> dict[str, Any]:
    """在抵押物列表登记解除证明，证明必须对应该押品本轮登记批次。"""
    result = release.register_certificate(
        collateral_id,
        payload.certificate_no,
        certificate_type=payload.certificate_type,
        batch=payload.batch,
        submitter=payload.submitter,
    )
    if not result.get("ok") and "不存在" in result.get("message", ""):
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.post("/certificates/{certificate_id}/verify")
def verify_certificate(certificate_id: int, payload: VerifyPayload) -> dict[str, Any]:
    """核验解除证明；通过且合同已结清时确认押品解除。"""
    result = release.verify_certificate(
        certificate_id, approved=payload.approved, remark=payload.remark or "")
    if not result.get("ok") and "不存在" in result.get("message", ""):
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.post("/collaterals/{collateral_id}/receipt")
def deliver_receipt(collateral_id: int, payload: DeliverPayload) -> dict[str, Any]:
    """交付解押回执；重复签收只计一次。"""
    result = release.deliver_receipt(collateral_id, signer=payload.signer)
    if not result.get("ok") and "不存在" in result.get("message", ""):
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.post("/contracts/{contract_id}/close")
def close_contract(contract_id: int, payload: ClosePayload) -> dict[str, Any]:
    """完成合同收尾：两件押品都确认解除后才允许。"""
    result = release.close_contract(contract_id, operator=payload.operator)
    if not result.get("ok") and "不存在" in result.get("message", ""):
        raise HTTPException(status_code=404, detail=result["message"])
    return result
