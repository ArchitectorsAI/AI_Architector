import json
from pathlib import Path
from core.logger import logger

BASE_DIR = Path(__file__).resolve().parent.parent
STORE_ROOT = BASE_DIR / "knowledge" / "store"


class MassiveKnowledgeBuilder:

    def __init__(self):
        self.domains = [
            "python/api_integration",
            "python/backend_fastapi",
            "python/async_io",
            "python/databases_orm",
            "python/algorithms",
            "python/data_structures",
            "python/security_crypto",
            "python/networking_websockets",
            "mit/connectivity_web",
            "mit/storage_db",
        ]

        self.sub_categories = {
            "python/api_integration": [
                "rest_client",
                "json_parser",
                "oauth_auth",
                "requests_wrapper",
                "error_handling",
            ],
            "python/backend_fastapi": [
                "fastapi_router",
                "uvicorn_server",
                "pydantic_models",
                "dependency_injection",
                "middleware",
            ],
            "python/async_io": [
                "asyncio_tasks",
                "aiohttp_client",
                "async_queues",
                "concurrency",
            ],
            "python/databases_orm": [
                "sqlite_manager",
                "sqlalchemy_models",
                "migrations",
                "connection_pool",
            ],
            "python/algorithms": [
                "sorting",
                "searching",
                "graphs",
                "dynamic_prog",
                "optimization",
            ],
            "python/data_structures": [
                "trees",
                "heaps",
                "graphs",
                "tries",
                "hash_tables",
            ],
            "python/security_crypto": [
                "jwt_tokens",
                "hashing_sha256",
                "encryption_aes",
                "api_keys",
            ],
            "python/networking_websockets": [
                "websocket_server",
                "websocket_client",
                "tcp_sockets",
            ],
            "mit/connectivity_web": ["web_api", "json_parser", "bluetooth_client"],
            "mit/storage_db": ["tinydb", "cloud_db", "shared_preferences"],
        }

    def build_massive_database(self):
        try:
            STORE_ROOT.mkdir(parents=True, exist_ok=True)
            total_models = 0

            for domain in self.domains:
                subs = self.sub_categories.get(domain, ["general"])
                for sub in subs:
                    for model_id in range(1, 105):  # Розширено до 1000+ моделей
                        path_str = f"{domain}/{sub}/model_{model_id:04d}"
                        dir_path = STORE_ROOT / path_str
                        dir_path.mkdir(parents=True, exist_ok=True)

                        is_mit = "mit" in domain

                        # Генерація професійного коду з урахуванням API та бекенду
                        if is_mit:
                            content = {
                                "component": f"Comp_{sub.capitalize()}_{model_id}",
                                "action": f"ApiAction_{model_id}",
                                "endpoint": f"/api/v1/{sub}/{model_id}",
                            }
                        else:
                            content = f"""import sys
import json

def api_integration_module_{model_id}():
    # Модуль інтеграції та бекенду №{model_id} для {sub}
    raw_input = sys.stdin.read().strip()
    payload = {{"status": "success", "module": "{sub}", "id": {model_id}, "data": raw_input}}

    print(f"=== [API / Backend Engine] Виконання завдання {sub} #{model_id} ===")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return payload

if __name__ == '__main__':
    api_integration_module_{model_id}()
"""

                        model_data = {
                            "id": f"{sub}_model_{model_id}",
                            "domain": domain,
                            "tags": [
                                sub,
                                "api",
                                "backend",
                                f"tag_{model_id}",
                                domain.split("/")[-1],
                            ],
                            "code" if not is_mit else "spec": content,
                        }

                        file_path = dir_path / "model_spec.json"
                        with open(file_path, "w", encoding="utf-8") as f:
                            json.dump(model_data, f, ensure_ascii=False, indent=2)

                        total_models += 1

            logger.info(f"Створено титанічну базу знань з API. Моделей: {total_models}")
            print(
                f"[УСПІХ] Базу знань (API + Python + MIT) на {total_models} моделей"
                f" розгорнуто у {STORE_ROOT}"
            )
            return True
        except Exception as e:
            logger.error(f"Помилка створення бази: {e}")
            return False


builder_core = MassiveKnowledgeBuilder()

if __name__ == "__main__":
    builder_core.build_massive_database()