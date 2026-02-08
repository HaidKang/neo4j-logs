# Neo4j Log Analysis System - Architecture Documentation

## 시스템 개요

Neo4j 디버그 로그를 파싱하고 그래프 데이터베이스와 벡터 검색을 결합하여, 정확한 조건 검색과 의미 기반 분석을 지원하는 통합 로그 분석 시스템입니다.

## 핵심 특징

- **Text2Cypher**: 자연어를 Cypher 쿼리로 변환하여 정확한 조건 검색
- **GraphRAG**: 벡터 검색 + 그래프 컨텍스트 확장 + LLM 분석
- **HybridGraphRAG**: Text2Cypher + GraphRAG 통합 (최고 품질)
- **ChromaRAG**: ChromaDB 기반 간단한 벡터 검색 (Neo4j 불필요)
- **Unified Search**: 자동으로 최적의 검색 방법 선택
- **Gradio Web UI**: 사용자 친화적인 웹 인터페이스

---

## 전체 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                    Input: Neo4j Debug Logs                      │
│         (debug_20251105_DB01.log, debug_20251105_DB02.log)      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                 main.py - Pipeline Orchestrator                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │ 1. Log Parsing (log_parser.py)                           │  │
│  │ 2. Neo4j Storage (neo4j_graph_schema.py)                 │  │
│  │ 3. ChromaDB Vector Storage (vector_db_integration.py)    │  │
│  └───────────────────────────────────────────────────────────┘  │
└────────────────┬────────────────────────┬───────────────────────┘
                 │                        │
    ┌────────────▼──────────┐   ┌─────────▼──────────────────┐
    │    Neo4j Graph DB     │   │  ChromaDB Vector Store     │
    │   (Bolt: 7687)        │   │   (Local: ./chroma_db)     │
    │                       │   │                            │
    │  - LogEvent Nodes     │   │  - Log Embeddings (384d)   │
    │  - LogClass Nodes     │   │  - Sentence Transformers   │
    │  - Database Nodes     │   │  - Semantic Search         │
    │  - LogLevel Nodes     │   │                            │
    │  - Server Nodes       │   │                            │
    │  - Relationships      │   │                            │
    └───────────┬───────────┘   └──────────┬─────────────────┘
                │                          │
                └────────┬─────────────────┘
                         │
           ┌─────────────▼─────────────────────────┐
           │      Search & Analysis Layer          │
           ├───────────────────────────────────────┤
           │  1. Text2Cypher (text2cypher.py)      │
           │     - LLM-based Cypher generation     │
           │     - Exact condition search          │
           │                                       │
           │  2. GraphRAG (graph_rag.py)           │
           │     - Vector search (Neo4j Index)     │
           │     - Graph context expansion         │
           │     - LLM answer generation           │
           │                                       │
           │  3. HybridGraphRAG (hybrid_graphrag.py│
           │     - Text2Cypher + GraphRAG 통합     │
           │     - Cypher 필터 + 의미 검색         │
           │                                       │
           │  4. ChromaRAG (chroma_rag.py)         │
           │     - ChromaDB 벡터 검색              │
           │     - Neo4j 불필요                    │
           │                                       │
           │  5. Unified Search (unified_search.py)│
           │     - Auto method selection           │
           │     - Query analysis                  │
           └─────────────┬─────────────────────────┘
                         │
           ┌─────────────▼─────────────────────────┐
           │        User Interfaces                │
           ├───────────────────────────────────────┤
           │  1. CLI (unified_search.py)           │
           │  2. Gradio Web UI (gradio_app.py)     │
           └───────────────────────────────────────┘
```

---

## 디렉토리 구조

```
GraphRAG/
├── core/                           # 핵심 모듈
│   ├── log_parser.py               # 로그 파싱
│   ├── neo4j_graph_schema.py       # Neo4j 그래프 스키마
│   ├── vector_db_integration.py    # ChromaDB 통합 (레거시)
│   ├── text2cypher.py              # Text2Cypher 검색
│   ├── graph_rag.py                # GraphRAG 검색 (Neo4j Vector Index)
│   ├── hybrid_graphrag.py          # HybridGraphRAG (Text2Cypher + GraphRAG)
│   ├── chroma_rag.py               # ChromaRAG (ChromaDB 벡터 검색)
│   ├── unified_search.py           # 통합 검색 인터페이스
│   └── setup_vector_index.py       # Neo4j Vector Index 설정 (GraphRAG 필수)
│
├── utilities/                      # 유틸리티 스크립트
│   ├── search_logs.py              # 하이브리드 검색 CLI
│   ├── cypher_validator.py         # Cypher 쿼리 검증
│   ├── backup_neo4j_debug_log.py   # 로그 백업
│   ├── download_gcs_logs.py        # GCS 로그 다운로드
│   ├── search_by_similarity.py     # 유사도 검색 (레거시)
│   ├── search_by_time.py           # 시간 기반 검색 (레거시)
│   └── search_combined.py          # 결합 검색 (레거시)
│
├── main.py                         # 메인 파이프라인
├── gradio_app.py                   # Gradio 웹 UI
│
├── logs/                           # 로그 파일
│   ├── debug_20251105_DB01.log
│   ├── debug_20251105_DB02.log
│   └── ...
│
├── chroma_db/                      # ChromaDB 저장소
│
├── md/                             # 문서
│   ├── ARCHITECTURE.md             # 아키텍처 문서
│   ├── README.md                   # 프로젝트 소개
│   ├── INSTALL_GUIDE.md            # 설치 가이드
│   ├── SEARCH_GUIDE.md             # 검색 가이드
│   └── ...
│
├── sample/                         # 샘플 및 예제
│
├── .env                            # 환경 변수 설정
├── requirements.txt                # Python 의존성
└── README_SEARCH_METHODS.md        # 검색 방법 비교
```

---

## 핵심 모듈 (Core)

### 1. log_parser.py - 로그 파서

**책임:**
- Neo4j 디버그 로그 파일 파싱
- 정규 표현식 기반 구조화
- 멀티라인 로그 처리

**주요 클래스:**

```python
@dataclass
class LogEntry:
    timestamp: Optional[datetime]      # 로그 발생 시간
    log_level: Optional[str]           # INFO, WARN, ERROR
    log_class: Optional[str]           # 로그 생성 클래스
    database: Optional[str]            # 데이터베이스 이름
    database_id: Optional[str]         # 데이터베이스 ID
    server: Optional[str]              # 서버 이름 (파일명에서 추출)
    message: str                       # 로그 메시지
    raw_line: str                      # 원본 라인
    is_structured: bool                # 구조화 여부
    id: Optional[str]                  # 고유 ID (MD5 해시)

class Neo4jLogParser:
    def parse_file(self, file_path: str) -> List[LogEntry]
    def get_statistics(self) -> Dict
    def get_entries_by_level(self, level: str) -> List[LogEntry]
```

**파싱 예제:**
```
입력: 2025-10-17 19:37:18.240+0000 INFO  [o.n.k.i.t.l.p.LogPruningImpl] [eglxspace20250428/406ca1f5] No log version pruned.

출력: LogEntry(
    timestamp=datetime(2025, 10, 17, 19, 37, 18, 240000),
    log_level='INFO',
    log_class='o.n.k.i.t.l.p.LogPruningImpl',
    database='eglxspace20250428',
    database_id='406ca1f5',
    server='DB01',
    message='No log version pruned.',
    ...
)
```

---

### 2. neo4j_graph_schema.py - Neo4j 그래프 스토어

**책임:**
- Neo4j 그래프 데이터베이스 스키마 정의
- 로그 데이터를 그래프 노드 및 관계로 변환
- 배치 삽입 및 쿼리 인터페이스

**그래프 스키마:**

#### 노드 타입 (Nodes)

1. **LogEvent** - 로그 이벤트
   ```
   Properties:
   - id (unique): MD5 해시 기반 고유 ID
   - timestamp: datetime
   - log_level: 로그 레벨
   - message: 로그 메시지
   - raw_line: 원본 라인
   - server: 서버 이름
   - embedding: 벡터 임베딩 (384차원) [GraphRAG용]
   ```

2. **LogClass** - 로그 생성 클래스
   ```
   Properties:
   - class_name (unique): 클래스 이름
   ```

3. **Database** - 데이터베이스
   ```
   Properties:
   - name (unique): 데이터베이스 이름
   ```

4. **LogLevel** - 로그 레벨
   ```
   Properties:
   - level (unique): INFO, WARN, ERROR
   ```

5. **Server** - 서버
   ```
   Properties:
   - name (unique): 서버 이름
   ```

#### 관계 타입 (Relationships)

- **LOGGED_BY**: `(LogEvent)-[:LOGGED_BY]->(LogClass)`
- **BELONGS_TO**: `(LogEvent)-[:BELONGS_TO]->(Database)`
- **HAS_LEVEL**: `(LogEvent)-[:HAS_LEVEL]->(LogLevel)`
- **FROM_SERVER**: `(LogEvent)-[:FROM_SERVER]->(Server)`
- **NEXT**: `(LogEvent)-[:NEXT]->(LogEvent)` (시간순 연결)

**주요 클래스:**

```python
class Neo4jGraphStore:
    def __init__(self, uri: str, user: str, password: str, database: str = None)
    def insert_log_entries_batch(self, entries: List[tuple], batch_size: int = 1000)
    def create_temporal_links(self)
    def query_logs_by_database(self, database: str, limit: int = 10) -> List[Dict]
    def get_statistics(self) -> Dict
```

---

### 3. vector_db_integration.py - ChromaDB 통합

**책임:**
- ChromaDB를 사용한 벡터 임베딩 저장
- Sentence Transformers 기반 임베딩 생성
- 의미 기반 검색 및 하이브리드 검색

**주요 클래스:**

```python
class ChromaVectorStore:
    """ChromaDB 벡터 저장소"""
    def __init__(self, persist_directory: str = "./chroma_db",
                 collection_name: str = "log_messages")
    def add_entries(self, entries: List[LogEntry], neo4j_ids: List[str])
    def search(self, query: str, n_results: int = 10, filters: Dict = None) -> List[Dict]

class HybridSearch:
    """ChromaDB + Neo4j 하이브리드 검색"""
    def __init__(self, neo4j_store: Neo4jGraphStore, chroma_store: ChromaVectorStore)
    def search_by_semantic_and_filter(self, query: str, log_level: str = None,
                                       database: str = None, n_results: int = 10) -> List[Dict]
```

**임베딩 모델:**
- 모델: `sentence-transformers/all-MiniLM-L6-v2`
- 차원: 384
- 메모리: ~120MB

---

### 4. text2cypher.py - Text2Cypher 검색

**책임:**
- 자연어 질문을 Cypher 쿼리로 변환
- LLM 기반 쿼리 생성 및 실행
- 정확한 조건 검색 (날짜, 서버, 집계)

**주요 클래스:**

```python
class Text2CypherQuery:
    def __init__(self, uri: str, username: str, password: str, openai_api_key: str = None)
    def query(self, question: str, return_intermediate_steps: bool = False) -> Dict
    def show_schema(self)
```

**사용 기술:**
- LangChain GraphCypherQAChain
- OpenAI GPT-4o-mini
- Neo4j 스키마 인식

**적합한 질문:**
- "DB01에서 2025-11-05에 ERROR 로그 개수"
- "각 서버별 로그 레벨 분포"
- "특정 시간 범위의 로그 통계"

---

### 5. graph_rag.py - GraphRAG 검색

**책임:**
- Neo4j Vector Index를 사용한 의미 검색
- 그래프 컨텍스트 확장 (이전/이후 로그)
- LLM 기반 자연어 답변 생성

**주요 클래스:**

```python
class LogGraphRAG:
    def __init__(self, uri: str, username: str, password: str,
                 openai_api_key: str = None,
                 embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
                 vector_index_name: str = "log_message_embeddings")

    def initialize_vector_store(self, text_node_property: str = "message")
    def search_logs(self, query: str, k: int = 5) -> List[Tuple[Any, float]]
    def expand_with_graph_context(self, log_ids: List[str],
                                    include_next_logs: int = 3,
                                    include_prev_logs: int = 2) -> List[Dict]
    def create_rag_chain(self, k: int = 5, expand_context: bool = True)
    def query(self, question: str) -> str
```

**워크플로우:**
1. 자연어 질문을 벡터로 변환
2. Neo4j Vector Index에서 유사한 로그 검색
3. 그래프 경로를 따라 컨텍스트 확장 (이전/이후 로그, 서버, DB)
4. LLM에 전달하여 자연어 답변 생성

**적합한 질문:**
- "Raft 합의 에러가 왜 발생했나요?"
- "connection timeout 패턴 분석"
- "메모리 부족 문제의 원인 조사"

---

### 6. unified_search.py - 통합 검색

**책임:**
- 자동으로 최적의 검색 방법 선택
- 질문 분석 및 패턴 매칭
- Text2Cypher와 GraphRAG 통합

**주요 클래스:**

```python
class QueryAnalyzer:
    """질문 분석하여 최적 방법 결정"""
    def analyze(self, question: str) -> Literal["text2cypher", "graphrag"]
    def explain_choice(self, question: str, method: str) -> str

class UnifiedSearch:
    """통합 검색 인터페이스"""
    def __init__(self, neo4j_uri: str, neo4j_username: str,
                 neo4j_password: str, openai_api_key: str = None,
                 auto_select: bool = True)

    def search(self, question: str,
               method: Literal["auto", "text2cypher", "graphrag"] = "auto") -> Dict

    def compare_methods(self, question: str) -> Dict
```

**자동 선택 로직:**

Text2Cypher 선택 조건:
- 정확한 날짜 (2025-11-05, 20251105)
- 정확한 서버/DB명 (DB01, server1)
- 집계 쿼리 (개수, 평균, 합계)
- 통계 (분포, 비율, 순위)

GraphRAG 선택 조건:
- 원인 분석 (왜, 이유, 원인)
- 패턴 분석 (패턴, 반복, 자주)
- 의미 검색 (유사, 비슷)
- 컨텍스트 분석 (이전, 이후, 전후)

---

### 7. setup_vector_index.py - Neo4j Vector Index 설정

**책임:**
- ChromaDB 임베딩을 Neo4j Vector Index로 마이그레이션
- GraphRAG 사용을 위한 필수 전제조건
- 벡터 인덱스 생성 및 검증

**주요 기능:**

```python
def create_vector_index(driver, index_name: str = "log_message_embeddings"):
    """Neo4j Vector Index 생성 (384차원, cosine similarity)"""

def migrate_embeddings_from_chromadb(driver, chroma_path: str = "./chroma_db"):
    """ChromaDB에서 Neo4j로 임베딩 마이그레이션"""

def verify_migration(driver):
    """마이그레이션 성공 여부 확인"""
```

**실행:**
```bash
python core/setup_vector_index.py
```

**워크플로우:**
1. Neo4j Vector Index 생성 (log_message_embeddings)
2. ChromaDB에서 모든 임베딩 로드
3. Neo4j LogEvent 노드에 embedding 속성 추가
4. 마이그레이션 검증

**중요:**
- **GraphRAG를 사용하기 전에 반드시 실행**해야 함
- main.py 실행 후, graph_rag.py 사용 전에 실행
- 한 번만 실행하면 됨 (이후 자동으로 사용)

---

## 유틸리티 (Utilities)

### 1. search_logs.py - 하이브리드 검색 CLI
- ChromaDB + Neo4j 하이브리드 검색
- Semantic/Hybrid/Graph 모드
- 명령줄 인터페이스

### 2. cypher_validator.py - Cypher 검증
- Cypher 쿼리 문법 검증
- 실행 전 안전성 체크

### 3. backup_neo4j_debug_log.py - 로그 백업
- Neo4j 디버그 로그 백업

### 4. download_gcs_logs.py - GCS 다운로드
- Google Cloud Storage에서 로그 다운로드

### 5. search_by_*.py - 레거시 검색 스크립트
- search_by_similarity.py, search_by_time.py, search_combined.py
- 이전 버전 호환성 유지

---

## 사용자 인터페이스

### 1. CLI (unified_search.py)

```bash
# 자동 선택
python unified_search.py "DB01에서 20251105에 connect 에러"

# 수동 선택
python unified_search.py "질문" --method text2cypher
python unified_search.py "질문" --method graphrag

# 비교 모드
python unified_search.py "질문" --compare

# 대화형 모드
python unified_search.py
```

### 2. Gradio Web UI (gradio_app.py)

```bash
# 웹 UI 실행
python gradio_app.py

# 브라우저에서 접속
http://localhost:7860
```

**기능:**
- 💬 챗봇 탭: 질문/답변 인터페이스
- ⚖️ 비교 탭: Text2Cypher vs GraphRAG 비교
- ℹ️ 도움말 탭: 사용 가이드
- ⚙️ 설정 탭: 시스템 설정 확인

---

## 데이터 플로우

### 1. 로그 수집 → 저장

```
debug_20251105_DB01.log (86,652 lines)
    ↓
main.py (파이프라인)
    ├─ 1. 로그 파싱 (log_parser.py)
    │    → 86,652 LogEntry 객체
    │
    ├─ 2. Neo4j 저장 (neo4j_graph_schema.py)
    │    → 99,101 LogEvent 노드
    │    → 374,440 관계
    │
    └─ 3. ChromaDB 저장 (vector_db_integration.py)
         → 86,652 임베딩 (384차원)
```

### 2. 검색 워크플로우

#### Text2Cypher
```
자연어 질문
    ↓
LLM (GPT-4o-mini)
    ↓
Cypher 쿼리 생성
    ↓
Neo4j 실행
    ↓
LLM 답변 생성
    ↓
자연어 답변
```

#### GraphRAG
```
자연어 질문
    ↓
Sentence Transformer (임베딩)
    ↓
Neo4j Vector Index 검색
    ↓
그래프 컨텍스트 확장
    ↓
LLM (GPT-4o-mini)
    ↓
자연어 답변
```

---

## 성능 특성

### 로그 파싱
- 속도: ~5,000 lines/sec
- 메모리: ~100 MB (86,652 entries)

### Neo4j 저장
- 배치 크기: 1,000 entries/batch
- 삽입 속도: ~500 entries/sec
- 총 시간: ~3분 (86,652 entries)

### ChromaDB 임베딩
- 모델: all-MiniLM-L6-v2 (384차원)
- 속도: ~32 messages/sec (CPU)
- 총 시간: ~45분 (86,652 messages)

### 검색 응답 시간
- Text2Cypher: ~3-5초 (LLM 2회 호출)
- GraphRAG: ~5-8초 (벡터 검색 + 그래프 쿼리 + LLM)
- Hybrid Search: ~0.5-1초 (LLM 없음)

---

## 기술 스택

### 백엔드
- **Python 3.13**
- **Neo4j 5.x** (그래프 데이터베이스)
- **ChromaDB** (벡터 데이터베이스)

### 머신러닝
- **Sentence Transformers** (임베딩)
- **OpenAI GPT-4o-mini** (LLM)
- **LangChain** (LLM 오케스트레이션)

### 프론트엔드
- **Gradio** (웹 UI)

### 주요 라이브러리
```
neo4j==5.27.0
chromadb==1.3.4
sentence-transformers==5.1.2
langchain-neo4j==0.2.4
langchain-openai==0.3.0
langchain-huggingface==1.0.1
gradio==5.49.1
```

---

## 보안 고려사항

### 인증
- Neo4j 비밀번호: `.env` 파일에서 관리
- OpenAI API 키: `.env` 파일에서 관리
- GCS Service Account: 키 파일 보안 관리

### 데이터 보호
- 로그 파일: 민감 정보 마스킹 권장
- 벡터 저장소: 접근 권한 제한
- API 키: `.gitignore`에 추가

---

## 확장성 고려사항

### 대용량 로그 처리
1. **스트리밍 파싱**: 메모리 최적화
2. **배치 크기 조정**: `--batch-size` 옵션
3. **병렬 처리**: 여러 로그 파일 동시 처리

### Neo4j 최적화
1. **배치 삽입**: UNWIND 사용
2. **인덱스 활용**: 타임스탬프, 로그 레벨
3. **Vector Index**: 임베딩 검색 가속

### ChromaDB 최적화
1. **컬렉션 분리**: 데이터베이스별
2. **배치 임베딩**: 32개씩 처리
3. **캐싱**: 자주 사용하는 쿼리

---

## 향후 개발 계획

1. ✅ **GraphRAG 구현** (완료)
2. ✅ **Gradio 웹 UI** (완료)
3. ✅ **통합 검색** (완료)
4. **실시간 로그 스트리밍**: Kafka 통합
5. **대시보드**: 시각화 및 모니터링
6. **이상 탐지**: 자동 알림
7. **멀티테넌시**: 여러 클러스터 지원

---

## 참고 문서

- [README.md](README.md) - 프로젝트 소개 및 Quick Start
- [INSTALL_GUIDE.md](INSTALL_GUIDE.md) - 설치 가이드
- [README_SEARCH_METHODS.md](README_SEARCH_METHODS.md) - 검색 방법 비교 (Text2Cypher vs GraphRAG vs Hybrid)
- [CHROMADB_SEARCH_GUIDE.md](CHROMADB_SEARCH_GUIDE.md) - ChromaDB 검색 상세 가이드
- [TEXT2CYPHER_GRAPHRAG_GUIDE.md](TEXT2CYPHER_GRAPHRAG_GUIDE.md) - Text2Cypher/GraphRAG 사용법
