# Test Scripts

Neo4j 그래프 데이터베이스 연결, 스키마 생성, 데이터 검증을 위한 테스트 스크립트 모음입니다.

## 📁 파일 구조

### 🧪 고급 기능 테스트

#### [test_hybrid_graphrag.py](test_hybrid_graphrag.py)
**HybridGraphRAG (Text2Cypher + GraphRAG) 통합 테스트**

```bash
# 모든 테스트 실행
python test/test_hybrid_graphrag.py

# 특정 테스트만 실행
python test/test_hybrid_graphrag.py --test 1
```

**테스트 시나리오:**
1. **기본 하이브리드 검색** - Text2Cypher로 필터 추출 → GraphRAG로 의미 분석
2. **순수 GraphRAG** - Cypher 필터 없이 의미 검색만 수행
3. **수동 필터 지정** - 직접 작성한 Cypher 필터와 함께 검색
4. **UnifiedSearch 통합** - UnifiedSearch의 hybrid 모드 테스트

**사용 시기:**
- HybridGraphRAG 기능 검증
- Text2Cypher + GraphRAG 통합 테스트
- 자연어 질의 시스템 개발/디버깅
- OpenAI API와 Neo4j Vector Index 연동 확인

**필수 요구사항:**
- `.env` 파일에 `OPENAI_API_KEY` 설정
- `.env` 파일에 `NEO4J_PASSWORD` 설정
- Neo4j Vector Index 생성 완료 (벡터 임베딩 저장됨)

---

### 🔌 연결 테스트

#### [test_neo4j_simple_connection.py](test_neo4j_simple_connection.py)
**가장 기본적인 Neo4j 연결 테스트**

```bash
python test/test_neo4j_simple_connection.py
```

**테스트 항목:**
- Neo4j 드라이버 임포트 확인
- Neo4j 서버 연결 확인
- 기본 쿼리 실행 (`RETURN 1`)
- Neo4j 버전 확인

**사용 시기:**
- Neo4j 설치 직후 연결 확인
- 네트워크/인증 문제 디버깅
- 빠른 헬스 체크

---

### 🏗️ 스키마 생성

#### [test_create_schema.py](test_create_schema.py)
**Neo4j 스키마(제약조건, 인덱스) 독립 생성**

```bash
python test/test_create_schema.py
```

**생성 항목:**
- **제약조건 (Constraints):**
  - LogEvent.id (unique)
  - LogClass.name (unique)
  - Database.name (unique)
  - LogLevel.level (unique)

- **인덱스 (Indexes):**
  - LogEvent.timestamp
  - LogEvent.log_level
  - LogEvent.database
  - LogEvent.is_structured
  - LogEvent.message (fulltext)

**사용 시기:**
- 데이터베이스 초기 설정
- 스키마 재생성
- 새 데이터베이스 마이그레이션

---

### 🔬 전체 설정 테스트

#### [test_neo4j_full_setup.py](test_neo4j_full_setup.py)
**Neo4j 연결, 스키마, 데이터 저장까지 완전한 통합 테스트**

```bash
python test/test_neo4j_full_setup.py
```

**테스트 항목:**
1. Neo4j 연결 확인
2. 데이터베이스 목록 조회
3. 스키마 생성 (제약조건, 인덱스)
4. 샘플 데이터 저장
5. 데이터 검증

**사용 시기:**
- 시스템 초기 구축 시 전체 검증
- 배포 전 통합 테스트
- 문제 발생 시 전체 플로우 검증

---

### ✅ 데이터 검증

#### [test_verify_neo4j_database.py](test_verify_neo4j_database.py)
**Neo4j에 저장된 데이터 확인 및 통계 출력**

```bash
python test/test_verify_neo4j_database.py
```

**확인 항목:**
- 전체 노드 수
- 노드 타입별 분포 (LogEvent, LogClass, Database, LogLevel)
- 관계 수 및 타입별 분포
- 샘플 데이터 조회
- 로그 클래스별 통계

**사용 시기:**
- 데이터 저장 후 검증
- 데이터 마이그레이션 확인
- 통계 및 데이터 분포 확인

---

## 🚀 사용 시나리오

