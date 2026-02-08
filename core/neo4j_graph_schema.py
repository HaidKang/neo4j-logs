"""
Neo4j Graph Schema for Log Analysis
로그 데이터를 Neo4j 그래프 데이터베이스에 저장하기 위한 스키마 정의
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from neo4j import GraphDatabase, Driver
from .log_parser import LogEntry


@dataclass
class GraphSchema:
    """
    Neo4j 그래프 스키마 정의

    노드 타입:
    - LogEvent: 개별 로그 이벤트
    - LogClass: 로그를 생성한 클래스/컴포넌트
    - Database: Neo4j 데이터베이스
    - LogLevel: 로그 레벨 (INFO, WARN, ERROR, etc.)
    - Server: 서버 (DB01, DB02, DB03, etc.)

    관계 타입:
    - LOGGED_BY: LogEvent -> LogClass
    - BELONGS_TO: LogEvent -> Database
    - HAS_LEVEL: LogEvent -> LogLevel
    - FROM_SERVER: LogEvent -> Server
    - NEXT: LogEvent -> LogEvent (시간순 연결)
    - SIMILAR_TO: LogEvent -> LogEvent (유사한 메시지)

    참고:
    - LogEvent 노드에 log_level 속성은 제거하고 HAS_LEVEL 관계를 통해서만 접근
    - 이를 통해 데이터 정규화 및 로그 레벨별 집계 쿼리 효율성 향상
    """

    NODE_TYPES = ['LogEvent', 'LogClass', 'Database', 'LogLevel', 'Server']
    RELATIONSHIP_TYPES = ['LOGGED_BY', 'BELONGS_TO', 'HAS_LEVEL', 'FROM_SERVER', 'NEXT', 'SIMILAR_TO']


class Neo4jGraphStore:
    """Neo4j 그래프 데이터베이스 저장소"""

    def __init__(self, uri: str, user: str, password: str, database: str = None):
        """
        Neo4j 연결 초기화

        Args:
            uri: Neo4j 서버 URI (예: bolt://localhost:7687)
            user: 사용자명
            password: 비밀번호
            database: 데이터베이스 이름 (기본값: None - 서버 기본 데이터베이스 사용)
        """
        self.driver: Driver = GraphDatabase.driver(uri, auth=(user, password))
        self.database = database
        self._create_constraints()
        self._create_indexes()

    def close(self):
        """데이터베이스 연결 종료"""
        self.driver.close()

    def _create_constraints(self):
        """유니크 제약조건 생성"""
        with self.driver.session() as session:
            # LogEvent 노드는 timestamp + log_class + database 조합으로 유니크
            session.run(
                "CREATE CONSTRAINT log_event_id IF NOT EXISTS "
                "FOR (e:LogEvent) REQUIRE e.id IS UNIQUE"
            )

            # LogClass 노드는 name으로 유니크
            session.run(
                "CREATE CONSTRAINT log_class_name IF NOT EXISTS "
                "FOR (c:LogClass) REQUIRE c.name IS UNIQUE"
            )

            # Database 노드는 name으로 유니크
            session.run(
                "CREATE CONSTRAINT database_name IF NOT EXISTS "
                "FOR (d:Database) REQUIRE d.name IS UNIQUE"
            )

            # LogLevel 노드는 level로 유니크
            session.run(
                "CREATE CONSTRAINT log_level_name IF NOT EXISTS "
                "FOR (l:LogLevel) REQUIRE l.level IS UNIQUE"
            )

            # Server 노드는 name으로 유니크
            session.run(
                "CREATE CONSTRAINT server_name IF NOT EXISTS "
                "FOR (s:Server) REQUIRE s.name IS UNIQUE"
            )

    def _create_indexes(self):
        """인덱스 생성"""
        with self.driver.session() as session:
            # 타임스탬프 인덱스
            session.run(
                "CREATE INDEX log_event_timestamp IF NOT EXISTS "
                "FOR (e:LogEvent) ON (e.timestamp)"
            )

            # 서버 이름 인덱스 (빠른 서버별 필터링)
            session.run(
                "CREATE INDEX log_event_server IF NOT EXISTS "
                "FOR (e:LogEvent) ON (e.server)"
            )

            # 전문 검색 인덱스 (메시지 검색용)
            try:
                session.run(
                    "CREATE FULLTEXT INDEX log_message_fulltext IF NOT EXISTS "
                    "FOR (e:LogEvent) ON EACH [e.message]"
                )
            except Exception:
                # Neo4j 버전에 따라 전문 검색 인덱스 생성이 실패할 수 있음
                pass

    def insert_log_entry(self, entry: LogEntry, log_id: str) -> str:
        """
        단일 로그 엔트리를 그래프에 저장

        Args:
            entry: LogEntry 객체
            log_id: 로그 이벤트 고유 ID

        Returns:
            생성된 LogEvent 노드의 ID
        """
        with self.driver.session() as session:
            result = session.run(
                """
                // LogEvent 노드 생성 (log_level 속성 제거, server 속성 추가)
                MERGE (event:LogEvent {id: $log_id})
                SET event.timestamp = datetime($timestamp),
                    event.server = $server,
                    event.message = $message,
                    event.raw_line = $raw_line,
                    event.is_structured = $is_structured

                // LogLevel 노드 생성 및 연결
                WITH event
                WHERE $log_level IS NOT NULL
                MERGE (level:LogLevel {level: $log_level})
                MERGE (event)-[:HAS_LEVEL]->(level)

                // LogClass 노드 생성 및 연결
                WITH event
                WHERE $log_class IS NOT NULL
                MERGE (class:LogClass {name: $log_class})
                MERGE (event)-[:LOGGED_BY]->(class)

                // Database 노드 생성 및 연결
                WITH event
                WHERE $database IS NOT NULL
                MERGE (db:Database {name: $database})
                SET db.database_id = $database_id
                MERGE (event)-[:BELONGS_TO]->(db)

                // Server 노드 생성 및 연결
                WITH event
                WHERE $server IS NOT NULL
                MERGE (srv:Server {name: $server})
                MERGE (event)-[:FROM_SERVER]->(srv)

                RETURN event.id AS event_id
                """,
                log_id=log_id,
                timestamp=entry.timestamp.isoformat() if entry.timestamp else None,
                log_level=entry.log_level,
                log_class=entry.log_class,
                database=entry.database,
                database_id=entry.database_id,
                server=entry.server,
                message=entry.message,
                raw_line=entry.raw_line,
                is_structured=entry.is_structured
            )

            record = result.single()
            return record['event_id'] if record else log_id

    def insert_log_entries_batch(self, entries: List[tuple], batch_size: int = 1000):
        """
        배치 모드로 여러 로그 엔트리를 저장

        Args:
            entries: (log_id, LogEntry) 튜플 리스트
            batch_size: 배치 크기
        """
        with self.driver.session() as session:
            for i in range(0, len(entries), batch_size):
                batch = entries[i:i + batch_size]

                # 데이터 준비
                params = []
                for log_id, entry in batch:
                    params.append({
                        'log_id': log_id,
                        'timestamp': entry.timestamp.isoformat() if entry.timestamp else None,
                        'log_level': entry.log_level,
                        'log_class': entry.log_class,
                        'database': entry.database,
                        'database_id': entry.database_id,
                        'server': entry.server,
                        'message': entry.message,
                        'raw_line': entry.raw_line,
                        'is_structured': entry.is_structured
                    })

                # 배치 실행
                session.run(
                    """
                    UNWIND $params AS param
                    MERGE (event:LogEvent {id: param.log_id})
                    SET event.timestamp = datetime(param.timestamp),
                        event.server = param.server,
                        event.message = param.message,
                        event.raw_line = param.raw_line,
                        event.is_structured = param.is_structured

                    // LogLevel 노드 생성 및 연결
                    WITH event, param
                    WHERE param.log_level IS NOT NULL
                    MERGE (level:LogLevel {level: param.log_level})
                    MERGE (event)-[:HAS_LEVEL]->(level)

                    // LogClass 노드 생성 및 연결
                    WITH event, param
                    WHERE param.log_class IS NOT NULL
                    MERGE (class:LogClass {name: param.log_class})
                    MERGE (event)-[:LOGGED_BY]->(class)

                    // Database 노드 생성 및 연결
                    WITH event, param
                    WHERE param.database IS NOT NULL
                    MERGE (db:Database {name: param.database})
                    SET db.database_id = param.database_id
                    MERGE (event)-[:BELONGS_TO]->(db)

                    // Server 노드 생성 및 연결
                    WITH event, param
                    WHERE param.server IS NOT NULL
                    MERGE (srv:Server {name: param.server})
                    MERGE (event)-[:FROM_SERVER]->(srv)
                    """,
                    params=params
                )

                print(f"Inserted batch {i // batch_size + 1}: {len(batch)} entries")

    def create_temporal_links(self):
        """
        시간순으로 LogEvent 노드들을 NEXT 관계로 연결
        """
        with self.driver.session() as session:
            session.run(
                """
                MATCH (e1:LogEvent)
                WHERE e1.timestamp IS NOT NULL
                WITH e1
                ORDER BY e1.timestamp
                WITH collect(e1) AS events
                UNWIND range(0, size(events)-2) AS idx
                WITH events[idx] AS current, events[idx+1] AS next
                MERGE (current)-[:NEXT]->(next)
                """
            )
            print("Created temporal links between log events")

    def query_logs_by_database(self, database: str, limit: int = 10) -> List[Dict]:
        """
        특정 데이터베이스의 로그 조회

        Args:
            database: 데이터베이스 이름
            limit: 결과 개수 제한

        Returns:
            로그 이벤트 리스트
        """
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database {name: $database})
                OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
                OPTIONAL MATCH (event)-[:FROM_SERVER]->(srv:Server)
                RETURN event.id AS id,
                       event.timestamp AS timestamp,
                       level.level AS log_level,
                       event.server AS server,
                       srv.name AS server_node,
                       event.message AS message
                ORDER BY event.timestamp DESC
                LIMIT $limit
                """,
                database=database,
                limit=limit
            )

            return [dict(record) for record in result]

    def query_logs_by_level(self, level: str, limit: int = 10) -> List[Dict]:
        """
        특정 로그 레벨의 로그 조회

        Args:
            level: 로그 레벨 (INFO, WARN, ERROR, etc.)
            limit: 결과 개수 제한

        Returns:
            로그 이벤트 리스트
        """
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel {level: $level})
                OPTIONAL MATCH (event)-[:FROM_SERVER]->(srv:Server)
                RETURN event.id AS id,
                       event.timestamp AS timestamp,
                       level.level AS log_level,
                       event.server AS server,
                       srv.name AS server_node,
                       event.message AS message
                ORDER BY event.timestamp DESC
                LIMIT $limit
                """,
                level=level,
                limit=limit
            )

            return [dict(record) for record in result]

    def query_logs_by_class(self, class_name: str, limit: int = 10) -> List[Dict]:
        """
        특정 클래스의 로그 조회

        Args:
            class_name: 로그 클래스 이름
            limit: 결과 개수 제한

        Returns:
            로그 이벤트 리스트
        """
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (event:LogEvent)-[:LOGGED_BY]->(class:LogClass {name: $class_name})
                OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
                OPTIONAL MATCH (event)-[:FROM_SERVER]->(srv:Server)
                RETURN event.id AS id,
                       event.timestamp AS timestamp,
                       level.level AS log_level,
                       event.server AS server,
                       srv.name AS server_node,
                       event.message AS message
                ORDER BY event.timestamp DESC
                LIMIT $limit
                """,
                class_name=class_name,
                limit=limit
            )

            return [dict(record) for record in result]

    def query_logs_by_server(self, server: str, limit: int = 10) -> List[Dict]:
        """
        특정 서버의 로그 조회

        Args:
            server: 서버 이름 (예: DB01, DB02)
            limit: 결과 개수 제한

        Returns:
            로그 이벤트 리스트
        """
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (event:LogEvent)-[:FROM_SERVER]->(srv:Server {name: $server})
                OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
                OPTIONAL MATCH (event)-[:BELONGS_TO]->(db:Database)
                RETURN event.id AS id,
                       event.timestamp AS timestamp,
                       level.level AS log_level,
                       srv.name AS server,
                       db.name AS database,
                       event.message AS message
                ORDER BY event.timestamp DESC
                LIMIT $limit
                """,
                server=server,
                limit=limit
            )

            return [dict(record) for record in result]

    def get_statistics(self) -> Dict:
        """
        그래프 통계 정보 조회

        Returns:
            통계 정보 딕셔너리
        """
        with self.driver.session() as session:
            # 노드 수 카운트
            result = session.run(
                """
                MATCH (e:LogEvent) RETURN count(e) AS log_events
                """
            )
            log_events = result.single()['log_events']

            result = session.run(
                """
                MATCH (c:LogClass) RETURN count(c) AS log_classes
                """
            )
            log_classes = result.single()['log_classes']

            result = session.run(
                """
                MATCH (d:Database) RETURN count(d) AS databases
                """
            )
            databases = result.single()['databases']

            result = session.run(
                """
                MATCH (l:LogLevel) RETURN count(l) AS log_levels
                """
            )
            log_levels = result.single()['log_levels']

            result = session.run(
                """
                MATCH (s:Server) RETURN count(s) AS servers
                """
            )
            servers = result.single()['servers']

            # 관계 수 카운트
            result = session.run(
                """
                MATCH ()-[r]->() RETURN count(r) AS relationships
                """
            )
            relationships = result.single()['relationships']

            return {
                'log_events': log_events,
                'log_classes': log_classes,
                'databases': databases,
                'log_levels': log_levels,
                'servers': servers,
                'relationships': relationships
            }

    def clear_all(self):
        """모든 데이터 삭제 (테스트용)"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Cleared all data from Neo4j")


