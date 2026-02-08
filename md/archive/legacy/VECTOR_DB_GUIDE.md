# Vector DB 통합 가이드

## 개요

비구조화된 로그 메시지를 벡터 임베딩으로 변환하여 의미 기반 검색을 지원합니다.

## 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                    로그 파일 (debug.log)                        │
└───────────────────────┬─────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                  로그 파서 (log_parser.py)                      │
│  - 구조화된 필드 추출                                           │
│  - 비구조화된 메시지 추출                                        │
└───────────┬─────────────────────┬───────────────────────────────┘
            │                     │
            │                     │
    ┌───────▼───────┐    ┌────────▼────────┐
    │   구조화 데이터  │    │ 비구조화 메시지  │
    │  (필드, 관계)   │    │   (텍스트)      │
    └───────┬───────┘    └────────┬────────┘
            │                     │
            ▼                     ▼
    ┌──────────────┐      ┌──────────────────┐
    │   Neo4j      │      │   임베딩 모델     │
    │  (그래프 DB)  │      │ (Sentence Trans) │
    └──────┬───────┘      └────────┬─────────┘
           │                       │
           │                       ▼
           │              ┌──────────────────┐
           │              │   벡터 임베딩     │
           │              │   (384차원)      │
           │              └────────┬─────────┘
           │                       │
           │                       ▼
           │              ┌──────────────────┐
           │              │    ChromaDB      │
           │              │  (벡터 저장소)    │
           │              └────────┬─────────┘
           │                       │
           └───────────┬───────────┘
                       │
                       ▼
            ┌─────────────────────┐
            │  하이브리드 검색     │
            │ (구조 + 의미 검색)   │
            └─────────────────────┘
```

## Vector DB 옵션 비교

### 1. ChromaDB ⭐ (권장)

**장점:**
- ✅ 설치 매우 간단 (`pip install chromadb`)
- ✅ 별도 서버 불필요 (embedded mode)
- ✅ 자동 영속성 (파일 기반)
- ✅ 메타데이터 필터링 지원
- ✅ Python 네이티브
- ✅ 소규모~중규모 데이터에 최적

**단점:**
- ⚠️ 대규모 데이터 (수백만 건)에는 비효율적
- ⚠️ 분산 처리 지원 안함

**설치:**
```bash
pip install chromadb sentence-transformers
```

**사용 예:**
```python
from vector_db_integration import ChromaVectorStore

# 저장
store = ChromaVectorStore(persist_directory="./chroma_db")
store.add_log_entries(entries, neo4j_ids)

# 검색
results = store.search("Raft log pruning", n_results=5)
```

### 2. FAISS (Facebook AI)

**장점:**
- ✅ 매우 빠른 검색 속도
- ✅ 대규모 데이터 처리 가능
- ✅ GPU 가속 지원
- ✅ 다양한 인덱스 타입

**단점:**
- ⚠️ 메타데이터 필터링 제한적
- ⚠️ 영속성 수동 관리 필요
- ⚠️ 설정 복잡

**설치:**
```bash
pip install faiss-cpu  # 또는 faiss-gpu
```

### 3. Neo4j Vector Index (Neo4j 5.11+)

**장점:**
- ✅ Neo4j와 완벽 통합
- ✅ 단일 쿼리로 그래프+벡터 검색
- ✅ 추가 DB 불필요
- ✅ ACID 트랜잭션 보장

**단점:**
- ⚠️ Neo4j 5.11 이상 필요
- ⚠️ Enterprise Edition 일부 기능

**설정:**
```cypher
// 벡터 인덱스 생성
CREATE VECTOR INDEX log_message_vector IF NOT EXISTS
FOR (e:LogEvent) ON (e.message_embedding)
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 384,
    `vector.similarity_function`: 'cosine'
  }
}
```

### 4. Qdrant

**장점:**
- ✅ 프로덕션급 성능
- ✅ 필터링 강력
- ✅ 클러스터링 지원
- ✅ REST API

**단점:**
- ⚠️ 별도 서버 필요
- ⚠️ 설정 복잡
- ⚠️ 리소스 소비

## 권장 구성: ChromaDB + Neo4j

### 아키텍처 특징

1. **구조화된 데이터** → Neo4j
   - 타임스탬프, 로그 레벨, 클래스, 데이터베이스
   - 관계: LOGGED_BY, BELONGS_TO, HAS_LEVEL
   - 쿼리: Cypher (그래프 쿼리)

2. **비구조화된 메시지** → ChromaDB
   - 로그 메시지 텍스트
   - 벡터 임베딩 (384차원)
   - 쿼리: 의미 기반 검색

3. **ID 공유**
   - Neo4j의 LogEvent.id = ChromaDB의 document ID
   - 양방향 연동 가능

### 데이터 흐름

```python
# 1. 로그 파싱
entries = parser.parse_file("debug.log")

