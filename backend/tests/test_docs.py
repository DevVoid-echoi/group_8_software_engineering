"""docs/api-sprint2.md và docs/api-sprint3-reviews.md không được ghi câu thông báo lỗi mà backend không trả.

Mỗi câu trong ngoặc kép ở các bảng của file docs phải có trong code (app/), hoặc được test
so khớp nguyên văn (tests/) với câu ghép động như "Vui lòng nhập họ và tên".
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = [ROOT / "docs" / "api-sprint2.md", ROOT / "docs" / "api-sprint3-reviews.md"]


def _source(folder: str) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "backend" / folder).rglob("*.py"))


def test_every_documented_message_exists():
    app_code, test_code = _source("app"), _source("tests")
    table_rows = [line for doc in DOCS for line in doc.read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    messages = {m for line in table_rows for m in re.findall(r'"([^"]+)"', line) if "..." not in m}
    assert len(messages) > 30  # đề phòng regex không bắt được gì mà test vẫn qua
    missing = sorted(m for m in messages if m not in app_code and m not in test_code)
    assert missing == [], f"Câu trong docs không có trong code hay test: {missing}"
