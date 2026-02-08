# ChromaDB 검색 가이드

ChromaDB를 사용한 벡터 검색 및 하이브리드 검색에 대한 상세 가이드입니다.

---

## 📍 ChromaDB 검색 모듈 위치

### **core/vector_db_integration.py**

이 파일에 ChromaDB 관련 모든 검색 기능이 구현되어 있습니다.

```
core/
└── vector_db_integration.py
    ├── ChromaVectorStore       # ChromaDB 관리 및 순수 벡터 검색
    └── HybridSearch            # ChromaDB + Neo4j 결합 검색
```

---

## 🏗️ 주요 클래스

### 1. ChromaVectorStore

ChromaDB 벡터 저장소를 관리하고 의미 기반 검색을 제공하는 핵심 클래스입니다.

#### 초기화

```python
class ChromaVectorStore:
    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        ChromaDB 초기화

        Args:
            persist_directory: 데이터 저장 디렉토리 (기본: ./chroma_db)

        기능:
        - ChromaDB 클라이언트 생성
        - Sentence Transformer 모델 로드 (all-MiniLM-L6-v2)
        - 컬렉션 생성 또는 로드
        """
```

**사용하는 모델:**
- **모델명**: all-MiniLM-L6-v2
- **차원**: 384
- **특징**: 경량, 빠른 속도, 충분한 정확도

---

#### 주요 메서드

##### 1) search() - 의미 기반 검색

```python
def search(
    self,
    query: str,
    n_results: int = 5,
    filters: Optional[Dict] = None
) -> List[Dict]:
    """
    의미 기반 검색

    Args:
        query: 검색 쿼리 (자연어)
        n_results: 반환할 결과 수
        filters: 메타데이터 필터
                예: {'log_level': 'ERROR'}
                    {'database': 'DB01'}

    Returns:
        검색 결과 리스트
        [
            {
                'id': 'log_123',
                'neo4j_id': 'abc123...',
                'document': '로그 메시지',
                'distance': 0.234,  # 낮을수록 유사
                'metadata': {...}
            },
            ...
        ]
    """
```

**검색 워크플로우:**
1. 쿼리를 벡터로 변환 (임베딩)
2. ChromaDB에서 유사도 검색 (cosine similarity)
3. 메타데이터 필터 적용 (옵션)
4. 결과 포맷팅 및 반환

**예제:**
```python
# 초기화
chroma = ChromaVectorStore()

# 기본 검색
results = chroma.search("connection timeout", n_results=5)

# 필터 적용 검색
results = chroma.search(
    query="database error",
    n_results=10,
    filters={'log_level': 'ERROR'}
)

# 결과 출력
for result in results:
    print(f"유사도: {1 - result['distance']:.2%}")
    print(f"메시지: {result['document']}")
    print(f"레벨: {result['metadata']['log_level']}")
    print("-" * 80)
```

---

##### 2) add_log_entries() - 로그 저장

```python
def add_log_entries(
    self,
    entries: List[LogEntry],
    neo4j_ids: List[str] = None
):
    """
    로그 엔트리를 벡터로 변환하여 저장

    Args:
        entries: LogEntry 객체 리스트
        neo4j_ids: Neo4j에서 생성된 로그 ID 리스트

    워크플로우:
    1. 로그 메시지 추출
    2. Sentence Transformer로 임베딩 생성 (batch_size=32)
    3. 메타데이터 구성
    4. ChromaDB에 저장
    """
```

**저장되는 메타데이터:**
- `neo4j_id`: Neo4j 로그 ID (연동용)
- `timestamp`: 로그 발생 시간
- `log_level`: 로그 레벨 (INFO, WARN, ERROR)
- `log_class`: 로그 생성 클래스
- `database`: 데이터베이스 이름
- `is_structured`: 구조화 여부

---

##### 3) get_statistics() - 통계 정보

```python
def get_statistics(self) -> Dict:
    """
    벡터 저장소 통계

    Returns:
        {
            'collection_name': 'log_messages',
            'total_documents': 86652,
            'embedding_dimension': 384
        }
    """
```

---

##### 4) delete_all() - 데이터 삭제

```python
def delete_all():
    """
    모든 데이터 삭제 (테스트용)

    주의: 이 작업은 되돌릴 수 없습니다!
    """
```

---

### 2. HybridSearch

ChromaDB의 의미 검색과 Neo4j의 구조화된 쿼리를 결합한 하이브리드 검색 클래스입니다.

#### 초기화

