# 데이터베이스 문제 해결 방법

## 문제 상황

데이터가 의도한 `analyzed-log` 데이터베이스가 아닌 기본 `neo4j` 데이터베이스에 저장되었습니다.

- **의도한 데이터베이스**: `analyzed-log`
- **실제 저장된 데이터베이스**: `neo4j`
- **저장된 데이터**: 12,495 nodes, 36,400 relationships

## 원인

`neo4j_graph_schema.py`의 `Neo4jGraphStore` 클래스에서 `session()` 생성 시 `database` 파라미터를 지정하지 않아서 기본 데이터베이스(`neo4j`)에 저장되었습니다.

```python
# 현재 코드 (문제)
with self.driver.session() as session:
    # 기본 데이터베이스(neo4j)에 접속

# 수정 필요 (해결)
with self.driver.session(database="analyzed-log") as session:
    # analyzed-log 데이터베이스에 접속
```

## 해결 방법

### 방법 1: 기본 데이터베이스(neo4j)를 그대로 사용 (권장 - 가장 간단)

데이터가 이미 `neo4j` 데이터베이스에 잘 저장되어 있으므로, 이를 그대로 사용하는 것이 가장 간단합니다.

**Neo4j Browser에서 확인:**
1. http://localhost:7474 접속
2. 상단에서 데이터베이스를 `neo4j`로 선택
3. 쿼리 실행:
   ```cypher
   MATCH (n) RETURN labels(n) AS type, count(n) AS count ORDER BY count DESC
   ```

**장점:**
- 추가 작업 불필요
- 데이터가 이미 정상적으로 저장됨
- 즉시 사용 가능

**단점:**
- `analyzed-log` 데이터베이스 이름을 사용하지 못함

### 방법 2: analyzed-log 데이터베이스에 다시 저장

기존 데이터를 삭제하고 `analyzed-log` 데이터베이스에 다시 저장합니다.

**단계:**

1. **neo4j 데이터베이스의 데이터 삭제 (선택적)**
   ```cypher
   // Neo4j Browser에서 neo4j 데이터베이스 선택 후 실행
   MATCH (n:LogEvent) DETACH DELETE n
   MATCH (n:LogClass) DETACH DELETE n
   MATCH (n:Database) DETACH DELETE n
   MATCH (n:LogLevel) DETACH DELETE n
   ```

2. **main.py에 --database 옵션 추가**

   `main.py`에 데이터베이스 파라미터 추가:
   ```python
   parser.add_argument(
       '--neo4j-database',
       default=None,
       help='Neo4j database name (default: server default)'
   )
   ```

   그리고 Neo4jGraphStore 생성 시 database 전달:
   ```python
   store = Neo4jGraphStore(
       uri=args.neo4j_uri,
       user=args.neo4j_user,
       password=args.neo4j_password,
       database=args.neo4j_database  # 추가
   )
   ```

3. **데이터 재저장**
   ```bash
   C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB01.log \
     --neo4j-password neo4j.123456 \
     --neo4j-database analyzed-log \
     --skip-vector
   ```

**장점:**
- 원하는 데이터베이스 이름 사용
- 데이터베이스 분리 가능

**단점:**
- 추가 작업 필요
- 재저장 시간 소요 (~20초)

### 방법 3: Neo4j에서 데이터베이스 복사

Neo4j Enterprise Edition에서만 가능합니다. Community Edition에서는 지원하지 않습니다.

## 권장 해결 방법

### 빠른 해결 (지금 바로 사용)

**neo4j 데이터베이스를 그대로 사용하세요!**

```bash
# Neo4j Browser 접속
http://localhost:7474

# 데이터베이스를 "neo4j"로 선택
# 상단 드롭다운: neo4j

# 쿼리 실행
MATCH (n) RETURN count(n)
```

### 장기적 해결 (향후 저장 시)

main.py를 수정하여 database 파라미터를 추가하고, 다음번 로그 저장 시 사용:

```bash
# 다음 로그 저장 시
C:\Users\haidk\anaconda3\python.exe main.py logs/debug_20251019_DB02.log \
  --neo4j-password neo4j.123456 \
  --neo4j-database analyzed-log \
  --skip-vector
```

## 현재 데이터 확인

### neo4j 데이터베이스 확인 스크립트

```bash
C:\Users\haidk\anaconda3\python.exe -c "
from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'neo4j.123456'))

with driver.session(database='neo4j') as session:
    result = session.run('MATCH (n) RETURN labels(n) AS type, count(n) AS count ORDER BY count DESC')
    print('=== Data in neo4j database ===')
    for record in result:
        print(f'{record[\"type\"]}: {record[\"count\"]}')

driver.close()
"
```

## Neo4j Browser 쿼리 (neo4j 데이터베이스)

```cypher
// 데이터베이스 선택: neo4j

// 1. 전체 노드 수
MATCH (n) RETURN count(n) AS total_nodes

// 2. 노드 타입별 수
MATCH (n) RETURN labels(n) AS type, count(n) AS count ORDER BY count DESC

// 3. 가장 많은 로그를 생성한 클래스 Top 10
MATCH (event:LogEvent)-[:LOGGED_BY]->(class:LogClass)
RETURN class.name, count(event) AS log_count
ORDER BY log_count DESC
LIMIT 10

// 4. 데이터베이스별 로그 분포
MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database)
RETURN db.name, count(event) AS log_count
ORDER BY log_count DESC

// 5. 그래프 시각화
MATCH path = (event:LogEvent)-[r]->(n)
RETURN path
LIMIT 50
```

## 결론

**현재 상태:**
- ✅ 데이터는 정상적으로 저장됨 (12,495 nodes, 36,400 relationships)
- ✅ 스키마는 정상적으로 생성됨
- ⚠ 데이터가 `neo4j` 데이터베이스에 저장됨 (`analyzed-log`가 아닌)

**권장 조치:**
1. **지금**: `neo4j` 데이터베이스를 사용하여 데이터 분석 시작
2. **향후**: main.py에 --neo4j-database 옵션 추가하여 원하는 데이터베이스 지정

데이터는 정상적으로 저장되었으므로, 데이터베이스 이름만 다를 뿐 모든 기능이 정상 작동합니다!
