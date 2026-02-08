# 로그 분석 시스템 - 검색 방법 비교

이 시스템은 **5가지** 로그 검색 방법을 제공합니다. 각 방법은 서로 다른 목적과 사용 사례에 최적화되어 있습니다.

## 🚀 빠른 시작

### 가장 쉬운 방법: Gradio Web UI
```bash
# 1. 환경 설정 (.env 파일)
OPENAI_API_KEY=sk-...
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 데이터 초기화
python main.py  # 로그 파싱 및 ChromaDB 저장
python core/setup_vector_index.py  # Neo4j Vector Index 생성

# 4. Web UI 실행
python gradio_app.py
```

브라우저에서 http://localhost:7860 열면 바로 사용 가능! 🎉

### 어떤 방법을 선택해야 할까요?

- 🎯 **처음 사용**: Gradio Web UI의 "자동 선택" 모드
- 🔍 **정확한 검색** (서버명, 날짜, 개수): Text2Cypher
- 🧠 **깊은 분석** (에러 원인, 패턴): GraphRAG
- ✨ **최고 품질** (정확도 + 분석): HybridGraphRAG
- 🗄️ **간단한 사용** (Neo4j 불필요): ChromaRAG

---

## 1. Text2Cypher (`text2cypher.py`)

### 개요
자연어 질문을 Neo4j Cypher 쿼리로 변환하여 그래프 데이터베이스에서 정확한 쿼리를 실행합니다.

### 특징
- **LLM 기반**: OpenAI GPT 모델 사용
- **그래프 쿼리**: Neo4j만 사용 (ChromaDB 사용 안 함)
- **정확한 쿼리**: 복잡한 그래프 패턴 검색 가능
- **스키마 인식**: 데이터베이스 스키마를 이해하고 올바른 Cypher 생성

### 사용 예제
```bash
# 기본 사용
python core/text2cypher.py -q "특정 서버의 에러 로그 찾기"

# Cypher 쿼리만 생성 (실행 안 함)
python core/text2cypher.py -q "Raft 합의 에러 찾기" --cypher-only

# 스키마 확인
python core/text2cypher.py --show-schema
```

### 장점
- 복잡한 그래프 관계 쿼리 가능 (예: 연속된 로그, 서버별 통계)
- 정확한 필터링 (로그 레벨, 시간 범위, 데이터베이스)
- 집계 쿼리 (COUNT, GROUP BY 등)

### 단점
- 의미 검색 불가능 (키워드 기반 매칭만 가능)
- LLM 비용 발생
- Cypher 생성 실패 가능성

### 사용 사례
- "server1에서 발생한 ERROR 로그 개수"
- "2025-01-01 이후 Raft 관련 로그"
- "neo4j 데이터베이스의 로그 레벨별 분포"

---

## 2. Hybrid Search (`search_logs.py`)

### 개요
ChromaDB의 의미 기반 벡터 검색과 Neo4j의 메타데이터를 결합한 하이브리드 검색입니다.

### 특징
- **의미 검색**: ChromaDB 사용 (Sentence Transformers)
- **메타데이터 확장**: Neo4j에서 추가 정보 가져오기
- **LLM 없음**: 비용 없음, 빠른 응답
- **384차원 임베딩**: all-MiniLM-L6-v2 모델

### 사용 예제
```bash
# Semantic 검색 (ChromaDB만)
python utilities/search_logs.py "database connection" --mode semantic --top-k 5

# Hybrid 검색 (ChromaDB + Neo4j)
python utilities/search_logs.py "Raft consensus error" --mode hybrid --top-k 5

# 필터링
python utilities/search_logs.py "error" --mode hybrid --log-level ERROR --server server1
```

### 장점
- 의미적으로 유사한 로그 찾기 가능
- LLM 비용 없음
- 빠른 응답 속도
- 메타데이터 확장 (timestamp, log_level, class_name, database)

### 단점
- 자연어 답변 생성 불가 (검색 결과만 반환)
- 복잡한 그래프 관계 탐색 불가
- 컨텍스트 확장 제한적

### 사용 사례
- "데이터베이스 연결 문제"와 유사한 로그 찾기
- 키워드 없이 의미 기반 검색
- 빠른 로그 검색 (LLM 없이)

---

## 3. GraphRAG (`graph_rag.py`)