```python
class HybridSearch:
    def __init__(self, neo4j_store, chroma_store):
        """
        하이브리드 검색 초기화

        Args:
            neo4j_store: Neo4jGraphStore 인스턴스
            chroma_store: ChromaVectorStore 인스턴스
        """
```

---

#### 주요 메서드

##### search_by_semantic_and_filter() - 하이브리드 검색

```python
def search_by_semantic_and_filter(
    self,
    query: str,
    log_level: Optional[str] = None,
    database: Optional[str] = None,
    n_results: int = 10
) -> List[Dict]:
    """
    의미 기반 검색 + Neo4j 메타데이터 확장

    Args:
        query: 검색 쿼리
        log_level: 로그 레벨 필터 (예: 'ERROR')
        database: 데이터베이스 필터 (예: 'DB01')
        n_results: 반환할 결과 수

    Returns:
        확장된 검색 결과
        [
            {
                'message': '로그 메시지',
                'similarity': 0.85,
                'timestamp': '2025-11-05T10:30:00',
                'log_level': 'ERROR',
                'class_name': 'o.n.k.Database',
                'database': 'DB01',
                'server': 'server1'
            },
            ...
        ]
    """
```

**하이브리드 검색 워크플로우:**

```
1. ChromaDB에서 의미 기반 검색
   ↓
   query: "connection error"
   → 유사한 로그 메시지 검색

2. ChromaDB 결과에서 neo4j_id 추출
   ↓
   neo4j_ids: ['abc123', 'def456', ...]

3. Neo4j에서 각 로그의 상세 메타데이터 조회
   ↓
   - timestamp (정확한 시간)
   - log_level (INFO, WARN, ERROR)
   - class_name (로그 생성 클래스)
   - database (데이터베이스 이름)
   - server (서버 이름)

4. 두 결과 결합 및 반환
   ↓
   ChromaDB 유사도 + Neo4j 메타데이터
```

**예제:**
```python
from core.vector_db_integration import ChromaVectorStore, HybridSearch
from core.neo4j_graph_schema import Neo4jGraphStore

# 초기화
neo4j_store = Neo4jGraphStore(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="neo4j.123456"
)
chroma_store = ChromaVectorStore()

# 하이브리드 검색 생성
hybrid = HybridSearch(neo4j_store, chroma_store)

# 검색 실행
results = hybrid.search_by_semantic_and_filter(
    query="database connection failed",
    log_level="ERROR",
    n_results=10
)

# 결과 출력
for result in results:
    print(f"[{result['timestamp']}] [{result['log_level']}]")
    print(f"Server: {result['server']}, DB: {result['database']}")
    print(f"Message: {result['message']}")
    print(f"유사도: {result['similarity']:.2%}")
    print("-" * 80)
```

---

## 🚀 사용 방법

### 1. Python 코드에서 직접 사용

#### ChromaVectorStore만 사용 (순수 벡터 검색)

```python
from core.vector_db_integration import ChromaVectorStore

# 초기화
chroma = ChromaVectorStore(persist_directory="./chroma_db")

# 검색
results = chroma.search(
    query="timeout error",
    n_results=5,
    filters={'log_level': 'ERROR'}
)

# 결과 처리
for result in results:
    print(result['document'])
```

---

#### HybridSearch 사용 (ChromaDB + Neo4j)

```python
from core.vector_db_integration import ChromaVectorStore, HybridSearch
from core.neo4j_graph_schema import Neo4jGraphStore

# Neo4j 초기화
neo4j_store = Neo4jGraphStore(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="neo4j.123456"
)

# ChromaDB 초기화
chroma_store = ChromaVectorStore()

# 하이브리드 검색
hybrid = HybridSearch(neo4j_store, chroma_store)

# 검색 실행
results = hybrid.search_by_semantic_and_filter(
    query="memory error",
    log_level="ERROR",
    database="DB01",
    n_results=10
)
```

---

### 2. CLI 도구 사용 (search_logs.py)

#### Semantic 모드 (ChromaDB만)

```bash
python utilities/search_logs.py "connection timeout" --mode semantic --top-k 5
```

**특징:**
- ChromaDB만 사용
- 빠른 응답 속도
- Neo4j 메타데이터 없음

---

#### Hybrid 모드 (ChromaDB + Neo4j)

```bash
python utilities/search_logs.py "database error" --mode hybrid --top-k 10
```

**특징:**
- ChromaDB + Neo4j 결합
- 더 풍부한 메타데이터
- 약간 느린 응답 (Neo4j 쿼리 추가)

---

#### 필터 적용

