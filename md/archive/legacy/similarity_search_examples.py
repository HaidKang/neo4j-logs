"""
Similarity Search 사용 예제
ChromaDB를 사용한 의미 기반 로그 검색
"""

from vector_db_integration import ChromaVectorStore, HybridSearch
from neo4j_graph_schema import Neo4jGraphStore
from typing import List, Dict
import json


class LogSimilaritySearcher:
    """로그 유사도 검색 클래스"""

    def __init__(
        self,
        chroma_path: str = "./chroma_db",
        neo4j_uri: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_password: str = "neo4j.123456",
        neo4j_database: str = "neo4j"
    ):
        """
        초기화

        Args:
            chroma_path: ChromaDB 저장 경로
            neo4j_uri: Neo4j URI
            neo4j_user: Neo4j 사용자
            neo4j_password: Neo4j 비밀번호
            neo4j_database: Neo4j 데이터베이스 이름
        """
        print("Initializing Log Similarity Searcher...")

        # ChromaDB 연결
        self.chroma_store = ChromaVectorStore(persist_directory=chroma_path)

        # Neo4j 연결
        self.neo4j_store = Neo4jGraphStore(
            uri=neo4j_uri,
            user=neo4j_user,
            password=neo4j_password,
            database=neo4j_database
        )

        # 하이브리드 검색
        self.hybrid = HybridSearch(self.neo4j_store, self.chroma_store)

        print("[OK] Initialized")

    def close(self):
        """연결 종료"""
        self.neo4j_store.close()


    # ========================================================================
    # 1. 기본 의미 검색 (ChromaDB만 사용)
    # ========================================================================

    def search_by_meaning(
        self,
        query: str,
        n_results: int = 10
    ) -> List[Dict]:
        """
        의미 기반 검색 (가장 기본)

        Args:
            query: 검색 쿼리 (자연어)
            n_results: 결과 개수

        Returns:
            검색 결과 리스트
        """
        print(f"\n[Search] Query: '{query}'")

        results = self.chroma_store.search(
            query=query,
            n_results=n_results
        )

        print(f"[OK] Found {len(results)} results")
        return results


    # ========================================================================
    # 2. 필터링된 의미 검색
    # ========================================================================

    def search_by_meaning_with_filters(
        self,
        query: str,
        log_level: str = None,
        database: str = None,
        log_class: str = None,
        n_results: int = 10
    ) -> List[Dict]:
        """
        필터 + 의미 검색

        Args:
            query: 검색 쿼리
            log_level: 로그 레벨 필터 (INFO, WARN, ERROR)
            database: 데이터베이스 필터
            log_class: 로그 클래스 필터
            n_results: 결과 개수

        Returns:
            검색 결과 리스트
        """
        print(f"\n[Filtered Search] Query: '{query}'")

        # 필터 생성
        filters = {}
        if log_level:
            filters['log_level'] = log_level
            print(f"  Filter: log_level = {log_level}")
        if database:
            filters['database'] = database
            print(f"  Filter: database = {database}")
        if log_class:
            filters['log_class'] = log_class
            print(f"  Filter: log_class = {log_class}")

        results = self.chroma_store.search(
            query=query,
            n_results=n_results,
            filters=filters if filters else None
        )

        print(f"[OK] Found {len(results)} results")
        return results


    # ========================================================================
    # 3. 하이브리드 검색 (의미 + Neo4j 컨텍스트)
    # ========================================================================

    def search_with_graph_context(
        self,
        query: str,
        log_level: str = None,
        database: str = None,
        n_results: int = 10
    ) -> List[Dict]:
        """
        의미 검색 + Neo4j 그래프 컨텍스트

        Args:
            query: 검색 쿼리
            log_level: 로그 레벨 필터
            database: 데이터베이스 필터
            n_results: 결과 개수

        Returns:
            검색 결과 (Neo4j 정보 포함)
        """
        print(f"\n[Hybrid Search] Query: '{query}'")

        results = self.hybrid.search_by_semantic_and_filter(
            query=query,
            log_level=log_level,
            database=database,
            n_results=n_results
        )

        print(f"[OK] Found {len(results)} results with graph context")
        return results


    # ========================================================================
    # 4. 특정 로그와 유사한 로그 찾기
    # ========================================================================

    def find_similar_to_log(
        self,
        log_id: str,
        n_results: int = 5
    ) -> List[Dict]:
        """
        특정 로그와 유사한 로그 찾기

        Args:
            log_id: Neo4j 로그 ID
            n_results: 결과 개수

        Returns:
            유사한 로그 리스트
        """
        print(f"\n[Similar Logs] Finding logs similar to: {log_id}")

        results = self.hybrid.find_similar_logs_in_context(
            log_id=log_id,
            n_results=n_results
        )

        print(f"[OK] Found {len(results)} similar logs")
        return results


    # ========================================================================
    # 5. 에러 패턴 찾기
    # ========================================================================

    def find_error_patterns(
        self,
        error_description: str,
        n_results: int = 10
    ) -> List[Dict]:
        """
        에러 설명으로 유사한 에러 로그 찾기

        Args:
            error_description: 에러 설명 (자연어)
            n_results: 결과 개수

        Returns:
            유사한 에러 로그
        """
        print(f"\n[Error Pattern Search] Description: '{error_description}'")

        # ERROR 또는 WARN 레벨만 검색
        results = self.search_by_meaning_with_filters(
            query=error_description,
            log_level='ERROR',  # 또는 'WARN'
            n_results=n_results
        )

        return results


    # ========================================================================
    # 6. 키워드 조합 검색
    # ========================================================================

    def search_by_keywords(
        self,
        keywords: List[str],
        n_results: int = 10
    ) -> List[Dict]:
        """
        여러 키워드로 검색

        Args:
            keywords: 키워드 리스트
            n_results: 결과 개수

        Returns:
            검색 결과
        """
        query = " ".join(keywords)
        print(f"\n[Keyword Search] Keywords: {keywords}")
        print(f"  Combined query: '{query}'")

        results = self.chroma_store.search(
            query=query,
            n_results=n_results
        )

        print(f"[OK] Found {len(results)} results")
        return results


    # ========================================================================
    # 7. 데이터베이스별 이상 패턴 찾기
    # ========================================================================

    def find_anomalies_by_database(
        self,
        database: str,
        anomaly_description: str,
        n_results: int = 10
    ) -> List[Dict]:
        """
        특정 데이터베이스에서 이상 패턴 찾기

        Args:
            database: 데이터베이스 이름
            anomaly_description: 이상 패턴 설명
            n_results: 결과 개수

        Returns:
            검색 결과
        """
        print(f"\n[Anomaly Search] Database: {database}")
        print(f"  Pattern: '{anomaly_description}'")

        results = self.search_by_meaning_with_filters(
            query=anomaly_description,
            database=database,
            n_results=n_results
        )

        return results


    # ========================================================================
    # 결과 출력 헬퍼
    # ========================================================================

    def print_results(self, results: List[Dict], show_full_message: bool = False):
        """
        검색 결과를 보기 좋게 출력

        Args:
            results: 검색 결과
            show_full_message: 전체 메시지 표시 여부
        """
        if not results:
            print("No results found.")
            return

        print(f"\n{'='*80}")
        print(f"Search Results ({len(results)} found)")
        print(f"{'='*80}")

        for i, result in enumerate(results, 1):
            print(f"\n[{i}]")

            # 유사도 점수
            if 'similarity' in result:
                print(f"  Similarity: {result['similarity']:.4f}")
            elif 'distance' in result:
                # Distance를 similarity로 변환 (거리가 작을수록 유사)
                similarity = 1 - result['distance']
                print(f"  Similarity: {similarity:.4f}")

            # Neo4j ID
            if 'neo4j_id' in result:
                print(f"  Neo4j ID: {result['neo4j_id']}")

            # 메타데이터
            if 'metadata' in result:
                meta = result['metadata']
                if meta.get('timestamp'):
                    print(f"  Timestamp: {meta['timestamp']}")
                if meta.get('log_level'):
                    print(f"  Level: {meta['log_level']}")
                if meta.get('log_class'):
                    print(f"  Class: {meta['log_class']}")
                if meta.get('database'):
                    print(f"  Database: {meta['database']}")

            # 메시지
            if 'message' in result:
                msg = result['message']
            elif 'document' in result:
                msg = result['document']
            else:
                msg = "No message"

            if show_full_message:
                print(f"  Message:\n    {msg}")
            else:
                print(f"  Message: {msg[:100]}...")


