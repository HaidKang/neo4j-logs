"""
Neo4j 스키마 생성 테스트 스크립트
"""

from neo4j import GraphDatabase

# 접속 정보
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "neo4j.123456"
DATABASE_NAME = "analyzed-log"  # 또는 "neo4j" (기본 데이터베이스)


def create_schema():
    """스키마 생성"""
    print("\n" + "=" * 80)
    print("Neo4j Schema Creation for Log Analysis")
    print("=" * 80)
    print(f"URI: {URI}")
    print(f"User: {USER}")
    print(f"Database: {DATABASE_NAME}")
    print("=" * 80)

    try:
        # 연결
        print("\n[1] Connecting to Neo4j...")
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        print("[OK] Connected!")

        # 데이터베이스 확인
        print("\n[2] Checking available databases...")
        with driver.session(database="system") as session:
            result = session.run("SHOW DATABASES")
            databases = []
            for record in result:
                db_name = record["name"]
                status = record.get("currentStatus", "unknown")
                databases.append(db_name)
                print(f"  - {db_name}: {status}")

        # 사용할 데이터베이스 결정
        if DATABASE_NAME in databases:
            target_db = DATABASE_NAME
            print(f"\n[OK] Using database: {target_db}")
        else:
            target_db = "neo4j"
            print(f"\n[WARN] Database '{DATABASE_NAME}' not found. Using default: {target_db}")

        # 제약조건 생성
        print("\n[3] Creating constraints...")
        constraints = [
            ("log_event_id",
             "CREATE CONSTRAINT log_event_id IF NOT EXISTS "
             "FOR (e:LogEvent) REQUIRE e.id IS UNIQUE",
             "LogEvent.id unique constraint"),

            ("log_class_name",
             "CREATE CONSTRAINT log_class_name IF NOT EXISTS "
             "FOR (c:LogClass) REQUIRE c.name IS UNIQUE",
             "LogClass.name unique constraint"),

            ("database_name",
             "CREATE CONSTRAINT database_name IF NOT EXISTS "
             "FOR (d:Database) REQUIRE d.name IS UNIQUE",
             "Database.name unique constraint"),

            ("log_level_name",
             "CREATE CONSTRAINT log_level_name IF NOT EXISTS "
             "FOR (l:LogLevel) REQUIRE l.level IS UNIQUE",
             "LogLevel.level unique constraint"),
        ]

        with driver.session(database=target_db) as session:
            for name, query, desc in constraints:
                try:
                    session.run(query)
                    print(f"  [OK] {desc}")
                except Exception as e:
                    error_msg = str(e)
                    if 'already exists' in error_msg.lower() or 'equivalent' in error_msg.lower():
                        print(f"  [SKIP] {desc} (already exists)")
                    else:
                        print(f"  [FAIL] {desc}: {e}")

        # 인덱스 생성
        print("\n[4] Creating indexes...")
        indexes = [
            ("log_event_timestamp",
             "CREATE INDEX log_event_timestamp IF NOT EXISTS "
             "FOR (e:LogEvent) ON (e.timestamp)",
             "LogEvent.timestamp index"),

            ("log_event_level",
             "CREATE INDEX log_event_level IF NOT EXISTS "
             "FOR (e:LogEvent) ON (e.log_level)",
             "LogEvent.log_level index"),

            ("log_event_database",
             "CREATE INDEX log_event_database IF NOT EXISTS "
             "FOR (e:LogEvent) ON (e.database)",
             "LogEvent.database index"),

            ("log_event_is_structured",
             "CREATE INDEX log_event_is_structured IF NOT EXISTS "
             "FOR (e:LogEvent) ON (e.is_structured)",
             "LogEvent.is_structured index"),
        ]

        with driver.session(database=target_db) as session:
            for name, query, desc in indexes:
                try:
                    session.run(query)
                    print(f"  [OK] {desc}")
                except Exception as e:
                    error_msg = str(e)
                    if 'already exists' in error_msg.lower() or 'equivalent' in error_msg.lower():
                        print(f"  [SKIP] {desc} (already exists)")
                    else:
                        print(f"  [FAIL] {desc}: {e}")

        # 전문 검색 인덱스 (옵션)
        print("\n[5] Creating fulltext index (optional)...")
        with driver.session(database=target_db) as session:
            try:
                session.run(
                    "CREATE FULLTEXT INDEX log_message_fulltext IF NOT EXISTS "
                    "FOR (e:LogEvent) ON EACH [e.message]"
                )
                print("  [OK] LogEvent.message fulltext index")
            except Exception as e:
                error_msg = str(e)
                if 'already exists' in error_msg.lower() or 'equivalent' in error_msg.lower():
                    print("  [SKIP] Fulltext index (already exists)")
                else:
                    print(f"  [WARN] Fulltext index not created (may not be supported): {e}")

        # 스키마 확인
        print("\n[6] Verifying schema...")
        with driver.session(database=target_db) as session:
            # 제약조건 수
            result = session.run("SHOW CONSTRAINTS")
            constraint_count = len(list(result))
            print(f"  Total constraints: {constraint_count}")

            # 인덱스 수
            result = session.run("SHOW INDEXES")
            index_count = len(list(result))
            print(f"  Total indexes: {index_count}")

        driver.close()

        print("\n" + "=" * 80)
        print("Schema creation completed successfully!")
        print("=" * 80)
        print("\nNext steps:")
        print("1. Run log parser:")
        print(f"   python log_parser.py logs/debug_20251019_DB01.log")
        print("\n2. Import data to Neo4j:")
        print(f"   python main.py logs/debug_20251019_DB01.log --neo4j-password {PASSWORD} --skip-vector")
        print("\n3. Query in Neo4j Browser (http://localhost:7474):")
        print("   MATCH (n) RETURN count(n) AS total_nodes")
        print("=" * 80)

        return True

    except Exception as e:
        print(f"\n[FAIL] Schema creation failed: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure Neo4j Desktop is running")
        print("2. Check if the database is started")
        print("3. Verify connection details")
        return False


if __name__ == '__main__':
    create_schema()
