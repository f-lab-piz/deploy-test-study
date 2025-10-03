## 활용 기술
docker
fastapi
nginx
PostgreSQL
Alemic
locust

## 목적
무중단 배포 시나리오 스터디
- 평상시 fastapi 서버 를 2개 띄움.
- 서버 1개씩 순차배포
- 배포를 위해 서버 종료시에 기존 실행중인 작업 마무리 하고 종료되도록.
- 배포 진행 절차와 방법 문서화. 필요 스크립트 작성.
- 서버 업데이트는 api 수정, DB 스키마 추가 등.
- locust로 배포 과정에서 끊김 없이 동작하는지 테스트.

## 개발 계획

### 1단계: 프로젝트 기본 설정 ✅
- [x] FastAPI 애플리케이션 기본 구조
- [x] PostgreSQL 데이터베이스 연결
- [x] Alembic 마이그레이션 설정
- [x] Docker 컨테이너 구성

### 2단계: API 개발 ✅
- [x] Item CRUD API 구현
  - POST /items/ - 아이템 생성
  - GET /items/ - 아이템 목록 조회
  - GET /items/{id} - 특정 아이템 조회
- [x] Health check 엔드포인트 (/health)
- [x] Graceful Shutdown 구현 (SIGTERM 처리)

### 3단계: 인프라 구성 ✅
- [x] Docker Compose로 멀티 컨테이너 환경 구성
  - FastAPI 서버 2개 (app1, app2)
  - PostgreSQL 데이터베이스
  - Nginx 로드 밸런서
- [x] Nginx 로드 밸런싱 설정 (least_conn 알고리즘)
- [x] Health check 및 재시작 정책 설정

### 4단계: 무중단 배포 스크립트 ✅
- [x] 순차 배포 스크립트 작성 (deploy.sh)
  - 서버별 Graceful Shutdown
  - Health check 확인
  - 롤백 메커니즘

### 5단계: 부하 테스트 ✅
- [x] Locust 시나리오 작성
  - FastAPIUser: 일반 사용자 시뮬레이션
  - DeploymentTestUser: 무중단 배포 검증
  - StressTestUser: 스트레스 테스트

### 다음 단계 계획
- [ ] 데이터베이스 마이그레이션 자동화
- [ ] 배포 스크립트 개선 (롤백 기능)
- [ ] 모니터링 및 로깅 추가
- [ ] 실제 배포 테스트 및 문서화