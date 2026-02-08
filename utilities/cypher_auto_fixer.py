"""
Cypher 쿼리 자동 수정 도구 (Auto-fixer)

유사도 기반으로 잘못된 Cypher 쿼리를 자동으로 수정합니다.
"""

import re
from typing import Set, Optional, Tuple, List
from difflib import get_close_matches


class CypherAutoFixer:
    """Cypher 쿼리 자동 수정기"""

    def __init__(
        self,
        valid_node_labels: Set[str],
        valid_relationship_types: Set[str],
        similarity_threshold: float = 0.7
    ):
        """
        Args:
            valid_node_labels: 유효한 노드 레이블 집합
            valid_relationship_types: 유효한 관계 타입 집합
            similarity_threshold: 유사도 임계값 (0.0~1.0, 기본 0.7)
        """
        self.valid_node_labels = valid_node_labels
        self.valid_relationship_types = valid_relationship_types
        self.similarity_threshold = similarity_threshold

        # 자주 발생하는 오류 패턴 (수동 매핑)
        self.common_label_mistakes = {
            'LogEvnet': 'LogEvent',
            'LogEvet': 'LogEvent',
            'LogClass': 'LogClass',  # 정확하므로 그대로
        }

        self.common_rel_mistakes = {
            'HAS_LOG_LEVEL': 'HAS_LEVEL',
            'IN_DATABASE': 'BELONGS_TO',
            'LOGGED_BY_CLASS': 'LOGGED_BY',
            'FROM_SRV': 'FROM_SERVER',
        }

    def fix_query(self, cypher_query: str) -> Tuple[str, List[str]]:
        """
        Cypher 쿼리 자동 수정

        Args:
            cypher_query: 원본 쿼리

        Returns:
            (fixed_query, changes): 수정된 쿼리와 변경 사항 목록
        """
        fixed_query = cypher_query
        changes = []

        # 1. 노드 레이블 수정
        fixed_query, label_changes = self._fix_node_labels(fixed_query)
        changes.extend(label_changes)

        # 2. 관계 타입 수정
        fixed_query, rel_changes = self._fix_relationship_types(fixed_query)
        changes.extend(rel_changes)

        return fixed_query, changes

    def _fix_node_labels(self, query: str) -> Tuple[str, List[str]]:
        """노드 레이블 자동 수정"""
        fixed_query = query
        changes = []

        # 쿼리에서 노드 레이블 추출
        # 패턴: (변수:Label) 또는 (:Label)
        pattern = r'\(([a-zA-Z0-9_]*):([a-zA-Z0-9_]+)\)'
        matches = re.finditer(pattern, query)

        replacements = {}  # {old_label: new_label}

        for match in matches:
            var_name = match.group(1)
            label = match.group(2)

            if label not in self.valid_node_labels:
                # 수정 시도
                fixed_label = self._find_best_match(
                    label,
                    self.valid_node_labels,
                    self.common_label_mistakes
                )

                if fixed_label:
                    replacements[label] = fixed_label
                    changes.append(f"Node label: {label} -> {fixed_label}")

        # 실제 교체 수행
        for old_label, new_label in replacements.items():
            # 정확한 레이블만 교체 (단어 경계 사용)
            fixed_query = re.sub(
                rf'\(([a-zA-Z0-9_]*):({old_label})\b',
                rf'(\1:{new_label}',
                fixed_query
            )

        return fixed_query, changes

    def _fix_relationship_types(self, query: str) -> Tuple[str, List[str]]:
        """관계 타입 자동 수정"""
        fixed_query = query
        changes = []

        # 쿼리에서 관계 타입 추출
        # 패턴: -[:REL_TYPE]-> 또는 <-[:REL_TYPE]-
        pattern = r'-\[:([a-zA-Z0-9_]+)\]-'
        matches = re.finditer(pattern, query)

        replacements = {}

        for match in matches:
            rel_type = match.group(1)

            if rel_type not in self.valid_relationship_types:
                # 수정 시도
                fixed_rel = self._find_best_match(
                    rel_type,
                    self.valid_relationship_types,
                    self.common_rel_mistakes
                )

                if fixed_rel:
                    replacements[rel_type] = fixed_rel
                    changes.append(f"Relationship: {rel_type} -> {fixed_rel}")

        # 실제 교체 수행
        for old_rel, new_rel in replacements.items():
            fixed_query = re.sub(
                rf'-\[:({old_rel})\]-',
                rf'-[:{new_rel}]-',
                fixed_query
            )

        return fixed_query, changes

    def _find_best_match(
        self,
        wrong_name: str,
        valid_options: Set[str],
        common_mistakes: dict
    ) -> Optional[str]:
        """
        가장 적합한 수정안 찾기

        Args:
            wrong_name: 잘못된 이름
            valid_options: 유효한 옵션들
            common_mistakes: 자주 발생하는 오류 매핑

        Returns:
            수정된 이름 또는 None
        """
        # 1. 수동 매핑에서 먼저 확인
        if wrong_name in common_mistakes:
            return common_mistakes[wrong_name]

        # 2. 유사도 기반 매칭
        matches = get_close_matches(
            wrong_name,
            valid_options,
            n=1,
            cutoff=self.similarity_threshold
        )

        if matches:
            return matches[0]

        # 3. 대소문자만 다른 경우
        for option in valid_options:
            if wrong_name.lower() == option.lower():
                return option

        return None


# 사용 예제
if __name__ == "__main__":
    # Auto-fixer 생성
    valid_labels = {'LogEvent', 'LogLevel', 'Database', 'LogClass', 'Server'}
    valid_rels = {'HAS_LEVEL', 'BELONGS_TO', 'LOGGED_BY', 'FROM_SERVER', 'NEXT'}

    fixer = CypherAutoFixer(valid_labels, valid_rels, similarity_threshold=0.6)

    # 테스트 쿼리들
    test_queries = [
        # 오타 1: LogEvnet (n과 e 위치 바뀜)
        """
        MATCH (event:LogEvnet)-[:HAS_LEVEL]->(level:LogLevel)
        RETURN COUNT(event)
        """,

        # 오타 2: 잘못된 관계명
        """
        MATCH (event:LogEvent)-[:HAS_LOG_LEVEL]->(level:LogLevel)
        RETURN event.message
        """,

        # 복합 오류
        """
        MATCH (event:LogEvnet)-[:LOGGED_BY_CLASS]->(lc:LogClass)
        WHERE event.timestamp > datetime('2025-11-05')
        RETURN event
        """,

        # 유사한 이름
        """
        MATCH (event:LogEvent)-[:FROM_SRV]->(srv:Server)
        RETURN srv.name
        """,
    ]

    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*80}")
        print(f"Test Query {i}")
        print(f"{'='*80}")
        print("\n[Original Query]")
        print(query.strip())

        fixed_query, changes = fixer.fix_query(query)

        if changes:
            print("\n[Changes Applied]")
            for change in changes:
                print(f"  -> {change}")

            print("\n[Fixed Query]")
            print(fixed_query.strip())
        else:
            print("\n-> No changes needed (query is valid)")
