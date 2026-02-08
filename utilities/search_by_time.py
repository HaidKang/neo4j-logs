"""
시간 기반 검색 예제
Neo4j 그래프 데이터베이스를 사용하여 시간 범위로 로그를 검색하는 프로그램
"""

import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from core.neo4j_graph_schema import Neo4jGraphStore


def parse_datetime(datetime_str: str) -> str:
    """
    다양한 형식의 날짜/시간 문자열을 파싱

    지원 형식:
    - 2025-11-05 14:30:00
    - 2025-11-05T14:30:00
    - 2025-11-05 (시간 생략 시 00:00:00)
    """
    try:
        # ISO 형식 시도
        if 'T' in datetime_str:
            return datetime_str
        # 날짜만 있는 경우
        if len(datetime_str) == 10:
            return f"{datetime_str} 00:00:00"
        return datetime_str
    except Exception as e:
        raise ValueError(f"Invalid datetime format: {datetime_str}. Expected format: YYYY-MM-DD HH:MM:SS")


def print_time_search_results(results: List[Dict], start_time: str, end_time: str):
    """검색 결과 출력"""
    print("\n" + "=" * 80)
    print(f"Time-based Search Results")
    print(f"Time Range: {start_time} ~ {end_time}")
    print("=" * 80)

    if not results:
        print("\nNo results found.")
        return

    print(f"\nFound {len(results)} results:\n")

    for i, result in enumerate(results, 1):
        print(f"\n[Result {i}]")
        print("-" * 80)

        # 로그 정보
        print(f"Timestamp: {result.get('timestamp', 'N/A')}")
        print(f"Log Level: {result.get('log_level', 'N/A')}")
        print(f"Server: {result.get('server', 'N/A')}")
        print(f"Database: {result.get('database', 'N/A')}")
        print(f"Class: {result.get('log_class', 'N/A')}")

        # 메시지
        message = result.get('message', '')
        if len(message) > 200:
            print(f"Message: {message[:200]}...")
        else:
            print(f"Message: {message}")

    print("\n" + "=" * 80)


def search_by_time_range(
    neo4j_store: Neo4jGraphStore,
    start_time: str,
    end_time: str,
    log_level: Optional[str] = None,
    server: Optional[str] = None,
    database: Optional[str] = None,
    log_class: Optional[str] = None,
    limit: int = 100
) -> List[Dict]:
    """
    시간 범위로 로그 검색

    Args:
        neo4j_store: Neo4jGraphStore 인스턴스
        start_time: 시작 시간 (YYYY-MM-DD HH:MM:SS)
        end_time: 종료 시간 (YYYY-MM-DD HH:MM:SS)
        log_level: 로그 레벨 필터 (옵션)
        server: 서버 필터 (옵션)
        database: 데이터베이스 필터 (옵션)
        log_class: 로그 클래스 필터 (옵션)
        limit: 최대 결과 수
    """
    # Cypher 쿼리 작성
    query = """
    MATCH (event:LogEvent)
    WHERE event.timestamp >= $start_time
      AND event.timestamp <= $end_time
    """

    params = {
        'start_time': start_time,
        'end_time': end_time,
        'limit': limit
    }

    # 옵션 필터 추가
    if log_level:
        query += " AND event.log_level = $log_level"
        params['log_level'] = log_level

    if server:
        query += " AND event.server = $server"
        params['server'] = server

    if database:
        query += " AND event.database = $database"
        params['database'] = database

    if log_class:
        query += " AND event.log_class = $log_class"
        params['log_class'] = log_class

    # 결과 반환
    query += """
    RETURN event.id AS id,
           event.timestamp AS timestamp,
           event.log_level AS log_level,
           event.server AS server,
           event.database AS database,
           event.log_class AS log_class,
           event.message AS message
    ORDER BY event.timestamp ASC
    LIMIT $limit
    """

    # 쿼리 실행
    with neo4j_store.driver.session(database=neo4j_store.database) as session:
        result = session.run(query, params)
        records = []
        for record in result:
            records.append({
                'id': record['id'],
                'timestamp': record['timestamp'],
                'log_level': record['log_level'],
                'server': record['server'],
                'database': record['database'],
                'log_class': record['log_class'],
                'message': record['message']
            })

    return records


