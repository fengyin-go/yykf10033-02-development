"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class GuaranteeService(BaseModuleService):
    MODULE = "guarantee"
    ENTITY = "担保单"
    OPERATION_TERM = "审核担保"
    LIST_FIELDS = ["关联申请", "担保人", "担保方式", "担保金额", "担保期限", "担保状态", "反担保物", "备注说明"]
    REQUIRED_FIELDS = ["关联申请", "担保人", "担保方式"]
    STATUS_ORDER = ["草稿", "待审核", "已生效", "已解除"]
    ACTION_RULES = {"审核担保": "已生效", "追偿担保": "草稿", "解除担保": "已解除"}
    NEGATIVE_ACTIONS = []
