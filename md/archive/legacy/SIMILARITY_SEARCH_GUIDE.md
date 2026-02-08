# Similarity Search 사용 가이드

## 개요

Similarity Search(유사도 검색)는 벡터 임베딩을 사용하여 **의미적으로 유사한** 로그를 찾는 기능입니다.

### 기존 검색 vs Similarity Search

**기존 키워드 검색:**
```cypher
// Neo4j Cypher - 정확한 매칭만 가능
MATCH (e:LogEvent)
WHERE e.message CONTAINS 'connection timeout'
RETURN e
```

**Similarity Search:**
```python
# ChromaDB - 의미적 유사성 기반
searcher.search_by_meaning("connection problems")

# 결과:
# - "connection timeout"
# - "client disconnected"
# - "network connection lost"
# - "failed to connect"
```

## 1. 기본 설정

### 1-1. 초기화

```python
from similarity_search_examples import LogSimilaritySearcher

# 검색기 초기화
searcher = LogSimilaritySearcher(
    chroma_path="./chroma_db",              # ChromaDB 경로
    neo4j_uri="bolt://localhost:7687",      # Neo4j URI
    neo4j_user="neo4j",                     # Neo4j 사용자
    neo4j_password="neo4j.123456",          # Neo4j 비밀번호
    neo4j_database="neo4j"                  # Neo4j 데이터베이스
)
```

### 1-2. 종료

```python
# 사용 후 반드시 종료
searcher.close()
```

## 2. 검색 방법

### 방법 1: 기본 의미 검색 (가장 간단)

**사용 시기:**
- 키워드로 정확히 매칭되지 않는 로그를 찾을 때
- 비슷한 의미의 로그를 찾을 때

**예제:**
```python
# "Raft log pruning"과 의미적으로 유사한 로그 찾기
results = searcher.search_by_meaning(
    query="Raft log pruning operation",
    n_results=10
)

# 결과 출력
searcher.print_results(results)
```

**출력 예시:**
```
[1]
  Similarity: 0.4355
  Neo4j ID: 61396be48c6f4718fcb2708ef7791411
  Level: INFO
  Message: Raft log has safely been pruned. Oldest index...

[2]
  Similarity: 0.4287
  ...
```

### 방법 2: 필터링된 의미 검색

**사용 시기:**
- 특정 로그 레벨(INFO, WARN, ERROR)만 검색
- 특정 데이터베이스의 로그만 검색
- 특정 클래스의 로그만 검색

**예제 1: 로그 레벨 필터**
```python
# ERROR 레벨에서만 "connection" 관련 로그 찾기
results = searcher.search_by_meaning_with_filters(
    query="connection failed",
    log_level="ERROR",
    n_results=10
)
```

**예제 2: 데이터베이스 필터**
```python
# "system" 데이터베이스에서 "timeout" 관련 로그 찾기
results = searcher.search_by_meaning_with_filters(
    query="operation timeout",
    database="system",
    n_results=10
)
```

**예제 3: 복합 필터**
```python
# "eglxapi" 데이터베이스의 INFO 레벨에서 검색
results = searcher.search_by_meaning_with_filters(
    query="database operation",
    log_level="INFO",
    database="eglxapi",
    n_results=10
)
```

### 방법 3: 하이브리드 검색 (의미 + 그래프)

**사용 시기:**
- Neo4j의 관계 정보가 필요할 때
- LogClass, Database 등의 메타데이터를 함께 보고 싶을 때

**예제:**
```python
results = searcher.search_with_graph_context(
    query="log pruning",
    log_level="INFO",
    n_results=10
)

# 결과에 Neo4j 그래프 정보 포함
for result in results:
    print(f"Class: {result['class_name']}")
    print(f"Database: {result['database']}")
    print(f"Message: {result['message']}")
```

### 방법 4: 특정 로그와 유사한 로그 찾기

**사용 시기:**
- 특정 로그와 비슷한 다른 로그를 찾을 때
- 반복되는 패턴을 찾을 때

**예제:**
```python
# 먼저 하나의 로그 ID를 찾고
first_result = searcher.search_by_meaning("connection error", n_results=1)
log_id = first_result[0]['neo4j_id']

# 그 로그와 유사한 로그 찾기
similar_logs = searcher.find_similar_to_log(
    log_id=log_id,
    n_results=5
)

searcher.print_results(similar_logs)
```

### 방법 5: 키워드 조합 검색

**사용 시기:**
- 여러 키워드를 동시에 검색
- 복합적인 조건으로 검색

**예제:**
```python
# 여러 키워드를 조합하여 검색
results = searcher.search_by_keywords(
    keywords=["raft", "log", "pruned"],
    n_results=10
)
```

### 방법 6: 에러 패턴 찾기

**사용 시기:**
- 특정 에러 설명으로 유사한 에러 찾기
- 에러 트렌드 분석

