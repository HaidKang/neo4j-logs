#!/usr/bin/env python3
"""
Neo4j 로그를 GCS로 백업하는 스크립트 - Server 에서 작업
가상환경 활성화: source /home/kyeongmin_kang_one_line_com/myenv/bin/activate
사용법: python backup_neo4j_debug_log.py <server_name>
예시: python backup_neo4j_debug_log.py DB01
"""

import sys
import os
import subprocess
from datetime import datetime


def main():
    # 변수 설정
    LOG_FILE = "/var/log/neo4j/debug.log"
    GCS_BUCKET = "gs://nprd-neo4j-log-dev/logs"
    DATE_SUFFIX = datetime.now().strftime("%Y%m%d")

    # 서버 이름 파라미터 확인
    if len(sys.argv) != 2:
        print("Error: Server name is required")
        print(f"Usage: {sys.argv[0]} <server_name>")
        print(f"Example: {sys.argv[0]} DB01")
        sys.exit(1)

    SERVER_NAME = sys.argv[1]

    # 로그 파일이 존재하는지 확인
    if not os.path.isfile(LOG_FILE):
        print(f"Error: Log file not found: {LOG_FILE}")
        sys.exit(1)

    # GCS로 로그 파일 복사 (날짜_서버이름 형식)
    DESTINATION = f"{GCS_BUCKET}/debug_{DATE_SUFFIX}_{SERVER_NAME}.log"

    try:
        # gsutil cp 명령 실행
        result = subprocess.run(
            ["gsutil", "cp", LOG_FILE, DESTINATION],
            capture_output=True,
            text=True,
            check=True
        )

        print(f"Successfully backed up {LOG_FILE} to {DESTINATION}")
        sys.exit(0)

    except subprocess.CalledProcessError as e:
        print(f"Error: Failed to backup log file")
        print(f"Error details: {e.stderr}")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: gsutil command not found. Please install Google Cloud SDK.")
        sys.exit(1)


if __name__ == "__main__":
    main()
