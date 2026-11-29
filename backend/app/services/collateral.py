"""抵押物管理领域服务：登记押品、登记解除证明并校验后确认解除。

“解除抵押”不再是无条件流转：必须存在本轮登记、已核验的解除证明，
且合同款项已结清，才允许把押品置为“已解押”，并回写合同收尾待办。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
import app.services.release as release


class CollateralService(BaseModuleService):
    MODULE = "collateral"
    ENTITY = "抵押物"
    OPERATION_TERM = "审核抵押"
    LIST_FIELDS = [
        "关联申请", "关联合同", "押品编号", "抵押物类型", "评估价值", "抵押率",
        "登记日期", "登记批次", "解押日期", "权属状态", "备注说明",
    ]
    REQUIRED_FIELDS = ["关联申请", "抵押物类型", "评估价值"]
    STATUS_ORDER = ["草稿", "待审核", "已登记", "已解押"]
    ACTION_RULES = {"审核抵押": "已登记", "办理登记": "草稿", "解除抵押": "已解押"}
    NEGATIVE_ACTIONS = []

    def create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        entry, missing = super().create_entry(values)
        if entry is None:
            return entry, missing
        if values.get("本轮登记") is not None:
            raw = values.get("本轮登记")
            entry["本轮登记"] = raw not in (False, "False", "false", "否", 0, "0")
        else:
            entry["本轮登记"] = True
        if not entry.get("押品编号"):
            entry["押品编号"] = f"COL-{int(entry['id']):04d}"
        if not entry.get("登记批次"):
            entry["登记批次"] = f"REG-{int(entry['id']):04d}-A"
        if not entry.get("回执状态"):
            entry["回执状态"] = release.RECEIPT_PENDING
        cert_no = str(values.get("证明编号") or "").strip()
        if cert_no:
            result = release.register_certificate(
                int(entry["id"]),
                cert_no,
                certificate_type=values.get("证明类型"),
                batch=values.get("登记批次") or entry.get("登记批次"),
                submitter=values.get("提交人"),
            )
            entry["证明状态"] = (
                result.get("certificate", {}).get("核验状态")
                if result.get("ok") else "登记失败"
            )
        return entry, missing

    def run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        if action == "解除抵押":
            entry, message = release.confirm_release_via_action(entry_id)
            return entry, message
        return super().run_action(entry_id, action)