### 개요
Neo4j Vector Index를 사용한 진정한 GraphRAG - 벡터 검색, 그래프 컨텍스트 확장, LLM 답변 생성을 결합합니다.

### 특징
- **Neo4j Vector Index**: 그래프 내 벡터 검색
- **그래프 컨텍스트 확장**: 이전/이후 로그, 서버, 데이터베이스 관계 탐색
- **LLM 답변 생성**: OpenAI GPT로 자연어 답변
- **384차원 임베딩**: all-MiniLM-L6-v2 (ChromaDB와 동일)

### 사용 예제
```bash
# 기본 사용
python core/graph_rag.py -q "What Raft consensus errors occurred?"

# 더 많은 로그 검색
python core/graph_rag.py -q "Show me database connection errors" --top-k 10

# 컨텍스트 확장 없이
python core/graph_rag.py -q "What errors happened?" --no-expand
```

### 장점
- **최고의 컨텍스트**: 이전/이후 로그를 통해 에러 원인 추론
- **그래프 관계 활용**: 서버, 데이터베이스, 로그 클래스 등 연결
- **자연어 답변**: 사용자가 이해하기 쉬운 요약 제공
- **의미 검색 + 그래프**: 두 가지 장점 결합

### 단점
- LLM 비용 발생
- 느린 응답 (벡터 검색 + 그래프 쿼리 + LLM)
- Neo4j Vector Index 필요 (setup_vector_index.py 실행 필요)

### 사용 사례
- "Raft 합의 에러가 왜 발생했나요?"
- "데이터베이스 연결 문제의 패턴 분석"
- "에러 발생 전후의 상황 분석"

---

## 4. HybridGraphRAG (`hybrid_graphrag.py`) ✨

### 개요
Text2Cypher와 GraphRAG를 통합한 최상의 검색 - Text2Cypher로 정확한 필터 추출, GraphRAG로 의미 검색 및 분석을 결합합니다.

### 특징
- **자동 필터 추출**: Text2Cypher가 질문에서 Cypher 조건 자동 생성
- **필터링된 의미 검색**: 조건에 맞는 로그만 벡터 검색
- **그래프 컨텍스트**: 이전/이후 로그까지 확장
- **LLM 답변**: 모든 컨텍스트를 기반으로 자연어 답변

### 사용 예제
```bash
# 기본 사용 (자동 필터 추출)
python core/hybrid_graphrag.py -q "DB01에서 20251105에 ERROR 로그 분석해줘"

# 수동 필터 지정
python core/hybrid_graphrag.py -q "이 에러들의 패턴 분석" \
    --manual-filter "MATCH (event:LogEvent)-[:HAS_LEVEL]->(:LogLevel {level: 'ERROR'})"

# Unified Search에서 hybrid 모드 사용
python core/unified_search.py "server1의 connection error 분석" --method hybrid
```

### 장점
- **최고의 정확도**: Text2Cypher의 정확한 필터 + GraphRAG의 의미 분석
- **컨텍스트 풍부**: Cypher로 범위 제한 후 그래프로 확장
- **유연성**: 필터 사용/미사용 선택 가능
- **자동화**: 질문에서 필터 자동 추출

### 단점
- 가장 높은 LLM 비용 (Text2Cypher + GraphRAG 모두 사용)
- 가장 느린 응답 (두 단계 처리)

### 사용 사례
- "DB01에서 20251105에 발생한 connection error의 원인 분석"
- "server1의 최근 ERROR 로그 패턴을 분석해줘"
- "2025-11-05 14:00~15:00 사이 Raft 에러가 왜 발생했나요?"

---

## 5. ChromaRAG (`chroma_rag.py`) 🗄️

### 개요
ChromaDB만 사용하는 간단한 벡터 검색 - Neo4j 없이도 로그 검색 가능한 경량 RAG 시스템입니다.

### 특징
- **Neo4j 불필요**: ChromaDB만 사용
- **간단한 설정**: OpenAI API 키만 있으면 OK
- **벡터 검색**: Sentence Transformers (384차원)
- **LLM 답변**: 검색 결과를 분석하여 자연어 답변
- **최신 LangChain**: LCEL 방식 사용

