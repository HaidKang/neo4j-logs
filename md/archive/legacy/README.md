# Neo4j 로그 백업 스크립트 (4개 서버용)

Python 스크립트 제공한다.

## 파일 목록

- `backup_neo4j_debug_log.py` - Python 스크립트 버전

## 설치 및 설정
sudo dnf install python3.12

```가상환경 생성/활성화
python3.12 -m venv myenv
source /home/kyeongmin_kang_one_line_com/myenv/bin/activate
```

### Python 스크립트 사용 시

#### 1. 스크립트 실행 권한 부여
```bash
chmod +x backup_neo4j_debug_log.py
```

#### 2. 스크립트를 적절한 위치로 이동 (옵션)
```bash
sudo mv backup_neo4j_debug_log.py /usr/local/bin/
```

#### 3. Python3 설치 확인
```bash
python3 --version
```

## Crontab 설정
### Python 스크립트 버전 사용 시

**DB01 서버에서 실행:**
```bash
# 매일 새벽 2시에 Neo4j 로그 백업 (DB01)
0 2 * * * /usr/bin/python3 /usr/local/bin/backup_neo4j_debug_log.py DB01 >> /var/log/neo4j_backup.log 2>&1
```

**DB02 서버에서 실행:**
```bash
# 매일 새벽 2시에 Neo4j 로그 백업 (DB02)
0 2 * * * /usr/bin/python3 /usr/local/bin/backup_neo4j_debug_log.py DB02 >> /var/log/neo4j_backup.log 2>&1
```

**DB03 서버에서 실행:**
```bash
# 매일 새벽 2시에 Neo4j 로그 백업 (DB03)
0 2 * * * /usr/bin/python3 /usr/local/bin/backup_neo4j_debug_log.py DB03 >> /var/log/neo4j_backup.log 2>&1
```

**DB04 서버에서 실행:**
```bash
# 매일 새벽 2시에 Neo4j 로그 백업 (DB04)
0 2 * * * /usr/bin/python3 /usr/local/bin/backup_neo4j_debug_log.py DB04 >> /var/log/neo4j_backup.log 2>&1
```

### Crontab 시간 설정 예시

- **매일 새벽 2시**: `0 2 * * *`
- **매일 자정**: `0 0 * * *`
- **매일 오전 9시**: `0 9 * * *`
- **12시간마다**: `0 */12 * * *`

### 4. Crontab 확인
```bash
crontab -l
```

## 스크립트 동작 설명

1. 서버 이름을 파라미터로 받습니다 (필수)
2. `/var/log/neo4j/debug.log` 파일을 읽습니다
3. 현재 날짜를 YYYYMMDD 형식으로 가져옵니다 (예: 20250119)
4. `gs://nprd-neo4j-log-dev/logs/debug_YYYYMMDD_<서버이름>.log` 형식으로 GCS에 업로드합니다
5. 성공/실패 여부를 로그로 출력합니다

## 백업 파일 예시

각 서버별로 다음과 같은 형식으로 저장됩니다:
- `gs://nprd-neo4j-log-dev/logs/debug_20250119_DB01.log`
- `gs://nprd-neo4j-log-dev/logs/debug_20250119_DB02.log`
- `gs://nprd-neo4j-log-dev/logs/debug_20250119_DB03.log`
- `gs://nprd-neo4j-log-dev/logs/debug_20250119_DB04.log`

다음 날:
- `gs://nprd-neo4j-log-dev/logs/debug_20250120_DB01.log`
- `gs://nprd-neo4j-log-dev/logs/debug_20250120_DB02.log`
- `gs://nprd-neo4j-log-dev/logs/debug_20250120_DB03.log`
- `gs://nprd-neo4j-log-dev/logs/debug_20250120_DB04.log`

## 수동 테스트

### Python 스크립트 테스트

각 서버에서 스크립트를 수동으로 실행하여 테스트:
```bash
# DB01 서버에서
python3 backup_neo4j_debug_log.py DB01

# DB02 서버에서
python3 backup_neo4j_debug_log.py DB02

# DB03 서버에서
python3 backup_neo4j_debug_log.py DB03

# DB04 서버에서
python3 backup_neo4j_debug_log.py DB04
```

## Windows에서 GCS 로그 다운로드

Windows 호스트에서 GCS에 백업된 로그 파일을 다운로드하는 스크립트입니다.

### 다운로드 스크립트 파일

