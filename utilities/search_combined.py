"""
통합 검색 예제 - 시간 기반 + 유사도 기반 검색 조합
실제 로그 분석 시나리오에서 두 검색 방법을 함께 사용하는 예제
"""

import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from core.vector_db_integration import ChromaVectorStore, HybridSearch
from core.neo4j_graph_schema import Neo4jGraphStore


def print_separator(char="=", length=80):
    """구분선 출력"""
    print(char * length)


def print_results(results: List[Dict], title: str):
    """검색 결과 출력"""
    print(f"\n{title}")
    print_separator("-")

    if not results:
        print("No results found.")
        return

    print(f"Found {len(results)} results:\n")

    for i, result in enumerate(results, 1):
        print(f"[{i}]")

        # 유사도 점수 (있는 경우)
        if 'similarity' in result:
            print(f"  Similarity: {result['similarity']:.4f}")
        elif 'distance' in result:
            print(f"  Distance: {result['distance']:.4f}")

        # 기본 정보
        print(f"  Timestamp: {result.get('timestamp', 'N/A')}")
        print(f"  Level: {result.get('log_level', 'N/A')}")
        print(f"  Server: {result.get('server', 'N/A')}")
        print(f"  Database: {result.get('database', 'N/A')}")

        # 메시지
        message = result.get('message', '')
        if len(message) > 150:
            print(f"  Message: {message[:150]}...")
        else:
            print(f"  Message: {message}")
        print()


def scenario_1_error_investigation(
    neo4j_store: Neo4jGraphStore,
    chroma_store: ChromaVectorStore,
    error_time: str,
    time_window_minutes: int = 30
):
    """
    시나리오 1: 특정 시간에 발생한 에러 조사

    1. 시간 범위 검색으로 에러 전후 로그 수집
    2. 유사도 검색으로 비슷한 에러 패턴 찾기

    Args:
        error_time: 에러 발생 시간 (YYYY-MM-DD HH:MM:SS)
        time_window_minutes: 전후 검색 범위 (분)
    """
    print_separator()
    print("SCENARIO 1: Error Investigation")
    print_separator()
    print(f"Error Time: {error_time}")
    print(f"Time Window: ±{time_window_minutes} minutes")
    print_separator()

    # Step 1: 시간 기반 검색 - 에러 전후 로그 수집
    print("\n[Step 1] Time-based search for context")

    # 시간 범위 계산
    error_dt = datetime.strptime(error_time, "%Y-%m-%d %H:%M:%S")
    start_time = (error_dt - timedelta(minutes=time_window_minutes)).strftime("%Y-%m-%d %H:%M:%S")
    end_time = (error_dt + timedelta(minutes=time_window_minutes)).strftime("%Y-%m-%d %H:%M:%S")

    # Neo4j 쿼리
    query = """
    MATCH (event:LogEvent)
    WHERE event.timestamp >= $start_time
      AND event.timestamp <= $end_time
      AND event.log_level IN ['ERROR', 'WARN']
    RETURN event.id AS id,
           event.timestamp AS timestamp,
           event.log_level AS log_level,
           event.server AS server,
           event.database AS database,
           event.log_class AS log_class,
           event.message AS message
    ORDER BY event.timestamp ASC
    LIMIT 20
    """

    with neo4j_store.driver.session(database=neo4j_store.database) as session:
        result = session.run(query, {
            'start_time': start_time,
            'end_time': end_time
        })
        time_results = [dict(record) for record in result]

    print_results(time_results, f"Errors/Warnings between {start_time} and {end_time}")

    # Step 2: 유사도 검색 - 비슷한 에러 패턴 찾기
    if time_results:
        print("\n[Step 2] Similarity search for similar error patterns")

        # 첫 번째 에러의 메시지를 쿼리로 사용
        first_error = time_results[0]
        query_message = first_error['message'][:200]  # 메시지 일부 사용

        print(f"Query: '{query_message[:80]}...'")

        hybrid = HybridSearch(neo4j_store, chroma_store)
        similar_results = hybrid.search_by_semantic_and_filter(
            query=query_message,
            log_level='ERROR',
            n_results=5
        )

        print_results(similar_results, "Similar error patterns in the entire log")

    return time_results