### 사용 예제
```bash
# 기본 사용 (RAG 모드)
python core/chroma_rag.py -q "connection error 관련 로그 검색"

# 검색만 (LLM 없이)
python core/chroma_rag.py -q "timeout 문제" --search-only

# 검색 결과 개수 조정
python core/chroma_rag.py -q "database error" --top-k 10

# ChromaDB 경로 지정
python core/chroma_rag.py -q "질문" --chroma-path ./my_chroma_db
```

### 장점
- **가장 간단한 설정**: Neo4j 설치 불필요
- **빠른 프로토타입**: 벡터 검색 빠르게 테스트
- **낮은 진입 장벽**: 그래프 DB 지식 불필요
- **독립 실행**: ChromaDB 파일만 있으면 OK

### 단점
- Neo4j 그래프 관계 활용 불가
- 정확한 필터링 제한 (로그 레벨, 시간 범위 등)
- 컨텍스트 확장 기능 없음

### 사용 사례
- "connection error 로그 찾기"
- "timeout 문제 분석"
- "에러 패턴 검색"
- Neo4j 없이 빠른 벡터 검색 테스트

---

## 비교표

| 특징 | Text2Cypher | Hybrid Search | GraphRAG | HybridGraphRAG ✨ | ChromaRAG 🗄️ |
|------|-------------|---------------|----------|------------------|----------------|
| **벡터 검색** | ❌ | ✅ (ChromaDB) | ✅ (Neo4j) | ✅ (Neo4j) | ✅ (ChromaDB) |
| **그래프 쿼리** | ✅ | 제한적 | ✅ | ✅ (자동 필터) | ❌ |
| **LLM 사용** | ✅ (Cypher 생성) | ❌ | ✅ (답변 생성) | ✅ (필터+답변) | ✅ (답변 생성) |
| **자연어 답변** | ✅ | ❌ | ✅ | ✅ | ✅ |
| **컨텍스트 확장** | 수동 (Cypher) | 메타데이터만 | ✅ (이전/이후 로그) | ✅ (필터+확장) | ❌ |
| **비용** | 중간 | 무료 | 높음 | 매우 높음 | 중간 |
| **응답 속도** | 중간 | 빠름 | 느림 | 가장 느림 | 빠름 |
| **정확도** | 높음 (키워드) | 중간 (의미) | 높음 (의미+그래프) | 최고 (모두) | 중간 (의미만) |
| **복잡한 쿼리** | ✅ | ❌ | ✅ | ✅ | ❌ |
| **Neo4j 필요** | ✅ | ✅ | ✅ | ✅ | ❌ |

---

## 선택 가이드

### Text2Cypher를 사용하세요
- 정확한 필터링이 필요한 경우 (시간 범위, 로그 레벨, 서버)
- 집계 쿼리가 필요한 경우 (개수, 분포, 통계)
- 복잡한 그래프 패턴이 필요한 경우 (연속 로그, 관계 추적)

### Hybrid Search를 사용하세요
- 빠른 의미 검색이 필요한 경우
- LLM 비용을 피하고 싶은 경우
- 간단한 메타데이터만 필요한 경우

### GraphRAG를 사용하세요
- **에러 원인 분석**이 필요한 경우
- **이전/이후 컨텍스트**가 중요한 경우
- **자연어 답변**이 필요한 경우
- **복잡한 패턴 분석**이 필요한 경우

### HybridGraphRAG를 사용하세요 ✨
- **정확한 조건 + 의미 분석**이 모두 필요한 경우
- **특정 서버/날짜의 에러를 깊이 분석**해야 하는 경우
- **최고의 정확도**가 필요한 경우
- **비용/속도보다 품질**이 우선인 경우

### ChromaRAG를 사용하세요 🗄️
- **Neo4j 설치 없이** 벡터 검색만 필요한 경우
- **빠른 프로토타입**이나 테스트 환경
- **간단한 벡터 검색**만으로 충분한 경우
- **그래프 관계**가 필요 없는 경우

---

## Gradio Web UI 🌐

모든 검색 방법을 브라우저에서 쉽게 사용할 수 있는 Web UI를 제공합니다.

### 실행 방법
```bash
python gradio_app.py
```

