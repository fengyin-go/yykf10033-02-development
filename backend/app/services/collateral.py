"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CollateralService(BaseModuleService):
    MODULE = "collateral"
    ENTITY = "抵押物"
    OPERATION_TERM = "审核抵押"
    LIST_FIELDS = ["关联申请", "抵押物类型", "评估价值", "抵押率", "登记日期", "解押日期", "权属状态", "备注说明"]
    REQUIRED_FIELDS = ["关联申请", "抵押物类型", "评估价值"]
    STATUS_ORDER = ["草稿", "待审核", "已登记", "已解押"]
    ACTION_RULES = {"审核抵押": "已登记", "办理登记": "草稿", "解除抵押": "已解押"}
    NEGATIVE_ACTIONS = []