# 2. ID 생성 (공통)
neo4j_ids = [generate_id(entry) for entry in entries]

# 3. Neo4j 저장 (구조화)
neo4j_store.insert_log_entries_batch(
    [(id, entry) for id, entry in zip(neo4j_ids, entries)]
)

# 4. ChromaDB 저장 (비구조화)
chroma_store.add_log_entries(entries, neo4j_ids)

# 5. 하이브리드 검색
hybrid = HybridSearch(neo4j_store, chroma_store)
results = hybrid.search_by_semantic_and_filter(
    query="Raft log pruning",
    log_level="INFO",
    database="system"
)
```

## 설치 및 실행

### 1. 의존성 설치

```bash
# Anaconda Python 사용
C:\Users\haidk\anaconda3\Scripts\pip install chromadb sentence-transformers
```

### 2. ChromaDB 단독 테스트

```bash
# 벡터 임베딩 생성 및 저장
C:\Users\haidk\anaconda3\python.exe vector_db_integration.py
```

예상 출력:
```
Initializing ChromaDB at ./chroma_db
Loading embedding model...
Model loaded. Embedding dimension: 384
Created new collection: log_messages

Adding 100 log entries to ChromaDB...
Generating embeddings...
Storing in ChromaDB...
[OK] Added 100 entries to ChromaDB

=== ChromaDB Statistics ===
Collection: log_messages
Total Documents: 100
Embedding Dimension: 384
```

### 3. Neo4j + ChromaDB 통합

```bash
# 전체 파이프라인 실행
C:\Users\haidk\anaconda3\python.exe main_with_chroma.py \
  logs/debug_20251019_DB01.log \
  --neo4j-password neo4j.123456 \
  --neo4j-database neo4j \
  --chroma-path ./chroma_db \
  --batch-size 500
```

## 사용 예제

### 1. 의미 기반 검색

```python
from vector_db_integration import ChromaVectorStore

# ChromaDB 로드
store = ChromaVectorStore(persist_directory="./chroma_db")

# 검색
results = store.search(
    query="Raft log was pruned",
    n_results=10
)

for result in results:
    print(f"ID: {result['neo4j_id']}")
    print(f"Distance: {result['distance']:.4f}")
    print(f"Message: {result['document'][:100]}...")
```

### 2. 필터링된 검색

```python
# ERROR 레벨만 검색
results = store.search(
    query="connection failed",
    n_results=5,
    filters={'log_level': 'ERROR'}
)

# 특정 데이터베이스만 검색
results = store.search(
    query="database operation",
    n_results=5,
    filters={'database': 'system'}
)
```

### 3. 하이브리드 검색 (Neo4j + ChromaDB)

```python
from vector_db_integration import HybridSearch
from neo4j_graph_schema import Neo4jGraphStore

# 연결
neo4j_store = Neo4jGraphStore(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="neo4j.123456",
    database="neo4j"
)
chroma_store = ChromaVectorStore(persist_directory="./chroma_db")

# 하이브리드 검색
hybrid = HybridSearch(neo4j_store, chroma_store)

# 의미 검색 + 구조 필터
results = hybrid.search_by_semantic_and_filter(
    query="log pruning operation",
    log_level="INFO",
    database="system",
    n_results=10
)

for result in results:
    print(f"Similarity: {result['similarity']:.4f}")
    print(f"Class: {result['class_name']}")
    print(f"Database: {result['database']}")
    print(f"Message: {result['message'][:100]}...")
```

### 4. 유사 로그 찾기

```python
# 특정 로그와 유사한 로그 찾기
similar_logs = hybrid.find_similar_logs_in_context(
    log_id="a1fe83d134769b58ad0fdc55c3d7a805",
    n_results=5
)