def scenario_2_pattern_analysis_in_timeframe(
    neo4j_store: Neo4jGraphStore,
    chroma_store: ChromaVectorStore,
    keyword: str,
    start_time: str,
    end_time: str,
    server: Optional[str] = None
):
    """
    시나리오 2: 특정 시간대의 패턴 분석

    1. 유사도 검색으로 관련 로그 찾기
    2. 시간 필터로 특정 기간으로 제한

    Args:
        keyword: 검색할 키워드 (예: "connection timeout", "memory")
        start_time: 시작 시간
        end_time: 종료 시간
        server: 서버 필터 (옵션)
    """
    print_separator()
    print("SCENARIO 2: Pattern Analysis in Timeframe")
    print_separator()
    print(f"Keyword: '{keyword}'")
    print(f"Time Range: {start_time} ~ {end_time}")
    if server:
        print(f"Server: {server}")
    print_separator()

    # Step 1: 유사도 검색으로 관련 로그 찾기
    print("\n[Step 1] Semantic search for related logs")

    # ChromaDB 검색 (서버 필터 포함)
    filters = {}
    if server:
        filters['server'] = server

    semantic_results = chroma_store.search(
        query_text=keyword,
        n_results=50,  # 많은 결과 수집
        where=filters if filters else None
    )

    # Step 2: 시간 필터 적용
    print("\n[Step 2] Applying time filter")

    # 시간 범위 내 결과만 필터링
    filtered_results = []
    for result in semantic_results:
        timestamp = result.get('timestamp', '')
        if start_time <= timestamp <= end_time:
            filtered_results.append(result)

    print_results(filtered_results[:10], f"Logs matching '{keyword}' in time range")

    # Step 3: 시간대별 분포 분석
    print("\n[Step 3] Time distribution analysis")

    if filtered_results:
        # 시간대별 카운트
        hourly_counts = {}
        for result in filtered_results:
            timestamp = result.get('timestamp', '')
            if timestamp:
                hour = timestamp[:13]  # YYYY-MM-DD HH까지만
                hourly_counts[hour] = hourly_counts.get(hour, 0) + 1

        print("\nHourly distribution:")
        for hour in sorted(hourly_counts.keys()):
            print(f"  {hour}: {'█' * hourly_counts[hour]} ({hourly_counts[hour]})")

    return filtered_results


def scenario_3_cross_server_correlation(
    neo4j_store: Neo4jGraphStore,
    chroma_store: ChromaVectorStore,
    query: str,
    time_range_hours: int = 24
):
    """
    시나리오 3: 서버 간 연관 문제 분석

    1. 유사도 검색으로 문제 패턴 찾기
    2. 서버별 시간대 분석

    Args:
        query: 검색 쿼리
        time_range_hours: 최근 N시간 이내
    """
    print_separator()
    print("SCENARIO 3: Cross-Server Correlation Analysis")
    print_separator()
    print(f"Query: '{query}'")
    print(f"Time Range: Last {time_range_hours} hours")
    print_separator()

    # Step 1: 최근 N시간 내 유사 로그 검색
    print("\n[Step 1] Searching for similar logs across all servers")

    # 최근 N시간 계산
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=time_range_hours)

    # 하이브리드 검색
    hybrid = HybridSearch(neo4j_store, chroma_store)
    results = hybrid.search_by_semantic_and_filter(
        query=query,
        n_results=30
    )

    # 시간 필터 적용
    start_str = start_time.strftime("%Y-%m-%d %H:%M:%S")
    filtered_results = [r for r in results if r.get('timestamp', '') >= start_str]

    print_results(filtered_results[:10], f"Similar logs in last {time_range_hours} hours")

    # Step 2: 서버별 분석
    print("\n[Step 2] Server-wise analysis")

    server_stats = {}
    for result in filtered_results:
        server = result.get('server', 'UNKNOWN')
        if server not in server_stats:
            server_stats[server] = {
                'count': 0,
                'levels': {},
                'databases': set()
            }

        server_stats[server]['count'] += 1
        level = result.get('log_level', 'UNKNOWN')
        server_stats[server]['levels'][level] = server_stats[server]['levels'].get(level, 0) + 1

        db = result.get('database')
        if db:
            server_stats[server]['databases'].add(db)

    print("\nServer Statistics:")
    for server in sorted(server_stats.keys()):
        stats = server_stats[server]
        print(f"\n  {server}:")
        print(f"    Total Logs: {stats['count']}")
        print(f"    Log Levels: {dict(stats['levels'])}")
        print(f"    Databases: {len(stats['databases'])}")

    return filtered_results


