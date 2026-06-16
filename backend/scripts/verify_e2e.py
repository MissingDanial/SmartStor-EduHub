"""E2E 验证脚本：启动 uvicorn 后跑 6 个接口的 curl 调用，绕开 shell 转义问题。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx


def main() -> int:
    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": "src",
            "CDES_LLM_PROVIDER": "mock",
            "CDES_DEBUG": "false",
            "CDES_LOG_LEVEL": "ERROR",
        }
    )

    # 1) 启动 uvicorn
    log_path = Path("verify.log")
    log_f = log_path.open("w")
    proc = subprocess.Popen(  # noqa: S603
        [
            r"C:\Users\Administrator\AppData\Local\Programs\Python\Python313\python.exe",
            "-m",
            "uvicorn",
            "cdes.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "5000",
            "--log-level",
            "error",
        ],
        env=env,
        stdout=log_f,
        stderr=subprocess.STDOUT,
    )
    print(f"[verify] uvicorn PID={proc.pid}")
    time.sleep(4)

    try:
        base = "http://127.0.0.1:5000"
        print("\n=== /health ===")
        r = httpx.get(f"{base}/health", timeout=5)
        print(f"  HTTP {r.status_code}: {r.json()}")

        print("\n=== 6 流程 E2E ===")
        # 1) 教案生成
        r = httpx.post(
            f"{base}/api/lesson/generate",
            json={"courseName": "创新思维", "hours": "32", "desc": "PBL", "syllabusText": ""},
            timeout=30,
        )
        d = r.json()
        print(f"[1] 教案生成: HTTP {r.status_code}")
        print(f"    cycles={len(d['auditCycles'])} pass={d['auditCycles'][-1]['overall_pass']}")
        print(f"    html 长度={len(d['lesson']['html'])}")

        # 2) 文件上传
        r = httpx.post(
            f"{base}/api/upload/parse",
            files={"file": ("syll.txt", b"\xe6\x95\x99\xe5\xad\xa6\xe5\xa4\xa7\xe7\xba\xb2", "text/plain")},
            timeout=5,
        )
        d = r.json()
        print(f"[2] 文件上传: HTTP {r.status_code}")
        print(f"    filename={d['filename']} content[:20]={d['content'][:20]}")

        # 3) 六维诊断
        r = httpx.post(
            f"{base}/api/diagnose/six-dim",
            json={"docContent": "x"},
            timeout=5,
        )
        d = r.json()
        print(f"[3] 六维诊断: HTTP {r.status_code}")
        print(f"    dimensions={len(d['dimensions'])} dia_id={d['diagnosisId']}")

        # 4) 人工复核
        r = httpx.post(
            f"{base}/api/manual-review/request",
            json={"diagnosisId": "DIA-FAKE", "disputePoints": ["维度1评估不准"]},
            timeout=5,
        )
        d = r.json()
        print(f"[4] 人工复核: HTTP {r.status_code}")
        print(f"    ticket={d['ticketId']} status={d['status']}")

        # 5) 苏格拉底对话
        r = httpx.post(
            f"{base}/api/chat/socratic",
            json={"message": "创新点是什么", "context": []},
            timeout=5,
        )
        d = r.json()
        print(f"[5] 对话: HTTP {r.status_code}")
        print(f"    reply[:50]={d['reply'][:50]}")

        # 6) 教案导出
        r = httpx.post(
            f"{base}/api/export/lesson",
            json={"html": "<h1>测试</h1><p>这是测试教案</p>"},
            timeout=5,
        )
        print(f"[6] 教案导出: HTTP {r.status_code} | size={len(r.content)} bytes")
        if r.status_code == 200 and r.content[:2] == b"PK":
            print(f"    type=ZIP/DOCX (header OK)")
        else:
            print(f"    !!! 异常: {r.content[:100]}")

        print("\n=== v1 别名验证（6 个） ===")
        for path, payload in [
            ("/api/v1/lesson/generate", {"courseName": "x", "hours": "32", "desc": "", "syllabusText": ""}),
            ("/api/v1/diagnose/six-dim", {"docContent": "x"}),
            ("/api/v1/chat/socratic", {"message": "hi"}),
            ("/api/v1/manual-review/request", {"disputePoints": ["x"]}),
            ("/api/v1/export/lesson", {"html": "<p>x</p>"}),
        ]:
            r = httpx.post(f"{base}{path}", json=payload, timeout=5)
            print(f"  {path} -> {r.status_code}")
        # upload 走 multipart
        r = httpx.post(
            f"{base}/api/v1/upload/parse",
            files={"file": ("a.txt", b"x", "text/plain")},
            timeout=5,
        )
        print(f"  /api/v1/upload/parse -> {r.status_code}")

        print("\n=== 可观测端点 ===")
        for path in ["/health", "/docs", "/openapi.json", "/metrics", "/"]:
            r = httpx.get(f"{base}{path}", timeout=5)
            print(f"  {path:20s} -> {r.status_code}")

        print("\n=== 错误响应 ===")
        # 422
        r = httpx.post(f"{base}/api/lesson/generate", json={}, timeout=5)
        d = r.json()
        print(f"  422 path: HTTP {r.status_code} code={d['error']['code']} rid={d['error']['request_id'][:8]}")

        # 405（v1 用错误方法）
        r = httpx.get(f"{base}/api/lesson/generate", timeout=5)
        d = r.json()
        print(f"  405 path: HTTP {r.status_code} code={d['error']['code']}")

        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_f.close()


if __name__ == "__main__":
    raise SystemExit(main())