def search_recent_logs(
    neo4j_store: Neo4jGraphStore,
    hours: int = 1,
    log_level: Optional[str] = None,
    server: Optional[str] = None,
    limit: int = 100
) -> List[Dict]:
    """
    최근 N시간 이내의 로그 검색

    Args:
        neo4j_store: Neo4jGraphStore 인스턴스
        hours: 최근 몇 시간 이내 (기본값: 1시간)
        log_level: 로그 레벨 필터
        server: 서버 필터
        limit: 최대 결과 수
    """
    query = """
    MATCH (event:LogEvent)
    WHERE event.timestamp >= datetime() - duration({hours: $hours})
    """

    params = {
        'hours': hours,
        'limit': limit
    }

    if log_level:
        query += " AND event.log_level = $log_level"
        params['log_level'] = log_level

    if server:
        query += " AND event.server = $server"
        params['server'] = server

    query += """
    RETURN event.id AS id,
           event.timestamp AS timestamp,
           event.log_level AS log_level,
           event.server AS server,
           event.database AS database,
           event.log_class AS log_class,
           event.message AS message
    ORDER BY event.timestamp DESC
    LIMIT $limit
    """

    with neo4j_store.driver.session(database=neo4j_store.database) as session:
        result = session.run(query, params)
        records = []
        for record in result:
            records.append({
                'id': record['id'],
                'timestamp': record['timestamp'],
                'log_level': record['log_level'],
                'server': record['server'],
                'database': record['database'],
                'log_class': record['log_class'],
                'message': record['message']
            })

    return records


def get_time_statistics(
    neo4j_store: Neo4jGraphStore,
    start_time: str,
    end_time: str
) -> Dict:
    """
    시간 범위 내 로그 통계

    Args:
        neo4j_store: Neo4jGraphStore 인스턴스
        start_time: 시작 시간
        end_time: 종료 시간
    """
    query = """
    MATCH (event:LogEvent)
    WHERE event.timestamp >= $start_time
      AND event.timestamp <= $end_time
    WITH event
    RETURN
        count(event) AS total_logs,
        collect(DISTINCT event.log_level) AS log_levels,
        collect(DISTINCT event.server) AS servers,
        collect(DISTINCT event.database) AS databases
    """

    params = {
        'start_time': start_time,
        'end_time': end_time
    }

    with neo4j_store.driver.session(database=neo4j_store.database) as session:
        result = session.run(query, params)
        record = result.single()
        if record:
            return {
                'total_logs': record['total_logs'],
                'log_levels': record['log_levels'],
                'servers': record['servers'],
                'databases': record['databases']
            }
    return {}


