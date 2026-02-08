"""
간단한 Neo4j 연결 테스트 (neo4j 패키지 필요)
"""

try:
    from neo4j import GraphDatabase
    print("[OK] neo4j module imported successfully")
except ImportError as e:
    print(f"[FAIL] Failed to import neo4j: {e}")
    print("\nPlease install neo4j package:")
    print("  pip install neo4j")
    exit(1)

# 접속 정보
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "neo4j.123456"

print("\n" + "=" * 60)
print("Neo4j Connection Test")
print("=" * 60)
print(f"URI: {URI}")
print(f"User: {USER}")
print("=" * 60)

try:
    print("\n[1] Connecting to Neo4j...")
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

    print("[2] Verifying connectivity...")
    driver.verify_connectivity()
    print("[OK] Successfully connected!")

    print("\n[3] Testing simple query...")
    with driver.session() as session:
        result = session.run("RETURN 1 AS number")
        record = result.single()
        print(f"[OK] Query result: {record['number']}")

    print("\n[4] Checking database version...")
    with driver.session() as session:
        result = session.run("CALL dbms.components() YIELD versions RETURN versions[0] AS version")
        record = result.single()
        print(f"[OK] Neo4j Version: {record['version']}")

    driver.close()

    print("\n" + "=" * 60)
    print("Connection test PASSED!")
    print("=" * 60)

except Exception as e:
    print(f"\n[FAIL] Connection test FAILED: {e}")
    print("\nTroubleshooting:")
    print("1. Make sure Neo4j Desktop is running")
    print("2. Check if the database is started")
    print("3. Verify password: neo4j.123456")
    print("4. Check URI: bolt://localhost:7687")
