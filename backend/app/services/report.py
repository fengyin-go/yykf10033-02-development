"""__NAME__领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ReportService(BaseModuleService):
    MODULE = "report"
    ENTITY = "报表"
    OPERATION_TERM = "签认报表"
    LIST_FIELDS = ["报表名称", "统计周期", "放款总额", "还款总额", "逾期率", "坏账率", "生成日期", "备注说明"]
    REQUIRED_FIELDS = ["报表名称", "统计周期", "放款总额"]
    STATUS_ORDER = ["草稿", "待签认", "已签认", "已发布"]
    ACTION_RULES = {"签认报表": "已签认", "补充说明": "草稿", "发布报表": "已发布"}
    NEGATIVE_ACTIONS = []
