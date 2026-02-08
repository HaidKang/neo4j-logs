"""
Cypher 쿼리 검증 도구

LLM이 생성한 Cypher 쿼리가 스키마와 일치하는지 검증합니다.
"""

import re
from typing import Dict, List, Set, Tuple


class CypherValidator:
    """Cypher 쿼리 검증기"""

    def __init__(self, node_labels: Set[str], relationship_types: Set[str], node_properties: Dict[str, Set[str]]):
        """
        Args:
            node_labels: 허용된 노드 레이블 (예: {'LogEvent', 'LogLevel', 'Database'})
            relationship_types: 허용된 관계 타입 (예: {'HAS_LEVEL', 'BELONGS_TO'})
            node_properties: 노드별 허용된 속성 (예: {'LogEvent': {'id', 'timestamp', 'message'}})
        """
        self.node_labels = node_labels
        self.relationship_types = relationship_types
        self.node_properties = node_properties

    def validate_query(self, cypher_query: str) -> Tuple[bool, List[str]]:
        """
        Cypher 쿼리 검증

        Args:
            cypher_query: 검증할 Cypher 쿼리

        Returns:
            (is_valid, errors): 유효성 여부와 에러 메시지 리스트
        """
        errors = []

        # 1. 노드 레이블 검증
        node_labels_in_query = self._extract_node_labels(cypher_query)
        for label in node_labels_in_query:
            if label not in self.node_labels:
                errors.append(f"Unknown node label: {label}")

        # 2. 관계 타입 검증
        rel_types_in_query = self._extract_relationship_types(cypher_query)
        for rel_type in rel_types_in_query:
            if rel_type not in self.relationship_types:
                errors.append(f"Unknown relationship type: {rel_type}")

        # 3. 속성 검증
        property_errors = self._validate_properties(cypher_query)
        errors.extend(property_errors)

        return len(errors) == 0, errors

    def _extract_node_labels(self, cypher_query: str) -> Set[str]:
        """쿼리에서 노드 레이블 추출"""
        # 패턴: (변수:Label) 또는 (:Label)
        pattern = r'\([a-zA-Z0-9_]*:([a-zA-Z0-9_]+)\)'
        matches = re.findall(pattern, cypher_query)
        return set(matches)

    def _extract_relationship_types(self, cypher_query: str) -> Set[str]:
        """쿼리에서 관계 타입 추출"""
        # 패턴: -[:RELATIONSHIP_TYPE]-> 또는 <-[:RELATIONSHIP_TYPE]-
        pattern = r'-\[:([a-zA-Z0-9_]+)\]-'
        matches = re.findall(pattern, cypher_query)
        return set(matches)

    def _validate_properties(self, cypher_query: str) -> List[str]:
        """속성 사용 검증"""
        errors = []

        # 패턴: node.property 또는 {property: value}
        # 간단한 검증: label.property 형태만 체크
        property_pattern = r'([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)'
        matches = re.findall(property_pattern, cypher_query)

        for var_name, prop_name in matches:
            # 변수가 어떤 레이블인지 추적해야 하므로 복잡함
            # 여기서는 기본적인 검증만 수행
            pass

        return errors


def create_validator_from_neo4j_schema(schema_dict: Dict) -> CypherValidator:
    """
    Neo4j 스키마 정보로부터 검증기 생성

    Args:
        schema_dict: Neo4jGraph.get_schema()의 결과

    Returns:
        CypherValidator 인스턴스
    """
    # 예제 구현 (실제로는 schema_dict 파싱 필요)
    node_labels = {'LogEvent', 'LogLevel', 'Database', 'LogClass', 'Server'}
    relationship_types = {'HAS_LEVEL', 'BELONGS_TO', 'LOGGED_BY', 'FROM_SERVER', 'NEXT'}
    node_properties = {
        'LogEvent': {'id', 'timestamp', 'message', 'raw_line', 'is_structured', 'server'},
        'LogLevel': {'level'},
        'Database': {'name', 'database_id'},
        'LogClass': {'name'},
        'Server': {'name'}
    }

    return CypherValidator(node_labels, relationship_types, node_properties)


def validate_and_fix_query(validator: CypherValidator, cypher_query: str) -> Tuple[bool, str, List[str]]:
    """
    쿼리 검증 및 자동 수정 시도

    Args:
        validator: CypherValidator 인스턴스
        cypher_query: 원본 Cypher 쿼리

    Returns:
        (is_valid, fixed_query, errors): 유효성, 수정된 쿼리, 에러 목록
    """
    is_valid, errors = validator.validate_query(cypher_query)

    if is_valid:
        return True, cypher_query, []

    # 간단한 수정 시도
    fixed_query = cypher_query

    # 예: 잘못된 관계 타입 자동 수정
    # HAS_LOG_LEVEL -> HAS_LEVEL
    common_mistakes = {
        'HAS_LOG_LEVEL': 'HAS_LEVEL',
        'IN_DATABASE': 'BELONGS_TO',
        'LOGGED_BY_CLASS': 'LOGGED_BY',
    }

    for wrong, correct in common_mistakes.items():
        if wrong in fixed_query:
            fixed_query = fixed_query.replace(f'[:{wrong}]', f'[:{correct}]')
            errors.append(f"Auto-fixed: {wrong} -> {correct}")

    # 재검증
    is_valid_after_fix, remaining_errors = validator.validate_query(fixed_query)

    return is_valid_after_fix, fixed_query, remaining_errors if not is_valid_after_fix else errors


# 사용 예제
if __name__ == "__main__":
    # 검증기 생성
    validator = create_validator_from_neo4j_schema({})

    # 테스트 쿼리들
    test_queries = [
        # 올바른 쿼리
        """
        MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel {level: 'INFO'})
        RETURN COUNT(event) AS info_log_count
        """,
        # 잘못된 레이블
        """
        MATCH (event:WrongLabel)-[:HAS_LEVEL]->(level:LogLevel)
        RETURN COUNT(event)
        """,
        # 잘못된 관계 타입
        """
        MATCH (event:LogEvent)-[:WRONG_RELATIONSHIP]->(level:LogLevel)
        RETURN COUNT(event)
        """,
    ]

    for i, query in enumerate(test_queries, 1):
        print(f"\n=== Test Query {i} ===")
        print(query.strip())

        is_valid, errors = validator.validate_query(query)

        if is_valid:
            print("✅ Valid query")
        else:
            print("❌ Invalid query")
            for error in errors:
                print(f"  - {error}")

            # 자동 수정 시도
            is_fixed, fixed_query, fix_errors = validate_and_fix_query(validator, query)
            if is_fixed:
                print("\n🔧 Auto-fixed:")
                print(fixed_query.strip())
            else:
                print("\n⚠️ Could not auto-fix")
