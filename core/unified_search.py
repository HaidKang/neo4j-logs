"""
Unified Search - 통합 검색 모듈

사용자의 자연어 질문을 분석하여 최적의 검색 방법을 자동으로 선택합니다:
- Text2Cypher: 정확한 조건, 집계, 통계 쿼리
- GraphRAG: 의미 검색, 원인 분석, 패턴 분석
"""

import os
import re
from pathlib import Path
from typing import Dict, Any, Literal
from dotenv import load_dotenv

# 환경 변수 로드
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

from .text2cypher import Text2CypherQuery
from .graph_rag import LogGraphRAG
from .hybrid_graphrag import HybridGraphRAG
from .chroma_rag import ChromaRAG


class QueryAnalyzer:
    """질문을 분석하여 최적의 검색 방법을 결정하는 클래스"""

    # Text2Cypher에 적합한 패턴
    TEXT2CYPHER_PATTERNS = [
        # 집계 쿼리
        r'(개수|count|몇\s*개|총|합계|평균|최대|최소)',
        # 통계 쿼리
        r'(통계|분포|비율|순위|top|상위|하위)',
        # 정확한 날짜/시간
        r'\d{4}[-/년]\d{1,2}[-/월]\d{1,2}',  # 2025-11-05, 2025년11월05일
        r'\d{8}',  # 20251105
        # 정확한 서버/DB명 패턴
        r'(server\d+|srv\d+|db\d+|database\d+)',
        # 시간 범위
        r'(이후|이전|부터|까지|~|between)',
        # 그룹화
        r'(별|각|every|per|그룹)',
    ]

    # GraphRAG에 적합한 패턴
    GRAPHRAG_PATTERNS = [
        # 원인 분석
        r'(왜|원인|이유|why|reason|때문)',
        # 패턴 분석
        r'(패턴|반복|계속|자주|pattern|frequent)',
        # 의미 검색 (명확한 키워드 없음)
        r'(유사|비슷|similar|like)',
        # 컨텍스트 분석
        r'(전|후|이전|이후|before|after|context)',
        # 분석/조사 요청
        r'(분석|조사|확인|check|analyze|investigate)',
    ]

    def __init__(self, llm_analysis: bool = False):
        """
        QueryAnalyzer 초기화

        Args:
            llm_analysis: LLM을 사용한 고급 분석 활성화 여부
        """
        self.llm_analysis = llm_analysis

    def analyze(self, question: str) -> Literal["text2cypher", "graphrag"]:
        """
        질문을 분석하여 최적의 검색 방법 결정

        Args:
            question: 사용자 질문

        Returns:
            "text2cypher" 또는 "graphrag"
        """
        # 1. 규칙 기반 분석
        text2cypher_score = self._calculate_pattern_score(question, self.TEXT2CYPHER_PATTERNS)
        graphrag_score = self._calculate_pattern_score(question, self.GRAPHRAG_PATTERNS)

        # 2. 점수 기반 결정
        if text2cypher_score > graphrag_score:
            return "text2cypher"
        elif graphrag_score > text2cypher_score:
            return "graphrag"

        # 3. 동점일 경우 추가 분석
        # 정확한 조건이 있으면 Text2Cypher
        if self._has_exact_conditions(question):
            return "text2cypher"

        # 기본값: GraphRAG (의미 검색이 더 유연함)
        return "graphrag"

    def _calculate_pattern_score(self, question: str, patterns: list) -> int:
        """패턴 매칭 점수 계산"""
        score = 0
        for pattern in patterns:
            if re.search(pattern, question, re.IGNORECASE):
                score += 1
        return score

    def _has_exact_conditions(self, question: str) -> bool:
        """정확한 조건(날짜, 서버명, DB명)이 있는지 확인"""
        exact_patterns = [
            r'\d{4}[-/년]\d{1,2}[-/월]\d{1,2}',
            r'\d{8}',
            r'(server|srv|db|database)\d+',
        ]
        for pattern in exact_patterns:
            if re.search(pattern, question, re.IGNORECASE):
                return True
        return False

    def explain_choice(self, question: str, method: str) -> str:
        """선택 이유를 설명"""
        if method == "text2cypher":
            reasons = []
            if re.search(r'(개수|count)', question, re.IGNORECASE):
                reasons.append("집계 쿼리")
            if re.search(r'\d{4}[-/년]\d{1,2}[-/월]\d{1,2}|\d{8}', question):
                reasons.append("정확한 날짜 조건")
            if re.search(r'(server|srv|db|database)\d+', question, re.IGNORECASE):
                reasons.append("정확한 서버/DB명")
            if re.search(r'(별|각|통계)', question):
                reasons.append("그룹화/통계")

            return f"Text2Cypher 선택 이유: {', '.join(reasons) if reasons else '정확한 조건 검색'}"
        else:
            reasons = []
            if re.search(r'(왜|원인|이유)', question):
                reasons.append("원인 분석")
            if re.search(r'(패턴|반복)', question):
                reasons.append("패턴 분석")
            if re.search(r'(분석|조사)', question):
                reasons.append("심층 분석")

            return f"GraphRAG 선택 이유: {', '.join(reasons) if reasons else '의미 기반 검색'}"


