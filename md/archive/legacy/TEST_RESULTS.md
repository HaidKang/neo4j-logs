# Neo4j 로그 분석 시스템 - 테스트 결과

## 테스트 환경

- **Neo4j Desktop**: 로컬 설치 (bolt://localhost:7687)
- **Database**: analyzed-log
- **Neo4j Version**: 5.24.0
- **Python**: Anaconda Python (`C:\Users\haidk\anaconda3\python.exe`)
- **로그 파일**: debug_20251019_DB01.log (12,764 lines)

## 테스트 결과

### 1. Neo4j 연결 테스트 ✓

```
[OK] neo4j module imported successfully
[OK] Successfully connected!
[OK] Query result: 1
[OK] Neo4j Version: 5.24.0
```

### 2. 스키마 생성 테스트 ✓

**생성된 제약조건 (Constraints):**
- LogEvent.id unique constraint ✓
- LogClass.name unique constraint ✓
- Database.name unique constraint ✓
- LogLevel.level unique constraint ✓

**생성된 인덱스 (Indexes):**
- LogEvent.timestamp index ✓
- LogEvent.log_level index ✓
- LogEvent.database index ✓
- LogEvent.is_structured index ✓
- LogEvent.message fulltext index ✓

**스키마 통계:**
- Total constraints: 4
- Total indexes: 11

### 3. 로그 파싱 테스트 ✓

```
[OK] Parsed 12449 log entries

=== Log Statistics ===
Structured entries: 12449
Unstructured entries: 0

Log Level Distribution:
  INFO: 12448
  WARN: 1

Top 5 Classes:
  c.n.c.c.c.l.s.SegmentedRaftLog: 5270
  c.n.c.c.s.RaftLogPruner: 5212
  o.n.d.i.InternalDriver: 468
  c.n.f.d.DriverFactoryWithClock: 467
  o.n.k.i.t.l.c.CheckPointerImpl: 324
```

### 4. Neo4j 데이터 저장 테스트 ✓

**저장 성능:**
- Batch size: 500 entries
- Total batches: 25 batches
- Total time: ~22 seconds
- Speed: ~565 entries/second

**저장된 데이터 통계:**
```
=== Neo4j Graph Statistics ===
Log Events: 12,449 nodes
Log Classes: 14 nodes
Databases: 30 nodes
Log Levels: 2 nodes
Relationships: 36,400 relationships
```

**그래프 구조:**
```
Total Nodes: 12,495
  - LogEvent: 12,449
  - LogClass: 14
  - Database: 30
  - LogLevel: 2

Total Relationships: 36,400
  - LOGGED_BY: ~12,449
  - BELONGS_TO: ~11,000 (일부 로그는 database 정보 없음)
  - HAS_LEVEL: ~12,449
```

## Neo4j Browser 확인

### 접속 정보
- URL: http://localhost:7474
- Username: neo4j
- Password: neo4j.123456
- Database: analyzed-log

### 기본 확인 쿼리

#### 1. 전체 노드 및 관계 수 확인
```cypher
MATCH (n)
RETURN labels(n) AS node_type, count(n) AS count
ORDER BY count DESC
```

예상 결과:
```
node_type       | count
----------------|-------
["LogEvent"]    | 12449
["Database"]    | 30
["LogClass"]    | 14
["LogLevel"]    | 2
```

#### 2. 관계 수 확인
```cypher
MATCH ()-[r]->()
RETURN type(r) AS rel_type, count(r) AS count
ORDER BY count DESC
```

예상 결과:
```
rel_type        | count
----------------|-------
LOGGED_BY       | 12449
HAS_LEVEL       | 12449
BELONGS_TO      | 11502
```

#### 3. 상위 10개 로그 클래스 (로그 발생 빈도)
```cypher
MATCH (event:LogEvent)-[:LOGGED_BY]->(class:LogClass)
RETURN class.name AS class, count(event) AS log_count
ORDER BY log_count DESC
LIMIT 10
```

예상 결과:
```
class                          | log_count
-------------------------------|----------
c.n.c.c.c.l.s.SegmentedRaftLog | 5270
c.n.c.c.s.RaftLogPruner        | 5212
o.n.d.i.InternalDriver         | 468
...
```

#### 4. 데이터베이스별 로그 빈도
```cypher
MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database)
RETURN db.name AS database,
       db.database_id AS db_id,
       count(event) AS log_count
ORDER BY log_count DESC
LIMIT 10
```

#### 5. 로그 레벨별 분포
```cypher
MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel)
RETURN level.level AS log_level, count(event) AS count
ORDER BY count DESC
```

예상 결과:
```
log_level | count
----------|-------
INFO      | 12448
WARN      | 1
```

#### 6. 특정 시간대의 로그 조회
```cypher
MATCH (event:LogEvent)
WHERE event.timestamp >= datetime('2025-10-17T19:30:00Z')
  AND event.timestamp <= datetime('2025-10-17T19:40:00Z')
RETURN event.timestamp, event.log_level, event.message
ORDER BY event.timestamp
LIMIT 20
```

#### 7. ERROR 또는 WARN 로그 조회
```cypher
MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel)
WHERE level.level IN ['ERROR', 'WARN']
RETURN event.timestamp,
       level.level,
       event.message
ORDER BY event.timestamp DESC
LIMIT 10
```

#### 8. 특정 데이터베이스의 로그만 조회
```cypher
MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database {name: 'system'})
RETURN event.timestamp, event.log_level, event.message
ORDER BY event.timestamp DESC
LIMIT 10
```

#### 9. 특정 클래스의 로그 패턴 분석
```cypher
MATCH (event:LogEvent)-[:LOGGED_BY]->(class:LogClass)
WHERE class.name CONTAINS 'RaftLogPruner'
RETURN event.timestamp, event.message
ORDER BY event.timestamp
LIMIT 10
```

#### 10. 그래프 시각화 (샘플)
```cypher
MATCH path = (event:LogEvent)-[r]->(n)
WHERE event.log_level = 'WARN'
RETURN path
LIMIT 50
```

## 고급 쿼리 예제

### 1. 시간대별 로그 빈도 분석
```cypher
MATCH (event:LogEvent)
WHERE event.timestamp IS NOT NULL
WITH event,
     duration.inSeconds(datetime('2025-10-17T00:00:00Z'), event.timestamp).minutes / 10 AS time_bucket
RETURN time_bucket * 10 AS minute, count(event) AS log_count
ORDER BY minute
```

### 2. 클래스와 데이터베이스 간 연결 패턴
```cypher
MATCH (class:LogClass)<-[:LOGGED_BY]-(event:LogEvent)-[:BELONGS_TO]->(db:Database)
RETURN class.name AS class,
       db.name AS database,
       count(event) AS connection_count
ORDER BY connection_count DESC
LIMIT 20
```

### 3. 로그 메시지 전문 검색 (Fulltext Index 활용)
```cypher
CALL db.index.fulltext.queryNodes('log_message_fulltext', 'Raft log pruned')
YIELD node, score
RETURN node.timestamp AS timestamp,
       node.message AS message,
       score
ORDER BY score DESC
LIMIT 10
```

### 4. 특정 데이터베이스의 로그 클래스 분포
```cypher
MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database {name: 'system'}),
      (event)-[:LOGGED_BY]->(class:LogClass)
RETURN class.name AS class, count(event) AS log_count
ORDER BY log_count DESC
```

## 성능 벤치마크

### 로그 파싱
- 파일 크기: 12,764 lines
- 처리 시간: ~2 seconds
- 속도: ~6,000 lines/sec

### Neo4j 저장
- 엔트리 수: 12,449
- 배치 크기: 500
- 총 시간: ~22 seconds
- 속도: ~565 entries/sec
- 노드 생성: 12,495
- 관계 생성: 36,400

## 다음 단계

### 1. 벡터 임베딩 추가 (옵션)

벡터 임베딩을 사용하려면 먼저 필요한 패키지를 설치해야 합니다:

```bash
# Anaconda Python 사용
C:\Users\haidk\anaconda3\Scripts\pip install sentence-transformers torch
```

설치 후 벡터 임베딩 포함하여 실행:

```bash
C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB01.log \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password neo4j.123456 \
  --vector-storage ./vector_storage \
  --clear-neo4j
```

### 2. 추가 로그 파일 처리

다른 서버의 로그 파일도 동일한 방법으로 처리:

```bash
# DB02 로그 처리
python download_gcs_logs.py 20251019
C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB02.log \
  --neo4j-password neo4j.123456 --skip-vector

# DB03 로그 처리
C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB03.log \
  --neo4j-password neo4j.123456 --skip-vector
```

### 3. GraphRAG 통합 (향후)

LangChain 또는 LlamaIndex와 통합하여 자연어 질의 시스템 구축:

```python
# 예시: "시스템 데이터베이스에서 가장 많이 발생한 로그는?"
# LLM이 Cypher 쿼리를 생성하여 실행
```

### 4. 대시보드 개발

Grafana 또는 Streamlit으로 실시간 모니터링 대시보드 구축

### 5. 이상 탐지

비정상적인 로그 패턴 자동 감지 및 알림

## 파일 참고

- **설치 가이드**: [INSTALL_GUIDE.md](INSTALL_GUIDE.md)
- **사용자 가이드**: [README.md](README.md)
- **아키텍처 문서**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **테스트 스크립트**:
  - `simple_test.py` - 기본 연결 테스트
  - `create_schema_test.py` - 스키마 생성 테스트
  - `test_neo4j_connection.py` - 전체 테스트 스위트

## 결론

✓ Neo4j 연결 성공
✓ 스키마 생성 성공 (4 constraints, 11 indexes)
✓ 로그 파싱 성공 (12,449 entries)
✓ 데이터 저장 성공 (12,495 nodes, 36,400 relationships)

모든 테스트가 성공적으로 완료되었습니다! 🎉

이제 Neo4j Browser (http://localhost:7474)에서 데이터를 확인하고
위의 Cypher 쿼리를 실행하여 로그 분석을 시작할 수 있습니다.
