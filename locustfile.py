"""
Locust 부하 테스트 설정
무중단 배포 과정에서 API 응답 연속성을 검증하기 위한 부하 테스트 시나리오
"""

from locust import HttpUser, task, between
import random


class FastAPIUser(HttpUser):
    """
    FastAPI 애플리케이션에 대한 부하 테스트 사용자

    실제 무중단 배포 테스트를 위해 적절한 대기 시간을 설정하여
    지속적인 요청 흐름을 생성합니다.
    """

    # 요청 간 대기 시간: 1~3초 (실제 사용자 행동 시뮬레이션)
    wait_time = between(1, 3)

    def on_start(self):
        """
        사용자 시작 시 한 번 실행
        초기 설정 및 준비 작업
        """
        self.created_items = []

    @task(5)
    def get_root(self):
        """
        루트 엔드포인트 테스트
        가중치: 5 (가장 빈번하게 호출)
        """
        with self.client.get("/", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Root endpoint failed with status {response.status_code}")

    @task(3)
    def health_check(self):
        """
        Health check 엔드포인트 테스트
        가중치: 3
        """
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed with status {response.status_code}")

    @task(2)
    def create_item(self):
        """
        아이템 생성 테스트
        가중치: 2
        """
        item_data = {
            "name": f"Test Item {random.randint(1, 10000)}",
            "description": f"Description for test item {random.randint(1, 10000)}",
            "price": round(random.uniform(10.0, 1000.0), 2),
            "is_available": random.choice([True, False])
        }

        with self.client.post("/items/", json=item_data, catch_response=True) as response:
            if response.status_code == 201 or response.status_code == 200:
                try:
                    response_data = response.json()
                    if "id" in response_data:
                        self.created_items.append(response_data["id"])
                    response.success()
                except Exception as e:
                    response.failure(f"Failed to parse response: {str(e)}")
            else:
                response.failure(f"Create item failed with status {response.status_code}")

    @task(4)
    def get_items(self):
        """
        아이템 목록 조회 테스트
        가중치: 4
        """
        # 다양한 쿼리 파라미터 테스트
        params = {}

        if random.choice([True, False]):
            params["skip"] = random.randint(0, 10)

        if random.choice([True, False]):
            params["limit"] = random.randint(5, 20)

        with self.client.get("/items/", params=params, catch_response=True) as response:
            if response.status_code == 200:
                try:
                    items = response.json()
                    if isinstance(items, list):
                        response.success()
                    else:
                        response.failure("Response is not a list")
                except Exception as e:
                    response.failure(f"Failed to parse response: {str(e)}")
            else:
                response.failure(f"Get items failed with status {response.status_code}")

    @task(2)
    def get_item_by_id(self):
        """
        특정 아이템 조회 테스트
        가중치: 2
        """
        if self.created_items:
            # 이전에 생성한 아이템 중 하나 조회
            item_id = random.choice(self.created_items)
        else:
            # 랜덤 ID 조회 (존재하지 않을 수 있음)
            item_id = random.randint(1, 100)

        with self.client.get(f"/items/{item_id}", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 404:
                # 404는 정상적인 응답으로 간주 (아이템이 없는 경우)
                response.success()
            else:
                response.failure(f"Get item failed with status {response.status_code}")


class DeploymentTestUser(HttpUser):
    """
    무중단 배포 테스트 전용 사용자

    배포 중에도 지속적으로 요청을 보내 서비스 중단 여부를 확인합니다.
    대기 시간을 최소화하여 연속적인 요청 흐름을 생성합니다.
    """

    # 짧은 대기 시간으로 지속적인 요청 생성
    wait_time = between(0.5, 1.5)

    @task(10)
    def continuous_health_check(self):
        """
        지속적인 health check
        배포 중 서비스 가용성 모니터링
        """
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                # 배포 중 실패를 명확히 기록
                response.failure(f"[DEPLOYMENT TEST] Health check failed: {response.status_code}")

    @task(5)
    def continuous_root_access(self):
        """
        지속적인 루트 접근
        기본 서비스 응답 검증
        """
        with self.client.get("/", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"[DEPLOYMENT TEST] Root access failed: {response.status_code}")


class StressTestUser(HttpUser):
    """
    스트레스 테스트 전용 사용자

    높은 부하 상황에서의 시스템 성능을 테스트합니다.
    대기 시간 없이 최대한 많은 요청을 생성합니다.
    """

    # 최소 대기 시간
    wait_time = between(0.1, 0.5)

    @task
    def stress_test_all_endpoints(self):
        """
        모든 엔드포인트에 대한 스트레스 테스트
        """
        endpoints = [
            ("/", "GET"),
            ("/health", "GET"),
            ("/items/", "GET"),
        ]

        endpoint, method = random.choice(endpoints)

        with self.client.request(method, endpoint, catch_response=True) as response:
            if response.status_code in [200, 201]:
                response.success()
            else:
                response.failure(f"Stress test failed on {endpoint}: {response.status_code}")
