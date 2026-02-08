# Neo4j Log Analysis System with GraphRAG

Neo4j 디버그 로그를 파싱하고 그래프 데이터베이스와 벡터 검색을 결합하여, **정확한 조건 검색**과 **의미 기반 분석**을 지원하는 통합 로그 분석 시스템입니다.

---

## 🎯 핵심 기능

### 1. **Text2Cypher** 🔍
자연어 질문을 Cypher 쿼리로 변환하여 정확한 조건 검색
- 정확한 날짜, 서버명, DB명 검색
- 집계 쿼리 (개수, 평균, 합계)
- 통계 분석 (분포, 비율, 순위)

**예시:**
```bash
python core/text2cypher.py -q "DB01에서 2025-11-05에 ERROR 로그 개수"
```

### 2. **GraphRAG** 🧠
벡터 검색 + 그래프 컨텍스트 확장 + LLM 분석
- 의미 기반 유사 로그 검색
- 이전/이후 로그 컨텍스트 확장
- 에러 원인 분석 및 패턴 감지

**예시:**
```bash
python core/graph_rag.py -q "Raft 합의 에러가 왜 발생했나요?"
```

### 3. **HybridGraphRAG** ✨
Text2Cypher + GraphRAG 통합 (최고 품질)
- 정확한 필터링 + 의미 검색 결합
- Text2Cypher로 조건 추출 → GraphRAG로 분석
- 복합 질의에 최적

**예시:**
```bash
python core/hybrid_graphrag.py -q "DB01에서 20251105 connection error 원인"
```

### 4. **ChromaRAG** 🗄️
ChromaDB 기반 간단한 벡터 검색 (Neo4j 불필요)
- Neo4j 없이 ChromaDB만 사용
- 빠른 설정과 간단한 사용
- 벡터 검색 + LLM 답변

**예시:**
```bash
python core/chroma_rag.py -q "connection error 관련 로그 검색"
```

### 5. **Unified Search** 🎯
자동으로 최적의 검색 방법 선택
- 질문 분석하여 최적 방법 자동 선택
- 5가지 방법 모두 지원 (auto/text2cypher/graphrag/hybrid/chroma)
- CLI 및 Gradio 웹 UI 지원

**예시:**
```bash
# 자동 선택
python core/unified_search.py "DB01에서 20251105에 connect 에러"

# 웹 UI (5가지 방법 모두 사용 가능)
python gradio_app.py
```

---

## 🚀 Quick Start

### 1. 설치

#### VM instance
# 1. Neo4j 로그 백업 스크립트 (4개 서버용)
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

#### Client
```bash
# 1. 저장소 클론
git clone https://github.com/HaidKang/graphRAG.git
cd GraphRAG

# 2. Python 가상환경 생성
python -m venv graphRAG_project_env
graphRAG_project_env\Scripts\activate

# 3. 의존성 설치
pip install -r requirements.txt

# 4. 환경 변수 설정
cp .env.example .env
# .env 파일 편집하여 Neo4j 및 OpenAI API 키 설정
```

### 2. 로그 파싱 및 저장

```bash
# 로그 파일을 Neo4j + ChromaDB에 저장
python main.py logs/debug_20251105_DB01.log
```

### 3. Neo4j Vector Index 생성 (GraphRAG용)

```bash
# ChromaDB 임베딩을 Neo4j Vector Index로 마이그레이션
# GraphRAG 사용 전 반드시 실행!
python core/setup_vector_index.py
```

### 4. 검색 실행

#### CLI 사용
```bash
# 자동 선택 (추천)
python core/unified_search.py "connection error"

# Text2Cypher
python core/text2cypher.py -q "서버별 에러 개수"

# GraphRAG
python core/graph_rag.py -q "timeout 패턴 분석"
```

#### Gradio 웹 UI 사용
```bash
# 웹 서버 실행
python gradio_app.py

# 브라우저에서 접속
http://localhost:7860
```

---

## 📂 프로젝트 구조

