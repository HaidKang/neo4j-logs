"""
neo4j 데이터베이스의 데이터 확인 및 샘플 쿼리 실행
"""

from neo4j import GraphDatabase

# 접속 정보
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "neo4j.123456"
DATABASE = "neo4j"  # 데이터가 실제로 저장된 데이터베이스


def verify_data():
    """데이터 확인 및 샘플 쿼리 실행"""
    print("=" * 80)
    print(f"Verifying Data in '{DATABASE}' Database")
    print("=" * 80)

    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        print(f"\n[OK] Connected to Neo4j (database: {DATABASE})")

        with driver.session(database=DATABASE) as session:
            # 1. 전체 노드 수
            print("\n[1] Total node count:")
            result = session.run("MATCH (n) RETURN count(n) AS count")
            total_nodes = result.single()["count"]
            print(f"    Total nodes: {total_nodes:,}")

            # 2. 노드 타입별 수
            print("\n[2] Nodes by label:")
            result = session.run(
                """
                MATCH (n)
                RETURN labels(n)[0] AS label, count(n) AS count
                ORDER BY count DESC
                """
            )
            for record in result:
                label = record["label"]
                count = record["count"]
                print(f"    - {label}: {count:,}")

            # 3. 관계 수
            print("\n[3] Relationship count:")
            result = session.run("MATCH ()-[r]->() RETURN count(r) AS count")
            total_rels = result.single()["count"]
            print(f"    Total relationships: {total_rels:,}")

            # 4. 관계 타입별 수
            print("\n[4] Relationships by type:")
            result = session.run(
                """
                MATCH ()-[r]->()
                RETURN type(r) AS rel_type, count(r) AS count
                ORDER BY count DESC
                """
            )
            for record in result:
                rel_type = record["rel_type"]
                count = record["count"]
                print(f"    - {rel_type}: {count:,}")

            # 5. 가장 많은 로그를 생성한 클래스 Top 10
            print("\n[5] Top 10 log classes:")
            result = session.run(
                """
                MATCH (event:LogEvent)-[:LOGGED_BY]->(class:LogClass)
                RETURN class.name AS class, count(event) AS log_count
                ORDER BY log_count DESC
                LIMIT 10
                """
            )
            for i, record in enumerate(result, 1):
                class_name = record["class"]
                count = record["log_count"]
                print(f"    {i}. {class_name}: {count:,}")

            # 6. 데이터베이스별 로그 분포
            print("\n[6] Top 10 databases by log count:")
            result = session.run(
                """
                MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database)
                RETURN db.name AS database, count(event) AS log_count
                ORDER BY log_count DESC
                LIMIT 10
                """
            )
            for i, record in enumerate(result, 1):
                db_name = record["database"]
                count = record["log_count"]
                print(f"    {i}. {db_name}: {count:,}")

            # 7. 로그 레벨 분포
            print("\n[7] Log level distribution:")
            result = session.run(
                """
                MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel)
                RETURN level.level AS log_level, count(event) AS count
                ORDER BY count DESC
                """
            )
            for record in result:
                level = record["log_level"]
                count = record["count"]
                print(f"    - {level}: {count:,}")

            # 8. 샘플 로그 이벤트 3개
            print("\n[8] Sample log events:")
            result = session.run(
                """
                MATCH (event:LogEvent)
                RETURN event.id AS id,
                       event.timestamp AS timestamp,
                       event.log_level AS level,
                       event.message AS message
                LIMIT 3
                """
            )
            for i, record in enumerate(result, 1):
                print(f"\n    Event {i}:")
                print(f"      ID: {record['id']}")
                print(f"      Time: {record['timestamp']}")
                print(f"      Level: {record['level']}")
                print(f"      Message: {record['message'][:80]}...")

            # 9. WARN 로그 조회
            print("\n[9] WARN level logs:")
            result = session.run(
                """
                MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel {level: 'WARN'})
                RETURN event.timestamp AS timestamp, event.message AS message
                LIMIT 5
                """
            )
            warn_count = 0
            for record in result:
                warn_count += 1
                print(f"    - {record['timestamp']}: {record['message'][:80]}...")
            if warn_count == 0:
                print("    No WARN logs found")

        driver.close()

        print("\n" + "=" * 80)
        print("Data verification completed successfully!")
        print("=" * 80)
        print("\nNext steps:")
        print(f"1. Open Neo4j Browser: http://localhost:7474")
        print(f"2. Select database: {DATABASE}")
        print("3. Run queries to explore your data")
        print("\nSample query:")
        print("  MATCH (e:LogEvent)-[:LOGGED_BY]->(c:LogClass)")
        print("  RETURN c.name, count(e) ORDER BY count(e) DESC LIMIT 10")
        print("=" * 80)

    except Exception as e:
        print(f"\n[FAIL] Verification failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    verify_data()