- `download_gcs_logs.py` - Python 스크립트 버전 (권장)

### 사전 준비사항

1. **Google Cloud SDK 설치**
   - 다운로드: https://cloud.google.com/sdk/docs/install
   - 설치 후 `gsutil` 명령어가 사용 가능해야 합니다

2. **GCS 인증 설정**
   ```bash
   gcloud auth login
   gcloud config set project [YOUR_PROJECT_ID]
   ```

3. **Python 설치 확인** (Python 스크립트 사용 시)
   ```bash
   python --version
   ```

### 사용법

#### Python 스크립트 사용

**오늘 날짜의 로그 다운로드:**
```bash
python download_gcs_logs.py
```

**특정 날짜의 로그 다운로드:**
```bash
python download_gcs_logs.py 20251019
```

### 다운로드 위치

모든 로그 파일은 스크립트가 있는 폴더의 `logs` 하위 폴더에 다운로드됩니다:
```
download_gcpstorage_log/
├── download_gcs_logs.py
└── logs/
    ├── debug_20251019_DB01.log
    ├── debug_20251019_DB02.log
    ├── debug_20251019_DB03.log
    └── debug_20251019_DB04.log
```

### Windows 작업 스케줄러 설정

매일 특정 시간에 자동으로 로그를 다운로드하도록 설정할 수 있습니다.

#### 방법 1: Python 스크립트를 작업 스케줄러에 등록

1. **작업 스케줄러 열기**
   - `Win + R` → `taskschd.msc` 입력

2. **기본 작업 만들기**
   - 우측 패널에서 "기본 작업 만들기" 클릭
   - 이름: `Neo4j Log Download`
   - 설명: `매일 GCS에서 Neo4j 로그 다운로드`

3. **트리거 설정**
   - "매일" 선택
   - 시작 시간: 오전 9시 (또는 원하는 시간)

4. **동작 설정**
   - "프로그램 시작" 선택
   - 프로그램/스크립트: `python` 또는 `C:\Python39\python.exe` (Python 경로)
   - 인수 추가: `download_gcs_logs.py`
   - 시작 위치: `d:\workspace\claude-edu\download_gcpstorage_log`

#### 방법 2: 배치 파일을 작업 스케줄러에 등록

1. **작업 스케줄러 열기**
   - `Win + R` → `taskschd.msc` 입력

2. **기본 작업 만들기**
   - 우측 패널에서 "기본 작업 만들기" 클릭
   - 이름: `Neo4j Log Download`

3. **트리거 설정**
   - "매일" 선택
   - 시작 시간: 오전 9시

4. **동작 설정**
   - "프로그램 시작" 선택
   - 프로그램/스크립트: `d:\workspace\claude-edu\download_gcpstorage_log\download_gcs_logs.bat`

### 수동 다운로드 예시

```bash
# 오늘 날짜의 로그 다운로드
python download_gcs_logs.py

# 2025년 10월 19일 로그 다운로드
python download_gcs_logs.py 20251019

# 어제 로그 다운로드 (PowerShell)
python download_gcs_logs.py (Get-Date).AddDays(-1).ToString("yyyyMMdd")
```

### 다운로드 결과 확인

스크립트 실행 후 다음과 같은 출력을 확인할 수 있습니다:

```
Downloading logs for date: 20251019
Download directory: d:\workspace\claude-edu\download_gcpstorage_log\logs
------------------------------------------------------------

Downloading DB01 log...
  Source: gs://nprd-neo4j-log-dev/logs/debug_20251019_DB01.log
  Destination: d:\workspace\claude-edu\download_gcpstorage_log\logs\debug_20251019_DB01.log
  ✓ Successfully downloaded debug_20251019_DB01.log

Downloading DB02 log...
  Source: gs://nprd-neo4j-log-dev/logs/debug_20251019_DB02.log
  Destination: d:\workspace\claude-edu\download_gcpstorage_log\logs\debug_20251019_DB02.log
  ✓ Successfully downloaded debug_20251019_DB02.log

...

============================================================
Download Summary:
  Success: 4/4
  Failed:  0/4
============================================================
```

## 필요한 권한

### Linux 서버 (로그 백업용)
- Neo4j 로그 파일에 대한 읽기 권한
- GCS 버킷에 대한 쓰기 권한 (gsutil 인증 필요)

