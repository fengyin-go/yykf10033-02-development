"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DisburseService(BaseModuleService):
    MODULE = "disburse"
    ENTITY = "放款单"
    OPERATION_TERM = "审批放款"
    LIST_FIELDS = ["关联合同", "放款金额", "收款账户", "计划放款", "实际放款", "放款状态", "经办人员", "备注说明"]
    REQUIRED_FIELDS = ["关联合同", "放款金额", "收款账户"]
    STATUS_ORDER = ["草稿", "待审批", "已放款", "已冻结"]
    ACTION_RULES = {"审批放款": "已放款", "冻结放款": "已冻结", "执行放款": "待审批"}
    NEGATIVE_ACTIONS = []
