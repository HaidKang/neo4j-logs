"""
Neo4j 전체 설정 테스트 스크립트
- Neo4j 연결 테스트
- 데이터베이스 확인
- 스키마 생성 (제약조건, 인덱스)
- 데이터 저장 및 검증

이 스크립트는 Neo4j 초기 설정을 완전히 테스트합니다.
"""

from neo4j import GraphDatabase
import sys


# 접속 정보
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "neo4j.123456"
DATABASE_NAME = "analyzed-log"


def test_connection():
    """Neo4j 연결 테스트"""
    print("=" * 80)
    print("Neo4j Connection Test")
    print("=" * 80)
    print(f"URI: {URI}")
    print(f"User: {USER}")
    print(f"Database: {DATABASE_NAME}")
    print("=" * 80)

    try:
        # 연결 생성
        print("\n[1] Connecting to Neo4j...")
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

        # 연결 확인
        driver.verify_connectivity()
        print("✓ Successfully connected to Neo4j!")

        # 데이터베이스 목록 조회
        print("\n[2] Checking available databases...")
        with driver.session(database="system") as session:
            result = session.run("SHOW DATABASES")
            databases = [record["name"] for record in result]
            print(f"Available databases: {', '.join(databases)}")

            if DATABASE_NAME in databases:
                print(f"✓ Database '{DATABASE_NAME}' exists")
            else:
                print(f"⚠ Database '{DATABASE_NAME}' does not exist")
                print(f"  Available databases: {databases}")
                print(f"  Will use default 'neo4j' database for testing")

        # 버전 확인
        print("\n[3] Checking Neo4j version...")
        with driver.session() as session:
            result = session.run("CALL dbms.components()")
            for record in result:
                print(f"✓ Neo4j Version: {record['versions'][0]}")

        # 기존 스키마 확인
        print("\n[4] Checking existing schema...")
        db = DATABASE_NAME if DATABASE_NAME in databases else "neo4j"
        with driver.session(database=db) as session:
            # 제약조건 확인
            try:
                result = session.run("SHOW CONSTRAINTS")
                constraints = list(result)
                print(f"Existing constraints: {len(constraints)}")
                for constraint in constraints[:5]:  # 최대 5개만 표시
                    print(f"  - {constraint.get('name', 'N/A')}")
            except Exception as e:
                print(f"  Could not list constraints: {e}")

            # 인덱스 확인
            try:
                result = session.run("SHOW INDEXES")
                indexes = list(result)
                print(f"Existing indexes: {len(indexes)}")
                for index in indexes[:5]:  # 최대 5개만 표시
                    print(f"  - {index.get('name', 'N/A')}")
            except Exception as e:
                print(f"  Could not list indexes: {e}")

            # 노드 수 확인
            result = session.run("MATCH (n) RETURN count(n) AS node_count")
            node_count = result.single()["node_count"]
            print(f"Existing nodes: {node_count}")

            # 관계 수 확인
            result = session.run("MATCH ()-[r]->() RETURN count(r) AS rel_count")
            rel_count = result.single()["rel_count"]
            print(f"Existing relationships: {rel_count}")

        driver.close()
        print("\n" + "=" * 80)
        print("Connection test completed successfully!")
        print("=" * 80)
        return True

    except Exception as e:
        print(f"\n✗ Connection test failed: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure Neo4j Desktop is running")
        print("2. Check if the database is started")
        print("3. Verify connection details (URI, username, password)")
        print("4. Check if firewall is blocking port 7687")
        return False


def create_schema():
    """스키마 생성 테스트"""
    print("\n" + "=" * 80)
    print("Creating Schema")
    print("=" * 80)

    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

        # 데이터베이스 확인
        with driver.session(database="system") as session:
            result = session.run("SHOW DATABASES")
            databases = [record["name"] for record in result]

        db = DATABASE_NAME if DATABASE_NAME in databases else "neo4j"
        print(f"Using database: {db}")

        with driver.session(database=db) as session:
            # 제약조건 생성
            print("\n[1] Creating constraints...")
            constraints = [
                ("log_event_id", "CREATE CONSTRAINT log_event_id IF NOT EXISTS FOR (e:LogEvent) REQUIRE e.id IS UNIQUE"),
                ("log_class_name", "CREATE CONSTRAINT log_class_name IF NOT EXISTS FOR (c:LogClass) REQUIRE c.name IS UNIQUE"),
                ("database_name", "CREATE CONSTRAINT database_name IF NOT EXISTS FOR (d:Database) REQUIRE d.name IS UNIQUE"),
                ("log_level_name", "CREATE CONSTRAINT log_level_name IF NOT EXISTS FOR (l:LogLevel) REQUIRE l.level IS UNIQUE"),
            ]

            for name, query in constraints:
                try:
                    session.run(query)
                    print(f"  ✓ {name}: Created")
                except Exception as e:
                    if 'already exists' in str(e).lower() or 'equivalent' in str(e).lower():
                        print(f"  ○ {name}: Already exists")
                    else:
                        print(f"  ✗ {name}: Failed - {e}")

            # 인덱스 생성
            print("\n[2] Creating indexes...")
            indexes = [
                ("log_event_timestamp", "CREATE INDEX log_event_timestamp IF NOT EXISTS FOR (e:LogEvent) ON (e.timestamp)"),
                ("log_event_level", "CREATE INDEX log_event_level IF NOT EXISTS FOR (e:LogEvent) ON (e.log_level)"),
                ("log_event_database", "CREATE INDEX log_event_database IF NOT EXISTS FOR (e:LogEvent) ON (e.database)"),
            ]

            for name, query in indexes:
                try:
                    session.run(query)
                    print(f"  ✓ {name}: Created")
                except Exception as e:
                    if 'already exists' in str(e).lower() or 'equivalent' in str(e).lower():
                        print(f"  ○ {name}: Already exists")
                    else:
                        print(f"  ✗ {name}: Failed - {e}")

            # 전문 검색 인덱스 생성 (옵션)
            print("\n[3] Creating fulltext index...")
            try:
                session.run("CREATE FULLTEXT INDEX log_message_fulltext IF NOT EXISTS FOR (e:LogEvent) ON EACH [e.message]")
                print("  ✓ log_message_fulltext: Created")
            except Exception as e:
                if 'already exists' in str(e).lower() or 'equivalent' in str(e).lower():
                    print("  ○ log_message_fulltext: Already exists")
                else:
                    print(f"  ⚠ log_message_fulltext: Skipped (not supported or failed)")

        driver.close()
        print("\n" + "=" * 80)
        print("Schema creation completed!")
        print("=" * 80)
        return True

    except Exception as e:
        print(f"\n✗ Schema creation failed: {e}")
        return False


