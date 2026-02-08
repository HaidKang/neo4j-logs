"""
유사도 기반 검색 예제
ChromaDB 벡터 유사도 검색을 사용하여 로그를 검색하는 프로그램
"""

import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
from typing import List, Dict
from core.vector_db_integration import ChromaVectorStore, HybridSearch
from core.neo4j_graph_schema import Neo4jGraphStore


def print_search_results(results: List[Dict], query: str):
    """검색 결과 출력"""
    print("\n" + "=" * 80)
    print(f"Search Results for: '{query}'")
    print("=" * 80)

    if not results:
        print("\nNo results found.")
        return

    print(f"\nFound {len(results)} results:\n")

    for i, result in enumerate(results, 1):
        print(f"\n[Result {i}]")
        print("-" * 80)

        # 유사도 점수 (거리가 작을수록 유사도가 높음)
        similarity = result.get('similarity', 0)
        distance = result.get('distance', 0)

        if similarity > 0:
            print(f"Similarity Score: {similarity:.4f}")
        elif distance > 0:
            print(f"Distance: {distance:.4f} (lower is better)")

        # 로그 정보
        print(f"Timestamp: {result.get('timestamp', 'N/A')}")
        print(f"Log Level: {result.get('log_level', 'N/A')}")
        print(f"Server: {result.get('server', 'N/A')}")
        print(f"Database: {result.get('database', 'N/A')}")
        print(f"Class: {result.get('log_class', 'N/A')}")

        # 메시지 (긴 경우 잘라서 표시)
        message = result.get('message', '')
        if len(message) > 200:
            print(f"Message: {message[:200]}...")
        else:
            print(f"Message: {message}")

    print("\n" + "=" * 80)


def search_by_semantic_similarity(
    chroma_store: ChromaVectorStore,
    query: str,
    n_results: int = 5,
    filter_dict: Dict = None
):
    """
    의미론적 유사도 검색 (ChromaDB만 사용)

    Args:
        chroma_store: ChromaVectorStore 인스턴스
        query: 검색 쿼리 (자연어)
        n_results: 반환할 결과 수
        filter_dict: 메타데이터 필터 (예: {"log_level": "ERROR"})
    """
    print("\n[1] Semantic Similarity Search (ChromaDB only)")
    print(f"Query: '{query}'")
    print(f"Requesting {n_results} results")

    if filter_dict:
        print(f"Filters: {filter_dict}")

    results = chroma_store.search(
        query_text=query,
        n_results=n_results,
        where=filter_dict
    )

    print_search_results(results, query)
    return results


def search_by_hybrid(
    hybrid_search: HybridSearch,
    query: str,
    n_results: int = 5,
    neo4j_filters: Dict = None
):
    """
    하이브리드 검색 (ChromaDB + Neo4j)

    Args:
        hybrid_search: HybridSearch 인스턴스
        query: 검색 쿼리
        n_results: 반환할 결과 수
        neo4j_filters: Neo4j 필터 (예: {"log_level": "ERROR", "server": "DB01"})
    """
    print("\n[2] Hybrid Search (ChromaDB + Neo4j)")
    print(f"Query: '{query}'")
    print(f"Requesting {n_results} results")

    if neo4j_filters:
        print(f"Neo4j Filters: {neo4j_filters}")

    results = hybrid_search.search_by_semantic_and_filter(
        query=query,
        n_results=n_results,
        **neo4j_filters if neo4j_filters else {}
    )

    print_search_results(results, query)
    return results


