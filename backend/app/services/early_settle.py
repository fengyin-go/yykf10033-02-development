"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class EarlySettleService(BaseModuleService):
    MODULE = "early_settle"
    ENTITY = "提前还款单"
    OPERATION_TERM = "审批结清"
    LIST_FIELDS = ["关联合同", "剩余本金", "申请日期", "违约金", "实还日期", "处理状态", "经办人员", "备注说明"]
    REQUIRED_FIELDS = ["关联合同", "剩余本金", "申请日期"]
    STATUS_ORDER = ["草稿", "待审批", "已结清", "已驳回"]
    ACTION_RULES = {"审批结清": "已结清", "退回协商": "草稿", "执行结清": "已驳回"}
    NEGATIVE_ACTIONS = []
