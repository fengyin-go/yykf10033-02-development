"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ChannelMgmtService(BaseModuleService):
    MODULE = "channel_mgmt"
    ENTITY = "渠道单"
    OPERATION_TERM = "审核渠道"
    LIST_FIELDS = ["渠道名称", "合作类型", "引流数量", "转化率", "佣金比例", "签约日期", "合作状态", "备注说明"]
    REQUIRED_FIELDS = ["渠道名称", "合作类型", "引流数量"]
    STATUS_ORDER = ["草稿", "待审核", "合作中", "已终止"]
    ACTION_RULES = {"审核渠道": "合作中", "调整佣金": "待审核", "终止合作": "已终止"}
    NEGATIVE_ACTIONS = []
