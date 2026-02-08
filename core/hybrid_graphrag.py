"""
HybridGraphRAG - Text2Cypher와 GraphRAG를 통합한 하이브리드 검색

Text2Cypher로 정확한 필터 조건을 추출하고,
GraphRAG로 의미 검색과 컨텍스트 확장을 결합합니다.
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

# 환경 변수 로드
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

# 직접 실행 시 프로젝트 루트를 import 경로에 추가
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from core.text2cypher import Text2CypherQuery
    from core.graph_rag import LogGraphRAG
else:
    from .text2cypher import Text2CypherQuery
    from .graph_rag import LogGraphRAG


class HybridGraphRAG:
    """
    Text2Cypher + GraphRAG 통합 클래스

    워크플로우:
    1. Text2Cypher로 자연어 질문에서 정확한 Cypher 조건 추출
    2. GraphRAG로 조건에 맞는 로그를 의미 검색
    3. 그래프 컨텍스트 확장 및 LLM 답변 생성
    """

    def __init__(
        self,
        neo4j_uri: str,
        neo4j_username: str,
        neo4j_password: str,
        openai_api_key: Optional[str] = None,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        llm_model: str = "gpt-4o-mini",
        vector_index_name: str = "log_message_embeddings",
        verbose: bool = True
    ):
        """
        HybridGraphRAG 초기화

        Args:
            neo4j_uri: Neo4j URI
            neo4j_username: Neo4j 사용자명
            neo4j_password: Neo4j 비밀번호
            openai_api_key: OpenAI API 키
            embedding_model: 임베딩 모델명
            llm_model: LLM 모델명
            vector_index_name: 벡터 인덱스 이름
            verbose: 상세 로그 출력 여부
        """
        self.verbose = verbose

        if self.verbose:
            print("[HybridGraphRAG] Initializing...")

        # Text2Cypher 초기화
        if self.verbose:
            print("[HybridGraphRAG] Initializing Text2Cypher...")
        self.text2cypher = Text2CypherQuery(
            uri=neo4j_uri,
            username=neo4j_username,
            password=neo4j_password,
            openai_api_key=openai_api_key,
            model=llm_model
        )

        # GraphRAG 초기화
        if self.verbose:
            print("[HybridGraphRAG] Initializing GraphRAG...")
        self.graph_rag = LogGraphRAG(
            uri=neo4j_uri,
            username=neo4j_username,
            password=neo4j_password,
            openai_api_key=openai_api_key,
            embedding_model=embedding_model,
            llm_model=llm_model,
            vector_index_name=vector_index_name
        )

        # GraphRAG 벡터 저장소 초기화
        if self.verbose:
            print("[HybridGraphRAG] Initializing vector store...")
        self.graph_rag.initialize_vector_store()

        if self.verbose:
            print("[HybridGraphRAG] Initialization complete!")

    def extract_cypher_filter(self, question: str) -> Optional[str]:
        """
        질문에서 Cypher 필터 조건 추출

        Args:
            question: 자연어 질문

        Returns:
            Cypher 필터 쿼리 (MATCH ... WHERE 형태) 또는 None
        """
        try:
            # Text2Cypher로 전체 쿼리 생성
            cypher_query = self.text2cypher.query_cypher_only(question)

            if not cypher_query:
                return None

            # MATCH와 WHERE 부분만 추출 (RETURN 이전까지)
            cypher_upper = cypher_query.upper()

            # RETURN 이전까지만 사용
            if 'RETURN' in cypher_upper:
                filter_part = cypher_query[:cypher_upper.index('RETURN')].strip()
            else:
                filter_part = cypher_query.strip()

            # 최소한 MATCH가 있어야 함
            if 'MATCH' not in filter_part.upper():
                return None

            if self.verbose:
                print(f"[HybridGraphRAG] Extracted Cypher filter:\n{filter_part}")

            return filter_part

        except Exception as e:
            if self.verbose:
                print(f"[HybridGraphRAG] Failed to extract Cypher filter: {e}")
            return None

    def query(
        self,
        question: str,
        top_k: int = 5,
        expand_context: bool = True,
        use_cypher_filter: bool = True
    ) -> Dict[str, Any]:
        """
        하이브리드 검색 실행

        Args:
            question: 자연어 질문
            top_k: 검색할 로그 수
            expand_context: 그래프 컨텍스트 확장 여부
            use_cypher_filter: Cypher 필터 사용 여부

        Returns:
            {
                'answer': str,  # LLM 답변
                'method': str,  # 사용된 방법
                'cypher_filter': str | None,  # 추출된 Cypher 필터
                'num_results': int  # 검색된 로그 수
            }
        """
        cypher_filter = None

        # 1. Cypher 필터 추출 (선택적)
        if use_cypher_filter:
            if self.verbose:
                print(f"\n[HybridGraphRAG] Step 1: Extracting Cypher filter from question...")
            cypher_filter = self.extract_cypher_filter(question)

        # 2. GraphRAG 체인 생성 (Cypher 필터 포함)
        if self.verbose:
            if cypher_filter:
                print(f"[HybridGraphRAG] Step 2: Creating RAG chain with Cypher filter...")
            else:
                print(f"[HybridGraphRAG] Step 2: Creating RAG chain (no Cypher filter)...")

        self.graph_rag.create_rag_chain(
            k=top_k,
            expand_context=expand_context,
            cypher_filter=cypher_filter
        )

        # 3. 질문 처리
        if self.verbose:
            print(f"[HybridGraphRAG] Step 3: Processing question with GraphRAG...")

        answer = self.graph_rag.query(question)

        # 4. 결과 반환
        return {
            'answer': answer,
            'method': 'hybrid' if cypher_filter else 'graphrag',
            'cypher_filter': cypher_filter,
            'question': question
        }

    def query_with_manual_filter(
        self,
        question: str,
        cypher_filter: str,
        top_k: int = 5,
        expand_context: bool = True
    ) -> str:
        """
        수동으로 지정한 Cypher 필터와 함께 검색

        Args:
            question: 자연어 질문
            cypher_filter: Cypher 필터 쿼리
            top_k: 검색할 로그 수
            expand_context: 그래프 컨텍스트 확장 여부

        Returns:
            LLM 답변
        """
        if self.verbose:
            print(f"[HybridGraphRAG] Using manual Cypher filter:\n{cypher_filter}")

        self.graph_rag.create_rag_chain(
            k=top_k,
            expand_context=expand_context,
            cypher_filter=cypher_filter
        )

        return self.graph_rag.query(question)


def main():
    """HybridGraphRAG 사용 예제"""
    import argparse

    parser = argparse.ArgumentParser(description='HybridGraphRAG - Text2Cypher + GraphRAG Integration')
    parser.add_argument('--neo4j-uri', help='Neo4j URI (default: from .env)')
    parser.add_argument('--neo4j-username', help='Neo4j username (default: from .env)')
    parser.add_argument('--neo4j-password', help='Neo4j password (default: from .env)')
    parser.add_argument('--openai-api-key', help='OpenAI API key (default: from .env)')
    parser.add_argument('--question', '-q', required=True, help='Question to ask')
    parser.add_argument('--top-k', type=int, default=5, help='Number of logs to retrieve')
    parser.add_argument('--no-expand', action='store_true', help='Do not expand graph context')
    parser.add_argument('--no-cypher-filter', action='store_true', help='Do not use Cypher filter')
    parser.add_argument('--manual-filter', help='Manually specify Cypher filter')
    parser.add_argument('--quiet', action='store_true', help='Quiet mode (less verbose)')

    args = parser.parse_args()

    # 환경 변수에서 설정 읽기
    neo4j_uri = args.neo4j_uri or os.getenv('NEO4J_URI') or 'bolt://localhost:7687'
    neo4j_username = args.neo4j_username or os.getenv('NEO4J_USERNAME') or 'neo4j'
    neo4j_password = args.neo4j_password or os.getenv('NEO4J_PASSWORD')

    if not neo4j_password:
        print("[ERROR] Neo4j password required. Set NEO4J_PASSWORD in .env or use --neo4j-password")
        return

    # HybridGraphRAG 초기화
    hybrid_rag = HybridGraphRAG(
        neo4j_uri=neo4j_uri,
        neo4j_username=neo4j_username,
        neo4j_password=neo4j_password,
        openai_api_key=args.openai_api_key,
        verbose=not args.quiet
    )

    print("\n" + "=" * 80)
    print("HybridGraphRAG - Text2Cypher + GraphRAG Integration")
    print("=" * 80)
    print(f"\nQuestion: {args.question}")
    print("=" * 80)

    # 검색 실행
    if args.manual_filter:
        # 수동 필터 사용
        print(f"\nUsing manual Cypher filter:\n{args.manual_filter}\n")
        answer = hybrid_rag.query_with_manual_filter(
            question=args.question,
            cypher_filter=args.manual_filter,
            top_k=args.top_k,
            expand_context=not args.no_expand
        )
        print(f"\n[Answer]\n{answer}")
    else:
        # 자동 필터 추출
        result = hybrid_rag.query(
            question=args.question,
            top_k=args.top_k,
            expand_context=not args.no_expand,
            use_cypher_filter=not args.no_cypher_filter
        )

        print(f"\n[Method Used] {result['method'].upper()}")

        if result.get('cypher_filter'):
            print(f"\n[Extracted Cypher Filter]\n{result['cypher_filter']}")

        print(f"\n[Answer]\n{result['answer']}")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
