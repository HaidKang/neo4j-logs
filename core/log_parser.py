"""
Neo4j Debug Log Parser
로그 파일을 파싱하여 구조화된 필드와 비구조화된 메시지를 분리하는 모듈
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class LogEntry:
    """파싱된 로그 엔트리"""
    timestamp: Optional[datetime]
    log_level: Optional[str]
    log_class: Optional[str]
    database: Optional[str]
    database_id: Optional[str]
    server: Optional[str]  # 로그 파일 이름에서 추출한 서버 정보 (예: DB01, DB02)
    message: str
    raw_line: str
    is_structured: bool

    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'log_level': self.log_level,
            'log_class': self.log_class,
            'database': self.database,
            'database_id': self.database_id,
            'server': self.server,
            'message': self.message,
            'is_structured': self.is_structured
        }


class Neo4jLogParser:
    """Neo4j Debug Log Parser"""

    # 구조화된 로그 라인 패턴
    # 예: 2025-10-17 19:37:18.240+0000 INFO  [o.n.k.i.t.l.p.LogPruningImpl] [eglxspace20250428/406ca1f5] No log version pruned.
    STRUCTURED_PATTERN = re.compile(
        r'^(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3}\+\d{4})\s+'
        r'(?P<level>INFO|WARN|ERROR|DEBUG|TRACE)\s+'
        r'\[(?P<class>[^\]]+)\]'
        r'(?:\s+\[(?P<database>[^/\]]+)(?:/(?P<db_id>[^\]]+))?\])?'
        r'\s*(?P<message>.*)'
    )

    # 타임스탬프만 있는 패턴 (멀티라인 로그의 시작)
    TIMESTAMP_PATTERN = re.compile(
        r'^(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d{3}\+\d{4})\s+'
        r'(?P<level>INFO|WARN|ERROR|DEBUG|TRACE)\s+'
        r'\[(?P<class>[^\]]+)\]'
    )

    # 서버 이름 추출 패턴 (파일명에서 DB01, DB02 등 추출)
    SERVER_PATTERN = re.compile(r'(DB\d+)', re.IGNORECASE)

    def __init__(self):
        self.entries: List[LogEntry] = []
        self.current_multiline_entry: Optional[LogEntry] = None
        self.current_server: Optional[str] = None  # 현재 파싱 중인 파일의 서버 정보

    def parse_line(self, line: str) -> Optional[LogEntry]:
        """
        단일 로그 라인을 파싱

        Args:
            line: 로그 라인

        Returns:
            LogEntry 객체 또는 None (멀티라인 로그의 경우)
        """
        line = line.rstrip('\n')

        # 빈 라인 처리
        if not line.strip():
            if self.current_multiline_entry:
                self.current_multiline_entry.message += '\n'
            return None

        # 구조화된 로그 매칭 시도
        match = self.STRUCTURED_PATTERN.match(line)

        if match:
            # 이전 멀티라인 엔트리가 있으면 종료
            previous_entry = None
            if self.current_multiline_entry:
                previous_entry = self.current_multiline_entry
                self.current_multiline_entry = None

            # 새로운 로그 엔트리 생성
            timestamp_str = match.group('timestamp')
            timestamp = self._parse_timestamp(timestamp_str)

            entry = LogEntry(
                timestamp=timestamp,
                log_level=match.group('level'),
                log_class=match.group('class'),
                database=match.group('database'),
                database_id=match.group('db_id'),
                server=self.current_server,
                message=match.group('message').strip(),
                raw_line=line,
                is_structured=True
            )

            self.entries.append(entry)

            # 이전 멀티라인 엔트리 반환
            if previous_entry:
                return previous_entry

            return None  # 다음 라인에서 멀티라인인지 확인

        else:
            # 구조화되지 않은 라인 - 멀티라인 메시지의 일부
            if self.current_multiline_entry is None and len(self.entries) > 0:
                # 마지막 엔트리를 멀티라인 엔트리로 전환
                self.current_multiline_entry = self.entries[-1]

            if self.current_multiline_entry:
                # 멀티라인 메시지에 추가
                self.current_multiline_entry.message += '\n' + line
                self.current_multiline_entry.raw_line += '\n' + line
            else:
                # 첫 번째 라인이 비구조화된 경우 - 독립적인 엔트리로 처리
                entry = LogEntry(
                    timestamp=None,
                    log_level=None,
                    log_class=None,
                    database=None,
                    database_id=None,
                    server=self.current_server,
                    message=line,
                    raw_line=line,
                    is_structured=False
                )
                self.entries.append(entry)

            return None

    def parse_file(self, file_path: str) -> List[LogEntry]:
        """
        로그 파일 전체를 파싱

        Args:
            file_path: 로그 파일 경로

        Returns:
            LogEntry 객체 리스트
        """
        self.entries = []
        self.current_multiline_entry = None

        # 파일 이름에서 서버 정보 추출
        self.current_server = self._extract_server_from_filename(file_path)

        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                self.parse_line(line)

        # 마지막 멀티라인 엔트리 처리
        if self.current_multiline_entry:
            self.current_multiline_entry = None

        return self.entries

    def _extract_server_from_filename(self, file_path: str) -> Optional[str]:
        """
        파일 경로에서 서버 이름 추출 (예: DB01, DB02, DB03)

        Args:
            file_path: 로그 파일 경로

        Returns:
            서버 이름 (예: DB01) 또는 None
        """
        import os
        filename = os.path.basename(file_path)
        match = self.SERVER_PATTERN.search(filename)
        if match:
            return match.group(1).upper()  # DB01, DB02 등을 대문자로 통일
        return None

    def _parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """
        타임스탬프 문자열을 datetime 객체로 변환

        Args:
            timestamp_str: 타임스탬프 문자열 (예: 2025-10-17 19:37:18.240+0000)

        Returns:
            datetime 객체
        """
        try:
            # 형식: 2025-10-17 19:37:18.240+0000
            return datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S.%f%z')
        except ValueError:
            try:
                # 밀리초 없는 형식
                return datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S%z')
            except ValueError:
                return None

    def get_structured_entries(self) -> List[LogEntry]:
        """구조화된 로그 엔트리만 반환"""
        return [entry for entry in self.entries if entry.is_structured]

    def get_unstructured_entries(self) -> List[LogEntry]:
        """비구조화된 로그 엔트리만 반환"""
        return [entry for entry in self.entries if not entry.is_structured]

    def get_entries_by_level(self, level: str) -> List[LogEntry]:
        """특정 로그 레벨의 엔트리만 반환"""
        return [entry for entry in self.entries if entry.log_level == level]

    def get_entries_by_database(self, database: str) -> List[LogEntry]:
        """특정 데이터베이스의 엔트리만 반환"""
        return [entry for entry in self.entries if entry.database == database]

    def get_entries_by_server(self, server: str) -> List[LogEntry]:
        """특정 서버의 엔트리만 반환"""
        return [entry for entry in self.entries if entry.server == server]

    def get_statistics(self) -> Dict:
        """로그 통계 정보 반환"""
        total = len(self.entries)
        structured = len(self.get_structured_entries())

        level_counts = {}
        database_counts = {}
        server_counts = {}
        class_counts = {}

        for entry in self.entries:
            if entry.log_level:
                level_counts[entry.log_level] = level_counts.get(entry.log_level, 0) + 1
            if entry.database:
                database_counts[entry.database] = database_counts.get(entry.database, 0) + 1
            if entry.server:
                server_counts[entry.server] = server_counts.get(entry.server, 0) + 1
            if entry.log_class:
                class_counts[entry.log_class] = class_counts.get(entry.log_class, 0) + 1

        return {
            'total_entries': total,
            'structured_entries': structured,
            'unstructured_entries': total - structured,
            'level_distribution': level_counts,
            'database_distribution': database_counts,
            'server_distribution': server_counts,
            'top_classes': sorted(class_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        }


def main():
    """테스트용 메인 함수"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python log_parser.py <log_file_path>")
        sys.exit(1)

    log_file = sys.argv[1]

    print(f"Parsing log file: {log_file}")
    parser = Neo4jLogParser()
    entries = parser.parse_file(log_file)

    print(f"\nTotal entries: {len(entries)}")

    # 통계 출력
    stats = parser.get_statistics()
    print(f"\n=== Statistics ===")
    print(f"Structured: {stats['structured_entries']}")
    print(f"Unstructured: {stats['unstructured_entries']}")
    print(f"\nLog Level Distribution:")
    for level, count in stats['level_distribution'].items():
        print(f"  {level}: {count}")

    if stats['server_distribution']:
        print(f"\nServer Distribution:")
        for server, count in stats['server_distribution'].items():
            print(f"  {server}: {count}")

    print(f"\nTop 10 Classes:")
    for cls, count in stats['top_classes']:
        print(f"  {cls}: {count}")

    # 샘플 엔트리 출력
    print(f"\n=== Sample Entries ===")
    for i, entry in enumerate(entries[:5]):
        print(f"\nEntry {i+1}:")
        print(f"  Server: {entry.server}")
        print(f"  Timestamp: {entry.timestamp}")
        print(f"  Level: {entry.log_level}")
        print(f"  Class: {entry.log_class}")
        print(f"  Database: {entry.database}/{entry.database_id}")
        print(f"  Message: {entry.message[:1000]}...")


if __name__ == '__main__':
    main()
