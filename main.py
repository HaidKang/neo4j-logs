"""
Log Analysis Pipeline with ChromaDB Integration
로그 파일을 파싱하고 Neo4j + ChromaDB에 저장하는 메인 스크립트
"""

import argparse
import hashlib
import os
from pathlib import Path
import sys
from dotenv import load_dotenv

# 환경 변수 로드
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

from core.log_parser import Neo4jLogParser
from core.neo4j_graph_schema import Neo4jGraphStore

# ChromaDB는 선택적 의존성 (optional dependency)
# pip install chromadb sentence-transformers로 설치 필요
try:
    from core.vector_db_integration import ChromaVectorStore, HybridSearch
    CHROMADB_AVAILABLE = True
except ImportError:
    ChromaVectorStore = None
    HybridSearch = None
    CHROMADB_AVAILABLE = False


def parse_arguments():
    """커맨드 라인 인자 파싱"""
    parser = argparse.ArgumentParser(
        description='Neo4j + ChromaDB Log Analysis Pipeline'
    )

    parser.add_argument(
        'log_file',
        help='Path to the debug log file'
    )

    parser.add_argument(
        '--neo4j-uri',
        default=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        help='Neo4j server URI (default: from .env or bolt://localhost:7687)'
    )

    parser.add_argument(
        '--neo4j-user',
        default=os.getenv('NEO4J_USERNAME', 'neo4j'),
        help='Neo4j username (default: from .env or neo4j)'
    )

    parser.add_argument(
        '--neo4j-password',
        default=os.getenv('NEO4J_PASSWORD'),
        help='Neo4j password (default: from .env)'
    )

    parser.add_argument(
        '--neo4j-database',
        default=None,
        help='Neo4j database name (default: server default)'
    )

    parser.add_argument(
        '--chroma-path',
        default='./chroma_db',
        help='ChromaDB storage path (default: ./chroma_db)'
    )

    parser.add_argument(
        '--embedding-provider',
        default='local',
        choices=['local', 'openai'],
        help='Embedding provider: local (SentenceTransformer) or openai (OpenAI API)'
    )

    parser.add_argument(
        '--batch-size',
        type=int,
        default=1000,
        help='Batch size for Neo4j insertion (default: 1000)'
    )

    parser.add_argument(
        '--skip-neo4j',
        action='store_true',
        help='Skip Neo4j storage'
    )

    parser.add_argument(
        '--skip-vector',
        action='store_true',
        help='Skip vector embedding generation'
    )

    parser.add_argument(
        '--create-temporal-links',
        action='store_true',
        help='Create temporal NEXT relationships'
    )

    parser.add_argument(
        '--clear-neo4j',
        action='store_true',
        help='Clear Neo4j data before inserting'
    )

    parser.add_argument(
        '--clear-chroma',
        action='store_true',
        help='Clear ChromaDB data before inserting'
    )

    return parser.parse_args()


