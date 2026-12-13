"""Chạy bộ test case hệ thống và ghi kết quả vào tests/report/.

Cách chạy (ở thư mục gốc repo, đã cài backend theo backend/README.md):

    backend/.venv/Scripts/python tests/system/run_system_tests.py          # Windows
    backend/.venv/bin/python tests/system/run_system_tests.py              # macOS, Linux
    ... run_system_tests.py --only AUTH,POST                                # chỉ chạy vài nhóm
    ... run_system_tests.py --spec                                         # chỉ xuất đặc tả, không chạy

Giống backend/tests/conftest.py: dữ liệu được tạo trong một schema Postgres tạm (system_<thời gian>) dựng từ
database/schema.sql + seed.sql rồi xóa khi chạy xong, nên không đụng dữ liệu thật của nhóm.
"""
import argparse
import logging
import os
import pathlib
import sys
import time
import traceback
import uuid
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(pathlib.Path(__file__).resolve().parent)]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import framework  # noqa: E402
import cases_sprint1, cases_sprint2, cases_sprint3, cases_integration  # noqa: E401,E402,F401

GROUPS = [
    # (tiền tố mã, tên nhóm, sprint)
    ("CMN", "Quy ước chung của API", "1–3"),
    ("AUTH", "Tài khoản: đăng ký, đăng nhập, xem tài khoản", "1"),
    ("CAT", "Danh mục", "1"),
    ("POST", "Bài đăng và tìm kiếm", "1–2"),
    ("PRO", "F6 Hồ sơ cá nhân", "2"),
    ("REQ", "F8 Yêu cầu nhận đồ", "2"),
    ("APR", "F9 Xét duyệt yêu cầu", "2"),
    ("HO", "F10 Bàn giao", "2"),
    ("NOTI", "F11 Thông báo", "3"),
    ("RVW", "F12 Đánh giá", "3"),
    ("ADM", "F14 Quản trị", "3"),
    ("DB", "Ràng buộc database", "1–3"),
    ("E2E", "Kịch bản end-to-end", "1–3"),
]
CASES_FILE = ROOT / "tests" / "cases" / "02-system-test-cases.md"
RESULT_FILE = ROOT / "tests" / "report" / "02-system-test-results.md"
LOG_FILE = ROOT / "tests" / "report" / "evidence" / "system-test-run.log"


def group_of(cid: str) -> str:
    return cid.split("-")[0]