### Windows 호스트 (로그 다운로드용)
- GCS 버킷에 대한 읽기 권한 (gsutil 인증 필요)
- 로컬 디스크에 대한 쓰기 권한

---

# Neo4j 로그 분석 시스템

다운로드한 로그 파일을 파싱하고, Neo4j 그래프 데이터베이스와 벡터 임베딩으로 저장하여 구조화된 분석과 의미 기반 검색을 지원하는 시스템입니다.

## 로그 분석 프로젝트 구조

```
GraphRAG/
├── log_parser.py                  # 로그 파서 모듈 (서버 정보 추출 포함)
├── neo4j_graph_schema.py          # Neo4j 그래프 스키마 및 저장소
├── vector_db_integration.py       # ChromaDB 통합 + 하이브리드 검색
├── main.py                        # 메인 파이프라인 (ChromaDB + Neo4j)
├── create_schema_test.py         # Neo4j 스키마 생성 유틸리티
├── verify_neo4j_database.py      # Neo4j 데이터 검증 유틸리티
├── logs/                          # 로그 파일 디렉토리
│   ├── debug_20251019_DB01.log
│   ├── debug_20251019_DB02.log
│   └── debug_20251019_DB03.log
└── chroma_db/                     # ChromaDB 저장소 (자동 생성)
```

## 시스템 아키텍처

### 1. 로그 파서 (log_parser.py)

**기능:**
- Neo4j 디버그 로그 파일을 구조화된 데이터로 변환
- 정규 표현식을 사용한 로그 패턴 매칭
- 멀티라인 로그 메시지 처리

**로그 구조 예시:**
```
2025-10-17 19:37:18.240+0000 INFO  [o.n.k.i.t.l.p.LogPruningImpl] [eglxspace20250428/406ca1f5] No log version pruned.
```

**파싱 결과:**
- **구조화된 필드:**
  - 타임스탬프: `2025-10-17 19:37:18.240+0000`
  - 로그 레벨: `INFO`
  - 로그 클래스: `o.n.k.i.t.l.p.LogPruningImpl`
  - 데이터베이스: `eglxspace20250428`
  - 데이터베이스 ID: `406ca1f5`
  - 서버: `DB01` (파일명에서 자동 추출)
- **비구조화된 메시지:**
  - `No log version pruned. The strategy used was '2 days 53687091200 size'.`

### 2. Neo4j 그래프 스키마 (neo4j_graph_schema.py)

**그래프 데이터 모델:**

#### 노드 타입 (Nodes)

1. **LogEvent** - 개별 로그 이벤트
   - `id` (unique): 로그 이벤트 고유 ID
   - `timestamp`: 로그 발생 시간
   - `log_level`: 로그 레벨
   - `message`: 로그 메시지
   - `raw_line`: 원본 로그 라인

2. **LogClass** - 로그를 생성한 Java 클래스
   - `name` (unique): 클래스 이름

3. **Database** - Neo4j 데이터베이스 인스턴스
   - `name` (unique): 데이터베이스 이름
   - `database_id`: 데이터베이스 ID

4. **Server** - 서버 정보
   - `name` (unique): 서버 이름 (DB01, DB02, DB03 등)

5. **LogLevel** - 로그 레벨
   - `level` (unique): 레벨 이름 (INFO, WARN, ERROR 등)

#### 관계 타입 (Relationships)

- **LOGGED_BY**: `(LogEvent)-[:LOGGED_BY]->(LogClass)` - 로그 생성 클래스
- **BELONGS_TO**: `(LogEvent)-[:BELONGS_TO]->(Database)` - 소속 데이터베이스
- **HAS_LEVEL**: `(LogEvent)-[:HAS_LEVEL]->(LogLevel)` - 로그 레벨
- **FROM_SERVER**: `(LogEvent)-[:FROM_SERVER]->(Server)` - 로그 발생 서버
- **NEXT**: `(LogEvent)-[:NEXT]->(LogEvent)` - 시간순 연결 (옵션)

### 3. ChromaDB 벡터 저장소 (vector_db_integration.py)

**기능:**
- ChromaDB를 사용한 전문 벡터 데이터베이스
- Neo4j와 ChromaDB 하이브리드 검색
- 자동 임베딩 생성 및 메타데이터 필터링
- Neo4j ID 연동 (양방향 참조)

**하이브리드 검색:**
1. ChromaDB에서 의미 기반 검색
2. Neo4j에서 그래프 정보 조회
3. 결과 통합 (벡터 유사도 + 그래프 관계)