def main():
    """메인 실행 함수"""
    args = parse_arguments()

    # 로그 파일 존재 확인
    log_file = Path(args.log_file)
    if not log_file.exists():
        print(f"Error: Log file not found: {log_file}")
        sys.exit(1)

    print("=" * 80)
    print("Neo4j + ChromaDB Log Analysis Pipeline")
    print("=" * 80)
    print(f"Log File: {log_file}")
    print(f"Neo4j URI: {args.neo4j_uri}")
    print(f"Neo4j Database: {args.neo4j_database or '(default)'}")
    print(f"Neo4j Database: {args.neo4j_database or '(default)'}")
    print(f"ChromaDB Path: {args.chroma_path}")
    print(f"Embedding Provider: {args.embedding_provider}")
    print("=" * 80)

    # Step 1: 로그 파싱
    print("\n[Step 1] Parsing log file...")
    parser = Neo4jLogParser()
    entries = parser.parse_file(str(log_file))
    print(f"[OK] Parsed {len(entries)} log entries")

    # 통계 출력
    stats = parser.get_statistics()
    print(f"\n=== Log Statistics ===")
    print(f"Structured entries: {stats['structured_entries']}")
    print(f"Unstructured entries: {stats['unstructured_entries']}")
    print(f"\nLog Level Distribution:")
    for level, count in stats['level_distribution'].items():
        print(f"  {level}: {count}")
    print(f"\nServer Distribution:")
    for server, count in stats['server_distribution'].items():
        print(f"  {server or '(unknown)'}: {count}")
    print(f"\nTop 5 Classes:")
    for cls, count in stats['top_classes'][:5]:
        print(f"  {cls}: {count}")

    # 데이터 ID 생성 (Neo4j와 ChromaDB 모두 사용)
    print("\n[Step 1.5] Generating IDs...")
    data = []
    neo4j_ids = []
    for i, entry in enumerate(entries):
        # server 정보를 포함하여 ID 생성 (같은 시간에 다른 서버에서 발생한 로그 구분)
        id_str = f"{entry.timestamp}_{entry.log_class}_{entry.database}_{entry.server}_{i}"
        log_id = hashlib.md5(id_str.encode()).hexdigest()
        data.append((log_id, entry))
        neo4j_ids.append(log_id)

    # Step 2: Neo4j 저장
    neo4j_store = None
    if not args.skip_neo4j:
        print("\n[Step 2] Storing logs in Neo4j...")
        try:
            neo4j_store = Neo4jGraphStore(
                uri=args.neo4j_uri,
                user=args.neo4j_user,
                password=args.neo4j_password,
                database=args.neo4j_database
            )

            if args.clear_neo4j:
                print("[WARN] Clearing all data from Neo4j...")
                neo4j_store.clear_all()

            print(f"Inserting {len(data)} entries into Neo4j (batch size: {args.batch_size})...")
            neo4j_store.insert_log_entries_batch(data, batch_size=args.batch_size)
            print("[OK] Successfully inserted all entries")

            if args.create_temporal_links:
                print("\nCreating temporal links...")
                neo4j_store.create_temporal_links()
                print("[OK] Temporal links created")

            neo4j_stats = neo4j_store.get_statistics()
            print(f"\n=== Neo4j Graph Statistics ===")
            print(f"Log Events: {neo4j_stats['log_events']}")
            print(f"Log Classes: {neo4j_stats['log_classes']}")
            print(f"Databases: {neo4j_stats['databases']}")
            print(f"Log Levels: {neo4j_stats['log_levels']}")
            print(f"Servers: {neo4j_stats['servers']}")
            print(f"Relationships: {neo4j_stats['relationships']}")

        except Exception as e:
            print(f"[FAIL] Error connecting to Neo4j: {e}")
            print("Skipping Neo4j storage...")
    else:
        print("\n[Step 2] Skipping Neo4j storage (--skip-neo4j flag)")

    # Step 3: ChromaDB 벡터 임베딩
    chroma_store = None
    if not args.skip_vector:
        print("\n[Step 3] Storing in ChromaDB...")
        try:
            if not CHROMADB_AVAILABLE:
                raise ImportError("ChromaDB dependencies not available")

            chroma_store = ChromaVectorStore(
                persist_directory=args.chroma_path,
                embedding_provider=args.embedding_provider
            )

            if args.clear_chroma:
                print("[WARN] Clearing all data from ChromaDB...")
                chroma_store.delete_all()

            print(f"Adding {len(entries)} entries to ChromaDB...")
            chroma_store.add_log_entries(entries, neo4j_ids)
            print("[OK] Successfully added all entries")

            chroma_stats = chroma_store.get_statistics()
            print(f"\n=== ChromaDB Statistics ===")
            print(f"Collection: {chroma_stats['collection_name']}")
            print(f"Total Documents: {chroma_stats['total_documents']}")
            print(f"Embedding Dimension: {chroma_stats['embedding_dimension']}")

        except ImportError as e:
            print(f"[FAIL] ChromaDB not installed: {e}")
            print("Install with: pip install chromadb sentence-transformers")
        except Exception as e:
            print(f"[FAIL] Error with ChromaDB: {e}")
            print("Skipping vector storage...")
    else:
        print("\n[Step 3] Skipping ChromaDB storage (--skip-vector flag)")

    # Step 4: 하이브리드 검색 테스트 (둘 다 성공한 경우)
    if neo4j_store and chroma_store and not args.skip_neo4j and not args.skip_vector:
        print("\n[Step 4] Testing hybrid search...")
        try:
            hybrid = HybridSearch(neo4j_store, chroma_store)

            # 테스트 쿼리
            test_query = "Raft log pruning"
            print(f"\nTest query: '{test_query}'")

            results = hybrid.search_by_semantic_and_filter(
                query=test_query,
                n_results=3
            )

            print(f"Found {len(results)} results:")
            for i, result in enumerate(results, 1):
                print(f"\n{i}. Similarity: {result.get('similarity', 0):.4f}")
                print(f"   Level: {result.get('log_level')}")
                print(f"   Database: {result.get('database')}")
                print(f"   Message: {result['message'][:80]}...")

        except Exception as e:
            print(f"[WARN] Hybrid search test failed: {e}")

    # 종료
    if neo4j_store:
        neo4j_store.close()

    print("\n" + "=" * 80)
    print("Pipeline completed successfully!")
    print("=" * 80)

    # 사용 가이드
    if not args.skip_neo4j:
        print("\nNeo4j Browser:")
        print(f"  URL: http://localhost:7474")
        print(f"  Database: {args.neo4j_database or 'neo4j'}")

    if not args.skip_vector:
        print("\nChromaDB:")
        print(f"  Storage: {args.chroma_path}")
        print(f"  Use Python API to query")

    print("=" * 80)


if __name__ == '__main__':
    main()