**예제:**
```python
# 자연어 설명으로 에러 찾기
results = searcher.find_error_patterns(
    error_description="client disconnected unexpectedly",
    n_results=10
)

# WARN 레벨에서도 검색 가능
results = searcher.search_by_meaning_with_filters(
    query="disconnected client",
    log_level="WARN",
    n_results=10
)
```

### 방법 7: 데이터베이스별 이상 패턴

**사용 시기:**
- 특정 데이터베이스에서 문제 찾기
- 데이터베이스별 로그 분석

**예제:**
```python
# "system" 데이터베이스에서 이상 패턴 찾기
results = searcher.find_anomalies_by_database(
    database="system",
    anomaly_description="connection issue",
    n_results=10
)
```

## 3. 실전 사용 사례

### 사례 1: 반복되는 에러 찾기

```python
# Step 1: 먼저 에러 로그 하나 찾기
error_logs = searcher.search_by_meaning_with_filters(
    query="connection failed",
    log_level="ERROR",
    n_results=1
)

if error_logs:
    error_id = error_logs[0]['neo4j_id']

    # Step 2: 유사한 에러 패턴 찾기
    similar_errors = searcher.find_similar_to_log(
        log_id=error_id,
        n_results=20
    )

    print(f"Found {len(similar_errors)} similar errors")
    searcher.print_results(similar_errors)
```

### 사례 2: 시간대별 특정 패턴 찾기

```python
# Neo4j에서 특정 시간대 로그 ID 가져오기
from neo4j_graph_schema import Neo4jGraphStore

neo4j = Neo4jGraphStore("bolt://localhost:7687", "neo4j", "neo4j.123456", "neo4j")

with neo4j.driver.session(database="neo4j") as session:
    result = session.run("""
        MATCH (e:LogEvent)
        WHERE e.timestamp >= datetime('2025-10-17T19:30:00Z')
          AND e.timestamp <= datetime('2025-10-17T20:00:00Z')
        RETURN e.id AS id
    """)
    time_range_ids = [record['id'] for record in result]

neo4j.close()

# ChromaDB에서 해당 ID들의 메시지를 가져와 패턴 찾기
# (현재 ChromaDB는 ID로 직접 필터링이 어려우므로 다른 방법 사용)
```

### 사례 3: 데이터베이스별 에러 트렌드

```python
databases = ["eglxapi", "system", "eglxspace20250428"]

for db in databases:
    print(f"\n=== Database: {db} ===")
    errors = searcher.search_by_meaning_with_filters(
        query="error or failure",
        database=db,
        n_results=5
    )
    searcher.print_results(errors)
```

### 사례 4: 특정 메시지 패턴 모니터링

```python
# 감지하고 싶은 패턴들
patterns = [
    "connection timeout",
    "memory overflow",
    "disk full",
    "authentication failed"
]

for pattern in patterns:
    print(f"\n=== Checking pattern: {pattern} ===")
    results = searcher.search_by_meaning(
        query=pattern,
        n_results=5
    )

    if results:
        print(f"Found {len(results)} logs matching '{pattern}'")
        searcher.print_results(results)
    else:
        print(f"No logs found for '{pattern}'")
```

### 사례 5: 클래스별 로그 패턴 분석

```python
# 특정 클래스의 로그 중 에러 패턴 찾기
results = searcher.search_by_meaning_with_filters(
    query="failed operation",
    log_class="RaftLogPruner",
    n_results=10
)

searcher.print_results(results)
```

## 4. 검색 쿼리 작성 팁

### 4-1. 자연어 쿼리 사용

**좋은 쿼리:**
```python
# 구체적이고 의미가 명확
"Raft consensus log was successfully pruned"
"Client connection unexpectedly disconnected"
"Database checkpoint operation completed"
```

**나쁜 쿼리:**
```python
# 너무 짧거나 모호함
"log"
"error"
"info"
```

### 4-2. 유사도 점수 해석

- **0.9 ~ 1.0**: 거의 동일한 메시지
- **0.7 ~ 0.9**: 매우 유사한 의미
- **0.5 ~ 0.7**: 관련있는 메시지
- **0.3 ~ 0.5**: 약간 관련있음
- **< 0.3**: 관련성 낮음

### 4-3. 필터 사용 권장

```python
# 나쁜 예: 필터 없이 전체 검색 (느림)
results = searcher.search_by_meaning("error", n_results=100)

# 좋은 예: 필터로 범위 축소 (빠름)
results = searcher.search_by_meaning_with_filters(
    query="error",
    log_level="ERROR",
    database="system",
    n_results=20
)
```

## 5. 성능 최적화

### 5-1. 결과 개수 제한

```python
# 많은 결과가 필요 없으면 n_results를 작게
results = searcher.search_by_meaning(
    query="log pruning",
    n_results=10  # 기본값, 필요에 따라 조정
)
```