for log in similar_logs:
    print(f"Similarity: {log['similarity']:.4f}")
    print(f"Message: {log['message'][:100]}...")
```

## 쿼리 패턴

### 패턴 1: 구조 우선 → 의미 검색

```python
# 1. Neo4j에서 ERROR 로그 ID 가져오기
with neo4j_store.driver.session(database="neo4j") as session:
    result = session.run("""
        MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel {level: 'ERROR'})
        RETURN event.id AS id
    """)
    error_ids = [record['id'] for record in result]

# 2. ChromaDB에서 해당 ID들의 유사 메시지 찾기
for error_id in error_ids[:5]:  # 상위 5개만
    similar = hybrid.find_similar_logs_in_context(error_id, n_results=3)
    print(f"\nSimilar to {error_id}:")
    for log in similar:
        print(f"  - {log['message'][:80]}...")
```

### 패턴 2: 의미 우선 → 구조 필터

```python
# 1. ChromaDB에서 의미 검색
results = chroma_store.search("connection timeout", n_results=50)

# 2. Neo4j에서 관계 정보 조회
for result in results:
    neo4j_id = result['neo4j_id']

    with neo4j_store.driver.session(database="neo4j") as session:
        neo4j_result = session.run("""
            MATCH (event:LogEvent {id: $id})-[:LOGGED_BY]->(class:LogClass)
            MATCH (event)-[:BELONGS_TO]->(db:Database)
            RETURN class.name AS class, db.name AS database
        """, id=neo4j_id)

        record = neo4j_result.single()
        if record:
            print(f"Class: {record['class']}, DB: {record['database']}")
```

### 패턴 3: 시간 기반 + 의미 검색

```python
# 특정 시간대의 로그 중 의미 검색
with neo4j_store.driver.session(database="neo4j") as session:
    result = session.run("""
        MATCH (event:LogEvent)
        WHERE event.timestamp >= datetime('2025-10-17T19:00:00Z')
          AND event.timestamp <= datetime('2025-10-17T20:00:00Z')
        RETURN event.id AS id
    """)
    time_range_ids = [record['id'] for record in result]

# ChromaDB에서 해당 ID들만 검색 (메타데이터 필터로는 시간 범위 검색 어려움)
# Neo4j에서 필터링된 ID 목록을 사용
```

## 성능 최적화

### 1. 배치 크기 조정

```python
# 대용량 데이터 처리 시
chroma_store.add_log_entries(
    entries=large_entry_list,
    neo4j_ids=id_list,
    batch_size=1000  # 한 번에 1000개씩 처리
)
```

### 2. 임베딩 모델 선택

```python
# 경량 모델 (빠름, 메모리 적음)
model = SentenceTransformer('all-MiniLM-L6-v2')  # 384차원

# 고성능 모델 (느림, 정확)
model = SentenceTransformer('all-mpnet-base-v2')  # 768차원

# 다국어 지원
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
```

### 3. 인덱스 최적화

```python
# ChromaDB 설정 최적화
chroma_store = ChromaVectorStore(
    persist_directory="./chroma_db",
    # 임베딩 함수 커스터마이징 가능
)
```

## 트러블슈팅

### 문제 1: ChromaDB 설치 오류

```bash
# 해결: Visual C++ 빌드 도구 필요
pip install --upgrade chromadb

# 또는 미리 빌드된 버전
pip install chromadb --no-build-isolation
```

### 문제 2: 메모리 부족

```python
# 해결: 배치 처리
for i in range(0, len(entries), 1000):
    batch = entries[i:i+1000]
    chroma_store.add_log_entries(batch, neo4j_ids[i:i+1000])
```

### 문제 3: 검색 속도 느림

```python
# 해결: 인덱스 크기 제한
chroma_store.collection.modify(
    metadata={"hnsw:space": "cosine", "hnsw:M": 16}
)
```

## 다음 단계

1. **GraphRAG 통합**: LangChain과 결합하여 자연어 질의
2. **실시간 스트리밍**: Kafka → ChromaDB 실시간 인덱싱
3. **대시보드**: Streamlit으로 검색 인터페이스 구축
4. **이상 탐지**: 벡터 클러스터링으로 비정상 패턴 감지

## 참고 자료

- [ChromaDB 문서](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [Neo4j Vector Index](https://neo4j.com/docs/cypher-manual/current/indexes-for-vector-search/)
