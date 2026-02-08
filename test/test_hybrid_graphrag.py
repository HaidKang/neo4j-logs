"""
HybridGraphRAG 테스트 스크립트

Text2Cypher + GraphRAG 통합 기능을 테스트합니다.
"""

import os
import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

from core.hybrid_graphrag import HybridGraphRAG


def test_basic_hybrid():
    """기본 하이브리드 검색 테스트"""
    print("\n" + "=" * 80)
    print("TEST 1: Basic Hybrid Search")
    print("=" * 80)

    question = "DB01에서 20251105에 ERROR 로그를 분석해줘"

    print(f"\nQuestion: {question}")
    print("\nExpected: Text2Cypher로 필터 추출 → GraphRAG로 의미 분석")

    hybrid_rag = HybridGraphRAG(
        neo4j_uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        neo4j_username=os.getenv('NEO4J_USERNAME', 'neo4j'),
        neo4j_password=os.getenv('NEO4J_PASSWORD'),
        verbose=True
    )

    result = hybrid_rag.query(question)

    print("\n" + "-" * 80)
    print("RESULT:")
    print("-" * 80)
    print(f"Method: {result['method']}")

    if result.get('cypher_filter'):
        print(f"\nCypher Filter:\n{result['cypher_filter']}")

    print(f"\nAnswer:\n{result['answer']}")


def test_no_filter():
    """Cypher 필터 없이 순수 GraphRAG 테스트"""
    print("\n" + "=" * 80)
    print("TEST 2: GraphRAG without Cypher Filter")
    print("=" * 80)

    question = "Raft consensus 에러가 왜 발생했나요?"

    print(f"\nQuestion: {question}")
    print("\nExpected: Cypher 필터 없이 순수 의미 검색")

    hybrid_rag = HybridGraphRAG(
        neo4j_uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        neo4j_username=os.getenv('NEO4J_USERNAME', 'neo4j'),
        neo4j_password=os.getenv('NEO4J_PASSWORD'),
        verbose=True
    )

    result = hybrid_rag.query(question)

    print("\n" + "-" * 80)
    print("RESULT:")
    print("-" * 80)
    print(f"Method: {result['method']}")

    if result.get('cypher_filter'):
        print(f"\nCypher Filter:\n{result['cypher_filter']}")
    else:
        print("\nNo Cypher Filter (expected)")

    print(f"\nAnswer:\n{result['answer']}")


def test_manual_filter():
    """수동 Cypher 필터 테스트"""
    print("\n" + "=" * 80)
    print("TEST 3: Manual Cypher Filter")
    print("=" * 80)

    question = "이 에러들의 패턴을 분석해줘"
    manual_filter = """
    MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel {level: 'ERROR'})
    WHERE event.timestamp >= datetime('2025-11-05T00:00:00')
      AND event.timestamp <= datetime('2025-11-05T23:59:59')
    """

    print(f"\nQuestion: {question}")
    print(f"\nManual Cypher Filter:\n{manual_filter}")

    hybrid_rag = HybridGraphRAG(
        neo4j_uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        neo4j_username=os.getenv('NEO4J_USERNAME', 'neo4j'),
        neo4j_password=os.getenv('NEO4J_PASSWORD'),
        verbose=True
    )

    answer = hybrid_rag.query_with_manual_filter(
        question=question,
        cypher_filter=manual_filter
    )

    print("\n" + "-" * 80)
    print("RESULT:")
    print("-" * 80)
    print(f"Answer:\n{answer}")


def test_unified_search_hybrid():
    """Unified Search의 hybrid 모드 테스트"""
    print("\n" + "=" * 80)
    print("TEST 4: Unified Search with Hybrid Mode")
    print("=" * 80)

    from core.unified_search import UnifiedSearch

    question = "서버 server1에서 발생한 connection error를 분석해줘"

    print(f"\nQuestion: {question}")

    unified = UnifiedSearch(
        neo4j_uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        neo4j_username=os.getenv('NEO4J_USERNAME', 'neo4j'),
        neo4j_password=os.getenv('NEO4J_PASSWORD'),
        verbose=True
    )

    # Hybrid 모드로 검색
    result = unified.search(question, method="hybrid")

    print("\n" + "-" * 80)
    print("RESULT:")
    print("-" * 80)
    print(f"Method: {result['method']}")

    if result.get('cypher_filter'):
        print(f"\nCypher Filter:\n{result['cypher_filter']}")

    print(f"\nAnswer:\n{result['answer']}")


def main():
    """모든 테스트 실행"""
    print("\n" + "=" * 80)
    print("HYBRIDGRAPHRAG TEST SUITE")
    print("=" * 80)
    print("\nTesting Text2Cypher + GraphRAG integration")

    # Neo4j 연결 확인
    if not os.getenv('NEO4J_PASSWORD'):
        print("\n[ERROR] NEO4J_PASSWORD not set in .env file")
        return

    if not os.getenv('OPENAI_API_KEY'):
        print("\n[ERROR] OPENAI_API_KEY not set in .env file")
        return

    try:
        # Test 1: 기본 하이브리드 검색
        test_basic_hybrid()

        # Test 2: Cypher 필터 없이
        test_no_filter()

        # Test 3: 수동 필터
        test_manual_filter()

        # Test 4: Unified Search의 hybrid 모드
        test_unified_search_hybrid()

        print("\n" + "=" * 80)
        print("ALL TESTS COMPLETED!")
        print("=" * 80)

    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Test HybridGraphRAG')
    parser.add_argument('--test', type=int, choices=[1, 2, 3, 4],
                       help='Run specific test (1-4)')

    args = parser.parse_args()

    if args.test:
        # 특정 테스트만 실행
        tests = {
            1: test_basic_hybrid,
            2: test_no_filter,
            3: test_manual_filter,
            4: test_unified_search_hybrid
        }
        tests[args.test]()
    else:
        # 모든 테스트 실행
        main()
