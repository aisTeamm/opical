"""로컬 가짜 백엔드 콜백 서버: 받은 본문을 CallbackPayload로 검증해 요약을 출력한다.
사용 (ai_part/에서): uv run python -m scripts.fake_callback --port 9000
요청의 callback_url은 http://localhost:9000/internal/ai/callback 로 둔다.
"""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pydantic import ValidationError

from ai_schemas import CallbackPayload
from server.callback import TOKEN_HEADER


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            p = CallbackPayload.model_validate_json(body)
        except ValidationError as e:
            print(f"[계약 위반] {e.error_count()}건\n{e}")
            self.send_response(422)
            self.end_headers()
            return
        token = "있음" if self.headers.get(TOKEN_HEADER) else "없음"
        head = f"job={p.job_id} attempt={p.attempt} 토큰={token}"
        if p.status == "done":
            r = p.result
            print(
                f"[done] {head} level={r.evaluation.estimated_level.value} wpm={r.metrics.wpm}"
                f" stt={p.meta.stt_provider} llm={p.meta.llm_model}"
            )
        else:
            print(f"[failed] {head} code={p.error.code.value}")
        self.send_response(200)
        self.end_headers()

    def log_message(self, *_: object) -> None:
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=9000)
    port = ap.parse_args().port
    print(f"콜백 대기: http://localhost:{port}/internal/ai/callback")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
