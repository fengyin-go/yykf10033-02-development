"""解押办理领域测试：结清合同收尾、本轮证明核验、回执交付与重复签收。

覆盖题目描述的主线：车辆证明先到、房产补件中；未结清合同不能交付回执；
旧登记证明不能替代本轮登记；两件押品都解除后才能收尾；重复签收只计一次。
"""
from __future__ import annotations

import importlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import app.seed as seed_mod
import app.store as store_mod


def _fresh():
    importlib.reload(seed_mod)
    importlib.reload(store_mod)
    import app.services.release as release
    importlib.reload(release)
    return store_mod.store, release


def _check(condition: bool, message: str, results: dict) -> None:
    if condition:
        results["pass"] += 1
    else:
        results["fail"] += 1
        results["errors"].append(message)
        print(f"  FAIL: {message}")


def _find_task(store, contract_id: int) -> dict:
    return next(
        row for row in store.rows("release_task")
        if int(row.get("合同ID", 0)) == contract_id
    )


def _register_vehicle(release):
    return release.register_certificate(7, "CERT-VEH-0001", certificate_type="车辆解除抵押证明")


def _run_tests() -> dict:
    results = {"pass": 0, "fail": 0, "errors": []}
    check = lambda cond, msg: _check(cond, msg, results)

    # ---------- 1. 初始看板：车辆证明已送达但尚未登记，房产缺证 ----------
    print("=== 1. 结清合同解押看板初始状态 ===")
    store, release = _fresh()
    board = release.get_board(9)
    check(board is not None, "合同9应有解押看板")
    check(len(board["items"]) == 2, f"本轮押品应为2件 (got {len(board['items'])})")
    types = {item["抵押物类型"] for item in board["items"]}
    check(types == {"车辆-乘用车", "房产-住宅"}, f"押品应为车辆和房产 (got {types})")
    vehicle = next(item for item in board["items"] if item["抵押物类型"] == "车辆-乘用车")
    check(vehicle["certificate"] is None, "车辆证明尚未登记")
    check(vehicle["certificate_status"] == "未提交", "车辆证明状态应为未提交")
    check(board["pending_certificates"] == [], "此时没有待核验证明")
    check(board["deliverable_receipts"] == [], "此时没有可交付回执")
    check(not board["can_close"], "缺证时不能收尾")
    check(any("车辆" in r for r in board["blocked_reasons"]), "收尾阻碍应点名车辆")
    check(any("房产" in r for r in board["blocked_reasons"]), "收尾阻碍应点名房产")
    check(all(item["登记批次"].startswith("REG-") for item in board["items"]), "每件押品都有本轮登记批次")
    # 旧登记押品与旧证明只作为历史记录出现，不进入本轮办理
    check(all(item["collateral_id"] != 9 for item in board["items"]), "旧登记押品不进入本轮办理")
    check(any(c["证明编号"] == "CERT-VEH-OLD-0001" for c in board["historical_certificates"]), "旧登记证明应作为历史记录展示")

    # ---------- 2. 登记车辆证明 → 核验 → 可交付回执 ----------
    print("=== 2. 登记并核验车辆证明后回执可交付 ===")
    store, release = _fresh()
    registered = _register_vehicle(release)
    check(registered["ok"], f"登记车辆证明应成功 ({registered['message']})")
    vehicle_cert_id = registered["certificate"]["id"]
    check(registered["board"]["pending_certificates"][0]["抵押物类型"] == "车辆-乘用车", "车辆证明进入待核验")
    result = release.verify_certificate(vehicle_cert_id)
    check(result["ok"], f"核验车辆证明应成功 ({result['message']})")
    board = result["board"]
    check(board["deliverable_receipts"] and board["deliverable_receipts"][0]["抵押物类型"] == "车辆-乘用车",
          "车辆回执应可交付")
    check(board["pending_certificates"] == [], "核验后无待核证明")
    check(not board["can_close"], "房产仍缺证，不能收尾")
    task = _find_task(store, 9)
    check(task["已解除数"] == 1, f"待办已解除数应为1 (got {task['已解除数']})")
    check(task["收尾状态"] == "办理中", f"待办状态应回写为办理中 (got {task['收尾状态']})")

    # ---------- 3. 客户领取视角：只看到车辆 ----------
    print("=== 3. 客户领取视角 ===")
    pickup = release.get_pickup(9)
    check([i["抵押物类型"] for i in pickup["available_receipts"]] == ["车辆-乘用车"], "客户只能领车辆回执")
    check([i["抵押物类型"] for i in pickup["unavailable_receipts"]] == ["房产-住宅"], "房产回执不可领")
    check(any(r["抵押物类型"] == "车辆-乘用车" for r in pickup["verified_records"]), "领取视角应带出已核验车辆记录")

    # ---------- 4. 交付车辆回执；房产缺证收尾失败要给出原因与已核验记录 ----------
    print("=== 4. 交付车辆回执 + 房产缺证时收尾失败 ===")
    store, release = _fresh()
    vehicle_cert_id = _register_vehicle(release)["certificate"]["id"]
    release.verify_certificate(vehicle_cert_id)
    delivered = release.deliver_receipt(7, signer="孙七")
    check(delivered["ok"], f"车辆回执交付应成功 ({delivered['message']})")
    check(delivered["board"]["summary"]["已交付回执数"] == 1, "已交付回执应为1张")

    failed = release.close_contract(9)
    check(not failed["ok"], "房产缺证时不能完成收尾")
    check(not failed["message"].startswith("ok"), "失败应返回可读原因")
    check(any("房产-住宅" in reason for reason in failed["reasons"]), "失败原因应点名房产")
    check(any(r["抵押物类型"] == "车辆-乘用车" and r["证明编号"] == "CERT-VEH-0001"
              for r in failed["verified_records"]), "失败响应应附带已核验车辆记录")
    check(any(item["抵押物类型"] == "车辆-乘用车" and item["receipt_delivered"]
              for item in failed["items"]), "失败响应应展示车辆回执已交付")

    # ---------- 5. 旧登记证明不能替代本轮证明 ----------
    print("=== 5. 旧登记证明不能替代 ===")
    store, release = _fresh()
    mismatch = release.register_certificate(8, "CERT-HOUSE-OLD", batch="REG-0007-OLD")
    check(not mismatch["ok"], "批次不匹配的证明不能登记")
    check(any("本轮登记" in reason for reason in mismatch["reasons"]), "应说明旧登记不能替代本轮")
    old_collateral = release.register_certificate(9, "CERT-VEH-OLD-NEW")
    check(not old_collateral["ok"], "旧登记押品不能再登记本轮证明")

    # ---------- 6. 合同未结清时，核验证明也不能交付回执 ----------
    print("=== 6. 未结清合同不能交付回执 ===")
    store, release = _fresh()
    for row in store.rows("collateral"):
        if row.get("关联申请") == "申请#4-张三":
            row["关联合同"] = "CONT-0004"
            row["押品编号"] = "COL-0003"
            row["登记批次"] = "REG-0003-A"
            row["本轮登记"] = True
            row["回执状态"] = "未交付"
    reg = release.register_certificate(3, "CERT-HOUSE-ZS-01")
    check(reg["ok"], f"未结清合同仍可登记证明 ({reg['message']})")
    cert_id = reg["certificate"]["id"]
    verified = release.verify_certificate(cert_id)
    check(verified["ok"], "证明核验本身应成功")
    check(verified.get("released") is False, "未结清时核验不应确认解除")
    board = verified["board"]
    check(board["deliverable_receipts"] == [], "未结清时不可交付回执")
    check(board["items"][0]["collateral_status"] != "已解押", "未结清时押品不能已解押")
    blocked = release.deliver_receipt(3, signer="张三")
    check(not blocked["ok"], "未结清时交付回执应失败")
    check(any("未结清" in reason for reason in blocked["reasons"]), "失败应说明合同未结清")

    # ---------- 7. 补齐房产并再次办理：核对两件押品与回执 ----------
    print("=== 7. 补齐房产后完成收尾 ===")
    store, release = _fresh()
    vehicle_cert_id = _register_vehicle(release)["certificate"]["id"]
    release.verify_certificate(vehicle_cert_id)
    release.deliver_receipt(7, signer="孙七")
    reg = release.register_certificate(8, "CERT-HOUSE-0001", certificate_type="房产解除抵押证明")
    check(reg["ok"], f"房产补件后应可登记 ({reg['message']})")
    house_cert = reg["certificate"]["id"]
    check(any(item["certificate_pending"] for item in reg["board"]["pending_certificates"]), "房产证明待核验")
    verified = release.verify_certificate(house_cert)
    check(verified["ok"] and verified["released"], "房产证明核验后应确认解除")
    # 已核验通过的本轮证明不能被再次登记替代
    dup_reg = release.register_certificate(8, "CERT-HOUSE-0002")
    check(not dup_reg["ok"], "同一押品本轮登记已有核验通过证明时不能再登记")

    release.deliver_receipt(8, signer="孙七")
    # 车辆回执重复签收只计一次
    duplicate = release.deliver_receipt(7, signer="孙七")
    check(duplicate["ok"] and duplicate.get("duplicate"), "重复签收应幂等返回")
    check(duplicate["counted_once"], "重复签收应标注只计一次")
    final_board = release.get_board(9)
    check(final_board["summary"]["已交付回执数"] == 2, "交付回执数应为2，不因重复签收变3")
    check(final_board["can_close"], "两件押品均解除后可收尾")

    closed = release.close_contract(9, operator="合同经办")
    check(closed["ok"], f"应能完成收尾 ({closed['message']})")
    check(len(closed["items"]) == 2, "收尾应核对两件押品")
    check(len(closed["delivered_receipts"]) == 2, "收尾应核对两张已交付回执")
    check({i["抵押物类型"] for i in closed["items"]} == {"车辆-乘用车", "房产-住宅"}, "收尾核对两类押品")
    task = _find_task(store, 9)
    check(task["收尾状态"] == "已收尾", f"待办应回写已收尾 (got {task['收尾状态']})")
    check(task["已解除数"] == 2 and task["已交付回执数"] == 2, "待办应回写两件押品与两张回执")
    check(store.find("contract", 9)["合同状态"] == "已结清已收尾", "合同状态应回写已收尾")

    # ---------- 8. 既有抵押物“解除抵押”动作走同一套校验 ----------
    print("=== 8. 抵押物确认解除动作校验 ===")
    store, release = _fresh()
    from app.services import service_for
    collateral_svc = service_for("collateral")
    entry, msg = collateral_svc.run_action(8, "解除抵押")
    check(entry is None and "证明" in msg, f"缺本轮证明时不能确认解除 ({msg})")
    vehicle_cert_id = _register_vehicle(release)["certificate"]["id"]
    release.verify_certificate(vehicle_cert_id)
    entry, msg = collateral_svc.run_action(7, "解除抵押")
    check(entry is not None and entry["status"] == "已解押", f"车辆有核验证明且合同结清后可解除 ({msg})")

    # ---------- 汇总 ----------
    print(f"\n{'='*50}")
    print(f"解押办理测试结果: {results['pass']} 通过, {results['fail']} 失败")
    for error in results["errors"]:
        print(f"  - {error}")
    return results


if __name__ == "__main__":
    results = _run_tests()
    sys.exit(1 if results["fail"] else 0)
