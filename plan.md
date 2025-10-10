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

### 6단계: Alembic 데이터베이스 마이그레이션 ⏳
#### 6-1. Alembic 기본 개념 ✅
Alembic은 SQLAlchemy를 위한 데이터베이스 마이그레이션 도구입니다.

**핵심 개념:**
- **마이그레이션 (Migration)**: 데이터베이스 스키마 변경을 추적하는 버전 관리 시스템
- **Revision**: 각 마이그레이션의 고유 ID (예: 0fee3ec0c79f)
- **upgrade()**: 스키마를 최신 버전으로 업데이트하는 함수
- **downgrade()**: 이전 버전으로 롤백하는 함수

**주요 명령어:**
```bash
# 마이그레이션 파일 자동 생성 (모델 변경 감지)
alembic revision --autogenerate -m "설명"

# 데이터베이스에 마이그레이션 적용
alembic upgrade head

# 한 단계 롤백
alembic downgrade -1

# 현재 마이그레이션 상태 확인
alembic current

# 마이그레이션 히스토리 확인
alembic history
```

**마이그레이션 파일 구조:**
- `alembic/versions/` 디렉토리에 생성됨
- 파일명: `{revision_id}_{message}.py`
- upgrade() 함수: 스키마 변경 적용
- downgrade() 함수: 변경 사항 되돌리기

**환경 설정:**
- `alembic/env.py`: Alembic 환경 설정 (DB 연결 등)
- `alembic.ini`: Alembic 설정 파일
- DATABASE_URL 환경변수로 DB 연결 정보 제공

**초기 마이그레이션 생성:**
1. Dockerfile에 alembic 파일 복사 추가
2. 로컬에서 마이그레이션 생성: `python3 -m alembic revision --autogenerate -m "Initial migration"`
3. 생성된 파일 확인: `alembic/versions/0fee3ec0c79f_initial_migration_create_items_table.py`

**생성된 마이그레이션 내용:**
- items 테이블 생성
- id (PK), name, description 컬럼
- created_at, updated_at 타임스탬프
- name, id에 인덱스 생성

#### 6-2. 스키마 변경 실습 ✅
스키마 변경과 마이그레이션 생성 과정을 실습했습니다.

**변경 내용:**
- Item 모델에 컬럼 추가
  - `price`: Numeric(10, 2) - 가격 필드, nullable
  - `stock`: Integer - 재고 필드, 기본값 0
- schemas.py도 함께 업데이트 (Decimal 타입 사용)

**마이그레이션 생성 과정:**
```bash
# 1. 먼저 기존 마이그레이션을 DB에 적용
alembic upgrade head

# 2. 모델 변경 후 새 마이그레이션 생성
alembic revision --autogenerate -m "Add price and stock columns to items table"
```

**Alembic이 자동으로 감지한 변경 사항:**
- Detected added column 'items.price'
- Detected added column 'items.stock'

**생성된 마이그레이션 (211d1fe6d912):**
```python
def upgrade() -> None:
    op.add_column('items', sa.Column('price', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column('items', sa.Column('stock', sa.Integer(), nullable=True))

def downgrade() -> None:
    op.drop_column('items', 'stock')
    op.drop_column('items', 'price')
```

**upgrade/downgrade 테스트:**
```bash
# 마이그레이션 적용
alembic upgrade head
# 출력: Running upgrade 0fee3ec0c79f -> 211d1fe6d912

# 현재 버전 확인
alembic current
# 출력: 211d1fe6d912 (head)

# 한 단계 롤백
alembic downgrade -1
# 출력: Running downgrade 211d1fe6d912 -> 0fee3ec0c79f

# 다시 최신 버전으로
alembic upgrade head
# 출력: Running upgrade 0fee3ec0c79f -> 211d1fe6d912
```

**학습 포인트:**
- `--autogenerate`는 모델 변경을 자동 감지하지만 항상 검토 필요
- nullable=True로 생성하여 기존 데이터와 호환성 유지
- down_revision이 자동으로 이전 마이그레이션을 참조
- upgrade/downgrade가 정확히 반대 동작 수행

#### 6-3. 무중단 배포 통합 ✅
deploy.sh 스크립트에 데이터베이스 마이그레이션을 통합했습니다.

**배포 프로세스 (개선 후):**
```
1. 이미지 빌드
2. 데이터베이스 마이그레이션 실행 ← 새로 추가!
3. app1 배포 (Graceful Shutdown)
4. 안정화 대기
5. app2 배포 (Graceful Shutdown)
```

**마이그레이션 통합 로직:**
```bash
# 2. 데이터베이스 마이그레이션 실행
echo "2. 데이터베이스 마이그레이션 실행..."
echo "   - 현재 마이그레이션 상태 확인"
docker-compose run --rm app1 alembic current

echo "   - 마이그레이션 적용 (upgrade head)"
if docker-compose run --rm app1 alembic upgrade head; then
    echo "   - 마이그레이션 완료!"
else
    echo "   - 오류: 마이그레이션 실패! 배포를 중단합니다."
    exit 1
fi

echo "   - 마이그레이션 후 상태 확인"
docker-compose run --rm app1 alembic current
```

**핵심 설계 원칙:**

1. **서버 재시작 전에 마이그레이션**
   - 스키마 변경을 먼저 적용
   - 이후 새 코드로 서버 재시작
   - 스키마-코드 호환성 보장

2. **실패 시 배포 중단 (Fail-Fast)**
   - `set -e`로 오류 시 즉시 중단
   - 마이그레이션 실패 시 `exit 1`
   - 불완전한 배포 방지

3. **마이그레이션 상태 추적**
   - 배포 전/후 `alembic current` 로그
   - 어떤 마이그레이션이 적용되었는지 확인 가능
   - 트러블슈팅 용이

**무중단 배포 시 마이그레이션 전략:**

**하위 호환 마이그레이션 (Backward Compatible):**
- ✅ 컬럼 추가 (nullable=True)
- ✅ 인덱스 추가
- ✅ 새 테이블 추가
- → 구 버전 서버가 계속 동작 가능

**주의가 필요한 마이그레이션:**
- ⚠️ 컬럼 삭제
- ⚠️ NOT NULL 제약 추가
- ⚠️ 컬럼명 변경
- → 2단계 배포 필요 (Blue-Green)

**2단계 배포 예시 (컬럼 삭제 시):**
```
1차 배포: 코드에서 컬럼 사용 중단 (읽기만)
대기 기간: 모든 서버가 새 코드로 전환
2차 배포: DB에서 컬럼 실제 삭제
```

**학습 포인트:**
- 마이그레이션은 애플리케이션 코드와 별개로 동작
- 배포 전 마이그레이션으로 다운타임 최소화
- nullable 컬럼으로 하위 호환성 유지
- 실패 시 자동 중단으로 안전성 확보

#### 6-4. 데이터 마이그레이션
- [ ] 데이터 변환 마이그레이션 작성
- [ ] op.execute() 사용법

### 다음 단계 계획
- [ ] 모니터링 및 로깅 추가
- [ ] 실제 배포 테스트 및 문서화