def md(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def write_spec() -> None:
    lines = [
        "# Test case hệ thống (chức năng, phân quyền, bảo mật, ràng buộc dữ liệu, E2E)",
        "",
        "File này sinh tự động từ `tests/system/cases_*.py` bằng `run_system_tests.py --spec`, nên đặc tả luôn khớp",
        "với bước kiểm tra tự động. Kết quả chạy: [02-system-test-results.md](../report/02-system-test-results.md).",
        "",
        "Cột **Loại**: Chức năng, Phân quyền, Bảo mật, Ràng buộc dữ liệu, E2E. Cột **Ưu tiên**: Cao, Trung bình, Thấp.",
        "Tất cả gọi API thật trên backend thật và PostgreSQL thật (schema tạm), không giả lập.",
        "",
        "| Nhóm | Mã | Số ca |",
        "|---|---|---|",
    ]
    for prefix, name, _ in GROUPS:
        n = sum(1 for c in framework.CASES if group_of(c["id"]) == prefix)
        lines.append(f"| {name} | `{prefix}` | {n} |")
    lines += [f"| **Tổng** | | **{len(framework.CASES)}** |", ""]
    for prefix, name, sprint in GROUPS:
        lines += [f"## {prefix}: {name} (Sprint {sprint})", "",
                  "| Mã | US | Tên test case | Điều kiện trước | Các bước | Kết quả mong đợi | Loại | Ưu tiên |",
                  "|---|---|---|---|---|---|---|---|"]
        for c in framework.CASES:
            if group_of(c["id"]) != prefix:
                continue
            steps = "<br>".join(f"{i}. {md(s)}" for i, s in enumerate(c["steps"], 1))
            lines.append(f"| {c['id']} | {md(c['us'])} | {md(c['title'])} | {md(c['pre']) or '–'} | {steps} | "
                         f"{md(c['expected'])} | {c['kind']} | {c['priority']} |")
        lines.append("")
    CASES_FILE.parent.mkdir(parents=True, exist_ok=True)
    CASES_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Đã ghi {CASES_FILE.relative_to(ROOT)} ({len(framework.CASES)} test case)")


def run(only: set[str] | None) -> int:
    import psycopg
    from fastapi.testclient import TestClient
    from psycopg.conninfo import make_conninfo
    from psycopg.rows import dict_row

    from app.core import db as db_module

    real = db_module._conninfo
    schema = f"system_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    in_schema = lambda: make_conninfo(real(), options=f"-c search_path={schema}")  # noqa: E731
    cases = [c for c in framework.CASES if not only or group_of(c["id"]) in only]
    results, log = [], []
    started = datetime.now(timezone.utc).astimezone()

    with psycopg.connect(real(), autocommit=True, prepare_threshold=None) as admin:
        admin.execute(f'CREATE SCHEMA "{schema}"')
        try:
            with psycopg.connect(in_schema(), autocommit=True, prepare_threshold=None, row_factory=dict_row) as db:
                assert db.execute("SHOW search_path").fetchone()["search_path"] == schema
                db.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
                db.execute((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
                db_module._conninfo = in_schema
                from app.main import app
                logging.getLogger("httpx").setLevel(logging.WARNING)
                with TestClient(app) as client:
                    for c in cases:
                        ctx = framework.Ctx(client, db)
                        t0 = time.perf_counter()
                        try:
                            c["fn"](ctx)
                            status, note = "Đạt", ""
                        except framework.CheckFailed as exc:
                            status, note = "Không đạt", str(exc)
                        except Exception as exc:  # lỗi bất ngờ của chính bước test
                            status, note = "Lỗi khi chạy", f"{type(exc).__name__}: {exc}"
                            log.append(traceback.format_exc())
                        ms = int((time.perf_counter() - t0) * 1000)
                        results.append({**c, "status": status, "note": note, "ms": ms, "calls": len(ctx.log)})
                        log.append(f"[{c['id']}] {status} ({ms} ms) {c['title']}")
                        log += [f"    {line}" for line in ctx.log]
                        if note:
                            log.append(f"    => {note}")
                        print(f"{c['id']:<8} {status:<12} {ms:>6} ms  {c['title']}", flush=True)
        finally:
            db_module._conninfo = real
            admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')

    finished = datetime.now(timezone.utc).astimezone()
    write_results(results, started, finished, only)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE.write_text(
        f"Chạy lúc {started:%d/%m/%Y %H:%M:%S %z} trên schema tạm {schema} (đã xóa sau khi chạy)\n\n" + "\n".join(log) + "\n",
        encoding="utf-8")
    passed = sum(r["status"] == "Đạt" for r in results)
    print(f"\n{passed}/{len(results)} test case đạt. Kết quả: {RESULT_FILE.relative_to(ROOT)}")
    return 0 if passed == len(results) else 1


def write_results(results, started, finished, only) -> None:
    total = len(results)
    passed = sum(r["status"] == "Đạt" for r in results)
    calls = sum(r["calls"] for r in results)
    commit = os.popen(f'git -C "{ROOT}" rev-parse --short HEAD').read().strip() or "?"
    lines = [
        "# Kết quả chạy test case hệ thống",
        "",
        "File này do `tests/system/run_system_tests.py` ghi ra sau mỗi lần chạy. Đặc tả từng ca:",
        "[02-system-test-cases.md](../cases/02-system-test-cases.md). Nhật ký từng lời gọi API:",
        "[evidence/system-test-run.log](evidence/system-test-run.log).",
        "",
        "| Mục | Giá trị |",
        "|---|---|",
        f"| Thời điểm chạy | {started:%d/%m/%Y %H:%M} → {finished:%H:%M} ({(finished - started).seconds // 60} phút {(finished - started).seconds % 60} giây) |",
        f"| Mã nguồn | commit `{commit}` |",
        "| Môi trường | Backend FastAPI chạy trong tiến trình (TestClient), PostgreSQL Supabase, schema tạm xóa sau khi chạy |",
        f"| Phạm vi | {'Nhóm ' + ', '.join(sorted(only)) if only else 'Toàn bộ'} |",
        f"| Số lời gọi API | {calls} |",
        f"| **Kết quả** | **{passed}/{total} đạt** ({passed * 100 // max(total, 1)}%) |",
        "",
        "## Theo nhóm chức năng",
        "",
        "| Nhóm | Số ca | Đạt | Không đạt | Lỗi khi chạy |",
        "|---|---|---|---|---|",
    ]
    for prefix, name, _ in GROUPS:
        rs = [r for r in results if group_of(r["id"]) == prefix]
        if rs:
            lines.append(f"| {prefix}: {name} | {len(rs)} | {sum(r['status'] == 'Đạt' for r in rs)} | "
                         f"{sum(r['status'] == 'Không đạt' for r in rs)} | {sum(r['status'] == 'Lỗi khi chạy' for r in rs)} |")
    lines += ["", "## Chi tiết", "", "| Mã | US | Tên test case | Kết quả | Thời gian | Ghi chú |", "|---|---|---|---|---|---|"]
    for r in results:
        mark = "✅ Đạt" if r["status"] == "Đạt" else f"❌ {r['status']}"
        lines.append(f"| {r['id']} | {md(r['us'])} | {md(r['title'])} | {mark} | {r['ms']} ms | {md(r['note'])} |")
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spec", action="store_true", help="chỉ xuất file đặc tả test case")
    parser.add_argument("--only", help="chỉ chạy các nhóm, ví dụ AUTH,POST")
    args = parser.parse_args()
    ids = [c["id"] for c in framework.CASES]
    assert len(ids) == len(set(ids)), "Trùng mã test case"
    write_spec()
    if not args.spec:
        sys.exit(run({p.strip().upper() for p in args.only.split(",")} if args.only else None))
