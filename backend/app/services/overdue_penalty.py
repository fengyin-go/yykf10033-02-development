"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class OverduePenaltyService(BaseModuleService):
    MODULE = "overdue_penalty"
    ENTITY = "罚息单"
    OPERATION_TERM = "审批减免"
    LIST_FIELDS = ["关联合同", "逾期本金", "罚息天数", "罚息利率", "罚息金额", "计算日期", "减免金额", "备注说明"]
    REQUIRED_FIELDS = ["关联合同", "逾期本金", "罚息天数"]
    STATUS_ORDER = ["草稿", "待审批", "已执行", "已减免"]
    ACTION_RULES = {"审批减免": "已执行", "退回重算": "草稿", "执行罚息": "已减免"}
    NEGATIVE_ACTIONS = []