**사용 모델:**
- 기본: `all-MiniLM-L6-v2` (384차원, 경량)

## 설치 및 실행

### 1. 의존성 설치

```bash
pip install neo4j chromadb sentence-transformers numpy torch
```

### 2. Neo4j 설치 및 실행

```bash
# Neo4j Desktop 을 이용한 Neo4j 실행
# 향후 Docker를 사용한 Neo4j 실행 필요
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_password \
  neo4j:latest
```

### 3. 로그 파일 분석

#### 기본 사용법

```bash
python main.py logs/debug_20251019_DB01.log --neo4j-password your_password
```

#### 고급 옵션

```bash
# 모든 옵션 사용 (ChromaDB + Neo4j + 하이브리드 검색)
python main.py logs/debug_20251019_DB01.log \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password your_password \
  --chroma-path ./chroma_db \
  --batch-size 1000 \
  --create-temporal-links

# Neo4j만 사용 (벡터 검색 건너뛰기)
python main.py logs/debug_20251019_DB01.log \
  --neo4j-password your_password \
  --skip-vector

# ChromaDB만 사용 (Neo4j 건너뛰기)
python main.py logs/debug_20251019_DB01.log \
  --neo4j-password dummy \
  --skip-neo4j

# 데이터 초기화 후 재로드
python main.py logs/debug_20251019_DB01.log \
  --neo4j-password your_password \
  --clear-neo4j --clear-chroma
```

## 사용 예제

### 1. 로그 파싱

```python
from log_parser import Neo4jLogParser

parser = Neo4jLogParser()
entries = parser.parse_file("logs/debug_20251019_DB01.log")

# 통계 확인
stats = parser.get_statistics()
print(f"Total: {stats['total_entries']}")
print(f"Structured: {stats['structured_entries']}")

# 특정 레벨 필터링
error_logs = parser.get_entries_by_level('ERROR')
```

### 2. Neo4j 그래프 쿼리

```python
from neo4j_graph_schema import Neo4jGraphStore

store = Neo4jGraphStore(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="your_password"
)

# 특정 데이터베이스의 로그 조회
logs = store.query_logs_by_database("system", limit=10)

# 통계 정보
stats = store.get_statistics()
print(f"Log Events: {stats['log_events']}")

store.close()
```

### 3. Cypher 쿼리 예제

```cypher
// 가장 많은 로그를 생성한 클래스 Top 10
MATCH (event:LogEvent)-[:LOGGED_BY]->(class:LogClass)
RETURN class.name, count(event) AS log_count
ORDER BY log_count DESC
LIMIT 10

// 특정 시간대의 ERROR 로그 조회
MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel {level: 'ERROR'})
WHERE event.timestamp >= datetime('2025-10-17T19:00:00Z')
RETURN event.timestamp, event.message
ORDER BY event.timestamp

// 데이터베이스별 로그 빈도
MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database)
RETURN db.name, count(event) AS log_count
ORDER BY log_count DESC
```

### 4. 하이브리드 검색 (ChromaDB + Neo4j)

```python
from vector_db_integration import ChromaVectorStore, HybridSearch
from neo4j_graph_schema import Neo4jGraphStore

# 저장소 초기화
neo4j_store = Neo4jGraphStore(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="your_password"
)
chroma_store = ChromaVectorStore(persist_directory="./chroma_db")

# 하이브리드 검색
hybrid = HybridSearch(neo4j_store, chroma_store)

# 의미 검색 + 그래프 필터링
results = hybrid.search_by_semantic_and_filter(
    query="Raft log pruning",
    log_level="INFO",
    n_results=5
)

for i, result in enumerate(results, 1):
    print(f"{i}. Similarity: {result['similarity']:.4f}")
    print(f"   Level: {result['log_level']}")
    print(f"   Server: {result.get('server', 'N/A')}")
    print(f"   Message: {result['message'][:80]}...")
```

## 트러블슈팅

### Neo4j 연결 오류
```bash
# Neo4j 실행 확인
docker ps | grep neo4j
docker logs neo4j
```

### 메모리 부족 오류
- 배치 크기 줄이기: `--batch-size 100`
- 로그 파일을 분할하여 처리

### 임베딩 생성 느림
- GPU 사용 (PyTorch CUDA 설치)
- 더 작은 모델 사용: `all-MiniLM-L6-v2`
