import random
import time
from locust import HttpUser, task, tag, between, events
from locust.runners import MasterRunner, WorkerRunner


class RAGLoadTestUser(HttpUser):
    wait_time = between(0.5, 2)
    
    def on_start(self):
        response = self.client.post("/api/v1/session", json={
            "user_name": f"user_{random.randint(1000, 9999)}",
            "metadata": {"source": "loadtest"}
        })
        if response.status_code == 200:
            self.session_id = response.json().get("session_id")
        else:
            self.session_id = None
    
    @task(10)
    @tag("hot")
    def query_hot_path(self):
        hot_queries = [
            "What is Redis?",
            "What is caching?",
            "What is SSE?",
            "What is RAG?",
            "What is P95 latency?"
        ]
        
        query = random.choice(hot_queries)
        with self.client.post(
            "/api/v1/query",
            json={
                "query": query,
                "session_id": self.session_id,
                "use_cache": True
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                latency = data.get("latency_ms", 0)
                
                if latency > 1500:
                    response.failure(f"Latency {latency}ms exceeds 1.5s target")
                else:
                    response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(5)
    @tag("warm")
    def query_warm_path(self):
        warm_queries = [
            "What is load testing?",
            "What is Telegram chunking?",
            "What is request timeout?",
            "What is embedding model?",
            "What is similarity search?"
        ]
        
        query = f"{random.choice(warm_queries)} {random.randint(1, 100)}"
        
        with self.client.post(
            "/api/v1/query",
            json={
                "query": query,
                "session_id": self.session_id,
                "use_cache": True
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                latency = data.get("latency_ms", 0)
                
                if latency > 1500:
                    response.failure(f"Latency {latency}ms exceeds 1.5s target")
                else:
                    response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(2)
    @tag("cold")
    def query_cold_path(self):
        cold_query = f"Tell me about random topic {random.randint(1, 10000)} with context {time.time()}"
        
        with self.client.post(
            "/api/v1/query",
            json={
                "query": cold_query,
                "session_id": self.session_id,
                "use_cache": False
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                latency = data.get("latency_ms", 0)
                
                if latency > 1500:
                    response.failure(f"Latency {latency}ms exceeds 1.5s target")
                else:
                    response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(3)
    @tag("hot", "warm")
    def telegram_webhook(self):
        queries = [
            "What is Redis?",
            "What is caching?",
            f"Random query {random.randint(1, 100)}"
        ]
        
        with self.client.post(
            "/api/v1/telegram/webhook",
            json={
                "message": {"text": random.choice(queries)},
                "chat_id": str(random.randint(1000, 9999))
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                latency = data.get("latency_ms", 0)
                
                if latency > 1500:
                    response.failure(f"Latency {latency}ms exceeds 1.5s target")
                else:
                    response.success()
            else:
                response.failure(f"Got status code {response.status_code}")
    
    @task(1)
    def check_health(self):
        self.client.get("/health")
    
    @task(1)
    def check_metrics(self):
        self.client.get("/metrics")


latency_data = {
    "hot": [],
    "warm": [],
    "cold": [],
    "all": []
}


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    if exception is None and "/api/v1/query" in name:
        latency_data["all"].append(response_time)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    if isinstance(environment.runner, MasterRunner) or isinstance(environment.runner, WorkerRunner):
        return
    
    print("\n" + "=" * 80)
    print("LOAD TEST SUMMARY")
    print("=" * 80)
    
    stats = environment.runner.stats
    
    if stats.total.num_requests > 0:
        print(f"\nTotal Requests: {stats.total.num_requests}")
        print(f"Failed Requests: {stats.total.num_failures}")
        print(f"Failure Rate: {stats.total.fail_ratio * 100:.2f}%")
        print(f"\nResponse Times:")
        print(f"  Average: {stats.total.avg_response_time:.2f}ms")
        print(f"  Median: {stats.total.median_response_time:.2f}ms")
        print(f"  P95: {stats.total.get_response_time_percentile(0.95):.2f}ms")
        print(f"  P99: {stats.total.get_response_time_percentile(0.99):.2f}ms")
        print(f"  Min: {stats.total.min_response_time:.2f}ms")
        print(f"  Max: {stats.total.max_response_time:.2f}ms")
        
        p95 = stats.total.get_response_time_percentile(0.95)
        target_p95 = 1500
        
        print(f"\nP95 Target: {target_p95}ms")
        print(f"P95 Actual: {p95:.2f}ms")
        
        if p95 <= target_p95:
            print(f"✓ P95 latency PASSED (under {target_p95}ms target)")
        else:
            print(f"✗ P95 latency FAILED (exceeded {target_p95}ms target by {p95 - target_p95:.2f}ms)")
        
        print("\nRequests per second: {:.2f}".format(stats.total.total_rps))
    
    print("=" * 80)
