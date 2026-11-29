"""业务路由汇总：解押办理等固定路径路由在前，通用资源路由在后。"""
from __future__ import annotations

from app.routers import release, resource

ROUTERS = [release, resource]
