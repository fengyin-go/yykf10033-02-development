"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class BlacklistService(BaseModuleService):
    MODULE = "blacklist"
    ENTITY = "黑名单"
    OPERATION_TERM = "审核名单"
    LIST_FIELDS = ["人员姓名", "身份证号", "列入原因", "列入日期", "列入来源", "解除条件", "名单状态", "备注说明"]
    REQUIRED_FIELDS = ["人员姓名", "身份证号", "列入原因"]
    STATUS_ORDER = ["草稿", "待审核", "已列管", "已解除"]
    ACTION_RULES = {"审核名单": "已列管", "申请解除": "待审核", "执行解除": "已解除"}
    NEGATIVE_ACTIONS = []