브라우저에서 자동으로 열립니다 (기본: http://localhost:7860)

### 주요 기능
- **5가지 검색 방법 지원**:
  - 🎯 자동 선택 (Auto): 질문 패턴 분석 후 최적 방법 선택
  - 🔍 Text2Cypher: 정확한 그래프 쿼리
  - 🧠 GraphRAG: 의미 검색 + 컨텍스트
  - ✨ HybridGraphRAG: Text2Cypher + GraphRAG 통합 (최고 품질)
  - 🗄️ ChromaRAG: ChromaDB 벡터 검색 (Neo4j 불필요)

- **방법 비교 기능**: 4가지 방법(Text2Cypher, GraphRAG, HybridGraphRAG, ChromaRAG)을 동시에 실행하여 결과 비교

- **상세 정보 표시**:
  - 사용된 검색 방법
  - 추출된 Cypher 필터 (HybridGraphRAG)
  - 생성된 Cypher 쿼리 (Text2Cypher)
  - LLM 답변

### 사용 예제
1. 질문 입력: "DB01에서 20251105에 ERROR 로그 분석해줘"
2. 검색 방법 선택: "✨ HybridGraphRAG (최고 품질)"
3. "전송" 버튼 클릭
4. 결과 확인: Cypher 필터 + 의미 검색 결과 + LLM 답변

---

## 설정 요구사항

### Text2Cypher
```bash
# 환경 변수
OPENAI_API_KEY=sk-...
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=neo4j.123456

# 패키지
pip install langchain-neo4j langchain-openai
```

### Hybrid Search
```bash
# 환경 변수
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=neo4j.123456

# 패키지
pip install chromadb sentence-transformers

# ChromaDB 초기화 필요
python main.py  # 로그 임베딩 생성
```

### GraphRAG
```bash
# 환경 변수
OPENAI_API_KEY=sk-...
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=neo4j.123456

# 패키지
pip install langchain-neo4j langchain-openai langchain-huggingface sentence-transformers

# Neo4j Vector Index 생성 필요
python core/setup_vector_index.py  # ChromaDB -> Neo4j 마이그레이션
```

### HybridGraphRAG
```bash
# 환경 변수 (Text2Cypher + GraphRAG 모두 필요)
OPENAI_API_KEY=sk-...
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=neo4j.123456

# 패키지 (GraphRAG와 동일)
pip install langchain-neo4j langchain-openai langchain-huggingface sentence-transformers

# Neo4j Vector Index 생성 필요
python core/setup_vector_index.py
```

### ChromaRAG
```bash
# 환경 변수 (Neo4j 불필요!)
OPENAI_API_KEY=sk-...

# 패키지
pip install langchain-openai langchain-huggingface langchain-community sentence-transformers chromadb

# ChromaDB 초기화 필요
python main.py  # 로그 임베딩 생성
```

### Gradio Web UI
```bash
# 추가 패키지
pip install gradio

# 위 설정들(Text2Cypher, GraphRAG, HybridGraphRAG)이 모두 완료되어야 함
```

---

## 실행 순서

1. **초기 설정**
   ```bash
   # .env 파일 생성
   cp .env.example .env

   # 패키지 설치
   pip install -r requirements.txt
   ```

2. **ChromaDB 초기화** (Hybrid Search & GraphRAG)
   ```bash
   python main.py  # 로그 파싱 및 ChromaDB 저장
   ```

3. **Neo4j Vector Index 생성** (GraphRAG & HybridGraphRAG)
   ```bash
   python core/setup_vector_index.py  # ChromaDB -> Neo4j 마이그레이션
   ```

4. **검색 실행**

   **방법 1: Gradio Web UI (권장) 🌐**
   ```bash
   python gradio_app.py
   # 브라우저에서 http://localhost:7860 자동 오픈
   # 5가지 검색 방법을 GUI에서 선택하여 사용
   ```

   **방법 2: 커맨드라인**
   ```bash
   # Option 1: Text2Cypher
   python core/text2cypher.py -q "서버별 에러 개수"

   # Option 2: Hybrid Search
   python utilities/search_logs.py "database error" --mode hybrid

   # Option 3: GraphRAG
   python core/graph_rag.py -q "What caused the Raft errors?"

   # Option 4: HybridGraphRAG ✨
   python core/hybrid_graphrag.py -q "DB01의 20251105 에러 분석"

   # Option 5: ChromaRAG 🗄️
   python core/chroma_rag.py -q "connection error 관련 로그 검색"

   # Option 6: Unified Search (자동 선택)
   python core/unified_search.py "connection error 분석" --method hybrid
   ```

---

## 예제 질문

### Text2Cypher 예제
```bash
python core/text2cypher.py -q "server1에서 발생한 ERROR 로그 개수"
python core/text2cypher.py -q "2025-01-01 이후 모든 로그"
python core/text2cypher.py -q "Raft 관련 로그의 서버별 분포"
```

### Hybrid Search 예제
```bash
python utilities/search_logs.py "database connection failed" --mode hybrid --top-k 5
python utilities/search_logs.py "timeout error" --mode semantic
python utilities/search_logs.py "error" --mode hybrid --log-level ERROR
```

### GraphRAG 예제
```bash
python core/graph_rag.py -q "What Raft consensus errors occurred?"
python core/graph_rag.py -q "Analyze database connection failures"
python core/graph_rag.py -q "What happened before the timeout error?"
```

### HybridGraphRAG 예제
```bash
python core/hybrid_graphrag.py -q "DB01에서 20251105에 발생한 ERROR 로그 분석"
python core/hybrid_graphrag.py -q "server1의 최근 connection error 원인 분석"
python core/hybrid_graphrag.py -q "2025-11-05 14시~15시 사이 Raft 에러 조사"

# 수동 Cypher 필터 지정
python core/hybrid_graphrag.py -q "이 에러들의 패턴 분석" \
    --manual-filter "MATCH (event:LogEvent)-[:HAS_LEVEL]->(:LogLevel {level: 'ERROR'})"
```

### ChromaRAG 예제
```bash
python core/chroma_rag.py -q "connection error 관련 로그 검색"
python core/chroma_rag.py -q "timeout 문제 분석"
python core/chroma_rag.py -q "database error" --top-k 10

# 검색만 (LLM 없이)
python core/chroma_rag.py -q "Raft consensus error" --search-only
```

### Gradio Web UI 예제
```bash
# 웹 UI 실행
python gradio_app.py

# 브라우저에서 질문 입력 예시:
# - "DB01에서 20251105에 ERROR 로그 분석해줘" (HybridGraphRAG)
# - "Raft consensus 에러가 왜 발생했나요?" (GraphRAG)
# - "server1의 connection error 패턴을 분석해줘" (HybridGraphRAG)
# - "connection error 로그 찾기" (ChromaRAG - Neo4j 없어도 OK)

# 비교 기능 사용:
# "방법 비교" 탭에서 여러 방법을 동시에 실행하여 결과 비교
```

---

## 워크플로우 비교

### Text2Cypher
```
질문 → LLM (Cypher 생성) → Neo4j 쿼리 실행 → 결과 반환
```

### Hybrid Search
```
질문 → ChromaDB 벡터 검색 → Neo4j 메타데이터 확장 → 결과 반환
```

### GraphRAG
```
질문 → Neo4j 벡터 검색 → 그래프 컨텍스트 확장 → LLM 답변 생성
```

### HybridGraphRAG ✨
```
질문 → Text2Cypher (필터 추출) → Neo4j 벡터 검색 (필터링) →
그래프 컨텍스트 확장 → LLM 답변 생성
```

### ChromaRAG 🗄️
```
질문 → ChromaDB 벡터 검색 → LLM 답변 생성
```

---

## 결론

### 방법별 특화 분야
- **정확한 쿼리**: Text2Cypher (집계, 통계, 정확한 필터링)
- **빠른 검색**: Hybrid Search (의미 검색, 비용 절감)
- **깊은 분석**: GraphRAG (에러 원인, 컨텍스트 중요)
- **최고 품질**: HybridGraphRAG ✨ (정확도 + 분석 + 컨텍스트)
- **간단한 사용**: ChromaRAG 🗄️ (Neo4j 불필요, 빠른 설정)

### 추천 사용 패턴
1. **개발/디버깅**: Gradio Web UI의 "자동 선택" 모드
2. **프로덕션 모니터링**: Text2Cypher (정확한 통계)
3. **사고 분석**: HybridGraphRAG (특정 시간/서버의 깊은 분석)
4. **일반 조사**: GraphRAG (의미 기반 패턴 분석)
5. **비용 절감**: Hybrid Search (LLM 없이 빠른 검색)
6. **빠른 프로토타입**: ChromaRAG (Neo4j 없이 벡터 검색)

### 통합 사용 시나리오
다섯 가지 방법을 조합하면 최고의 로그 분석 경험을 얻을 수 있습니다:

1. **ChromaRAG**로 빠른 초기 조사 (Neo4j 없이)
2. **Text2Cypher**로 특정 조건의 로그 개수 확인
3. **HybridGraphRAG**로 해당 로그들의 원인 깊이 분석
4. **GraphRAG**로 유사한 패턴 추가 조사
5. **Hybrid Search**로 관련 키워드 빠른 탐색

### 시작하기
```bash
python gradio_app.py
```
브라우저에서 바로 시작하세요! 🚀

---

## 문제 해결 (Troubleshooting)

### ModuleNotFoundError 발생 시
```bash
# 문제: "No module named 'xxx'" 에러
# 해결: 누락된 패키지 설치
pip install -r requirements.txt
pip install langchain-neo4j langchain-openai langchain-huggingface sentence-transformers gradio
```

### Neo4j 연결 실패 시
```bash
# 1. Neo4j가 실행 중인지 확인
# 2. .env 파일의 연결 정보 확인
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password

# 3. 연결 테스트
python -c "from neo4j import GraphDatabase; driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'your_password')); driver.verify_connectivity()"
```

### Vector Index가 없다는 에러
```bash
# 문제: "Vector index not found" 에러
# 해결: Vector Index 생성
python core/setup_vector_index.py
```

### OpenAI API 에러 (Text2Cypher, GraphRAG, HybridGraphRAG)
```bash
# 1. .env 파일에 API 키 확인
OPENAI_API_KEY=sk-...

# 2. API 키 유효성 확인
python -c "import openai; import os; openai.api_key = os.getenv('OPENAI_API_KEY'); print(openai.models.list())"
```

### ChromaDB가 비어있다는 에러 (Hybrid Search)
```bash
# 문제: "No data in ChromaDB" 에러
# 해결: 로그 데이터 초기화
python main.py
```

### Gradio UI가 열리지 않을 때
```bash
# 1. 포트 충돌 확인 (7860 포트)
netstat -ano | findstr :7860  # Windows
lsof -i :7860  # Linux/Mac

# 2. 다른 포트로 실행
# gradio_app.py의 demo.launch(server_port=8080)으로 수정
```

### 성능이 느릴 때
- **Text2Cypher**: LLM 호출 1회 (중간 속도)
- **Hybrid Search**: LLM 없음 (가장 빠름) ⚡
- **GraphRAG**: LLM 호출 1회 + 벡터 검색 (느림)
- **HybridGraphRAG**: LLM 호출 2회 + 벡터 검색 (가장 느림)
- **ChromaRAG**: LLM 호출 1회 + 벡터 검색 (빠름)

**해결책**:
- LLM 없이: Hybrid Search 사용
- LLM 필요 시: ChromaRAG 사용 (Neo4j 불필요, 빠름)

---

## 추가 리소스

### 파일 구조
```
GraphRAG/
├── core/                      # 핵심 모듈
│   ├── text2cypher.py        # Text2Cypher 구현
│   ├── graph_rag.py          # GraphRAG 구현
│   ├── hybrid_graphrag.py    # HybridGraphRAG 구현 ✨
│   ├── chroma_rag.py         # ChromaRAG 구현 🗄️
│   ├── unified_search.py     # 통합 검색 인터페이스
│   └── setup_vector_index.py # Vector Index 설정
├── utilities/                 # 유틸리티
│   └── search_logs.py        # Hybrid Search 구현
├── gradio_app.py             # Gradio Web UI 🌐 (5가지 방법 지원)
├── main.py                   # 로그 파싱 및 초기화
└── test/                     # 테스트 스크립트
    └── test_hybrid_graphrag.py   # HybridGraphRAG 테스트

```

### 관련 문서
- [Neo4j Cypher 문법](https://neo4j.com/docs/cypher-manual/)
- [LangChain Documentation](https://python.langchain.com/)
- [Gradio Documentation](https://www.gradio.app/docs/)

### 지원
- 이슈 제출: GitHub Issues
- 질문: gradio_app.py의 "도움말" 탭 참고