class UnifiedSearch:
    """Text2Cypher와 GraphRAG를 통합한 검색 인터페이스"""

    def __init__(
        self,
        neo4j_uri: str,
        neo4j_username: str,
        neo4j_password: str,
        openai_api_key: str = None,
        auto_select: bool = True,
        verbose: bool = True
    ):
        """
        UnifiedSearch 초기화

        Args:
            neo4j_uri: Neo4j URI
            neo4j_username: Neo4j 사용자명
            neo4j_password: Neo4j 비밀번호
            openai_api_key: OpenAI API 키
            auto_select: 자동 방법 선택 활성화
            verbose: 상세 출력
        """
        self.neo4j_uri = neo4j_uri
        self.neo4j_username = neo4j_username
        self.neo4j_password = neo4j_password
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self.auto_select = auto_select
        self.verbose = verbose

        # Query Analyzer 초기화
        self.analyzer = QueryAnalyzer()

        # 모듈 초기화 (lazy loading)
        self._text2cypher = None
        self._graphrag = None
        self._hybrid_graphrag = None
        self._chroma_rag = None

    @property
    def text2cypher(self) -> Text2CypherQuery:
        """Text2Cypher 인스턴스 (lazy loading)"""
        if self._text2cypher is None:
            if self.verbose:
                print("[Init] Initializing Text2Cypher...")
            self._text2cypher = Text2CypherQuery(
                uri=self.neo4j_uri,
                username=self.neo4j_username,
                password=self.neo4j_password,
                openai_api_key=self.openai_api_key
            )
        return self._text2cypher

    @property
    def graphrag(self) -> LogGraphRAG:
        """GraphRAG 인스턴스 (lazy loading)"""
        if self._graphrag is None:
            if self.verbose:
                print("[Init] Initializing GraphRAG...")
            self._graphrag = LogGraphRAG(
                uri=self.neo4j_uri,
                username=self.neo4j_username,
                password=self.neo4j_password,
                openai_api_key=self.openai_api_key
            )
            self._graphrag.initialize_vector_store()
            self._graphrag.create_rag_chain()
        return self._graphrag

    @property
    def hybrid_graphrag(self) -> HybridGraphRAG:
        """HybridGraphRAG 인스턴스 (lazy loading)"""
        if self._hybrid_graphrag is None:
            if self.verbose:
                print("[Init] Initializing HybridGraphRAG...")
            self._hybrid_graphrag = HybridGraphRAG(
                neo4j_uri=self.neo4j_uri,
                neo4j_username=self.neo4j_username,
                neo4j_password=self.neo4j_password,
                openai_api_key=self.openai_api_key,
                verbose=self.verbose
            )
        return self._hybrid_graphrag

    @property
    def chroma_rag(self) -> ChromaRAG:
        """ChromaRAG 인스턴스 (lazy loading)"""
        if self._chroma_rag is None:
            if self.verbose:
                print("[Init] Initializing ChromaRAG...")
            self._chroma_rag = ChromaRAG(
                openai_api_key=self.openai_api_key
            )
        return self._chroma_rag

    def search(
        self,
        question: str,
        method: Literal["auto", "text2cypher", "graphrag", "hybrid", "chroma"] = "auto"
    ) -> Dict[str, Any]:
        """
        통합 검색 실행

        Args:
            question: 사용자 질문
            method: 검색 방법 ("auto", "text2cypher", "graphrag", "hybrid", "chroma")

        Returns:
            검색 결과 딕셔너리
        """
        # 1. 방법 선택
        if method == "auto" and self.auto_select:
            selected_method = self.analyzer.analyze(question)
            if self.verbose:
                print(f"\n[Auto-Select] {self.analyzer.explain_choice(question, selected_method)}")
                print(f"[Method] Using: {selected_method.upper()}\n")
        else:
            selected_method = method if method != "auto" else "graphrag"

        # 2. 선택된 방법으로 검색
        if selected_method == "text2cypher":
            return self._search_with_text2cypher(question)
        elif selected_method == "hybrid":
            return self._search_with_hybrid(question)
        elif selected_method == "chroma":
            return self._search_with_chroma(question)
        else:
            return self._search_with_graphrag(question)

    def _search_with_text2cypher(self, question: str) -> Dict[str, Any]:
        """Text2Cypher로 검색"""
        if self.verbose:
            print("[Text2Cypher] Processing query...")

        result = self.text2cypher.query(question, return_intermediate_steps=True)

        return {
            "method": "text2cypher",
            "question": question,
            "answer": result.get("result", ""),
            "cypher_query": self._extract_cypher(result),
            "raw_result": result
        }

    def _search_with_graphrag(self, question: str) -> Dict[str, Any]:
        """GraphRAG로 검색"""
        if self.verbose:
            print("[GraphRAG] Processing query...")

        answer = self.graphrag.query(question)

        return {
            "method": "graphrag",
            "question": question,
            "answer": answer,
            "raw_result": answer
        }

    def _search_with_hybrid(self, question: str) -> Dict[str, Any]:
        """HybridGraphRAG로 검색 (Text2Cypher + GraphRAG)"""
        if self.verbose:
            print("[HybridGraphRAG] Processing query...")

        result = self.hybrid_graphrag.query(question)

        return {
            "method": result['method'],  # 'hybrid' or 'graphrag'
            "question": question,
            "answer": result['answer'],
            "cypher_filter": result.get('cypher_filter'),
            "raw_result": result
        }

    def _search_with_chroma(self, question: str) -> Dict[str, Any]:
        """ChromaRAG로 검색 (ChromaDB + LLM)"""
        if self.verbose:
            print("[ChromaRAG] Processing query...")

        result = self.chroma_rag.query(question)

        return {
            "method": "chroma",
            "question": question,
            "answer": result['answer'],
            "num_sources": result['num_sources'],
            "raw_result": result
        }

    def _extract_cypher(self, result: Dict) -> str:
        """Text2Cypher 결과에서 Cypher 쿼리 추출"""
        if 'intermediate_steps' in result:
            for step in result['intermediate_steps']:
                if 'query' in step:
                    return step['query']
        return ""

    def compare_methods(self, question: str) -> Dict[str, Any]:
        """
        두 방법을 모두 실행하여 결과 비교

        Args:
            question: 사용자 질문

        Returns:
            두 방법의 결과를 담은 딕셔너리
        """
        print("[Compare] Running both Text2Cypher and GraphRAG...\n")

        # Text2Cypher 실행
        print("=" * 80)
        print("1. TEXT2CYPHER RESULT")
        print("=" * 80)
        text2cypher_result = self._search_with_text2cypher(question)
        print(f"\n{text2cypher_result['answer']}\n")

        # GraphRAG 실행
        print("=" * 80)
        print("2. GRAPHRAG RESULT")
        print("=" * 80)
        graphrag_result = self._search_with_graphrag(question)
        print(f"\n{graphrag_result['answer']}\n")

        return {
            "question": question,
            "text2cypher": text2cypher_result,
            "graphrag": graphrag_result
        }


