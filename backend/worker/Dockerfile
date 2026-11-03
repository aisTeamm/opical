# 분석 Lambda (컨테이너 이미지). 빌드 컨텍스트: backend/
#   docker build -f worker/Dockerfile -t opical-worker .
FROM public.ecr.aws/lambda/python:3.12

# ffmpeg (정적 빌드) — PRD F07: 16kHz 모노 WAV 변환
RUN dnf install -y tar xz && \
    curl -sL https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz \
      | tar -xJ -C /tmp && mv /tmp/ffmpeg-*-static/ffmpeg /usr/local/bin/ && rm -rf /tmp/ffmpeg-* && \
    dnf clean all

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --extra worker --extra aws -o requirements.txt && \
    uv pip install --system -r requirements.txt --target "${LAMBDA_TASK_ROOT}"

COPY core/ ${LAMBDA_TASK_ROOT}/core/
COPY worker/ ${LAMBDA_TASK_ROOT}/worker/

CMD ["worker.handler.handler"]
