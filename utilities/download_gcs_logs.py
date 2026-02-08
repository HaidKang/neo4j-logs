#!/usr/bin/env python3
"""
GCS에서 Neo4j 로그를 Windows 호스트로 다운로드하는 스크립트
conda 활성화: conda activate base
사용법: python download_gcs_logs.py [날짜]
예시:
  python download_gcs_logs.py              # 오늘 날짜의 로그 다운로드
  python download_gcs_logs.py 20251019     # 특정 날짜의 로그 다운로드
"""

import sys
import os
import subprocess
from datetime import datetime
from pathlib import Path
import shutil


def find_gsutil():
    """gsutil 실행 파일 경로를 찾습니다."""
    # 먼저 PATH에서 gsutil을 찾습니다
    gsutil_path = shutil.which("gsutil")
    if gsutil_path:
        return gsutil_path

    # Windows에서 일반적인 Google Cloud SDK 설치 위치를 확인
    possible_paths = [
        os.path.expanduser(r"~\AppData\Local\Google\Cloud SDK\google-cloud-sdk\bin\gsutil.cmd"),
        os.path.expanduser(r"~\AppData\Local\Google\Cloud SDK\google-cloud-sdk\bin\gsutil"),
        r"C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gsutil.cmd",
        r"C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gsutil.cmd",
    ]

    for path in possible_paths:
        if os.path.exists(path):
            return path

    return None


def main():
    # 변수 설정
    GCS_BUCKET = "gs://nprd-neo4j-log-dev/logs"
    SERVER_NAMES = ["DB01", "DB02", "DB03", "DB04"]

    # 다운로드 디렉토리 설정 (프로젝트 루트의 logs 폴더)
    SCRIPT_DIR = Path(__file__).parent
    PROJECT_ROOT = SCRIPT_DIR.parent  # GraphRAG 프로젝트 루트
    DOWNLOAD_DIR = PROJECT_ROOT / "logs"

    # 다운로드 디렉토리 생성
    DOWNLOAD_DIR.mkdir(exist_ok=True)

    # gsutil 경로 찾기
    gsutil_cmd = find_gsutil()
    if not gsutil_cmd:
        print("Error: gsutil command not found.")
        print("Please check if Google Cloud SDK is installed.")
        print("Common installation path: C:\\Users\\[USERNAME]\\AppData\\Local\\Google\\Cloud SDK")
        print("\nIf installed, you can add it to PATH or the script will try to find it automatically.")
        sys.exit(1)

    print(f"Using gsutil: {gsutil_cmd}")
    print()

    # 날짜 파라미터 확인 (없으면 오늘 날짜 사용)
    if len(sys.argv) > 1:
        DATE_SUFFIX = sys.argv[1]
        # 날짜 형식 검증
        try:
            datetime.strptime(DATE_SUFFIX, "%Y%m%d")
        except ValueError:
            print(f"Error: Invalid date format '{DATE_SUFFIX}'. Use YYYYMMDD format.")
            print(f"Example: {sys.argv[0]} 20251019")
            sys.exit(1)
    else:
        DATE_SUFFIX = datetime.now().strftime("%Y%m%d")

    print(f"Downloading logs for date: {DATE_SUFFIX}")
    print(f"Download directory: {DOWNLOAD_DIR.absolute()}")
    print("-" * 60)

    # 각 서버별 로그 파일 다운로드
    success_count = 0
    fail_count = 0

    for server_name in SERVER_NAMES:
        log_filename = f"debug_{DATE_SUFFIX}_{server_name}.log"
        source_path = f"{GCS_BUCKET}/{log_filename}"
        dest_path = DOWNLOAD_DIR / log_filename

        print(f"\nDownloading {server_name} log...")
        print(f"  Source: {source_path}")
        print(f"  Destination: {dest_path}")

        try:
            # gsutil cp 명령 실행
            result = subprocess.run(
                [gsutil_cmd, "cp", source_path, str(dest_path)],
                capture_output=True,
                text=True,
                check=True
            )

            print(f"  [OK] Successfully downloaded {log_filename}")
            success_count += 1

        except subprocess.CalledProcessError as e:
            print(f"  [FAIL] Failed to download {log_filename}")
            if "No URLs matched" in e.stderr:
                print(f"    File does not exist in GCS")
            else:
                print(f"    Error: {e.stderr.strip()}")
            fail_count += 1

    # 결과 요약
    print("\n" + "=" * 60)
    print(f"Download Summary:")
    print(f"  Success: {success_count}/{len(SERVER_NAMES)}")
    print(f"  Failed:  {fail_count}/{len(SERVER_NAMES)}")
    print("=" * 60)

    if fail_count > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
