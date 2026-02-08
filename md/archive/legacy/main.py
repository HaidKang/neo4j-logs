"""
Log Analysis Pipeline - Main Execution Script
로그 파일을 파싱하고 Neo4j 그래프 및 벡터 임베딩으로 저장하는 메인 스크립트
"""

import argparse
import hashlib
from pathlib import Path
import sys

from log_parser import Neo4jLogParser
from neo4j_graph_schema import Neo4jGraphStore

# vector_embedding은 필요한 경우에만 import
LogEmbedder = None
VectorStore = None


def parse_arguments():
    """커맨드 라인 인자 파싱"""
    parser = argparse.ArgumentParser(
        description='Neo4j Log Analysis Pipeline - Parse and store logs in Neo4j graph and vector store'
    )

    parser.add_argument(
        'log_file',
        help='Path to the debug log file'
    )

    parser.add_argument(
        '--neo4j-uri',
        default='bolt://localhost:7687',
        help='Neo4j server URI (default: bolt://localhost:7687)'
    )

    parser.add_argument(
        '--neo4j-user',
        default='neo4j',
        help='Neo4j username (default: neo4j)'
    )

    parser.add_argument(
        '--neo4j-password',
        required=True,
        help='Neo4j password (required)'
    )

    parser.add_argument(
        '--vector-storage',
        default='./vector_storage',
        help='Vector storage directory (default: ./vector_storage)'
    )

    parser.add_argument(
        '--embedding-model',
        default='sentence-transformers/all-MiniLM-L6-v2',
        help='Sentence transformer model name (default: sentence-transformers/all-MiniLM-L6-v2)'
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
        help='Skip Neo4j storage (only parse and create vector embeddings)'
    )

    parser.add_argument(
        '--skip-vector',
        action='store_true',
        help='Skip vector embedding generation (only parse and store in Neo4j)'
    )

    parser.add_argument(
        '--create-temporal-links',
        action='store_true',
        help='Create temporal NEXT relationships between log events'
    )

    parser.add_argument(
        '--clear-neo4j',
        action='store_true',
        help='Clear all data from Neo4j before inserting (DANGER: deletes all data!)'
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
    print("Neo4j Log Analysis Pipeline")
    print("=" * 80)
    print(f"Log File: {log_file}")
    print(f"Neo4j URI: {args.neo4j_uri}")
    print(f"Vector Storage: {args.vector_storage}")
    print(f"Embedding Model: {args.embedding_model}")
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
    print(f"\nTop 5 Classes:")
    for cls, count in stats['top_classes'][:5]:
        print(f"  {cls}: {count}")

    # Step 2: Neo4j 저장
    if not args.skip_neo4j:
        print("\n[Step 2] Storing logs in Neo4j...")
        try:
            store = Neo4jGraphStore(
                uri=args.neo4j_uri,
                user=args.neo4j_user,
                password=args.neo4j_password
            )

            # 데이터 삭제 (옵션)
            if args.clear_neo4j:
                print("[WARN] Clearing all data from Neo4j...")
                store.clear_all()

            # 데이터 준비
            data = []
            for i, entry in enumerate(entries):
                # 고유 ID 생성
                id_str = f"{entry.timestamp}_{entry.log_class}_{entry.database}_{i}"
                log_id = hashlib.md5(id_str.encode()).hexdigest()
                data.append((log_id, entry))

            # 배치 삽입
            print(f"Inserting {len(data)} entries into Neo4j (batch size: {args.batch_size})...")
            store.insert_log_entries_batch(data, batch_size=args.batch_size)
            print("[OK] Successfully inserted all entries")

            # 시간순 링크 생성 (옵션)
            if args.create_temporal_links:
                print("\nCreating temporal links...")
                store.create_temporal_links()
                print("[OK] Temporal links created")

            # Neo4j 통계
            neo4j_stats = store.get_statistics()
            print(f"\n=== Neo4j Graph Statistics ===")
            print(f"Log Events: {neo4j_stats['log_events']}")
            print(f"Log Classes: {neo4j_stats['log_classes']}")
            print(f"Databases: {neo4j_stats['databases']}")
            print(f"Log Levels: {neo4j_stats['log_levels']}")
            print(f"Relationships: {neo4j_stats['relationships']}")

            store.close()

        except Exception as e:
            print(f"[FAIL] Error connecting to Neo4j: {e}")
            print("Skipping Neo4j storage...")
    else:
        print("\n[Step 2] Skipping Neo4j storage (--skip-neo4j flag)")

    # Step 3: 벡터 임베딩 생성
    if not args.skip_vector:
        print("\n[Step 3] Generating vector embeddings...")
        try:
            # vector_embedding 모듈 import
            global LogEmbedder, VectorStore
            from vector_embedding import LogEmbedder, VectorStore

            embedder = LogEmbedder(model_name=args.embedding_model)

            # 메시지 임베딩 생성
            messages = [entry.message for entry in entries]
            print(f"Embedding {len(messages)} messages...")
            embeddings = embedder.embed_messages(messages, batch_size=32)
            print("[OK] Embeddings generated")

            # 벡터 저장소에 저장
            print(f"\nSaving embeddings to {args.vector_storage}...")
            vector_store = VectorStore(storage_dir=args.vector_storage)
            vector_store.add_embeddings(entries, embeddings)
            vector_store.save()
            print("[OK] Embeddings saved")

            # 벡터 저장소 통계
            vector_stats = vector_store.get_statistics()
            print(f"\n=== Vector Store Statistics ===")
            print(f"Total Embeddings: {vector_stats['total_embeddings']}")
            print(f"Embedding Dimension: {vector_stats['embedding_dimension']}")
            print(f"Storage Size: {vector_stats['storage_size_mb']:.2f} MB")

        except Exception as e:
            print(f"[FAIL] Error generating embeddings: {e}")
            print("Skipping vector embedding generation...")
    else:
        print("\n[Step 3] Skipping vector embedding generation (--skip-vector flag)")

    print("\n" + "=" * 80)
    print("Pipeline completed successfully!")
    print("=" * 80)


if __name__ == '__main__':
    main()
