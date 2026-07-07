from pathlib import Path
import socket
import sys
import threading
import time

import requests
import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.main import app


def main() -> None:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    time.sleep(2)

    base_url = f"http://127.0.0.1:{port}"
    health = requests.get(f"{base_url}/api/health", timeout=30).json()
    workflow = requests.get(
        f"{base_url}/api/workflows",
        params={"equipment_type": "摩托车发动机", "maintenance_level": "常规检修"},
        timeout=30,
    ).json()
    search = requests.post(
        f"{base_url}/api/search",
        json={"query": "发动机 启动 困难 火花塞", "limit": 2},
        timeout=30,
    ).json()

    assert health["status"] == "ok", health
    assert health["knowledge_chunks"] >= 1, health
    assert workflow["title"] == "发动机启动困难检修流程", workflow
    assert search["items"], search

    print("smoke_test ok")
    print(f"knowledge_chunks={health['knowledge_chunks']}")
    print(f"workflow={workflow['title']}")
    print(f"first_source={search['items'][0]['title']}")

    server.should_exit = True
    thread.join(timeout=5)


if __name__ == "__main__":
    main()