def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(
        description='Time-based Log Search Examples'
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
        '--neo4j-database',
        default=None,
        help='Neo4j database name (default: server default)'
    )

    # 검색 모드 선택
    search_mode = parser.add_mutually_exclusive_group(required=True)

    search_mode.add_argument(
        '--time-range',
        nargs=2,
        metavar=('START', 'END'),
        help='Search by time range (format: "YYYY-MM-DD HH:MM:SS" "YYYY-MM-DD HH:MM:SS")'
    )

    search_mode.add_argument(
        '--recent-hours',
        type=int,
        metavar='HOURS',
        help='Search recent N hours'
    )

    # 필터 옵션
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
        '--log-class',
        help='Filter by log class'
    )

    parser.add_argument(
        '--limit',
        type=int,
        default=100,
        help='Maximum number of results (default: 100)'
    )

    parser.add_argument(
        '--show-stats',
        action='store_true',
        help='Show statistics for the time range'
    )

    args = parser.parse_args()

    print("=" * 80)
    print("Time-based Log Search")
    print("=" * 80)
    print(f"Neo4j URI: {args.neo4j_uri}")
    print(f"Neo4j Database: {args.neo4j_database or '(default)'}")
    print("=" * 80)

    # Neo4j 연결
    print("\nConnecting to Neo4j...")
    try:
        neo4j_store = Neo4jGraphStore(
            uri=args.neo4j_uri,
            user=args.neo4j_user,
            password=args.neo4j_password,
            database=args.neo4j_database
        )
        print("[OK] Connected to Neo4j")

        # 통계 확인
        stats = neo4j_store.get_statistics()
        print(f"\n=== Database Statistics ===")
        print(f"Log Events: {stats['log_events']}")
        print(f"Databases: {stats['databases']}")
        print(f"Log Levels: {stats['log_levels']}")

    except Exception as e:
        print(f"[FAIL] Failed to connect to Neo4j: {e}")
        return

    # 검색 실행
    results = []

    if args.time_range:
        # 시간 범위 검색
        start_time = parse_datetime(args.time_range[0])
        end_time = parse_datetime(args.time_range[1])

        print(f"\n[Search Mode] Time Range Search")
        print(f"Start: {start_time}")
        print(f"End: {end_time}")

        if args.log_level:
            print(f"Log Level Filter: {args.log_level}")
        if args.server:
            print(f"Server Filter: {args.server}")
        if args.database:
            print(f"Database Filter: {args.database}")
        if args.log_class:
            print(f"Log Class Filter: {args.log_class}")

        # 통계 출력 (옵션)
        if args.show_stats:
            print("\nGathering statistics...")
            time_stats = get_time_statistics(neo4j_store, start_time, end_time)
            print(f"\n=== Time Range Statistics ===")
            print(f"Total Logs: {time_stats.get('total_logs', 0)}")
            print(f"Log Levels: {', '.join(time_stats.get('log_levels', []))}")
            print(f"Servers: {', '.join(time_stats.get('servers', []))}")
            print(f"Databases: {', '.join(time_stats.get('databases', []))}")

        results = search_by_time_range(
            neo4j_store=neo4j_store,
            start_time=start_time,
            end_time=end_time,
            log_level=args.log_level,
            server=args.server,
            database=args.database,
            log_class=args.log_class,
            limit=args.limit
        )

        print_time_search_results(results, start_time, end_time)

    elif args.recent_hours:
        # 최근 N시간 검색
        print(f"\n[Search Mode] Recent {args.recent_hours} hour(s)")

        if args.log_level:
            print(f"Log Level Filter: {args.log_level}")
        if args.server:
            print(f"Server Filter: {args.server}")

        results = search_recent_logs(
            neo4j_store=neo4j_store,
            hours=args.recent_hours,
            log_level=args.log_level,
            server=args.server,
            limit=args.limit
        )

        print_time_search_results(
            results,
            f"Last {args.recent_hours} hour(s)",
            "Now"
        )

    neo4j_store.close()

    print("\n" + "=" * 80)
    print("Search completed!")
    print(f"Total results: {len(results)}")
    print("=" * 80)

    # 사용 예제
    print("\nExample Usage:")
    print("1. Search by time range:")
    print('   python search_by_time.py --neo4j-password YOUR_PASSWORD \\')
    print('       --time-range "2025-11-05 14:00:00" "2025-11-05 15:00:00"')
    print("\n2. Search with filters:")
    print('   python search_by_time.py --neo4j-password YOUR_PASSWORD \\')
    print('       --time-range "2025-11-05 00:00:00" "2025-11-05 23:59:59" \\')
    print('       --log-level ERROR --server DB01')
    print("\n3. Search recent logs:")
    print('   python search_by_time.py --neo4j-password YOUR_PASSWORD \\')
    print('       --recent-hours 24 --log-level WARN')
    print("\n4. Show statistics:")
    print('   python search_by_time.py --neo4j-password YOUR_PASSWORD \\')
    print('       --time-range "2025-11-05" "2025-11-06" --show-stats')
    print("=" * 80)


if __name__ == '__main__':
    main()
