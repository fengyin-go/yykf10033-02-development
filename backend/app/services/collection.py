"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CollectionService(BaseModuleService):
    MODULE = "collection"
    ENTITY = "催收单"
    OPERATION_TERM = "审核催收"
    LIST_FIELDS = ["关联合同", "逾期金额", "逾期天数", "催收方式", "催收日期", "催收结果", "催收人员", "备注说明"]
    REQUIRED_FIELDS = ["关联合同", "逾期金额", "逾期天数"]
    STATUS_ORDER = ["草稿", "待审核", "催收中", "已回收"]
    ACTION_RULES = {"审核催收": "催收中", "升级措施": "待审核", "确认回收": "已回收"}
    NEGATIVE_ACTIONS = []