def main():
    """사용 예제"""

    print("="*80)
    print("Similarity Search Examples")
    print("="*80)

    # 초기화
    searcher = LogSimilaritySearcher(
        chroma_path="./chroma_db",
        neo4j_uri="bolt://localhost:7687",
        neo4j_user="neo4j",
        neo4j_password="neo4j.123456",
        neo4j_database="neo4j"
    )

    try:
        # ========================================================================
        # 예제 1: 기본 의미 검색
        # ========================================================================
        print("\n" + "="*80)
        print("Example 1: Basic Semantic Search")
        print("="*80)

        results = searcher.search_by_meaning(
            query="Raft log pruning operation",
            n_results=5
        )
        searcher.print_results(results)


        # ========================================================================
        # 예제 2: 필터링된 검색
        # ========================================================================
        print("\n" + "="*80)
        print("Example 2: Filtered Semantic Search")
        print("="*80)

        results = searcher.search_by_meaning_with_filters(
            query="database operation",
            log_level="INFO",
            n_results=5
        )
        searcher.print_results(results)


        # ========================================================================
        # 예제 3: 하이브리드 검색 (의미 + 그래프)
        # ========================================================================
        print("\n" + "="*80)
        print("Example 3: Hybrid Search (Semantic + Graph)")
        print("="*80)

        results = searcher.search_with_graph_context(
            query="log pruning",
            log_level="INFO",
            n_results=3
        )
        searcher.print_results(results)


        # ========================================================================
        # 예제 4: 키워드 조합 검색
        # ========================================================================
        print("\n" + "="*80)
        print("Example 4: Multi-keyword Search")
        print("="*80)

        results = searcher.search_by_keywords(
            keywords=["raft", "log", "pruned"],
            n_results=5
        )
        searcher.print_results(results)


        # ========================================================================
        # 예제 5: 특정 로그와 유사한 로그 찾기
        # ========================================================================
        print("\n" + "="*80)
        print("Example 5: Find Similar Logs")
        print("="*80)

        # 첫 번째 검색 결과의 ID 사용
        if results and len(results) > 0:
            first_log_id = results[0].get('neo4j_id')
            if first_log_id:
                similar = searcher.find_similar_to_log(
                    log_id=first_log_id,
                    n_results=3
                )
                searcher.print_results(similar)


        # ========================================================================
        # 예제 6: 에러 패턴 찾기
        # ========================================================================
        print("\n" + "="*80)
        print("Example 6: Find Error Patterns")
        print("="*80)

        # WARN 로그 검색 (샘플 데이터에 WARN이 있음)
        results = searcher.search_by_meaning_with_filters(
            query="disconnected client",
            log_level="WARN",
            n_results=5
        )
        searcher.print_results(results)


        # ========================================================================
        # 예제 7: 특정 데이터베이스의 이상 패턴
        # ========================================================================
        print("\n" + "="*80)
        print("Example 7: Database-specific Anomaly Search")
        print("="*80)

        results = searcher.find_anomalies_by_database(
            database="system",
            anomaly_description="connection problem",
            n_results=5
        )
        searcher.print_results(results)


    finally:
        searcher.close()
        print("\n" + "="*80)
        print("Examples completed!")
        print("="*80)


if __name__ == '__main__':
    main()