def main():
    """테스트용 메인 함수"""
    from log_parser import Neo4jLogParser
    import hashlib

    # Neo4j 연결
    store = Neo4jGraphStore(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="your_password"
    )

    try:
        # 로그 파싱
        parser = Neo4jLogParser()
        entries = parser.parse_file("logs/debug_20251019_DB01.log")

        print(f"Parsed {len(entries)} log entries")

        # 데이터 저장
        data = []
        for i, entry in enumerate(entries):
            # 고유 ID 생성
            log_id = hashlib.md5(
                f"{entry.timestamp}_{entry.log_class}_{i}".encode()
            ).hexdigest()
            data.append((log_id, entry))

        print(f"Inserting {len(data)} entries into Neo4j...")
        store.insert_log_entries_batch(data, batch_size=1000)

        # 시간순 링크 생성
        print("Creating temporal links...")
        store.create_temporal_links()

        # 통계 출력
        stats = store.get_statistics()
        print("\n=== Neo4j Graph Statistics ===")
        print(f"Log Events: {stats['log_events']}")
        print(f"Log Classes: {stats['log_classes']}")
        print(f"Databases: {stats['databases']}")
        print(f"Log Levels: {stats['log_levels']}")
        print(f"Relationships: {stats['relationships']}")

    finally:
        store.close()


if __name__ == '__main__':
    main()
