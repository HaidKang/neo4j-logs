# Text2Cypher & GraphRAG 사용 가이드

이 가이드는 로그 분석 시스템에 추가된 **Text2Cypher**와 **GraphRAG** 기능의 사용법을 설명합니다.

## 목차

1. [개요](#개요)
2. [설치 및 설정](#설치-및-설정)
3. [Text2Cypher 사용법](#text2cypher-사용법)
4. [GraphRAG 사용법](#graphrag-사용법)
5. [활용 시나리오](#활용-시나리오)
6. [문제 해결](#문제-해결)

---

## 개요

### Text2Cypher란?

**Text2Cypher**는 자연어 질문을 Neo4j Cypher 쿼리로 자동 변환하는 기능입니다.

**장점:**
- Cypher 쿼리 문법을 몰라도 데이터베이스 조회 가능
- 복잡한 그래프 패턴을 자연어로 표현
- LLM이 스키마를 이해하고 최적화된 쿼리 생성

**예시:**
```
질문: "서버 server1에서 발생한 ERROR 로그를 최근 10개 보여줘"

생성된 Cypher:
MATCH (event:LogEvent)-[:FROM_SERVER]->(srv:Server {name: 'server1'})
MATCH (event)-[:HAS_LEVEL]->(level:LogLevel {level: 'ERROR'})
RETURN event.timestamp, event.message, srv.name
ORDER BY event.timestamp DESC
LIMIT 10
```

### GraphRAG란?

**GraphRAG**는 벡터 검색과 그래프 경로 탐색을 결합한 RAG(Retrieval Augmented Generation) 시스템입니다.

**장점:**
- 의미적으로 유사한 로그를 벡터 검색으로 찾음
- 그래프 관계를 통해 연관 정보 확장 (이전/이후 로그, 서버, 데이터베이스)
- 풍부한 컨텍스트로 정확한 답변 생성

**예시:**
```
질문: "Raft consensus 관련 에러가 발생한 원인을 분석해줘"

처리 과정:
1. 벡터 검색: "Raft consensus error" 유사 로그 5개 찾기
2. 그래프 확장: 각 로그의 이전 2개, 이후 3개 로그 가져오기
3. LLM 분석: 전체 컨텍스트를 바탕으로 원인 분석
```

---

## 설치 및 설정

### 1. 의존성 설치

```bash
# 기본 패키지 + Text2Cypher/GraphRAG 패키지 설치
pip install -r requirements.txt

# 또는 선택적 설치
pip install python-dotenv langchain langchain-neo4j langchain-openai openai
```

### 2. 환경 변수 설정

`.env` 파일을 프로젝트 루트에 생성:

```env
# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Neo4j Database Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password_here
```

**보안 주의사항:**
- `.env` 파일은 절대 Git에 커밋하지 마세요 (`.gitignore`에 추가됨)
- API 키는 안전하게 보관하세요

### 3. Neo4j 벡터 인덱스 생성 (GraphRAG용)

GraphRAG를 사용하려면 Neo4j에 벡터 인덱스가 필요합니다:

```cypher
// LogEvent의 message_embedding에 대한 벡터 인덱스 생성
CREATE VECTOR INDEX log_message_embeddings IF NOT EXISTS
FOR (e:LogEvent) ON (e.message_embedding)
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 1536,
    `vector.similarity_function`: 'cosine'
  }
}
```

**참고:** OpenAI `text-embedding-3-small` 모델은 1536차원 벡터를 생성합니다.

---

## Text2Cypher 사용법

### 기본 사용법

```bash
# 단일 질문 실행
python text2cypher.py \
  --neo4j-password your_password \
  --question "서버 server1의 ERROR 로그를 보여줘"

# 대화형 모드
python text2cypher.py --neo4j-password your_password
```

### Python 코드에서 사용

```python
from text2cypher import Text2CypherQuery

# 초기화
t2c = Text2CypherQuery(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your_password",
    model="gpt-4o-mini"
)

# 질문 실행
result = t2c.query("서버 server1에서 발생한 ERROR 로그 10개를 보여줘")
print(result['result'])

# Cypher 쿼리만 생성 (실행하지 않음)
cypher = t2c.query_cypher_only("최근 1시간 동안 발생한 에러 로그는?")
print(cypher)
```

### 지원하는 질문 유형

#### 1. 로그 레벨별 검색
```
질문: "ERROR 레벨 로그를 최근 순으로 10개 보여줘"
질문: "WARN과 ERROR 로그가 각각 몇 개 있어?"
```

#### 2. 서버별 검색
```
질문: "server1에서 발생한 로그를 시간순으로 보여줘"
질문: "각 서버별로 에러 발생 횟수를 알려줘"
```

#### 3. 시간 범위 검색
```
질문: "2025-01-01부터 2025-01-31까지의 로그를 보여줘"
질문: "최근 24시간 동안 발생한 에러 로그는?"
```

#### 4. 로그 클래스 검색
```
질문: "RaftLog 클래스의 로그를 보여줘"
질문: "어떤 로그 클래스가 가장 많이 발생했어?"
```

#### 5. 연속 로그 추적
```
질문: "특정 로그 이후에 발생한 5개의 로그를 보여줘"
질문: "에러 발생 전후의 로그 흐름을 보여줘"
```

### 고급 옵션

```python
# 중간 단계 확인 (생성된 Cypher 쿼리 보기)
result = t2c.query(
    "서버별 에러 통계를 보여줘",
    return_intermediate_steps=True
)
print(result['intermediate_steps'])

# Cypher 실행 결과만 반환 (LLM 답변 생성 생략)
result = t2c.query(
    "모든 서버 목록",
    return_direct=True
)
print(result['result'])  # 원본 데이터

# 결과 개수 제한
result = t2c.query(
    "모든 로그 보여줘",
    top_k=5  # 최대 5개만
)
```

---

## GraphRAG 사용법

### 기본 사용법

```bash
# 단일 질문 실행
python graph_rag.py \
  --neo4j-password your_password \
  --question "Raft consensus 관련 에러의 원인을 분석해줘"

# 대화형 모드
python graph_rag.py --neo4j-password your_password
```

### Python 코드에서 사용

```python
from graph_rag import LogGraphRAG

# 초기화
graph_rag = LogGraphRAG(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your_password",
    llm_model="gpt-4o-mini",
    embedding_model="text-embedding-3-small"
)

# 벡터 저장소 초기화
graph_rag.initialize_vector_store()

# RAG 체인 생성
graph_rag.create_rag_chain(
    k=5,  # 검색할 로그 수
    expand_context=True  # 그래프 컨텍스트 확장
)

# 질문
answer = graph_rag.query("데이터베이스 연결 실패 원인을 분석해줘")
print(answer)
```

### 벡터 검색만 사용

```python
# 유사한 로그 찾기
results = graph_rag.search_logs(
    query="Raft log pruning error",
    k=5,
    filters={'log_level': 'ERROR'}  # ERROR만 검색
)

for doc, score in results:
    print(f"Score: {score}")
    print(f"Message: {doc.page_content}")
    print(f"Metadata: {doc.metadata}")
```

### 그래프 컨텍스트 확장

```python
# 특정 로그의 컨텍스트 확장
log_ids = ['abc123...', 'def456...']
expanded = graph_rag.expand_with_graph_context(
    log_ids,
    include_server=True,
    include_database=True,
    include_next_logs=3,  # 이후 3개 로그
    include_prev_logs=2   # 이전 2개 로그
)

for log in expanded:
    print(f"[{log['timestamp']}] {log['message']}")

    # 이전 로그
    for prev in log.get('prev_logs', []):
        print(f"  [이전] {prev['message']}")

    # 이후 로그
    for next_log in log.get('next_logs', []):
        print(f"  [이후] {next_log['message']}")
```

### 고급 옵션

```python
# 컨텍스트 확장 없이 기본 검색만
graph_rag.create_rag_chain(k=5, expand_context=False)

# 더 많은 로그 검색
graph_rag.create_rag_chain(k=10, expand_context=True)

# 커스텀 벡터 인덱스 사용
graph_rag = LogGraphRAG(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your_password",
    vector_index_name="custom_index_name"
)
```

---

## 활용 시나리오

### 시나리오 1: 에러 원인 분석

**상황:** 시스템에 간헐적으로 에러가 발생하는데 원인을 모르겠음

**GraphRAG 사용:**
```python
answer = graph_rag.query(
    "Connection timeout error가 발생한 원인을 분석해줘. "
    "에러 발생 전후의 로그를 함께 고려해서 답변해줘."
)
print(answer)
```

**결과:**
- 벡터 검색으로 유사한 에러 로그 5개 찾음
- 각 에러 로그의 이전 2개, 이후 3개 로그 확장
- LLM이 전체 흐름을 분석하여 원인 추론

### 시나리오 2: 서버별 로그 통계

**상황:** 각 서버의 로그 발생 패턴을 파악하고 싶음

**Text2Cypher 사용:**
```python
result = t2c.query(
    "각 서버별로 로그 레벨(INFO, WARN, ERROR)의 발생 횟수를 "
    "표 형태로 보여줘"
)
print(result['result'])
```

**결과:**
```
서버별 로그 레벨 통계:

server1:
- INFO: 1234건
- WARN: 56건
- ERROR: 12건

server2:
- INFO: 987건
- WARN: 34건
- ERROR: 8건
```

### 시나리오 3: 특정 시간대 문제 조사

**상황:** 2025-01-15 14:00~16:00 사이에 시스템 장애가 있었음

**Text2Cypher + GraphRAG 결합:**

```python
# 1단계: Text2Cypher로 해당 시간대 에러 로그 찾기
result = t2c.query(
    "2025-01-15 14:00부터 16:00 사이에 발생한 ERROR 로그를 "
    "시간순으로 모두 보여줘",
    return_direct=True
)

error_logs = result['result']
print(f"발견된 에러: {len(error_logs)}건")

# 2단계: GraphRAG로 주요 에러 분석
answer = graph_rag.query(
    "2025-01-15 오후 2시~4시 사이에 발생한 에러들의 공통점과 "
    "장애 원인을 분석해줘. 에러 발생 순서도 고려해서 설명해줘."
)
print(answer)
```

### 시나리오 4: 연속 로그 패턴 분석

**상황:** Raft consensus 관련 에러가 특정 패턴으로 발생

**GraphRAG 사용:**
```python
answer = graph_rag.query(
    "Raft consensus timeout 에러가 발생할 때, "
    "그 직전과 직후에 어떤 로그들이 발생하는지 패턴을 분석해줘"
)
print(answer)
```

**결과:**
- 벡터 검색으로 "Raft consensus timeout" 유사 로그 찾음
- 각 로그의 이전 2개, 이후 3개 로그 자동 확장
- LLM이 패턴을 분석하여 보고

---

## 문제 해결

### 1. ImportError: No module named 'langchain'

**원인:** LangChain 패키지가 설치되지 않음

**해결:**
```bash
pip install langchain langchain-neo4j langchain-openai
```

### 2. OpenAI API 키 에러

**에러 메시지:**
```
ValueError: OpenAI API key must be provided or set in environment variables
```

**해결:**
1. `.env` 파일 확인
2. `OPENAI_API_KEY` 값이 올바른지 확인
3. 파일이 프로젝트 루트에 있는지 확인

```bash
# .env 파일 경로 확인
ls -la .env

# 환경 변수 로드 테스트
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('OPENAI_API_KEY'))"
```

### 3. Vector index not found (GraphRAG)

**에러 메시지:**
```
Failed to initialize vector store: index 'log_message_embeddings' not found
```

**해결:**
Neo4j에 벡터 인덱스 생성:

```cypher
CREATE VECTOR INDEX log_message_embeddings IF NOT EXISTS
FOR (e:LogEvent) ON (e.message_embedding)
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 1536,
    `vector.similarity_function`: 'cosine'
  }
}

// 인덱스 확인
SHOW INDEXES
```

### 4. 생성된 Cypher 쿼리가 부정확함

**원인:** LLM이 스키마를 잘못 이해했거나 질문이 모호함

**해결:**
1. 더 구체적인 질문 작성
2. 스키마 확인
```python
t2c.refresh_schema()
```
3. `return_intermediate_steps=True`로 생성된 쿼리 확인
```python
result = t2c.query(
    "질문",
    return_intermediate_steps=True
)
print(result['intermediate_steps'])
```

### 5. GraphRAG 답변이 느림

**원인:**
- 많은 로그 검색 (`k` 값이 큼)
- 그래프 컨텍스트 확장으로 인한 추가 쿼리

**해결:**
```python
# 검색 개수 줄이기
graph_rag.create_rag_chain(k=3, expand_context=True)

# 컨텍스트 확장 비활성화
graph_rag.create_rag_chain(k=5, expand_context=False)

# 또는 확장 범위 조정
expanded = graph_rag.expand_with_graph_context(
    log_ids,
    include_next_logs=2,  # 5 → 2
    include_prev_logs=1   # 3 → 1
)
```

### 6. 벡터 임베딩이 없음

**에러:** 검색 결과가 없거나 비어있음

**원인:** LogEvent 노드에 `message_embedding` 속성이 없음

**해결:**
벡터 임베딩 생성 필요 (main.py 실행 시 자동 생성되지 않음):

```python
from langchain_openai import OpenAIEmbeddings
from neo4j import GraphDatabase

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Neo4j 연결
driver = GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j", "password")
)

# 모든 LogEvent의 message를 임베딩으로 변환
with driver.session() as session:
    # 임베딩이 없는 로그 가져오기
    logs = session.run(
        "MATCH (e:LogEvent) WHERE e.message_embedding IS NULL "
        "RETURN e.id AS id, e.message AS message LIMIT 1000"
    ).data()

    for log in logs:
        # 임베딩 생성
        embedding = embeddings.embed_query(log['message'])

        # 저장
        session.run(
            "MATCH (e:LogEvent {id: $id}) "
            "SET e.message_embedding = $embedding",
            id=log['id'],
            embedding=embedding
        )

    print(f"[OK] Updated {len(logs)} embeddings")
```

---

## 추가 리소스

- [Neo4j Cypher 문법 가이드](https://neo4j.com/docs/cypher-manual/current/)
- [LangChain 공식 문서](https://python.langchain.com/docs/)
- [OpenAI API 문서](https://platform.openai.com/docs)
- 프로젝트 내 예제: `sample/KG_P1_03_neo4j_movie_05_text2cypher.ipynb`
- 프로젝트 내 예제: `sample/KG_P1_03_neo4j_movie_06_graphRAG.ipynb`