```
GraphRAG/
├── core/                           # 핵심 모듈
│   ├── log_parser.py               # 로그 파싱
│   ├── neo4j_graph_schema.py       # Neo4j 그래프 스키마
│   ├── vector_db_integration.py    # ChromaDB 통합
│   ├── text2cypher.py              # Text2Cypher 검색
│   ├── graph_rag.py                # GraphRAG 검색
│   ├── unified_search.py           # 통합 검색 인터페이스
│   └── setup_vector_index.py       # Vector Index 설정 (GraphRAG 필수)
│
├── utilities/                      # 유틸리티 스크립트
│   ├── search_logs.py              # 하이브리드 검색 CLI
│   ├── cypher_validator.py         # Cypher 검증
│   └── ...
│
├── main.py                         # 메인 파이프라인
├── gradio_app.py                   # Gradio 웹 UI
├── .env                            # 환경 변수 설정
├── requirements.txt                # Python 의존성
│
├── logs/                           # 로그 파일
├── chroma_db/                      # ChromaDB 저장소
├── md/                             # 문서
└── sample/                         # 샘플 및 예제
```

---

## 📖 주요 모듈 설명

### Core 모듈

#### 1. log_parser.py
Neo4j 디버그 로그 파일을 파싱하여 구조화된 LogEntry 객체로 변환

#### 2. neo4j_graph_schema.py
로그 데이터를 Neo4j 그래프 노드 및 관계로 저장
- LogEvent, LogClass, Database, LogLevel, Server 노드
- LOGGED_BY, BELONGS_TO, HAS_LEVEL, FROM_SERVER, NEXT 관계

#### 3. vector_db_integration.py
ChromaDB를 사용한 벡터 임베딩 저장 및 검색
- Sentence Transformers (all-MiniLM-L6-v2, 384차원)
- 하이브리드 검색 (ChromaDB + Neo4j)

#### 4. text2cypher.py
자연어 질문을 Cypher 쿼리로 변환
- LangChain GraphCypherQAChain
- OpenAI GPT-4o-mini

#### 5. graph_rag.py
Neo4j Vector Index를 사용한 GraphRAG
- 벡터 검색 + 그래프 컨텍스트 확장
- LLM 기반 자연어 답변 생성

#### 6. unified_search.py
자동으로 최적의 검색 방법 선택
- 질문 분석 (QueryAnalyzer)
- Text2Cypher vs GraphRAG 자동 선택

#### 7. setup_vector_index.py
Neo4j Vector Index 설정 (GraphRAG 필수 전제조건)
- ChromaDB → Neo4j Vector Index 마이그레이션
- 384차원 cosine similarity 인덱스 생성
- GraphRAG 사용 전 **반드시 한 번 실행** 필요

---

## 💡 사용 예제

### Text2Cypher 예제

```bash
# 집계 쿼리
python core/text2cypher.py -q "DB01에서 2025-11-05에 ERROR 로그 개수"

# 통계
python core/text2cypher.py -q "각 서버별 로그 레벨 분포"

# 시간 범위
python core/text2cypher.py -q "2025-11-01부터 2025-11-05까지 WARN 로그"

# 스키마 확인
python core/text2cypher.py --show-schema
```

### GraphRAG 예제

```bash
# 원인 분석
python core/graph_rag.py -q "Raft 합의 에러가 왜 발생했나요?"

# 패턴 분석
python core/graph_rag.py -q "connection timeout 패턴 분석"

# 의미 검색
python core/graph_rag.py -q "메모리 부족 문제 조사"

# 더 많은 로그 검색
python core/graph_rag.py -q "데이터베이스 연결 실패" --top-k 10
```

### Unified Search 예제

```bash
# 자동 선택 (추천)
python core/unified_search.py "DB01에서 20251105에 connect 에러"

# 수동 선택
python core/unified_search.py "에러 분석" --method graphrag

# 비교 모드
python core/unified_search.py "connection error" --compare

# 대화형 모드
python core/unified_search.py
```

### Gradio 웹 UI

```bash
# 웹 서버 실행
python gradio_app.py

# 웹 브라우저에서 접속
http://localhost:7860
```

**기능:**
- 💬 **챗봇 탭**: 자연어 질문/답변
- ⚖️ **비교 탭**: Text2Cypher vs GraphRAG 비교
- ℹ️ **도움말 탭**: 사용 가이드
- ⚙️ **설정 탭**: 시스템 설정 확인

---

## 🔧 설정

### .env 파일 설정

```bash
# Neo4j 설정
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password

# OpenAI 설정
OPENAI_API_KEY=sk-...
```

### main.py 옵션