def test_insert_sample_data():
    """샘플 데이터 삽입 테스트"""
    print("\n" + "=" * 80)
    print("Testing Sample Data Insert")
    print("=" * 80)

    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

        # 데이터베이스 확인
        with driver.session(database="system") as session:
            result = session.run("SHOW DATABASES")
            databases = [record["name"] for record in result]

        db = DATABASE_NAME if DATABASE_NAME in databases else "neo4j"

        with driver.session(database=db) as session:
            print("\n[1] Inserting sample LogEvent...")

            # 샘플 로그 이벤트 삽입
            result = session.run(
                """
                MERGE (event:LogEvent {id: 'test_log_001'})
                SET event.timestamp = datetime('2025-10-17T19:37:18.240Z'),
                    event.log_level = 'INFO',
                    event.message = 'Test log message for Neo4j schema validation',
                    event.raw_line = '2025-10-17 19:37:18.240+0000 INFO [TestClass] Test log',
                    event.is_structured = true

                // LogLevel 생성 및 연결
                MERGE (level:LogLevel {level: 'INFO'})
                MERGE (event)-[:HAS_LEVEL]->(level)

                // LogClass 생성 및 연결
                MERGE (class:LogClass {name: 'TestClass'})
                MERGE (event)-[:LOGGED_BY]->(class)

                // Database 생성 및 연결
                MERGE (db:Database {name: 'test_database'})
                SET db.database_id = 'test_db_001'
                MERGE (event)-[:BELONGS_TO]->(db)

                RETURN event.id AS event_id
                """
            )

            record = result.single()
            print(f"  ✓ Inserted LogEvent: {record['event_id']}")

            # 삽입된 데이터 확인
            print("\n[2] Verifying inserted data...")

            # 노드 수 확인
            result = session.run(
                """
                MATCH (event:LogEvent {id: 'test_log_001'})
                OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
                OPTIONAL MATCH (event)-[:LOGGED_BY]->(class:LogClass)
                OPTIONAL MATCH (event)-[:BELONGS_TO]->(db:Database)
                RETURN event, level, class, db
                """
            )

            record = result.single()
            print(f"  ✓ LogEvent: {record['event']['id']}")
            print(f"  ✓ LogLevel: {record['level']['level']}")
            print(f"  ✓ LogClass: {record['class']['name']}")
            print(f"  ✓ Database: {record['db']['name']}")

            # 관계 확인
            result = session.run(
                """
                MATCH (event:LogEvent {id: 'test_log_001'})-[r]->()
                RETURN type(r) AS rel_type, count(r) AS count
                """
            )

            print("\n  Relationships:")
            for record in result:
                print(f"    - {record['rel_type']}: {record['count']}")

            # 샘플 데이터 삭제 (선택)
            print("\n[3] Cleaning up sample data...")
            session.run(
                """
                MATCH (event:LogEvent {id: 'test_log_001'})
                DETACH DELETE event
                """
            )
            print("  ✓ Sample data cleaned up")

        driver.close()
        print("\n" + "=" * 80)
        print("Sample data test completed!")
        print("=" * 80)
        return True

    except Exception as e:
        print(f"\n✗ Sample data test failed: {e}")
        return False


def main():
    """메인 실행 함수"""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "Neo4j Desktop Test Suite" + " " * 34 + "║")
    print("╚" + "═" * 78 + "╝")

    # 1. 연결 테스트
    if not test_connection():
        print("\n⚠ Connection test failed. Please check your Neo4j Desktop settings.")
        sys.exit(1)

    # 2. 스키마 생성 테스트
    print("\n\nProceed with schema creation? (yes/no): ", end='')
    response = input().strip().lower()
    if response in ['yes', 'y']:
        if not create_schema():
            print("\n⚠ Schema creation failed.")
            sys.exit(1)
    else:
        print("Schema creation skipped.")

    # 3. 샘플 데이터 테스트
    print("\n\nProceed with sample data test? (yes/no): ", end='')
    response = input().strip().lower()
    if response in ['yes', 'y']:
        if not test_insert_sample_data():
            print("\n⚠ Sample data test failed.")
            sys.exit(1)
    else:
        print("Sample data test skipped.")

    print("\n" + "=" * 80)
    print("All tests completed successfully! ✓")
    print("=" * 80)
    print("\nNext steps:")
    print("1. Run: python main.py logs/debug_20251019_DB01.log --neo4j-password neo4j.123456")
    print("2. Open Neo4j Browser: http://localhost:7474")
    print("3. Run Cypher queries to explore your data")
    print("=" * 80)


if __name__ == '__main__':
    main()
