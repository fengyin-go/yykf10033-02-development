"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FeeMgmtService(BaseModuleService):
    MODULE = "fee_mgmt"
    ENTITY = "费用单"
    OPERATION_TERM = "审核费用"
    LIST_FIELDS = ["关联合同", "费用类型", "费用金额", "收费日期", "收费方式", "经办人员", "是否开票", "备注说明"]
    REQUIRED_FIELDS = ["关联合同", "费用类型", "费用金额"]
    STATUS_ORDER = ["草稿", "待审核", "已收取", "已退还"]
    ACTION_RULES = {"审核费用": "已收取", "退回费用": "草稿", "开票处理": "已收取"}
    NEGATIVE_ACTIONS = []