```bash
# 기본 사용 (.env에서 Neo4j 설정 자동 로드)
python main.py logs/debug_20251105_DB01.log

# 옵션 지정
python main.py logs/debug_20251105_DB01.log \
    --batch-size 1000 \
    --create-temporal-links \
    --chroma-path ./chroma_db

# Neo4j 스킵 (ChromaDB만)
python main.py logs/debug_20251105_DB01.log --skip-neo4j

# ChromaDB 스킵 (Neo4j만)
python main.py logs/debug_20251105_DB01.log --skip-vector

# 데이터 초기화
python main.py logs/debug_20251105_DB01.log --clear-neo4j --clear-chroma
```

---

## 📊 데이터 플로우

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

### 2. 검색 방법 선택

| 질문 유형 | 최적 방법 | 이유 |
|----------|----------|------|
| "DB01에서 20251105에 에러 개수" | Text2Cypher | 정확한 조건 + 집계 |
| "Raft 에러가 왜 발생했나요?" | GraphRAG | 원인 분석 |
| "connection 문제 패턴" | GraphRAG | 의미 검색 + 패턴 |
| "각 서버별 로그 분포" | Text2Cypher | 통계 쿼리 |

---

## 🛠️ 기술 스택

- **Python 3.13**
- **Neo4j 5.x** - 그래프 데이터베이스
- **ChromaDB** - 벡터 데이터베이스
- **Sentence Transformers** - 임베딩 (all-MiniLM-L6-v2)
- **OpenAI GPT-4o-mini** - LLM
- **LangChain** - LLM 오케스트레이션
- **Gradio** - 웹 UI

---

## 📈 성능

- **로그 파싱**: ~5,000 lines/sec
- **Neo4j 저장**: ~500 entries/sec (배치)
- **ChromaDB 임베딩**: ~32 messages/sec (CPU)
- **Text2Cypher 검색**: ~3-5초
- **GraphRAG 검색**: ~5-8초
- **Hybrid Search**: ~0.5-1초 (LLM 없음)

---

## 📚 문서

- [ARCHITECTURE.md](ARCHITECTURE.md) - 시스템 아키텍처 상세
- [INSTALL_GUIDE.md](INSTALL_GUIDE.md) - 설치 및 설정 가이드
- [README_SEARCH_METHODS.md](README_SEARCH_METHODS.md) - 검색 방법 비교 (Text2Cypher vs GraphRAG vs Hybrid)
- [CHROMADB_SEARCH_GUIDE.md](CHROMADB_SEARCH_GUIDE.md) - ChromaDB 검색 상세 가이드
- [TEXT2CYPHER_GRAPHRAG_GUIDE.md](TEXT2CYPHER_GRAPHRAG_GUIDE.md) - Text2Cypher/GraphRAG 사용법

---

## 🤝 기여

이슈 및 Pull Request를 환영합니다!

---

## 📝 라이선스

[MIT License](LICENSE)

---

## 👥 작성자

**Neo4j Log Analysis System Team**

---

## 🔗 참고 자료

- [Neo4j Documentation](https://neo4j.com/docs/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [Gradio Documentation](https://www.gradio.app/)

---

## ⚠️ 주의사항

1. **OpenAI API 키 필수**: Text2Cypher 및 GraphRAG 사용 시 필요
2. **Neo4j 실행 필수**: 로컬 또는 원격 Neo4j 서버 필요
3. **ChromaDB 초기화**: main.py 실행 후 setup_vector_index.py 실행 필요
4. **메모리 요구사항**: 최소 4GB RAM 권장 (대용량 로그 처리 시 8GB+)

---

## 🆘 문제 해결

### ModuleNotFoundError 발생 시
```bash
pip install -r requirements.txt
```

### Neo4j 연결 실패 시
```bash
# Neo4j가 실행 중인지 확인
neo4j status

# .env 파일의 설정 확인
cat .env
```

### Gradio 웹 UI 실행 안 될 때
```bash
# Gradio 재설치
pip install --upgrade gradio

# 포트 충돌 확인
netstat -ano | findstr :7860
```

### ChromaDB 에러 시
```bash
# ChromaDB 디렉토리 삭제 후 재생성
rm -rf chroma_db/
python main.py logs/debug_20251105_DB01.log
```

---

## 🎉 완료!

이제 Neo4j Log Analysis System을 사용할 준비가 되었습니다!

질문이나 도움이 필요하면 이슈를 생성해주세요.