def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(
        description='Similarity-based Log Search Examples'
    )

    parser.add_argument(
        '--query',
        required=True,
        help='Search query (natural language)'
    )

    parser.add_argument(
        '--chroma-path',
        default='./chroma_db',
        help='ChromaDB storage path (default: ./chroma_db)'
    )

    parser.add_argument(
        '--neo4j-uri',
        default='bolt://localhost:7687',
        help='Neo4j server URI (for hybrid search)'
    )

    parser.add_argument(
        '--neo4j-user',
        default='neo4j',
        help='Neo4j username'
    )

    parser.add_argument(
        '--neo4j-password',
        help='Neo4j password (required for hybrid search)'
    )

    parser.add_argument(
        '--neo4j-database',
        default=None,
        help='Neo4j database name'
    )

    parser.add_argument(
        '--n-results',
        type=int,
        default=5,
        help='Number of results to return (default: 5)'
    )

    parser.add_argument(
        '--log-level',
        help='Filter by log level (e.g., ERROR, WARN, INFO)'
    )

    parser.add_argument(
        '--server',
        help='Filter by server (e.g., DB01, DB02)'
    )

    parser.add_argument(
        '--database',
        help='Filter by database name'
    )

    parser.add_argument(
        '--search-mode',
        choices=['semantic', 'hybrid', 'both'],
        default='both',
        help='Search mode: semantic (ChromaDB only), hybrid (ChromaDB+Neo4j), or both (default: both)'
    )

    args = parser.parse_args()

    print("=" * 80)
    print("Similarity-based Log Search")
    print("=" * 80)
    print(f"Query: '{args.query}'")
    print(f"ChromaDB Path: {args.chroma_path}")
    print(f"Results Count: {args.n_results}")
    print("=" * 80)

    # ChromaDB 연결
    print("\nConnecting to ChromaDB...")
    try:
        chroma_store = ChromaVectorStore(persist_directory=args.chroma_path)
        stats = chroma_store.get_statistics()
        print(f"[OK] Connected to ChromaDB")
        print(f"     Collection: {stats['collection_name']}")
        print(f"     Documents: {stats['total_documents']}")
        print(f"     Embedding Dim: {stats['embedding_dimension']}")
    except Exception as e:
        print(f"[FAIL] Failed to connect to ChromaDB: {e}")
        return

    # 필터 설정
    filters = {}
    if args.log_level:
        filters['log_level'] = args.log_level
    if args.server:
        filters['server'] = args.server
    if args.database:
        filters['database'] = args.database

    # 검색 모드에 따른 실행
    if args.search_mode in ['semantic', 'both']:
        # ChromaDB만 사용한 의미론적 검색
        chroma_filter = {k: v for k, v in filters.items()}
        search_by_semantic_similarity(
            chroma_store=chroma_store,
            query=args.query,
            n_results=args.n_results,
            filter_dict=chroma_filter if chroma_filter else None
        )

    if args.search_mode in ['hybrid', 'both']:
        # 하이브리드 검색 (Neo4j 연결 필요)
        if not args.neo4j_password:
            print("\n[WARN] Skipping hybrid search: --neo4j-password not provided")
        else:
            print("\nConnecting to Neo4j...")
            try:
                neo4j_store = Neo4jGraphStore(
                    uri=args.neo4j_uri,
                    user=args.neo4j_user,
                    password=args.neo4j_password,
                    database=args.neo4j_database
                )
                print(f"[OK] Connected to Neo4j")

                hybrid = HybridSearch(neo4j_store, chroma_store)

                search_by_hybrid(
                    hybrid_search=hybrid,
                    query=args.query,
                    n_results=args.n_results,
                    neo4j_filters=filters if filters else None
                )

                neo4j_store.close()

            except Exception as e:
                print(f"[FAIL] Failed to connect to Neo4j: {e}")

    print("\n" + "=" * 80)
    print("Search completed!")
    print("=" * 80)

    # 사용 예제
    print("\nExample Usage:")
    print("1. Basic semantic search:")
    print(f'   python search_by_similarity.py --query "Raft log pruning"')
    print("\n2. Search with filters:")
    print(f'   python search_by_similarity.py --query "error" --log-level ERROR --server DB01')
    print("\n3. Hybrid search (requires Neo4j password):")
    print(f'   python search_by_similarity.py --query "timeout" --neo4j-password YOUR_PASSWORD --search-mode hybrid')
    print("\n4. Get more results:")
    print(f'   python search_by_similarity.py --query "connection" --n-results 10')
    print("=" * 80)


if __name__ == '__main__':
    main()