### 5-2. 필터 우선 사용

```python
# Step 1: 필터로 범위 축소
filtered = searcher.search_by_meaning_with_filters(
    query="operation",
    database="system",
    n_results=50
)

# Step 2: 결과 중 추가 필터링 (Python에서)
important = [r for r in filtered if r['metadata']['log_level'] == 'ERROR']
```

### 5-3. 배치 검색

```python
# 여러 쿼리를 순차적으로
queries = ["connection error", "timeout", "failed operation"]

all_results = {}
for query in queries:
    results = searcher.search_by_meaning(query, n_results=5)
    all_results[query] = results
```

## 6. 전체 워크플로우 예제

```python
from similarity_search_examples import LogSimilaritySearcher

# 1. 초기화
searcher = LogSimilaritySearcher(
    chroma_path="./chroma_db",
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="neo4j.123456",
    neo4j_database="neo4j"
)

try:
    # 2. 의미 검색 수행
    print("=== Step 1: Basic Search ===")
    results = searcher.search_by_meaning(
        query="Raft log pruning",
        n_results=10
    )
    searcher.print_results(results)

    # 3. 필터링 검색
    print("\n=== Step 2: Filtered Search ===")
    filtered_results = searcher.search_by_meaning_with_filters(
        query="database operation",
        log_level="INFO",
        database="system",
        n_results=5
    )
    searcher.print_results(filtered_results)

    # 4. 유사 로그 찾기
    print("\n=== Step 3: Similar Logs ===")
    if results:
        first_id = results[0]['neo4j_id']
        similar = searcher.find_similar_to_log(first_id, n_results=5)
        searcher.print_results(similar)

    # 5. 하이브리드 검색 (의미 + 그래프)
    print("\n=== Step 4: Hybrid Search ===")
    hybrid_results = searcher.search_with_graph_context(
        query="log pruning operation",
        log_level="INFO",
        n_results=5
    )
    searcher.print_results(hybrid_results)

finally:
    # 6. 종료
    searcher.close()
```

## 7. 실행 방법

### 7-1. 테스트 실행

```bash
# similarity_search_examples.py 실행
C:\Users\haidk\anaconda3\python.exe similarity_search_examples.py
```

### 7-2. Python 스크립트에서 사용

```python
# 직접 사용
from similarity_search_examples import LogSimilaritySearcher

searcher = LogSimilaritySearcher()
results = searcher.search_by_meaning("your query here")
searcher.print_results(results)
searcher.close()
```

### 7-3. Jupyter Notebook에서 사용

```python
# 셀 1: 초기화
from similarity_search_examples import LogSimilaritySearcher
searcher = LogSimilaritySearcher()

# 셀 2: 검색
results = searcher.search_by_meaning("Raft log pruning", n_results=5)
searcher.print_results(results)

# 셀 3: 추가 검색
more_results = searcher.search_by_meaning_with_filters(
    query="connection error",
    log_level="ERROR"
)
searcher.print_results(more_results)

# 마지막 셀: 종료
searcher.close()
```

## 8. 트러블슈팅

### 문제 1: ChromaDB 데이터 없음

```python
# 해결: ChromaDB에 데이터 먼저 저장
C:\Users\haidk\anaconda3\python.exe main_with_chroma.py \
  logs/debug_20251019_DB01.log \
  --neo4j-password neo4j.123456 \
  --neo4j-database neo4j
```

### 문제 2: 검색 결과 없음

```python
# 원인 1: 쿼리가 너무 구체적
# 해결: 더 일반적인 쿼리 사용
results = searcher.search_by_meaning("log", n_results=10)

# 원인 2: 필터가 너무 엄격
# 해결: 필터 제거 또는 완화
results = searcher.search_by_meaning("query", n_results=10)  # 필터 없이
```

### 문제 3: 속도 느림

```python
# 해결: 결과 개수 줄이기
results = searcher.search_by_meaning("query", n_results=5)  # 10 대신 5

# 해결: 필터 사용
results = searcher.search_by_meaning_with_filters(
    query="query",
    database="system",  # 범위 축소
    n_results=5
)
```

## 9. 다음 단계

1. **전체 데이터 로드**: 12,449개 로그를 모두 ChromaDB에 저장
2. **대시보드 구축**: Streamlit으로 검색 UI 만들기
3. **자동화**: 주기적으로 새 로그 검색
4. **알림**: 특정 패턴 발견 시 알림

## 참고 자료

- **[VECTOR_DB_GUIDE.md](VECTOR_DB_GUIDE.md)** - Vector DB 전체 가이드
- **[FINAL_SUMMARY.md](FINAL_SUMMARY.md)** - 시스템 요약
- **similarity_search_examples.py** - 실제 코드 예제