```bash
# ERROR 레벨만
python utilities/search_logs.py "error" --mode hybrid --log-level ERROR

# 특정 데이터베이스
python utilities/search_logs.py "timeout" --mode hybrid --database DB01

# 특정 서버
python utilities/search_logs.py "connection" --mode hybrid --server server1

# 복합 필터
python utilities/search_logs.py "error" \
    --mode hybrid \
    --log-level ERROR \
    --database DB01 \
    --top-k 20
```

---

## 📊 ChromaDB 사용하는 모듈들

| 모듈 | 위치 | ChromaDB 사용 방식 | 설명 |
|------|------|-------------------|------|
| **vector_db_integration.py** | core/ | ✅ 직접 구현 | 검색 로직 구현 |
| **main.py** | root | ✅ 저장 | 로그 임베딩 저장 |
| **setup_vector_index.py** | core/ | ✅ 읽기 | Neo4j로 마이그레이션 |
| **search_logs.py** | utilities/ | ✅ 검색 | CLI 인터페이스 |
| **graph_rag.py** | core/ | ❌ 사용 안 함 | Neo4j Vector Index 사용 |
| **text2cypher.py** | core/ | ❌ 사용 안 함 | Cypher 쿼리만 사용 |

---

## 🔄 데이터 플로우

### 1. 로그 저장 (main.py)

```
로그 파일
    ↓
log_parser.py (파싱)
    ↓
LogEntry 객체 리스트
    ↓
ChromaVectorStore.add_log_entries()
    ↓
임베딩 생성 (Sentence Transformer)
    ↓
ChromaDB 저장 (./chroma_db/)
```

---

### 2. 검색 실행

```
사용자 질문: "connection timeout"
    ↓
ChromaVectorStore.search()
    ↓
질문 → 벡터 변환 (임베딩)
    ↓
ChromaDB에서 유사도 검색
    ↓
    ├─ Semantic 모드: ChromaDB 결과 반환
    │
    └─ Hybrid 모드:
        ↓
        Neo4j에서 메타데이터 조회
        ↓
        결합된 결과 반환
```

---

## 🎯 검색 방법 비교

| 특징 | Semantic (ChromaDB만) | Hybrid (ChromaDB + Neo4j) |
|------|----------------------|--------------------------|
| **속도** | 빠름 (~0.5초) | 중간 (~1초) |
| **메타데이터** | 제한적 | 풍부함 |
| **정확도** | 높음 (의미 기반) | 매우 높음 (의미 + 구조) |
| **사용 사례** | 빠른 검색 | 상세 분석 |
| **Neo4j 필요** | ❌ | ✅ |

---

## 💡 사용 예제 시나리오

### 시나리오 1: 빠른 키워드 검색

**요구사항**: "timeout"과 관련된 로그를 빠르게 찾기

**해결책**: Semantic 검색
```bash
python utilities/search_logs.py "timeout" --mode semantic --top-k 10
```

**결과**: 0.5초 이내에 유사한 로그 10개 반환

---

### 시나리오 2: ERROR 로그 상세 분석

**요구사항**: ERROR 레벨의 연결 문제를 서버/DB 정보와 함께 분석

**해결책**: Hybrid 검색
```bash
python utilities/search_logs.py "connection problem" \
    --mode hybrid \
    --log-level ERROR \
    --top-k 20
```

**결과**:
- ChromaDB에서 의미적으로 유사한 로그 검색
- Neo4j에서 timestamp, server, database 정보 추가
- 시간순 정렬된 상세 결과

---

### 시나리오 3: 특정 데이터베이스 문제 추적

**요구사항**: DB01에서 발생한 메모리 관련 문제

**해결책**: Hybrid 검색 + 필터
```bash
python utilities/search_logs.py "memory" \
    --mode hybrid \
    --database DB01 \
    --top-k 15
```

**결과**: DB01에서 발생한 메모리 관련 로그만 선별

---

## 🔧 고급 사용법

### 1. 커스텀 필터 사용

```python
from core.vector_db_integration import ChromaVectorStore

chroma = ChromaVectorStore()

# 복합 필터 (AND 조건)
results = chroma.search(
    query="database error",
    n_results=10,
    filters={
        'log_level': 'ERROR',
        'database': 'DB01'
    }
)
```

---

### 2. 배치 검색

```python
queries = [
    "connection timeout",
    "memory error",
    "disk full"
]

all_results = []
for query in queries:
    results = chroma.search(query, n_results=5)
    all_results.extend(results)

# 유사도 순 정렬
all_results.sort(key=lambda x: x['distance'])
```

