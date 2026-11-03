"""openapi.json 생성 → frontend `npm run gen:api` 의 입력.
사용: uv run python -m app.export_openapi"""

import json
from pathlib import Path

from app.main import app

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "openapi.json"
    out.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {out}")
