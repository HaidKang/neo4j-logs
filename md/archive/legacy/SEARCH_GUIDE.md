# 로그 검색 가이드

Neo4j + ChromaDB 로그 분석 시스템의 검색 기능 사용 가이드입니다. 시간 기반 검색, 유사도 기반 검색, 그리고 두 방법을 조합한 하이브리드 검색을 제공합니다.

---

## 목차

1. [검색 프로그램 개요](#검색-프로그램-개요)
2. [유사도 기반 검색](#1-유사도-기반-검색-search_by_similaritypy)
3. [시간 기반 검색](#2-시간-기반-검색-search_by_timepy)
4. [통합 검색 시나리오](#3-통합-검색-시나리오-search_combinedpy)
5. [실전 사용 예제](#실전-사용-예제)
6. [검색 방법 비교](#검색-방법-비교)

---

## 검색 프로그램 개요

### 제공되는 검색 프로그램

| 프로그램 | 주요 기능 | 사용 사례 |
|---------|----------|----------|
| **search_by_similarity.py** | 의미론적 유사도 검색 | "비슷한 에러 찾기", "관련 로그 탐색" |
| **search_by_time.py** | 시간 범위 검색 | "특정 시간대 로그 조회", "최근 로그 확인" |
| **search_combined.py** | 통합 검색 (4가지 시나리오) | "에러 조사", "패턴 분석", "서버 간 연관 분석" |

### 검색 기술 스택

- **ChromaDB**: 벡터 임베딩 기반 의미론적 검색
  - 모델: `all-MiniLM-L6-v2` (384차원)
  - 자연어 쿼리 지원
  - 메타데이터 필터링

- **Neo4j**: 시간 및 그래프 기반 검색
  - Cypher 쿼리
  - 시간 인덱스 활용
  - 관계 탐색

- **하이브리드 검색**: ChromaDB + Neo4j 통합
  - 의미적 유사성 + 시간적 맥락
  - 서버/데이터베이스 필터링
  - 그래프 관계 정보 통합

---

## 1. 유사도 기반 검색 (search_by_similarity.py)

### 기능 설명

ChromaDB의 벡터 임베딩을 사용하여 자연어 쿼리와 의미적으로 유사한 로그를 찾습니다.

### 검색 모드

#### 1.1 Semantic Search (ChromaDB만 사용)

```bash
python search_by_similarity.py \
    --query "Raft log pruning" \
    --search-mode semantic \
    --n-results 5
```

**동작:**
- ChromaDB에서만 벡터 유사도 검색
- Neo4j 연결 불필요
- 빠른 검색 속도

**출력 예제:**
```
[Result 1]
Distance: 0.1234 (lower is better)
Timestamp: 2025-10-17 19:37:18.240+0000
Log Level: INFO
Server: DB01
Database: eglxspace20250428
Class: o.n.k.i.t.l.p.LogPruningImpl
Message: No log version pruned. The strategy used was '2 days 53687091200 size'.
```

#### 1.2 Hybrid Search (ChromaDB + Neo4j)

```bash
python search_by_similarity.py \
    --query "Raft log pruning" \
    --neo4j-password YOUR_PASSWORD \
    --search-mode hybrid \
    --n-results 5
```

**동작:**
1. ChromaDB에서 유사 로그 검색
2. Neo4j에서 그래프 관계 정보 조회
3. 결과 통합 (LogClass, Database, Server 정보 포함)

**출력 예제:**
```
[Result 1]
Similarity Score: 0.8756
Timestamp: 2025-10-17 19:37:18.240+0000
Log Level: INFO
Server: DB01
Database: eglxspace20250428
Class: o.n.k.i.t.l.p.LogPruningImpl
Message: No log version pruned. The strategy used was '2 days 53687091200 size'.
```

### 필터링 옵션

```bash
# 로그 레벨로 필터링 (ERROR만)
python search_by_similarity.py \
    --query "connection failed" \
    --log-level ERROR \
    --n-results 10

# 특정 서버의 로그만 검색
python search_by_similarity.py \
    --query "memory pressure" \
    --server DB01 \
    --n-results 5

# 특정 데이터베이스의 로그만 검색
python search_by_similarity.py \
    --query "index creation" \
    --database eglxspace20250428 \
    --n-results 5

# 복합 필터링
python search_by_similarity.py \
    --query "timeout" \
    --log-level ERROR \
    --server DB01 \
    --database eglxspace20250428 \
    --neo4j-password YOUR_PASSWORD \
    --search-mode hybrid
```

### 사용 사례

#### Case 1: 비슷한 에러 패턴 찾기
```bash
# 특정 에러 메시지와 유사한 모든 에러 찾기
python search_by_similarity.py \
    --query "Connection reset by peer" \
    --log-level ERROR \
    --n-results 20
```

#### Case 2: 특정 기능 관련 로그 탐색
```bash
# Raft consensus 관련 모든 로그 찾기
python search_by_similarity.py \
    --query "Raft consensus voting" \
    --neo4j-password YOUR_PASSWORD \
    --search-mode hybrid \
    --n-results 10
```

#### Case 3: 서버별 문제 비교
```bash
# DB01 서버의 메모리 관련 로그
python search_by_similarity.py \
    --query "memory allocation failed" \
    --server DB01 \
    --n-results 10

# DB02 서버의 메모리 관련 로그
python search_by_similarity.py \
    --query "memory allocation failed" \
    --server DB02 \
    --n-results 10
```

---

## 2. 시간 기반 검색 (search_by_time.py)

### 기능 설명

Neo4j의 시간 인덱스를 활용하여 특정 시간 범위 또는 최근 N시간 내의 로그를 검색합니다.

### 검색 모드

#### 2.1 시간 범위 검색

```bash
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05 14:00:00" "2025-11-05 15:00:00"
```

**동작:**
- 지정된 시간 범위 내의 모든 로그 조회
- 시간순 정렬

**날짜 형식 지원:**
```bash
# 전체 형식
--time-range "2025-11-05 14:30:00" "2025-11-05 15:30:00"

# 날짜만 (시간은 00:00:00으로 자동 설정)
--time-range "2025-11-05" "2025-11-06"

# ISO 형식
--time-range "2025-11-05T14:30:00" "2025-11-05T15:30:00"
```

#### 2.2 최근 N시간 검색

```bash
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --recent-hours 24
```

**동작:**
- 현재 시간 기준 최근 N시간 이내 로그 조회
- 최신 로그부터 역순 정렬

### 필터링 옵션

```bash
# 로그 레벨 필터링
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05 00:00:00" "2025-11-05 23:59:59" \
    --log-level ERROR

# 서버 필터링
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --recent-hours 24 \
    --server DB01

# 데이터베이스 필터링
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05" "2025-11-06" \
    --database eglxspace20250428

# 로그 클래스 필터링
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05" "2025-11-06" \
    --log-class "o.n.k.i.t.l.p.LogPruningImpl"

# 복합 필터링
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05 14:00:00" "2025-11-05 15:00:00" \
    --log-level ERROR \
    --server DB01 \
    --database eglxspace20250428 \
    --limit 50
```

### 통계 정보 조회

```bash
# 시간 범위 내 통계 정보 표시
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05" "2025-11-06" \
    --show-stats
```

**출력 예제:**
```
=== Time Range Statistics ===
Total Logs: 12,449
Log Levels: INFO, WARN, ERROR
Servers: DB01, DB02, DB03
Databases: eglxspace20250428, testdb01, proddb02
```

### 사용 사례

#### Case 1: 에러 발생 시간대 로그 조회
```bash
# 14:30에 에러 발생 → 전후 30분 로그 확인
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05 14:00:00" "2025-11-05 15:00:00" \
    --log-level ERROR
```

#### Case 2: 하루 동안의 WARN 로그 확인
```bash
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --time-range "2025-11-05" "2025-11-06" \
    --log-level WARN \
    --show-stats
```

#### Case 3: 특정 서버의 최근 활동 모니터링
```bash
# DB01 서버의 최근 1시간 로그
python search_by_time.py \
    --neo4j-password YOUR_PASSWORD \
    --recent-hours 1 \
    --server DB01 \
    --limit 100
```

---

## 3. 통합 검색 시나리오 (search_combined.py)

시간 기반 검색과 유사도 기반 검색을 조합한 4가지 실전 시나리오를 제공합니다.

### 시나리오 1: 에러 조사 (Error Investigation)

**목적:** 특정 시간에 발생한 에러의 전후 맥락 파악 및 유사 패턴 찾기

**검색 흐름:**
```
1. 시간 검색: 에러 시간 ±30분 내 ERROR/WARN 로그 수집
                    ↓
2. 유사도 검색: 발견된 에러와 비슷한 과거 패턴 탐색
```

**사용법:**
```bash
python search_combined.py \
    --scenario 1 \
    --neo4j-password YOUR_PASSWORD \
    --error-time "2025-11-05 14:30:00" \
    --time-window 30
```

**파라미터:**
- `--error-time`: 에러 발생 시간 (YYYY-MM-DD HH:MM:SS)
- `--time-window`: 전후 검색 범위 (분 단위, 기본값: 30)

**출력 예제:**
```
================================================================================
SCENARIO 1: Error Investigation
================================================================================
Error Time: 2025-11-05 14:30:00
Time Window: ±30 minutes
================================================================================

[Step 1] Time-based search for context
--------------------------------------------------------------------------------
Errors/Warnings between 2025-11-05 14:00:00 and 2025-11-05 15:00:00
--------------------------------------------------------------------------------
Found 3 results:

[1]
  Timestamp: 2025-11-05 14:28:15.123+0000
  Level: WARN
  Server: DB01
  Database: eglxspace20250428
  Message: Transaction timeout after 30 seconds...

[2]
  Timestamp: 2025-11-05 14:30:05.456+0000
  Level: ERROR
  Server: DB01
  Database: eglxspace20250428
  Message: Connection reset by peer during transaction commit...

[3]
  Timestamp: 2025-11-05 14:32:00.789+0000
  Level: WARN
  Server: DB01
  Database: eglxspace20250428
  Message: Retrying failed transaction...

[Step 2] Similarity search for similar error patterns
--------------------------------------------------------------------------------
Query: 'Connection reset by peer during transaction commit...'
Similar error patterns in the entire log
--------------------------------------------------------------------------------
Found 5 results:

[1]
  Similarity: 0.9234
  Timestamp: 2025-11-03 10:15:00.000+0000
  Level: ERROR
  Server: DB02
  Database: testdb01
  Message: Connection reset by peer during transaction commit...

[2]
  Similarity: 0.8765
  Timestamp: 2025-11-04 16:20:00.000+0000
  Level: ERROR
  Server: DB01
  Database: eglxspace20250428
  Message: Network connection lost during commit phase...
```

**활용 방법:**
1. Step 1 결과로 에러 전후 상황 파악
2. Step 2 결과로 과거 유사 에러 확인
3. 패턴 분석 및 근본 원인 추적

---

### 시나리오 2: 시간대별 패턴 분석 (Pattern Analysis in Timeframe)

**목적:** 특정 키워드와 관련된 로그가 특정 시간대에 어떻게 분포하는지 분석

**검색 흐름:**
```
1. 유사도 검색: 키워드와 관련된 모든 로그 수집
                    ↓
2. 시간 필터링: 지정된 시간 범위로 제한
                    ↓
3. 시간대별 분포: 시간대(hourly) 통계 분석
```

**사용법:**
```bash
python search_combined.py \
    --scenario 2 \
    --neo4j-password YOUR_PASSWORD \
    --query "connection timeout" \
    --start-time "2025-11-05 00:00:00" \
    --end-time "2025-11-05 23:59:59" \
    --server DB01
```

**파라미터:**
- `--query`: 검색 키워드
- `--start-time`: 시작 시간
- `--end-time`: 종료 시간
- `--server`: (선택) 서버 필터

**출력 예제:**
```
================================================================================
SCENARIO 2: Pattern Analysis in Timeframe
================================================================================
Keyword: 'connection timeout'
Time Range: 2025-11-05 00:00:00 ~ 2025-11-05 23:59:59
Server: DB01
================================================================================

[Step 1] Semantic search for related logs
--------------------------------------------------------------------------------
Found 127 semantically related logs

[Step 2] Applying time filter
--------------------------------------------------------------------------------
Logs matching 'connection timeout' in time range
--------------------------------------------------------------------------------
Found 45 results (showing top 10):

[1]
  Similarity: 0.9456
  Timestamp: 2025-11-05 08:15:23.000+0000
  Level: WARN
  Server: DB01
  Message: Connection timeout detected after 5000ms...

[2]
  Similarity: 0.9123
  Timestamp: 2025-11-05 08:17:45.000+0000
  Level: ERROR
  Server: DB01
  Message: Connection timeout while waiting for server response...

[Step 3] Time distribution analysis
--------------------------------------------------------------------------------
Hourly distribution:

  2025-11-05 08: ████████████ (12)
  2025-11-05 09: ████████ (8)
  2025-11-05 10: ███ (3)
  2025-11-05 14: ██████████████ (14)
  2025-11-05 15: ████ (4)
  2025-11-05 20: ██ (2)
  2025-11-05 22: ██ (2)
```

**활용 방법:**
1. 문제가 집중된 시간대 식별
2. 피크 시간대와 업무 패턴 상관관계 분석
3. 예방적 조치 시점 결정

---

### 시나리오 3: 서버 간 연관 분석 (Cross-Server Correlation)

**목적:** 여러 서버에서 유사한 문제가 동시에 발생했는지 분석

**검색 흐름:**
```
1. 하이브리드 검색: 모든 서버에서 유사 로그 검색
                    ↓
2. 시간 제한: 최근 N시간으로 제한
                    ↓
3. 서버별 통계: 서버별 로그 빈도 및 레벨 분석
```

**사용법:**
```bash
python search_combined.py \
    --scenario 3 \
    --neo4j-password YOUR_PASSWORD \
    --query "memory pressure" \
    --time-range-hours 24
```

**파라미터:**
- `--query`: 검색 키워드
- `--time-range-hours`: 최근 N시간 (기본값: 24)

**출력 예제:**
```
================================================================================
SCENARIO 3: Cross-Server Correlation Analysis
================================================================================
Query: 'memory pressure'
Time Range: Last 24 hours
================================================================================

[Step 1] Searching for similar logs across all servers
--------------------------------------------------------------------------------
Similar logs in last 24 hours
--------------------------------------------------------------------------------
Found 38 results (showing top 10):

[1]
  Similarity: 0.9567
  Timestamp: 2025-11-06 10:30:00.000+0000
  Level: WARN
  Server: DB01
  Message: Memory pressure detected, initiating garbage collection...

[2]
  Similarity: 0.9423
  Timestamp: 2025-11-06 10:32:00.000+0000
  Level: WARN
  Server: DB02
  Message: High memory usage detected, heap at 85%...

[3]
  Similarity: 0.9201
  Timestamp: 2025-11-06 10:33:00.000+0000
  Level: ERROR
  Server: DB03
  Message: Out of memory error in transaction processing...

[Step 2] Server-wise analysis
--------------------------------------------------------------------------------
Server Statistics:

  DB01:
    Total Logs: 15
    Log Levels: {'WARN': 12, 'ERROR': 3}
    Databases: 5

  DB02:
    Total Logs: 18
    Log Levels: {'WARN': 15, 'ERROR': 3}
    Databases: 6

  DB03:
    Total Logs: 5
    Log Levels: {'ERROR': 4, 'WARN': 1}
    Databases: 2
```

**활용 방법:**
1. 문제가 특정 서버만의 문제인지 전체 문제인지 판단
2. 가장 심각한 서버 우선순위 결정
3. 서버 간 시간차 분석으로 전파 패턴 파악

---

### 시나리오 4: 점진적 검색 (Progressive Search)

**목적:** 관련성 높은 로그를 찾고, 그 시점의 전후 맥락을 상세히 조사

**검색 흐름:**
```
1. 유사도 검색: 가장 관련성 높은 로그 찾기
                    ↓
2. 최적 결과 선택: 최고 유사도 로그의 시간 파악
                    ↓
3. 맥락 확장: 해당 시간 ±5분의 모든 로그 조회
```

**사용법:**
```bash
python search_combined.py \
    --scenario 4 \
    --neo4j-password YOUR_PASSWORD \
    --query "Raft consensus" \
    --start-time "2025-11-05 00:00:00" \
    --end-time "2025-11-05 23:59:59"
```

**파라미터:**
- `--query`: 검색 쿼리
- `--start-time`: 초기 검색 시작 시간
- `--end-time`: 초기 검색 종료 시간

**출력 예제:**
```
================================================================================
SCENARIO 4: Progressive Search (Context Expansion)
================================================================================
Initial Query: 'Raft consensus'
Time Range: 2025-11-05 00:00:00 ~ 2025-11-05 23:59:59
================================================================================

[Step 1] Initial semantic search
--------------------------------------------------------------------------------
Initial search results
--------------------------------------------------------------------------------
Found 5 results:

[1]
  Similarity: 0.9678
  Timestamp: 2025-11-05 14:25:30.123+0000
  Level: INFO
  Server: DB01
  Message: Raft consensus achieved for log entry 12345...

[2]
  Similarity: 0.9234
  Timestamp: 2025-11-05 10:15:00.000+0000
  Level: INFO
  Server: DB02
  Message: Initiating Raft leader election...

[Step 2] Expanding context around most relevant result
--------------------------------------------------------------------------------
Best match timestamp: 2025-11-05 14:25:30.123+0000
Server: DB01

[Step 3] Time-based context search (±5 minutes)
--------------------------------------------------------------------------------
Context logs around 2025-11-05 14:25:30.123+0000
--------------------------------------------------------------------------------
Found 20 results:

[1]
  Timestamp: 2025-11-05 14:20:00.000+0000
  Level: INFO
  Server: DB01
  Message: Starting new Raft term...

[2]
  Timestamp: 2025-11-05 14:22:15.000+0000
  Level: INFO
  Server: DB01
  Message: Broadcasting heartbeat to followers...

[3]
  Timestamp: 2025-11-05 14:25:30.123+0000
  Level: INFO
  Server: DB01
  Message: Raft consensus achieved for log entry 12345...

[4]
  Timestamp: 2025-11-05 14:26:00.000+0000
  Level: INFO
  Server: DB01
  Message: Committing entry to state machine...

[5]
  Timestamp: 2025-11-05 14:30:00.000+0000
  Level: INFO
  Server: DB01
  Message: Raft log compaction initiated...
```

**활용 방법:**
1. 관심 있는 이벤트의 정확한 발생 시점 파악
2. 이벤트 전후의 시스템 상태 이해
3. 인과 관계 분석

---

## 실전 사용 예제

### 예제 1: 프로덕션 에러 조사 워크플로우

**상황:** 11월 5일 14:30에 프로덕션 서버 DB01에서 에러 발생

**Step 1: 에러 시점 전후 로그 확인**
```bash
python search_combined.py \
    --scenario 1 \
    --neo4j-password mypass \
    --error-time "2025-11-05 14:30:00" \
    --time-window 30
```

**Step 2: 하루 동안 비슷한 에러 패턴 분석**
```bash
python search_combined.py \
    --scenario 2 \
    --neo4j-password mypass \
    --query "찾은 에러 메시지" \
    --start-time "2025-11-05 00:00:00" \
    --end-time "2025-11-05 23:59:59"
```

**Step 3: 다른 서버에도 발생했는지 확인**
```bash
python search_combined.py \
    --scenario 3 \
    --neo4j-password mypass \
    --query "동일 에러 메시지" \
    --time-range-hours 48
```

**Step 4: 최초 발생 시점의 상세 맥락 파악**
```bash
python search_combined.py \
    --scenario 4 \
    --neo4j-password mypass \
    --query "에러 메시지" \
    --start-time "2025-11-04 00:00:00" \
    --end-time "2025-11-05 23:59:59"
```

---

### 예제 2: 성능 문제 분석

**상황:** 최근 24시간 동안 간헐적인 성능 저하 발생

**Step 1: 타임아웃 관련 로그 검색**
```bash
python search_by_similarity.py \
    --query "timeout slow performance" \
    --neo4j-password mypass \
    --search-mode hybrid \
    --n-results 20
```

**Step 2: 시간대별 분포 확인**
```bash
python search_combined.py \
    --scenario 2 \
    --neo4j-password mypass \
    --query "timeout slow performance" \
    --start-time "2025-11-06 00:00:00" \
    --end-time "2025-11-06 23:59:59"
```

**Step 3: 서버별 비교**
```bash
# DB01
python search_by_similarity.py \
    --query "timeout" \
    --server DB01 \
    --n-results 10

# DB02
python search_by_similarity.py \
    --query "timeout" \
    --server DB02 \
    --n-results 10
```

---

### 예제 3: 정기 모니터링

**매일 아침 확인 루틴:**

```bash
#!/bin/bash
# daily_check.sh

NEO4J_PASSWORD="your_password"

echo "=== Daily Log Analysis ==="
echo ""

# 1. 어제 발생한 모든 ERROR 로그
echo "1. Yesterday's ERROR logs:"
python search_by_time.py \
    --neo4j-password "$NEO4J_PASSWORD" \
    --recent-hours 24 \
    --log-level ERROR \
    --limit 20

echo ""

# 2. 어제 발생한 모든 WARN 로그
echo "2. Yesterday's WARN logs:"
python search_by_time.py \
    --neo4j-password "$NEO4J_PASSWORD" \
    --recent-hours 24 \
    --log-level WARN \
    --limit 20

echo ""

# 3. 메모리 관련 문제
echo "3. Memory-related issues:"
python search_by_similarity.py \
    --query "memory pressure out of memory" \
    --log-level ERROR \
    --n-results 10

echo ""

# 4. 네트워크 관련 문제
echo "4. Network-related issues:"
python search_by_similarity.py \
    --query "connection timeout network error" \
    --log-level ERROR \
    --n-results 10

echo ""
echo "=== Analysis Complete ==="
```

**실행:**
```bash
chmod +x daily_check.sh
./daily_check.sh > daily_report_$(date +%Y%m%d).txt
```

---

## 검색 방법 비교

### 단독 사용 vs 조합 사용

| 검색 방법 | 단독 사용 장점 | 조합 사용 장점 |
|----------|---------------|---------------|
| **시간 검색** | • 빠른 검색 속도<br>• 명확한 시간 범위<br>• 시간순 조회 | • 유사도로 찾은 로그의 전후 맥락 파악<br>• 시간적 인과관계 분석 |
| **유사도 검색** | • 의미적 유사성 발견<br>• 자연어 쿼리 가능<br>• 패턴 탐지 | • 시간 범위로 제한하여 정확도 향상<br>• 시간대별 분포 분석 |
| **하이브리드** | • 벡터 + 그래프 통합<br>• 풍부한 메타데이터 | • 4가지 시나리오로 체계적 분석<br>• 시간 + 의미 동시 활용 |

### 검색 성능 가이드

| 데이터 규모 | 권장 검색 방법 | 이유 |
|-----------|--------------|------|
| **소규모 (<10K)** | 모든 방법 사용 가능 | 성능 차이 미미 |
| **중규모 (10K-100K)** | 시간 필터 + 유사도 검색 | 시간으로 먼저 필터링 후 유사도 검색 |
| **대규모 (>100K)** | 시간 검색 → 유사도 검색 순차 실행 | 시간 인덱스로 빠른 필터링 |

### 쿼리 작성 팁

#### 유사도 검색 쿼리

**좋은 예:**
```bash
# 구체적이고 명확한 키워드
--query "Raft log pruning strategy"
--query "Connection timeout during transaction commit"
--query "Memory allocation failed in heap"
```

**나쁜 예:**
```bash
# 너무 짧거나 모호한 키워드
--query "error"
--query "log"
--query "problem"
```

#### 시간 검색 범위

**좋은 예:**
```bash
# 명확한 시간 범위
--time-range "2025-11-05 14:00:00" "2025-11-05 15:00:00"

# 최근 로그 확인
--recent-hours 1
--recent-hours 24
```

**나쁜 예:**
```bash
# 너무 넓은 범위 (성능 저하)
--time-range "2025-01-01" "2025-12-31"

# 너무 긴 최근 기간
--recent-hours 720  # 30일
```

---

## 고급 활용

### 1. 스크립트 자동화

```python
# auto_search.py
import subprocess
import json

def search_and_alert(query, threshold=5):
    """에러가 임계값 이상이면 알림"""
    result = subprocess.run([
        'python', 'search_by_similarity.py',
        '--query', query,
        '--log-level', 'ERROR',
        '--n-results', '20'
    ], capture_output=True, text=True)

    # 결과 파싱 및 알림 로직
    # ...

# 5분마다 실행
import schedule
schedule.every(5).minutes.do(
    search_and_alert,
    query="connection timeout memory error"
)
```

### 2. 결과 내보내기

```bash
# JSON 형식으로 저장 (추후 구현 예정)
python search_by_similarity.py \
    --query "error" \
    --format json \
    > results.json

# CSV 형식으로 저장
python search_by_time.py \
    --neo4j-password mypass \
    --recent-hours 24 \
    --format csv \
    > daily_logs.csv
```

### 3. 대시보드 통합

검색 결과를 Grafana, Kibana 등과 연동하여 시각화할 수 있습니다.

---

## 문제 해결

### ChromaDB 연결 오류
```
[FAIL] ChromaDB not installed
```
**해결:**
```bash
pip install chromadb sentence-transformers
```

### Neo4j 연결 오류
```
[FAIL] Failed to connect to Neo4j: Unable to retrieve routing information
```
**해결:**
1. Neo4j 실행 확인: `docker ps | grep neo4j`
2. 비밀번호 확인
3. URI 확인: `bolt://localhost:7687`

### 검색 결과 없음
```
No results found.
```
**해결:**
1. 데이터 로드 확인:
   ```bash
   python verify_neo4j_database.py
   ```
2. 쿼리 수정 (더 일반적인 키워드 사용)
3. 필터 조건 완화

---

## 다음 단계

- [ARCHITECTURE.md](ARCHITECTURE.md): 시스템 아키텍처 이해
- [README.md](README.md): 전체 시스템 설치 및 설정
- [Neo4j Browser](http://localhost:7474): 그래프 시각화

---

**작성일:** 2025-11-07
**버전:** 1.0
**관련 파일:**
- `search_by_similarity.py`
- `search_by_time.py`
- `search_combined.py`
