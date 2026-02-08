"""
Neo4j Vector Index 생성 스크립트

ChromaDB의 임베딩을 Neo4j Vector Index로 마이그레이션합니다.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase
from .vector_db_integration import ChromaVectorStore
from tqdm import tqdm

# 환경 변수 로드
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)


def create_vector_index(driver, index_name: str = "log_message_embeddings"):
    """Neo4j Vector Index 생성"""

    with driver.session() as session:
        # 기존 인덱스 확인
        result = session.run(
            "SHOW INDEXES YIELD name WHERE name = $index_name RETURN count(*) as count",
            index_name=index_name
        )

        if result.single()['count'] > 0:
            print(f"[INFO] Vector index '{index_name}' already exists")

            # 인덱스 재생성 여부 확인
            response = input("Do you want to drop and recreate it? (y/N): ")
            if response.lower() == 'y':
                print(f"[Step] Dropping existing index '{index_name}'...")
                session.run(f"DROP INDEX {index_name}")
                print("[OK] Index dropped")
            else:
                print("[SKIP] Using existing index")
                return

        # Vector Index 생성
        print(f"[Step] Creating vector index '{index_name}'...")
        session.run(f"""
            CREATE VECTOR INDEX {index_name} IF NOT EXISTS
            FOR (e:LogEvent)
            ON e.embedding
            OPTIONS {{
                indexConfig: {{
                    `vector.dimensions`: 384,
                    `vector.similarity_function`: 'cosine'
                }}
            }}
        """)
        print("[OK] Vector index created")


def migrate_embeddings_from_chromadb(
    driver,
    chroma_path: str = "./chroma_db",
    batch_size: int = 100
):
    """ChromaDB의 임베딩을 Neo4j로 마이그레이션"""

    print("[Step 1] Loading ChromaDB...")
    chroma_store = ChromaVectorStore(persist_directory=chroma_path)
    print(f"[OK] ChromaDB loaded with {chroma_store.collection.count()} documents")

    # 모든 문서 가져오기
    print("[Step 2] Fetching all documents from ChromaDB...")
    all_results = chroma_store.collection.get(
        include=['embeddings', 'documents', 'metadatas']
    )

    total_docs = len(all_results['ids'])
    print(f"[OK] Found {total_docs} documents")

    # Neo4j에 임베딩 추가
    print("[Step 3] Migrating embeddings to Neo4j...")

    with driver.session() as session:
        for i in tqdm(range(0, total_docs, batch_size), desc="Migrating"):
            batch_ids = all_results['ids'][i:i+batch_size]
            batch_embeddings = all_results['embeddings'][i:i+batch_size]
            batch_metadatas = all_results['metadatas'][i:i+batch_size]

            # 배치 업데이트
            for neo4j_id, embedding, metadata in zip(batch_ids, batch_embeddings, batch_metadatas):
                # Neo4j ID는 ChromaDB의 ID와 동일
                session.run("""
                    MATCH (e:LogEvent {id: $neo4j_id})
                    SET e.embedding = $embedding
                """, neo4j_id=neo4j_id, embedding=embedding)

    print(f"[OK] Migrated {total_docs} embeddings to Neo4j")


def verify_embeddings(driver):
    """임베딩이 제대로 저장되었는지 확인"""

    with driver.session() as session:
        result = session.run("""
            MATCH (e:LogEvent)
            WHERE e.embedding IS NOT NULL
            RETURN count(e) as count
        """)

        count = result.single()['count']
        print(f"[Verification] {count} LogEvent nodes have embeddings")

        if count > 0:
            # 샘플 임베딩 확인
            result = session.run("""
                MATCH (e:LogEvent)
                WHERE e.embedding IS NOT NULL
                RETURN e.id as id, size(e.embedding) as embedding_size
                LIMIT 1
            """)

            record = result.single()
            print(f"[Sample] LogEvent ID: {record['id']}, Embedding size: {record['embedding_size']}")


def main():
    """메인 함수"""
    import argparse

    parser = argparse.ArgumentParser(description='Setup Neo4j Vector Index for GraphRAG')
    parser.add_argument('--neo4j-uri', default=os.getenv('NEO4J_URI', 'bolt://localhost:7687'))
    parser.add_argument('--neo4j-username', default=os.getenv('NEO4J_USERNAME', 'neo4j'))
    parser.add_argument('--neo4j-password', default=os.getenv('NEO4J_PASSWORD'))
    parser.add_argument('--chroma-path', default='./chroma_db')
    parser.add_argument('--index-name', default='log_message_embeddings')
    parser.add_argument('--skip-migration', action='store_true', help='Skip embedding migration')

    args = parser.parse_args()

    if not args.neo4j_password:
        print("[ERROR] Neo4j password is required")
        return

    print("=" * 80)
    print("Neo4j Vector Index Setup for GraphRAG")
    print("=" * 80)

    # Neo4j 연결
    driver = GraphDatabase.driver(
        args.neo4j_uri,
        auth=(args.neo4j_username, args.neo4j_password)
    )

    try:
        # Vector Index 생성
        create_vector_index(driver, args.index_name)

        # ChromaDB에서 임베딩 마이그레이션
        if not args.skip_migration:
            migrate_embeddings_from_chromadb(
                driver,
                chroma_path=args.chroma_path
            )

        # 검증
        verify_embeddings(driver)

        print("\n" + "=" * 80)
        print("[SUCCESS] Vector index setup completed!")
        print("=" * 80)
        print("\nYou can now use GraphRAG:")
        print("  python graph_rag.py -q 'What Raft consensus errors occurred?'")

    finally:
        driver.close()


if __name__ == "__main__":
    main()
