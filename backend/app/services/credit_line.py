"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CreditLineService(BaseModuleService):
    MODULE = "credit_line"
    ENTITY = "额度单"
    OPERATION_TERM = "审批授信"
    LIST_FIELDS = ["关联客户", "授信金额", "已用额度", "可用额度", "授信起日", "授信止日", "额度状态", "备注说明"]
    REQUIRED_FIELDS = ["关联客户", "授信金额", "已用额度"]
    STATUS_ORDER = ["草稿", "待审批", "已生效", "已冻结"]
    ACTION_RULES = {"审批授信": "已生效", "调整额度": "待审批", "冻结额度": "已冻结"}
    NEGATIVE_ACTIONS = []
