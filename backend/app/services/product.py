"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ProductService(BaseModuleService):
    MODULE = "product"
    ENTITY = "产品单"
    OPERATION_TERM = "确认产品"
    LIST_FIELDS = ["产品名称", "利率区间", "期限范围", "额度上限", "适用客群", "风控规则", "产品状态", "备注说明"]
    REQUIRED_FIELDS = ["产品名称", "利率区间", "期限范围"]
    STATUS_ORDER = ["草稿", "待确认", "已上线", "已停售"]
    ACTION_RULES = {"确认产品": "已上线", "调整参数": "待确认", "停售产品": "已停售"}
    NEGATIVE_ACTIONS = []
