"""
로그 검색 도구 - ChromaDB + Neo4j HybridSearch

현재 시스템에서 사용 가능한 검색 기능:
1. 의미 기반 검색 (ChromaDB)
2. 하이브리드 검색 (ChromaDB + Neo4j)
"""

import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
from core.vector_db_integration import ChromaVectorStore, HybridSearch
from core.neo4j_graph_schema import Neo4jGraphStore


def semantic_search(chroma_store, query, n_results=5, filters=None):
    """의미 기반 검색"""
    print(f"\n[Semantic Search] Query: {query}")
    print(f"Filters: {filters}")
    print("-" * 80)

    results = chroma_store.search(query, n_results=n_results, filters=filters)

    for i, (doc, distance) in enumerate(results, 1):
        print(f"\n{i}. [Distance: {distance:.4f}]")
        print(f"   Message: {doc.page_content}")
        print(f"   Metadata: {doc.metadata}")

    return results


def hybrid_search(hybrid_searcher, query, log_level=None, database=None, n_results=5):
    """하이브리드 검색 (의미 + 그래프)"""
    print(f"\n[Hybrid Search] Query: {query}")
    print(f"Log Level: {log_level}, Database: {database}")
    print("-" * 80)

    results = hybrid_searcher.search_by_semantic_and_filter(
        query=query,
        log_level=log_level,
        database=database,
        n_results=n_results
    )

    for i, result in enumerate(results, 1):
        print(f"\n{i}. Result:")
        print(f"   Message: {result.get('message', result.get('page_content', 'N/A'))}")
        print(f"   Timestamp: {result.get('timestamp', 'N/A')}")
        print(f"   Level: {result.get('log_level', 'N/A')}")
        print(f"   Server: {result.get('server', 'N/A')}")
        if 'distance' in result:
            print(f"   Similarity: {1 - result['distance']:.4f}")

    return results


def main():
    parser = argparse.ArgumentParser(description='Log Search Tool - ChromaDB + Neo4j Hybrid')
    parser.add_argument('query', help='Search query')
    parser.add_argument('--mode', choices=['semantic', 'hybrid'], default='hybrid',
                        help='Search mode (default: hybrid)')
    parser.add_argument('--neo4j-uri', default='bolt://localhost:7687')
    parser.add_argument('--neo4j-username', default='neo4j')
    parser.add_argument('--neo4j-password', default='neo4j.123456')
    parser.add_argument('--chroma-path', default='./chroma_db')
    parser.add_argument('--top-k', type=int, default=5, help='Number of results')
    parser.add_argument('--log-level', help='Filter by log level (INFO, WARN, ERROR)')
    parser.add_argument('--server', help='Filter by server name')
    parser.add_argument('--semantic-weight', type=float, default=0.7,
                        help='Semantic search weight (0-1, default: 0.7)')

    args = parser.parse_args()

    # ChromaDB 초기화
    print("[1/2] Initializing ChromaDB...")
    chroma_store = ChromaVectorStore(persist_directory=args.chroma_path)
    print("[OK] ChromaDB ready")

    # 필터 설정
    filters = {}
    graph_filters = {}

    if args.log_level:
        filters['log_level'] = args.log_level
        graph_filters['log_level'] = args.log_level

    if args.server:
        filters['server'] = args.server
        graph_filters['server'] = args.server

    # 검색 모드에 따라 실행
    if args.mode == 'semantic':
        results = semantic_search(
            chroma_store,
            args.query,
            n_results=args.top_k,
            filters=filters if filters else None
        )
    else:  # hybrid
        print("[2/2] Initializing Neo4j...")
        neo4j_graph = Neo4jGraphStore(
            uri=args.neo4j_uri,
            user=args.neo4j_username,
            password=args.neo4j_password
        )
        print("[OK] Neo4j ready")

        hybrid_searcher = HybridSearch(
            neo4j_store=neo4j_graph,
            chroma_store=chroma_store
        )

        results = hybrid_search(
            hybrid_searcher,
            args.query,
            log_level=args.log_level,
            database=None,
            n_results=args.top_k
        )

    print(f"\n[Summary] Found {len(results)} results")


if __name__ == "__main__":
    main()
