# Python 3.11 기반 이미지 사용
FROM python:3.11-slim

# 작업 디렉토리 설정
WORKDIR /app

# curl 설치 (헬스체크용)
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# 의존성 파일 복사 및 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 애플리케이션 코드 복사
COPY app ./app
COPY alembic.ini .
COPY alembic ./alembic

# 포트 8000 노출
EXPOSE 8000

# Graceful shutdown을 위한 설정
# SIGTERM 신호를 제대로 처리하도록 함
STOPSIGNAL SIGTERM

# uvicorn으로 FastAPI 실행
# --host 0.0.0.0: 모든 네트워크 인터페이스에서 접근 가능
# --port 8000: 8000 포트에서 실행
# --timeout-graceful-shutdown 30: graceful shutdown 타임아웃 30초
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "30"]