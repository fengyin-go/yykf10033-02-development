"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CustomerProfileService(BaseModuleService):
    MODULE = "customer_profile"
    ENTITY = "客户"
    OPERATION_TERM = "审核建档"
    LIST_FIELDS = ["客户姓名", "身份证号", "联系电话", "职业信息", "年收入", "家庭住址", "信用等级", "备注说明"]
    REQUIRED_FIELDS = ["客户姓名", "身份证号", "联系电话"]
    STATUS_ORDER = ["草稿", "待审核", "已建档", "已注销"]
    ACTION_RULES = {"审核建档": "已建档", "更新信息": "待审核", "注销客户": "已注销"}
    NEGATIVE_ACTIONS = []
