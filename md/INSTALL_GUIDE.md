# Neo4j 로그 분석 시스템 설치 가이드

## 문제 상황

현재 시스템에 두 개의 Python 환경이 있습니다:
- **Anaconda Python**: `C:\Users\haidk\anaconda3\python.exe` (neo4j 패키지 설치됨)
- **Python 3.13**: `D:\Programs\Python\Python313\python.exe` (pip 없음, neo4j 패키지 없음)

기본 `python` 명령어가 Python 3.13을 사용하고 있어서 neo4j 패키지를 찾지 못합니다.

## 해결 방법

### 방법 1: Anaconda Python 사용 (권장)

Anaconda 환경에는 이미 neo4j 패키지가 설치되어 있으므로 이를 사용하는 것이 가장 간단합니다.

```bash
# Anaconda Python을 직접 사용
C:\Users\haidk\anaconda3\python.exe test_neo4j_connection.py

# 또는 Anaconda Prompt를 열고 실행
python test_neo4j_connection.py
```

### 방법 2: Python 3.13에 pip 및 neo4j 설치

1. **pip 설치**
   ```bash
   # get-pip.py 다운로드
   curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

   # pip 설치
   D:\Programs\Python\Python313\python.exe get-pip.py
   ```

2. **neo4j 패키지 설치**
   ```bash
   D:\Programs\Python\Python313\python.exe -m pip install neo4j
   ```

3. **추가 패키지 설치**
   ```bash
   D:\Programs\Python\Python313\python.exe -m pip install sentence-transformers numpy torch
   ```

### 방법 3: 가상 환경 생성 (권장)

프로젝트별로 독립적인 환경을 만드는 것이 좋습니다.

```bash
# 현재 디렉토리에서 가상환경 생성
python -m venv venv

# 가상환경 활성화 (Windows)
venv\Scripts\activate

# 필요한 패키지 설치
pip install -r requirements.txt
```

## 빠른 테스트

### 1. Anaconda Python으로 연결 테스트

```bash
cd d:\workspace\claude-edu\download_gcpstorage_log

# Windows Command Prompt
C:\Users\haidk\anaconda3\python.exe simple_test.py

# 또는 PowerShell
& "C:\Users\haidk\anaconda3\python.exe" simple_test.py
```

### 2. Neo4j Desktop 확인 사항

테스트를 실행하기 전에 다음을 확인하세요:

1. **Neo4j Desktop이 실행 중인지 확인**
   - Neo4j Desktop 애플리케이션 열기
   - 프로젝트에서 데이터베이스 선택
   - "Start" 버튼 클릭

2. **데이터베이스 연결 정보 확인**
   - Database: `neo4j` 
   - Bolt URL: `bolt://localhost:7687`
   - Username: `neo4j`
   - Password: `neo4j.123456`

3. **Neo4j Browser로 연결 테스트**
   - 브라우저에서 http://localhost:7474 열기
   - 로그인 (neo4j / neo4j.123456)
   - `RETURN 1` 쿼리 실행해보기

## 전체 테스트 실행

### 1. 간단한 연결 테스트

```bash
# Anaconda Prompt 사용
python test_neo4j_simple_connection.py
```

### 2. 스키마 생성 및 데이터 삽입 테스트

```bash
# 전체 테스트 실행
C:\Users\haidk\anaconda3\python.exe test_neo4j_connection.py
```

### 3. 실제 로그 파일 분석

```bash
# 로그 파싱 테스트
C:\Users\haidk\anaconda3\python.exe log_parser.py logs/debug_20251019_DB01.log

# Neo4j에 저장 (벡터 임베딩 건너뛰기)
C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB01.log \
  --neo4j-uri bolt://localhost:7687 \
  --neo4j-user neo4j \
  --neo4j-password neo4j.123456 \
  --skip-vector
```

## 트러블슈팅

### 오류 1: "No module named 'neo4j'"

**원인**: 현재 Python 환경에 neo4j 패키지가 설치되지 않음

**해결**:
```bash
# 현재 사용 중인 Python 확인
python -c "import sys; print(sys.executable)"

# Anaconda Python 사용
C:\Users\haidk\anaconda3\python.exe [script_name].py

# 또는 neo4j 설치
pip install neo4j
```

### 오류 2: "ServiceUnavailable: Failed to establish connection"

**원인**: Neo4j 서버가 실행되지 않음

**해결**:
1. Neo4j Desktop 열기
2. 데이터베이스 Start 버튼 클릭
3. 상태가 "Running"인지 확인

### 오류 3: "AuthError: The client is unauthorized"

**원인**: 비밀번호가 잘못됨

**해결**:
1. Neo4j Desktop에서 데이터베이스 설정 확인
2. 비밀번호 재설정 (필요시)
3. 스크립트의 PASSWORD 변수 업데이트

### 오류 4: "Database does not exist"

**원인**: `analyzed-log` 데이터베이스가 생성되지 않음

**해결**:
1. Neo4j Browser에서 데이터베이스 생성:
   ```cypher
   CREATE DATABASE `analyzed-log`
   ```
2. 또는 기본 `neo4j` 데이터베이스 사용

## 다음 단계

테스트가 성공하면:

1. **로그 파일 분석**
   ```bash
   C:\Users\haidk\anaconda3\python.exe log_parser.py logs/debug_20251019_DB01.log
   ```

2. **Neo4j에 데이터 저장**
   ```bash
   C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB01.log \
     --neo4j-password neo4j.123456 \
     --skip-vector
   ```

3. **Neo4j Browser에서 데이터 확인**
   - http://localhost:7474 접속
   - Cypher 쿼리 실행:
     ```cypher
     MATCH (n) RETURN count(n) AS total_nodes
     MATCH ()-[r]->() RETURN count(r) AS total_relationships
     MATCH (e:LogEvent) RETURN e LIMIT 10
     ```

4. **벡터 임베딩 추가** (옵션)
   ```bash
   # sentence-transformers 설치 필요
   C:\Users\haidk\anaconda3\python.exe -m pip install sentence-transformers torch

   # 벡터 임베딩 생성
   C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB01.log \
     --neo4j-password neo4j.123456
   ```

## 참고 자료

- [Neo4j Desktop 다운로드](https://neo4j.com/download/)
- [Neo4j Python Driver 문서](https://neo4j.com/docs/python-manual/current/)
- [프로젝트 README](README.md)
- [아키텍처 문서](ARCHITECTURE.md)
