## API 엔드포인트

### Health Check
- `GET /health` - 서버 상태 확인

### Root
- `GET /` - 기본 응답 (버전 정보 포함) 응답시간을 의도적으로 늘리기 위해 sleep(10)를 넣어놓음.

### 2. 서비스 실행

```bash
# Docker Compose로 모든 서비스 실행
docker-compose up -d

# 로그 확인
docker-compose logs -f
```

실행되는 서비스:
- `db`: PostgreSQL 데이터베이스 (포트 5432)
- `app1`: FastAPI 서버 1 (포트 8001)
- `app2`: FastAPI 서버 2 (포트 8002)
- `nginx`: 로드 밸런서 (포트 80)

## 무중단 배포 구현 요소

무중단 배포를 위해서는 다음 요소들이 필요합니다:

### 1. FastAPI 애플리케이션 설정

#### Health Check 엔드포인트 (필수)
로드 밸런서와 배포 스크립트가 서버 상태를 확인하기 위해 필요합니다.

```python
@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

#### Lifespan 이벤트 (권장)
애플리케이션 시작/종료 시 리소스 정리를 위해 사용합니다.

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: 데이터베이스 연결, 리소스 초기화
    Base.metadata.create_all(bind=engine)
    print("Application started")
    yield
    # Shutdown: 연결 종료, 리소스 정리
    print("Shutting down gracefully...")
    await asyncio.sleep(0.1)  # 진행 중인 요청 대기

app = FastAPI(lifespan=lifespan)
```

**주의**: 커스텀 signal handler를 추가하면 Uvicorn의 graceful shutdown을 방해할 수 있으므로 제거하는 것이 좋습니다.

### 2. Uvicorn 설정

#### Graceful Shutdown Timeout (필수)
Dockerfile CMD에서 설정:

```dockerfile
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--timeout-graceful-shutdown", "30"]
```

- SIGTERM 수신 시 새 요청 거부
- 진행 중인 요청은 최대 30초 대기
- 요청 완료 시 즉시 종료

#### STOPSIGNAL (권장)
Dockerfile에 명시:

```dockerfile
STOPSIGNAL SIGTERM
```

### 3. Docker Compose 설정

#### Health Check (필수)
각 서비스의 상태를 모니터링:

```yaml
app1:
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
    interval: 10s
    timeout: 5s
    retries: 3
    start_period: 10s
```

**주의**: 컨테이너에 curl이 설치되어 있어야 합니다 (Dockerfile에 추가).

#### Restart Policy (선택)
운영 환경에서는 자동 재시작 설정:

```yaml
app1:
  restart: unless-stopped
```

#### Depends On (권장)
서비스 시작 순서 및 의존성 관리:

```yaml
app1:
  depends_on:
    db:
      condition: service_healthy
```

### 4. Nginx 로드 밸런서 설정

#### Upstream Health Check
백엔드 서버 상태 자동 감지:

```nginx
upstream backend {
    least_conn;  # 연결 수가 적은 서버로 요청 분산
    server app1:8000 max_fails=3 fail_timeout=30s;
    server app2:8000 max_fails=3 fail_timeout=30s;
}
```

#### Proxy Timeout 설정
긴 요청 처리를 위한 타임아웃 설정:

```nginx
proxy_connect_timeout 60s;
proxy_send_timeout 60s;
proxy_read_timeout 60s;
```

### 5. 배포 스크립트

#### 핵심 로직
```bash
# 1. SIGTERM으로 graceful shutdown 시작
docker-compose stop -t 30 app1

# 2. 새 컨테이너 시작
docker-compose up -d app1

# 3. Health check 확인
until curl -f http://localhost:8001/health; do
    sleep 1
done
```

#### 왜 docker-compose kill이 아닌 stop을 사용하나?
- `stop -t 30`: SIGTERM → 30초 대기 → SIGKILL (graceful)
- `kill`: 즉시 강제 종료 (진행 중인 요청 손실)

### 요약: 필수 vs 선택 요소

| 요소 | 필수 여부 | 이유 |
|------|----------|------|
| `/health` 엔드포인트 | **필수** | 서버 상태 확인용 |
| Uvicorn graceful shutdown timeout | **필수** | 진행 중인 요청 보호 |
| Docker health check | **필수** | 서비스 준비 상태 확인 |
| Lifespan 이벤트 | 권장 | 리소스 정리 |
| Nginx 로드 밸런서 | 권장 | 무중단 전환 |
| 커스텀 signal handler | ❌ 불필요 | Uvicorn이 자동 처리 |

## 무중단 배포하기

### 배포 스크립트 실행

```bash
# 배포 스크립트에 실행 권한 부여
chmod +x deploy.sh

# 무중단 배포 실행
./deploy.sh
```

### 배포 프로세스

1. **새 이미지 빌드**: 최신 코드로 Docker 이미지 생성
2. **app1 배포**:
   - SIGTERM 신호 전송 → Graceful Shutdown
   - 기존 요청 완료 대기 (최대 30초)
   - 컨테이너 재시작
   - Health check 통과 확인
3. **안정화 대기**: 5초간 대기
4. **app2 배포**: app1과 동일한 과정 반복

### Graceful Shutdown 동작

FastAPI 애플리케이션은 SIGTERM 신호를 받으면:
1. 새로운 요청 수락 중지
2. 현재 처리 중인 요청 완료 대기 (최대 30초)
3. 모든 연결 정리 후 종료

참고: [app/main.py](app/main.py), [Dockerfile](Dockerfile)

## 부하 테스트

### Locust 설치

```bash
pip install locust
```

### 테스트 시나리오

#### 무중단 배포 검증 (DeploymentTestUser)
배포 중 서비스 연속성 확인:

```bash
# 터미널 1: Locust 실행
locust -f locustfile.py --users 20 --spawn-rate 2 --host http://localhost DeploymentTestUser

localhost:8089 에 접속해서 http://localhost 에 요청 보내기 시작.

# 터미널 2: 배포 실행
./deploy.sh
```