---

### 3. 결과 후처리

```python
results = chroma.search("error", n_results=20)

# 유사도가 높은 것만 (distance < 0.5)
filtered = [r for r in results if r['distance'] < 0.5]

# 시간순 정렬
from datetime import datetime
filtered.sort(key=lambda x: datetime.fromisoformat(x['metadata']['timestamp']))

# 중복 제거 (유사한 메시지)
unique_messages = []
seen_messages = set()
for result in filtered:
    msg = result['document'][:50]  # 첫 50자
    if msg not in seen_messages:
        unique_messages.append(result)
        seen_messages.add(msg)
```

---

## 📈 성능 최적화

### 1. 임베딩 캐싱

동일한 쿼리를 반복 검색할 때:
```python
class CachedSearch:
    def __init__(self, chroma_store):
        self.chroma = chroma_store
        self.cache = {}

    def search(self, query, n_results=5):
        if query in self.cache:
            return self.cache[query]

        results = self.chroma.search(query, n_results)
        self.cache[query] = results
        return results
```

---

### 2. 배치 크기 조정

대량 저장 시 배치 크기 조정:
```python
# vector_db_integration.py의 add_log_entries 메서드에서
embeddings = self.embedding_model.encode(
    messages,
    batch_size=64,  # 기본 32 → 64로 증가 (GPU 사용 시)
    show_progress_bar=True
)
```

---

### 3. 필터 우선 적용

필터를 먼저 적용하면 검색 범위 감소:
```python
# 효율적
results = chroma.search(
    query="error",
    n_results=10,
    filters={'log_level': 'ERROR'}  # 먼저 필터링
)

# 비효율적
results = chroma.search("error", n_results=1000)
filtered = [r for r in results if r['metadata']['log_level'] == 'ERROR']
```

---

## ⚠️ 주의사항

### 1. ChromaDB 저장소 크기

- **86,652개 로그**: 약 100MB (임베딩 + 메타데이터)
- **1,000,000개 로그**: 약 1.2GB
- 디스크 공간 확인 필요

---

### 2. 임베딩 모델 메모리

- **all-MiniLM-L6-v2**: 약 120MB RAM
- 첫 로드 시 시간 소요 (~5초)
- 이후 재사용 (메모리에 유지)

---

### 3. 검색 속도

- **단일 검색**: ~0.1-0.5초
- **Hybrid 검색**: ~0.5-1초 (Neo4j 쿼리 추가)
- **대량 결과 (n_results > 100)**: 느려질 수 있음

---

### 4. 데이터 일관성

- main.py 실행 → ChromaDB 업데이트
- Neo4j와 동기화 필요
- 불일치 시 재생성 권장:
  ```bash
  rm -rf chroma_db/
  python main.py logs/debug_20251105_DB01.log
  ```

---

## 🆘 문제 해결

### 1. "Collection not found" 에러

**원인**: ChromaDB 초기화 안 됨

**해결**:
```bash
python main.py logs/debug_20251105_DB01.log
```

---

### 2. "Embedding dimension mismatch" 에러

**원인**: 다른 임베딩 모델 사용

**해결**:
```bash
rm -rf chroma_db/
python main.py logs/debug_20251105_DB01.log
```

---

### 3. 검색 결과가 없음

**확인 사항**:
1. ChromaDB에 데이터가 있는지 확인
   ```python
   chroma = ChromaVectorStore()
   print(chroma.get_statistics())
   ```

2. 필터 조건이 너무 엄격한지 확인
   ```python
   # 필터 제거 후 테스트
   results = chroma.search("error", n_results=10)
   ```

---

## 📚 참고 자료

- [ChromaDB 공식 문서](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [core/vector_db_integration.py](../core/vector_db_integration.py) - 소스 코드
- [ARCHITECTURE.md](ARCHITECTURE.md) - 시스템 아키텍처
- [README.md](README.md) - 프로젝트 개요

---

## 🎉 요약

**ChromaDB 검색의 핵심:**
- **위치**: `core/vector_db_integration.py`
- **클래스**: `ChromaVectorStore`, `HybridSearch`
- **사용법**: 직접 import 또는 `search_logs.py` CLI
- **특징**: 빠른 의미 기반 검색, Neo4j와 결합 가능

**언제 사용할까?**
- 키워드 없이 의미로 검색할 때
- 빠른 응답이 필요할 때
- Neo4j 메타데이터가 필요할 때 (Hybrid)

ChromaDB를 활용하여 효과적인 로그 검색을 수행하세요! 🚀