def scenario_4_progressive_search(
    neo4j_store: Neo4jGraphStore,
    chroma_store: ChromaVectorStore,
    initial_query: str,
    time_start: str,
    time_end: str
):
    """
    시나리오 4: 점진적 검색 (Progressive Search)

    1. 유사도 검색으로 초기 결과 찾기
    2. 가장 관련성 높은 결과의 시간대 주변 검색
    3. 시간순 전후 맥락 파악

    Args:
        initial_query: 초기 검색 쿼리
        time_start: 검색 시작 시간
        time_end: 검색 종료 시간
    """
    print_separator()
    print("SCENARIO 4: Progressive Search (Context Expansion)")
    print_separator()
    print(f"Initial Query: '{initial_query}'")
    print(f"Time Range: {time_start} ~ {time_end}")
    print_separator()

    # Step 1: 초기 유사도 검색
    print("\n[Step 1] Initial semantic search")

    hybrid = HybridSearch(neo4j_store, chroma_store)
    initial_results = hybrid.search_by_semantic_and_filter(
        query=initial_query,
        n_results=5
    )

    # 시간 필터 적용
    filtered_initial = [r for r in initial_results
                       if time_start <= r.get('timestamp', '') <= time_end]

    print_results(filtered_initial, "Initial search results")

    if not filtered_initial:
        print("\nNo results found in the specified time range.")
        return []

    # Step 2: 가장 관련성 높은 결과 선택
    print("\n[Step 2] Expanding context around most relevant result")

    best_match = filtered_initial[0]
    best_time = best_match.get('timestamp')
    best_server = best_match.get('server')

    print(f"Best match timestamp: {best_time}")
    print(f"Server: {best_server}")

    # Step 3: 해당 시간 전후 ±5분 검색
    print("\n[Step 3] Time-based context search (±5 minutes)")

    best_dt = datetime.strptime(best_time, "%Y-%m-%d %H:%M:%S.%f%z")
    context_start = (best_dt - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
    context_end = (best_dt + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")

    query = """
    MATCH (event:LogEvent)
    WHERE event.timestamp >= $start_time
      AND event.timestamp <= $end_time
      AND event.server = $server
    RETURN event.id AS id,
           event.timestamp AS timestamp,
           event.log_level AS log_level,
           event.server AS server,
           event.database AS database,
           event.log_class AS log_class,
           event.message AS message
    ORDER BY event.timestamp ASC
    LIMIT 20
    """

    with neo4j_store.driver.session(database=neo4j_store.database) as session:
        result = session.run(query, {
            'start_time': context_start,
            'end_time': context_end,
            'server': best_server
        })
        context_results = [dict(record) for record in result]

    print_results(context_results, f"Context logs around {best_time}")

    return context_results


def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(
        description='Combined Search Examples (Time + Similarity)'
    )

    # 연결 정보
    parser.add_argument(
        '--neo4j-uri',
        default='bolt://localhost:7687',
        help='Neo4j server URI'
    )

    parser.add_argument(
        '--neo4j-user',
        default='neo4j',
        help='Neo4j username'
    )

    parser.add_argument(
        '--neo4j-password',
        required=True,
        help='Neo4j password'
    )

    parser.add_argument(
        '--neo4j-database',
        default=None,
        help='Neo4j database name'
    )

    parser.add_argument(
        '--chroma-path',
        default='./chroma_db',
        help='ChromaDB storage path'
    )

    # 시나리오 선택
    parser.add_argument(
        '--scenario',
        type=int,
        choices=[1, 2, 3, 4],
        required=True,
        help='Search scenario (1-4)'
    )

    # 공통 파라미터
    parser.add_argument(
        '--query',
        help='Search query or keyword'
    )

    parser.add_argument(
        '--start-time',
        help='Start time (YYYY-MM-DD HH:MM:SS)'
    )

    parser.add_argument(
        '--end-time',
        help='End time (YYYY-MM-DD HH:MM:SS)'
    )

    parser.add_argument(
        '--server',
        help='Server filter (e.g., DB01, DB02)'
    )

    # 시나리오별 파라미터
    parser.add_argument(
        '--error-time',
        help='Error occurrence time (for scenario 1)'
    )

    parser.add_argument(
        '--time-window',
        type=int,
        default=30,
        help='Time window in minutes (for scenario 1, default: 30)'
    )

    parser.add_argument(
        '--time-range-hours',
        type=int,
        default=24,
        help='Time range in hours (for scenario 3, default: 24)'
    )

    args = parser.parse_args()

    print_separator()
    print("Combined Search System")
    print_separator()

    # ChromaDB 연결
    print("\nConnecting to ChromaDB...")
    try:
        chroma_store = ChromaVectorStore(persist_directory=args.chroma_path)
        stats = chroma_store.get_statistics()
        print(f"[OK] ChromaDB connected ({stats['total_documents']} documents)")
    except Exception as e:
        print(f"[FAIL] ChromaDB connection failed: {e}")
        return

    # Neo4j 연결
    print("Connecting to Neo4j...")
    try:
        neo4j_store = Neo4jGraphStore(
            uri=args.neo4j_uri,
            user=args.neo4j_user,
            password=args.neo4j_password,
            database=args.neo4j_database
        )
        print("[OK] Neo4j connected")
    except Exception as e:
        print(f"[FAIL] Neo4j connection failed: {e}")
        return

    # 시나리오 실행
    try:
        if args.scenario == 1:
            # 에러 조사
            if not args.error_time:
                print("[ERROR] --error-time is required for scenario 1")
                return

            scenario_1_error_investigation(
                neo4j_store=neo4j_store,
                chroma_store=chroma_store,
                error_time=args.error_time,
                time_window_minutes=args.time_window
            )

        elif args.scenario == 2:
            # 시간대별 패턴 분석
            if not all([args.query, args.start_time, args.end_time]):
                print("[ERROR] --query, --start-time, --end-time are required for scenario 2")
                return

            scenario_2_pattern_analysis_in_timeframe(
                neo4j_store=neo4j_store,
                chroma_store=chroma_store,
                keyword=args.query,
                start_time=args.start_time,
                end_time=args.end_time,
                server=args.server
            )

        elif args.scenario == 3:
            # 서버 간 연관 분석
            if not args.query:
                print("[ERROR] --query is required for scenario 3")
                return

            scenario_3_cross_server_correlation(
                neo4j_store=neo4j_store,
                chroma_store=chroma_store,
                query=args.query,
                time_range_hours=args.time_range_hours
            )

        elif args.scenario == 4:
            # 점진적 검색
            if not all([args.query, args.start_time, args.end_time]):
                print("[ERROR] --query, --start-time, --end-time are required for scenario 4")
                return

            scenario_4_progressive_search(
                neo4j_store=neo4j_store,
                chroma_store=chroma_store,
                initial_query=args.query,
                time_start=args.start_time,
                time_end=args.end_time
            )

    except Exception as e:
        print(f"\n[ERROR] Scenario execution failed: {e}")
        import traceback
        traceback.print_exc()

    finally:
        neo4j_store.close()

    print_separator()
    print("Search completed!")
    print_separator()

    # 사용 예제
    print("\nUsage Examples:")
    print("\n1. Scenario 1 - Error Investigation:")
    print('   python search_combined.py --scenario 1 \\')
    print('       --neo4j-password YOUR_PASSWORD \\')
    print('       --error-time "2025-11-05 14:30:00" \\')
    print('       --time-window 30')

    print("\n2. Scenario 2 - Pattern Analysis in Timeframe:")
    print('   python search_combined.py --scenario 2 \\')
    print('       --neo4j-password YOUR_PASSWORD \\')
    print('       --query "connection timeout" \\')
    print('       --start-time "2025-11-05 00:00:00" \\')
    print('       --end-time "2025-11-05 23:59:59" \\')
    print('       --server DB01')

    print("\n3. Scenario 3 - Cross-Server Correlation:")
    print('   python search_combined.py --scenario 3 \\')
    print('       --neo4j-password YOUR_PASSWORD \\')
    print('       --query "memory pressure" \\')
    print('       --time-range-hours 24')

    print("\n4. Scenario 4 - Progressive Search:")
    print('   python search_combined.py --scenario 4 \\')
    print('       --neo4j-password YOUR_PASSWORD \\')
    print('       --query "Raft consensus" \\')
    print('       --start-time "2025-11-05 00:00:00" \\')
    print('       --end-time "2025-11-05 23:59:59"')
    print_separator()


if __name__ == '__main__':
    main()