def main():
    """통합 검색 CLI"""
    import argparse

    parser = argparse.ArgumentParser(description='Unified Search - Auto-select best search method')
    parser.add_argument('question', nargs='?', help='Question to ask')
    parser.add_argument('--method', choices=['auto', 'text2cypher', 'graphrag', 'hybrid', 'chroma'],
                       default='auto', help='Search method (default: auto)')
    parser.add_argument('--compare', action='store_true',
                       help='Compare results from all methods')
    parser.add_argument('--neo4j-uri', default=os.getenv('NEO4J_URI', 'bolt://localhost:7687'))
    parser.add_argument('--neo4j-username', default=os.getenv('NEO4J_USERNAME', 'neo4j'))
    parser.add_argument('--neo4j-password', default=os.getenv('NEO4J_PASSWORD'))
    parser.add_argument('--openai-api-key', default=os.getenv('OPENAI_API_KEY'))
    parser.add_argument('--no-verbose', action='store_true', help='Disable verbose output')

    args = parser.parse_args()

    if not args.neo4j_password:
        print("[ERROR] Neo4j password is required")
        return

    # UnifiedSearch 초기화
    print("=" * 80)
    print("Unified Search - Intelligent Query Router")
    print("=" * 80)

    unified = UnifiedSearch(
        neo4j_uri=args.neo4j_uri,
        neo4j_username=args.neo4j_username,
        neo4j_password=args.neo4j_password,
        openai_api_key=args.openai_api_key,
        verbose=not args.no_verbose
    )

    # 질문 처리
    if args.question:
        if args.compare:
            # 비교 모드
            unified.compare_methods(args.question)
        else:
            # 일반 검색
            result = unified.search(args.question, method=args.method)

            print("\n" + "=" * 80)
            print(f"[Answer]")
            print("=" * 80)
            print(result['answer'])

            if result['method'] == 'text2cypher' and result.get('cypher_query'):
                print("\n" + "-" * 80)
                print("[Generated Cypher Query]")
                print("-" * 80)
                print(result['cypher_query'])
    else:
        # 대화형 모드
        print("\n=== Interactive Mode ===")
        print("Commands:")
        print("  exit       - Quit")
        print("  compare    - Compare both methods")
        print("  method:X   - Force method (text2cypher or graphrag)")
        print()

        while True:
            try:
                question = input("\nYour question: ").strip()

                if not question:
                    continue

                if question.lower() == 'exit':
                    print("Goodbye!")
                    break

                if question.lower() == 'compare':
                    q = input("Question to compare: ").strip()
                    if q:
                        unified.compare_methods(q)
                    continue

                if question.lower().startswith('method:'):
                    method = question.split(':')[1].strip()
                    if method in ['text2cypher', 'graphrag']:
                        print(f"Method set to: {method}")
                    continue

                # 일반 검색
                result = unified.search(question, method='auto')
                print(f"\n[Answer]\n{result['answer']}")

            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")


if __name__ == "__main__":
    main()
