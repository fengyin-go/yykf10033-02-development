"""解押办理领域服务：结清合同收尾、解除证明核验与回执交付。

业务约束（与合同收尾待办一一对应）：
1. 合同必须已结清，款项未结清时即使收到解除证明也不能交付解押回执。
2. 解除证明必须对应同一件押品及其本轮登记批次，旧登记证明不能替代。
3. 一件押品只有在“本轮证明核验通过 + 合同已结清”后才确认解除。
4. 合同收尾必须等全部押品都已确认解除，且同一件押品的回执重复签收只计一次。
5. 每次证明核验、确认解除、回执签收都会回写合同收尾待办。

数据仍保存在 app.store 的内存表里，便于与现有模块共享同一份数据。
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

import app.store as _store_mod

CONTRACT_MODULE = "contract"
COLLATERAL_MODULE = "collateral"
CERT_MODULE = "release_certificate"
TASK_MODULE = "release_task"

CERT_PENDING = "待核验"
CERT_VERIFIED = "已核验"
CERT_REJECTED = "已退回"
RECEIPT_PENDING = "未交付"
RECEIPT_DELIVERED = "已交付"


def _store():
    """动态取当前仓库实例，兼容测试里的 importlib.reload。"""
    return _store_mod.store


def _today() -> str:
    return _dt.date.today().isoformat()


def _next_id(module: str) -> int:
    rows = _store().rows(module)
    return max((int(row.get("id", 0)) for row in rows), default=0) + 1


def _contract_no(contract: dict[str, Any]) -> str:
    return str(contract.get("合同编号") or "")


def _case_no(contract: dict[str, Any]) -> str:
    return str(contract.get("解押办理编号") or f"REL-{int(contract.get('id', 0)):04d}")


def _is_settled(contract: dict[str, Any]) -> bool:
    """合同款项是否已结清；只有“已结清”合同才允许交付回执与收尾。"""
    return contract.get("status") == "已结清"


def _batch_of(collateral: dict[str, Any]) -> str:
    return str(collateral.get("登记批次") or f"REG-{int(collateral.get('id', 0)):04d}-A")


def _find_contract_for_collateral(collateral: dict[str, Any]) -> dict[str, Any] | None:
    contract_no = str(collateral.get("关联合同") or "")
    if contract_no:
        for row in _store().rows(CONTRACT_MODULE):
            if row.get("合同编号") == contract_no:
                return row
    linked_app = str(collateral.get("关联申请") or "")
    if linked_app:
        for row in _store().rows(CONTRACT_MODULE):
            if row.get("关联申请") == linked_app and row.get("status") in ("已结清", "已生效"):
                return row
    return None


def _collateral_rows_for(
    contract: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """按合同取本轮押品和历史登记押品，历史登记不参与解押办理。"""
    contract_no = _contract_no(contract)
    linked_app = str(contract.get("关联申请") or "")
    current: list[dict[str, Any]] = []
    historical: list[dict[str, Any]] = []
    for row in _store().rows(COLLATERAL_MODULE):
        linked = (
            (contract_no and row.get("关联合同") == contract_no)
            or (linked_app and str(row.get("关联申请") or "") == linked_app)
        )
        if not linked:
            continue
        if row.get("本轮登记") is False or row.get("status") == "已失效":
            historical.append(row)
            continue
        current.append(row)
    current.sort(key=lambda row: (str(row.get("押品编号") or ""), int(row.get("id", 0))))
    historical.sort(key=lambda row: int(row.get("id", 0)))
    return current, historical


def _certificates_for(collateral_id: int) -> list[dict[str, Any]]:
    return [
        row for row in _store().rows(CERT_MODULE)
        if int(row.get("关联抵押物", 0)) == collateral_id
    ]


def _certificate_is_current(cert: dict[str, Any], collateral: dict[str, Any]) -> bool:
    return (
        bool(cert.get("是否本轮", True))
        and cert.get("核验状态") != "已替换"
        and str(cert.get("登记批次") or "") == _batch_of(collateral)
    )


def _certificate_reject_reason(cert: dict[str, Any], collateral: dict[str, Any]) -> str:
    if cert.get("核验状态") == "已替换":
        return f"已被补交证明替换（{cert.get('核验意见') or '同批次补交'}）"
    return (
        f"旧登记证明（登记批次 {cert.get('登记批次')}）"
        f"不能替代本轮登记（{_batch_of(collateral)}）"
    )


def _current_certificate(collateral: dict[str, Any]) -> dict[str, Any] | None:
    candidates = [
        cert for cert in _certificates_for(int(collateral.get("id", 0)))
        if _certificate_is_current(cert, collateral)
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda cert: int(cert.get("id", 0)))


def _historical_certificates(collateral: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        cert for cert in _certificates_for(int(collateral.get("id", 0)))
        if not _certificate_is_current(cert, collateral)
    ]


def _certificate_summary(cert: dict[str, Any] | None) -> dict[str, Any] | None:
    if cert is None:
        return None
    return {
        "id": cert.get("id"),
        "证明编号": cert.get("证明编号"),
        "证明类型": cert.get("证明类型"),
        "登记批次": cert.get("登记批次"),
        "核验状态": cert.get("核验状态"),
        "核验意见": cert.get("核验意见") or "",
        "提交时间": cert.get("提交时间"),
        "交付状态": cert.get("交付状态"),
        "签收时间": cert.get("签收时间") or "—",
        "签收人": cert.get("签收人") or "—",
        "是否本轮": bool(cert.get("是否本轮", True)),
    }


def _release_confirmed(collateral: dict[str, Any]) -> bool:
    return collateral.get("status") == "已解押"


def _receipt_delivered(collateral: dict[str, Any]) -> bool:
    return collateral.get("回执状态") == RECEIPT_DELIVERED


def _item(contract: dict[str, Any], collateral: dict[str, Any]) -> dict[str, Any]:
    cert = _current_certificate(collateral)
    cert_status = str((cert or {}).get("核验状态") or "未提交")
    released = _release_confirmed(collateral)
    delivered = _receipt_delivered(collateral)
    reasons: list[str] = []
    if not _is_settled(contract):
        reasons.append("合同款项未结清，不能交付解押回执")
    if cert is None:
        reasons.append(
            f"缺少本轮登记（{_batch_of(collateral)}）的解除证明"
        )
    elif cert_status == CERT_PENDING:
        reasons.append("解除证明待核验")
    elif cert_status == CERT_REJECTED:
        reasons.append("解除证明核验未通过，需补交")
    if not released:
        reasons.append("抵押物尚未确认解除")
    if delivered:
        reasons.append("回执已签收")

    deliverable = (
        _is_settled(contract)
        and cert is not None
        and cert_status == CERT_VERIFIED
        and released
        and not delivered
    )
    if deliverable:
        reasons = []

    historical = _historical_certificates(collateral)
    return {
        "collateral_id": collateral.get("id"),
        "押品编号": collateral.get("押品编号") or f"COL-{int(collateral.get('id', 0)):04d}",
        "抵押物类型": collateral.get("抵押物类型"),
        "评估价值": collateral.get("评估价值"),
        "登记批次": _batch_of(collateral),
        "登记日期": collateral.get("登记日期"),
        "关联合同": collateral.get("关联合同") or _contract_no(contract),
        "collateral_status": collateral.get("status"),
        "release_confirmed": released,
        "解押日期": collateral.get("解押日期") or "—",
        "certificate": _certificate_summary(cert),
        "certificate_status": cert_status,
        "certificate_pending": cert_status == CERT_PENDING,
        "certificate_verified": cert_status == CERT_VERIFIED,
        "certificate_rejected": cert_status == CERT_REJECTED,
        "receipt_status": collateral.get("回执状态") or RECEIPT_PENDING,
        "receipt_delivered": delivered,
        "签收时间": collateral.get("签收时间") or "—",
        "签收人": collateral.get("签收人") or "—",
        "签收次数": int(collateral.get("签收次数") or (1 if delivered else 0)),
        "重复签收次数": int(collateral.get("重复签收次数") or 0),
        "deliverable": deliverable,
        "legacy_release": released and cert is None,
        "blocked_reasons": reasons,
        "historical_certificates": [
            {
                **(_certificate_summary(item) or {}),
                "不可用原因": _certificate_reject_reason(item, collateral),
            }
            for item in historical
        ],
    }


def _verified_records(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for item in items:
        cert = item.get("certificate")
        if not cert or cert.get("核验状态") != CERT_VERIFIED:
            continue
        records.append({
            "collateral_id": item["collateral_id"],
            "押品编号": item["押品编号"],
            "抵押物类型": item["抵押物类型"],
            "登记批次": item["登记批次"],
            "证明编号": cert.get("证明编号"),
            "证明类型": cert.get("证明类型"),
            "核验状态": cert.get("核验状态"),
            "核验意见": cert.get("核验意见"),
            "押品是否解除": item.get("release_confirmed"),
            "回执状态": item.get("receipt_status"),
        })
    return records


def _status_text(item: dict[str, Any]) -> str:
    if item.get("release_confirmed") and item.get("receipt_delivered"):
        return "已解除，回执已签收"
    if item.get("release_confirmed"):
        return "已确认解除，回执待签收"
    if item.get("legacy_release"):
        return "历史已解除（无本轮证明）"
    if item.get("certificate_pending"):
        return "解除证明待核验"
    if item.get("certificate_rejected"):
        return "证明核验未通过，需补交"
    if item.get("certificate_verified"):
        return "证明已核验，待确认解除"
    return "待提交解除证明"


def _find_task(contract: dict[str, Any]) -> dict[str, Any] | None:
    contract_id = int(contract.get("id", 0))
    contract_no = _contract_no(contract)
    for row in _store().rows(TASK_MODULE):
        if int(row.get("合同ID", 0)) == contract_id or (
            contract_no and row.get("合同编号") == contract_no
        ):
            return row
    return None


def _customer_name(contract: dict[str, Any]) -> str:
    linked = str(contract.get("关联申请") or "")
    if not linked:
        return "客户"
    for app_row in _store().rows("application"):
        name = str(app_row.get("申请人") or "")
        if name and linked.endswith(name):
            return name
    return "客户"


def _ensure_task(contract: dict[str, Any]) -> dict[str, Any]:
    existing = _find_task(contract)
    if existing is not None:
        return existing
    contract_id = int(contract.get("id", 0))
    contract_no = _contract_no(contract)
    row = {
        "id": _next_id(TASK_MODULE),
        "关联合同": contract_no,
        "合同ID": contract_id,
        "合同编号": contract_no,
        "解押办理编号": _case_no(contract),
        "关联申请": contract.get("关联申请"),
        "客户": _customer_name(contract),
        "押品总数": 0,
        "已解除数": 0,
        "已交付回执数": 0,
        "待核证明数": 0,
        "收尾状态": "待办理",
        "待办摘要": "",
        "更新时间": _today(),
    }
    _store().rows(TASK_MODULE).append(row)
    return row


def _write_back(contract: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    """把押品确认解除、回执签收的结果回写到合同收尾待办。"""
    task = _ensure_task(contract)
    total = len(items)
    released = sum(1 for item in items if item.get("release_confirmed"))
    delivered = sum(1 for item in items if item.get("receipt_delivered"))
    pending = sum(1 for item in items if item.get("certificate_pending"))
    all_released = total > 0 and released == total
    closed = contract.get("收尾状态") == "已收尾"
    if closed:
        closing_status = "已收尾"
    elif all_released:
        closing_status = "待收尾"
    elif pending or any(item.get("certificate") for item in items) or released:
        closing_status = "办理中"
    else:
        closing_status = "待办理"

    summary = "；".join(
        f"{item.get('抵押物类型') or item.get('押品编号')}：{_status_text(item)}"
        for item in items
    )
    task.update({
        "status": closing_status,
        "pending": closing_status != "已收尾",
        "押品总数": total,
        "已解除数": released,
        "已交付回执数": delivered,
        "待核证明数": pending,
        "收尾状态": closing_status,
        "待办摘要": summary,
        "更新时间": _today(),
    })
    contract["收尾状态"] = closing_status
    contract["收尾待办"] = summary
    contract["解押办理编号"] = _case_no(contract)
    if closed:
        contract["合同状态"] = "已结清已收尾"
    elif all_released:
        contract["合同状态"] = "已结清待收尾（押品已解除）"
    elif contract.get("合同状态") in ("", None):
        contract["合同状态"] = "已结清待收尾"
    return task


def get_board(contract_id: int) -> dict[str, Any] | None:
    contract = _store().find(CONTRACT_MODULE, contract_id)
    if contract is None:
        return None
    current, historical = _collateral_rows_for(contract)
    items = [_item(contract, row) for row in current]
    verified = _verified_records(items)
    pending_certificates = [
        item for item in items if item.get("certificate_pending")
    ]
    deliverable_receipts = [
        item for item in items if item.get("deliverable")
    ]
    delivered_receipts = [
        item for item in items if item.get("receipt_delivered")
    ]
    all_released = bool(items) and all(item.get("release_confirmed") for item in items)
    blocked: list[str] = []
    if not _is_settled(contract):
        blocked.append("合同款项未结清，不能完成收尾")
    if not items:
        blocked.append("合同未关联本轮抵押物")
    for item in items:
        if item.get("release_confirmed"):
            continue
        if item.get("certificate") is None:
            blocked.append(
                f"{item.get('抵押物类型')}（{item.get('押品编号')}）缺少本轮解除证明"
            )
        elif item.get("certificate_pending"):
            blocked.append(
                f"{item.get('抵押物类型')}（{item.get('押品编号')}）解除证明待核验"
            )
        elif item.get("certificate_rejected"):
            blocked.append(
                f"{item.get('抵押物类型')}（{item.get('押品编号')}）证明核验未通过"
            )
        else:
            blocked.append(
                f"{item.get('抵押物类型')}（{item.get('押品编号')}）尚未确认解除"
            )
    can_close = _is_settled(contract) and all_released
    if can_close:
        blocked = []

    task = _ensure_task(contract)
    return {
        "contract": {
            "id": contract.get("id"),
            "合同编号": _contract_no(contract),
            "关联申请": contract.get("关联申请"),
            "借款金额": contract.get("借款金额"),
            "status": contract.get("status"),
            "合同状态": contract.get("合同状态"),
            "收尾状态": contract.get("收尾状态") or "待办理",
            "收尾待办": contract.get("收尾待办") or "",
        },
        "release_case": {
            "解押办理编号": _case_no(contract),
            "客户": task.get("客户") or "客户",
            "合同结清": _is_settled(contract),
            "押品件数": len(items),
        },
        "items": items,
        "pending_certificates": pending_certificates,
        "deliverable_receipts": deliverable_receipts,
        "delivered_receipts": delivered_receipts,
        "historical_certificates": [
            {
                **(_certificate_summary(cert) or {}),
                "关联抵押物": cert.get("关联抵押物"),
                "押品编号": cert.get("押品编号"),
                "不可用原因": _certificate_reject_reason(cert, row),
            }
            for row in historical
            for cert in _certificates_for(int(row.get("id", 0)))
        ],
        "verified_records": verified,
        "summary": {
            "押品总数": len(items),
            "已解除押品数": sum(1 for item in items if item.get("release_confirmed")),
            "待核证明数": len(pending_certificates),
            "可交付回执数": len(deliverable_receipts),
            "已交付回执数": len(delivered_receipts),
            "收尾状态": contract.get("收尾状态") or "待办理",
        },
        "can_close": can_close,
        "blocked_reasons": blocked,
        "settled": _is_settled(contract),
    }


def get_pickup(contract_id: int) -> dict[str, Any] | None:
    """客户领取视角：只展示此刻真正能领走的回执，未满足条件的给出原因。"""
    board = get_board(contract_id)
    if board is None:
        return None
    items = board["items"]
    available = [item for item in items if item.get("deliverable")]
    delivered = [item for item in items if item.get("receipt_delivered")]
    unavailable = [
        item for item in items
        if not item.get("deliverable") and not item.get("receipt_delivered")
    ]
    return {
        "contract": board["contract"],
        "release_case": board["release_case"],
        "settled": board["settled"],
        "available_receipts": available,
        "unavailable_receipts": unavailable,
        "delivered_receipts": delivered,
        "verified_records": board["verified_records"],
        "notice": (
            "合同款项未结清，暂不能交付解押回执"
            if not board["settled"]
            else "已按本轮登记证明核验结果列出可领取回执"
        ),
    }


def list_settled_contracts() -> list[dict[str, Any]]:
    """结清合同的解押收尾清单，供解押看板入口使用。"""
    result: list[dict[str, Any]] = []
    for contract in _store().rows(CONTRACT_MODULE):
        if contract.get("status") != "已结清":
            continue
        board = get_board(int(contract.get("id", 0)))
        if board is None:
            continue
        result.append({
            "contract_id": contract.get("id"),
            "合同编号": _contract_no(contract),
            "关联申请": contract.get("关联申请"),
            "客户": board["release_case"]["客户"],
            "解押办理编号": board["release_case"]["解押办理编号"],
            "合同结清": True,
            **board["summary"],
            "can_close": board["can_close"],
            "blocked_reasons": board["blocked_reasons"],
        })
    return result


def _failed(
    message: str,
    reasons: list[str],
    verified_records: list[dict[str, Any]],
    **extra: Any,
) -> dict[str, Any]:
    return {
        "ok": False,
        "message": message,
        "reasons": reasons,
        "verified_records": verified_records,
        **extra,
    }


def register_certificate(
    collateral_id: int,
    certificate_no: str,
    certificate_type: str | None = None,
    batch: str | None = None,
    submitter: str | None = None,
) -> dict[str, Any]:
    """在抵押物列表登记一份解除证明；证明必须落在该押品的本轮登记批次上。"""
    collateral = _store().find(COLLATERAL_MODULE, collateral_id)
    if collateral is None:
        return _failed(f"抵押物 {collateral_id} 不存在", [f"抵押物 {collateral_id} 不存在"], [])
    contract = _find_contract_for_collateral(collateral)
    if contract is None:
        return _failed("抵押物未关联合同，无法登记解除证明", ["抵押物未关联合同"], [])
    if collateral.get("本轮登记") is False or collateral.get("status") == "已失效":
        board = get_board(int(contract.get("id", 0)))
        return _failed(
            "旧登记押品不能办理本轮解押",
            ["旧登记押品不能办理本轮解押"],
            (board or {}).get("verified_records", []),
            board=board,
        )
    batch = str(batch or _batch_of(collateral))
    current_batch = _batch_of(collateral)
    if batch != current_batch:
        board = get_board(int(contract.get("id", 0)))
        return _failed(
            f"证明登记批次与押品本轮登记不一致：{batch} ≠ {current_batch}",
            [f"旧登记证明不能替代本轮登记（{current_batch}）"],
            (board or {}).get("verified_records", []),
            board=board,
        )
    certificate_no = str(certificate_no or "").strip()
    if not certificate_no:
        return _failed("证明编号不能为空", ["证明编号不能为空"], [])

    existing = _current_certificate(collateral)
    superseded: dict[str, Any] | None = None
    if existing and existing.get("核验状态") == CERT_VERIFIED:
        board = get_board(int(contract.get("id", 0)))
        return _failed(
            f"该押品本轮登记已有核验通过的解除证明（{existing.get('证明编号')}），"
            f"不能再用新证明替代",
            ["同一件押品本轮登记已有一份核验通过的解除证明"],
            (board or {}).get("verified_records", []),
            board=board,
        )
    if existing and existing.get("核验状态") in (CERT_PENDING, CERT_REJECTED):
        # 补交：同一押品、同一本轮登记批次允许替换未核验/被退回的证明。
        existing["核验状态"] = "已替换"
        existing["核验意见"] = f"已被补交证明 {certificate_no} 替换"
        existing["是否本轮"] = True
        superseded = existing

    cert = {
        "id": _next_id(CERT_MODULE),
        "关联合同": _contract_no(contract),
        "合同ID": contract.get("id"),
        "关联抵押物": collateral_id,
        "押品编号": collateral.get("押品编号") or f"COL-{collateral_id:04d}",
        "登记批次": batch,
        "证明类型": certificate_type or f"{collateral.get('抵押物类型') or '抵押物'}解除抵押证明",
        "证明编号": certificate_no,
        "提交时间": _today(),
        "核验状态": CERT_PENDING,
        "核验意见": "",
        "是否本轮": True,
        "交付状态": RECEIPT_PENDING,
        "签收时间": "—",
        "签收人": "—",
        "签收次数": 0,
        "提交人": submitter or "合同经办",
    }
    _store().rows(CERT_MODULE).append(cert)
    collateral["证明状态"] = CERT_PENDING
    board = get_board(int(contract.get("id", 0)))
    _write_back(contract, board["items"])
    board = get_board(int(contract.get("id", 0)))
    return {
        "ok": True,
        "message": (
            f"已登记{collateral.get('抵押物类型')}本轮解除证明"
            f"（{certificate_no}），待核验"
            + (f"；原证明 {superseded.get('证明编号')} 已标记替换" if superseded else "")
        ),
        "superseded": _certificate_summary(superseded),
        "certificate": _certificate_summary(cert),
        "board": board,
    }


def _mark_released(contract: dict[str, Any], collateral: dict[str, Any]) -> None:
    collateral["status"] = "已解押"
    collateral["pending"] = False
    collateral["abnormal"] = False
    collateral["证明状态"] = CERT_VERIFIED
    collateral["解押日期"] = _today()
    collateral["权属状态"] = "已解除抵押"
    collateral["回执状态"] = collateral.get("回执状态") or RECEIPT_PENDING


def confirm_release_via_action(collateral_id: int) -> tuple[dict[str, Any] | None, str]:
    """现有抵押物“解除抵押”动作的领域校验：必须有本轮已核验证明且合同已结清。"""
    collateral = _store().find(COLLATERAL_MODULE, collateral_id)
    if collateral is None:
        return None, f"抵押物 {collateral_id} 不存在或已归档"
    contract = _find_contract_for_collateral(collateral)
    if contract is None:
        return None, "抵押物未关联合同，不能确认解除"
    cert = _current_certificate(collateral)
    if cert is None or cert.get("核验状态") != CERT_VERIFIED:
        return None, "缺少本轮登记且已核验的解除证明，不能确认解除"
    if not _is_settled(contract):
        return None, "合同款项未结清，不能确认解除押品"
    if collateral.get("status") == "已解押":
        return collateral, "抵押物此前已确认解除"
    _mark_released(contract, collateral)
    board = get_board(int(contract.get("id", 0)))
    _write_back(contract, board["items"])
    return collateral, f"{collateral.get('抵押物类型')}已确认解除"


def verify_certificate(
    certificate_id: int,
    approved: bool = True,
    remark: str = "",
) -> dict[str, Any]:
    """核验解除证明；核验通过且合同已结清时同步确认押品解除并回写收尾待办。"""
    cert = _store().find(CERT_MODULE, certificate_id)
    if cert is None:
        return _failed(f"解除证明 {certificate_id} 不存在", ["解除证明不存在"], [])
    if cert.get("核验状态") != CERT_PENDING:
        board = get_board(int(cert.get("合同ID", 0)))
        return _failed(
            f"证明当前状态为{cert.get('核验状态')}，不能重复核验",
            [f"证明当前状态为{cert.get('核验状态')}"],
            (board or {}).get("verified_records", []),
            board=board,
        )
    collateral = _store().find(COLLATERAL_MODULE, int(cert.get("关联抵押物", 0)))
    if collateral is None:
        return _failed("证明关联的抵押物不存在", ["证明关联的抵押物不存在"], [])
    contract = _store().find(CONTRACT_MODULE, int(cert.get("合同ID", 0)))
    if contract is None:
        return _failed("证明关联的合同不存在", ["证明关联的合同不存在"], [])

    if not approved:
        cert["核验状态"] = CERT_REJECTED
        cert["核验意见"] = remark or "材料不完整，需补交"
        collateral["证明状态"] = CERT_REJECTED
        board = get_board(int(contract.get("id", 0)))
        _write_back(contract, board["items"])
        board = get_board(int(contract.get("id", 0)))
        return {
            "ok": True,
            "message": (
                f"{collateral.get('抵押物类型')}解除证明核验未通过，已退回补交"
            ),
            "certificate": _certificate_summary(cert),
            "board": board,
        }

    cert["核验状态"] = CERT_VERIFIED
    cert["核验意见"] = remark or "核验通过"
    collateral["证明状态"] = CERT_VERIFIED
    released = False
    if _is_settled(contract):
        _mark_released(contract, collateral)
        cert["交付状态"] = RECEIPT_PENDING
        released = True
    board = get_board(int(contract.get("id", 0)))
    _write_back(contract, board["items"])
    board = get_board(int(contract.get("id", 0)))
    message = (
        f"{collateral.get('抵押物类型')}解除证明核验通过，已确认解除，回执可交付"
        if released
        else "解除证明核验通过；合同款项未结清，暂不能确认解除与交付回执"
    )
    return {
        "ok": True,
        "message": message,
        "released": released,
        "certificate": _certificate_summary(cert),
        "board": board,
    }


def deliver_receipt(collateral_id: int, signer: str | None = None) -> dict[str, Any]:
    """交付解押回执；同一押品重复签收只计一次。"""
    collateral = _store().find(COLLATERAL_MODULE, collateral_id)
    if collateral is None:
        return _failed(f"抵押物 {collateral_id} 不存在", ["抵押物不存在"], [])
    contract = _find_contract_for_collateral(collateral)
    if contract is None:
        return _failed("抵押物未关联合同", ["抵押物未关联合同"], [])
    board = get_board(int(contract.get("id", 0)))
    item = next(
        (row for row in board["items"] if row["collateral_id"] == collateral_id),
        None,
    )
    if item is None:
        return _failed(
            "该押品不属于合同本轮解押办理范围",
            ["该押品不属于合同本轮解押办理范围"],
            board["verified_records"],
            board=board,
        )

    if item.get("receipt_delivered"):
        collateral["重复签收次数"] = int(collateral.get("重复签收次数") or 0) + 1
        board = get_board(int(contract.get("id", 0)))
        return {
            "ok": True,
            "duplicate": True,
            "counted_once": True,
            "message": (
                f"{item.get('抵押物类型')}回执此前已签收，重复签收不重复计数"
            ),
            "item": item,
            "board": board,
        }

    if not item.get("deliverable"):
        reasons = item.get("blocked_reasons") or ["当前不满足交付解押回执的条件"]
        return _failed(
            f"不能交付{item.get('抵押物类型')}解押回执：" + "；".join(reasons),
            reasons,
            board["verified_records"],
            board=board,
            item=item,
        )

    signer = signer or "客户"
    collateral["回执状态"] = RECEIPT_DELIVERED
    collateral["签收时间"] = _today()
    collateral["签收人"] = signer
    collateral["签收次数"] = 1
    cert = _current_certificate(collateral)
    if cert is not None:
        cert["交付状态"] = RECEIPT_DELIVERED
        cert["签收时间"] = _today()
        cert["签收人"] = signer
        cert["签收次数"] = 1
    board = get_board(int(contract.get("id", 0)))
    _write_back(contract, board["items"])
    board = get_board(int(contract.get("id", 0)))
    return {
        "ok": True,
        "duplicate": False,
        "counted_once": True,
        "message": f"{item.get('抵押物类型')}解押回执已交付{signer}",
        "item": next(
            row for row in board["items"] if row["collateral_id"] == collateral_id
        ),
        "board": board,
    }


def close_contract(contract_id: int, operator: str | None = None) -> dict[str, Any]:
    """完成合同收尾：两件押品都确认解除后才允许。"""
    contract = _store().find(CONTRACT_MODULE, contract_id)
    if contract is None:
        return _failed(f"合同 {contract_id} 不存在或已归档", ["合同不存在"], [])
    board = get_board(contract_id)
    if contract.get("收尾状态") == "已收尾":
        return {
            "ok": True,
            "already_closed": True,
            "message": "合同此前已完成收尾，无需重复办理",
            "items": board["items"],
            "delivered_receipts": board["delivered_receipts"],
            "verified_records": board["verified_records"],
            "board": board,
        }
    if board["can_close"]:
        contract["收尾状态"] = "已收尾"
        contract["收尾待办"] = "两件押品均已解除，收尾完成"
        contract["合同状态"] = "已结清已收尾"
        contract["pending"] = False
        task = _write_back(contract, board["items"])
        task["收尾状态"] = "已收尾"
        task["待办摘要"] = "两件押品均已解除，收尾完成"
        task["经办人"] = operator or "合同经办"
        task["更新时间"] = _today()
        board = get_board(contract_id)
        delivered = len(board["delivered_receipts"])
        return {
            "ok": True,
            "already_closed": False,
            "message": (
                f"合同收尾完成：已核对{len(board['items'])}件押品、"
                f"{delivered}张已交付回执"
            ),
            "items": board["items"],
            "delivered_receipts": board["delivered_receipts"],
            "verified_records": board["verified_records"],
            "board": board,
        }

    reasons = board["blocked_reasons"] or ["押品尚未全部确认解除"]
    return _failed(
        "不能完成合同收尾：" + "；".join(reasons),
        reasons,
        board["verified_records"],
        board=board,
        items=board["items"],
        pending_certificates=board["pending_certificates"],
        deliverable_receipts=board["deliverable_receipts"],
    )