### 시나리오 1: 처음 Neo4j 설정
```bash
# 1단계: 기본 연결 확인
python test/test_neo4j_simple_connection.py

# 2단계: 스키마 생성
python test/test_create_schema.py

# 3단계: 전체 설정 테스트
python test/test_neo4j_full_setup.py

# 4단계: 데이터 검증
python test/test_verify_neo4j_database.py
```

### 시나리오 2: HybridGraphRAG 기능 테스트
```bash
# 전제조건: 데이터 저장 및 벡터 인덱스 생성 완료

# 모든 하이브리드 기능 테스트
python test/test_hybrid_graphrag.py

# 특정 테스트만 실행
python test/test_hybrid_graphrag.py --test 1  # 기본 하이브리드 검색
python test/test_hybrid_graphrag.py --test 2  # 순수 GraphRAG
python test/test_hybrid_graphrag.py --test 3  # 수동 필터
python test/test_hybrid_graphrag.py --test 4  # UnifiedSearch 통합
```

### 시나리오 3: 빠른 디버깅
```bash
# 연결만 확인
python test/test_neo4j_simple_connection.py
```

### 시나리오 4: 스키마 재생성
```bash
# 스키마만 재생성
python test/test_create_schema.py
```

### 시나리오 5: 데이터 검증
```bash
# 저장된 데이터 확인
python test/test_verify_neo4j_database.py
```

---

## ⚙️ 설정

### 기본 Neo4j 연결 설정

모든 스크립트는 다음 기본 설정을 사용합니다:

```python
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "neo4j.123456"
DATABASE = "neo4j"  # 또는 "analyzed-log"
```

필요시 각 파일에서 직접 수정하거나, 환경 변수로 설정할 수 있습니다.

### HybridGraphRAG 추가 설정

`test_hybrid_graphrag.py`는 `.env` 파일이 필요합니다:

```bash
# .env 파일 예시
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=neo4j.123456
OPENAI_API_KEY=sk-...
```

---

## 📦 레거시 파일

이전 버전의 테스트 스크립트는 [../md/archive/legacy/](../md/archive/legacy/)로 이동되었습니다:

- `main.py` - 초기 파이프라인 (루트 main.py로 대체됨)
- `main_with_chroma.py` - ChromaDB 통합 버전 (Neo4j Vector로 전환)
- `vector_embedding.py` - 독립 벡터 임베딩 모듈 (현재 미사용)
- `similarity_search_examples.py` - ChromaDB 검색 예제 (현재 미사용)

---

## 🔧 트러블슈팅

### 연결 실패
```
[FAIL] Could not connect to Neo4j
```
**해결:**
1. Neo4j Desktop이 실행 중인지 확인
2. URI/포트 확인 (`bolt://localhost:7687`)
3. 비밀번호 확인

### 스키마 생성 실패
```
[FAIL] Failed to create constraint
```
**해결:**
1. 데이터베이스가 비어있는지 확인
2. 기존 제약조건 삭제 후 재시도
3. Neo4j 버전 확인 (5.0+ 권장)

### 데이터 없음
```
Total nodes: 0
```
**해결:**
1. `main.py`를 먼저 실행하여 데이터 저장
2. 올바른 데이터베이스에 연결했는지 확인

### HybridGraphRAG 테스트 실패
```
[ERROR] NEO4J_PASSWORD not set in .env file
[ERROR] OPENAI_API_KEY not set in .env file
```
**해결:**
1. 프로젝트 루트에 `.env` 파일 생성
2. 필수 환경 변수 설정:
   ```bash
   NEO4J_PASSWORD=neo4j.123456
   OPENAI_API_KEY=sk-your-api-key
   ```

### 벡터 인덱스 없음
```
Vector index 'log_message_embeddings' not found
```
**해결:**
1. 벡터 인덱스 생성:
   ```bash
   python core/setup_vector_index.py
   ```
2. 또는 `main.py` 실행 시 자동 생성됨

---

## 📚 관련 문서

- [프로젝트 README](../md/README.md)
- [설치 가이드](../md/INSTALL_GUIDE.md)
- [아키텍처 문서](../md/ARCHITECTURE.md)
- [검색 가이드](../md/README_SEARCH_METHODS.md)
