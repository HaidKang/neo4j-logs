"""
Text2Cypher 모듈 - 자연어 질의를 Neo4j Cypher 쿼리로 변환

이 모듈은 LangChain을 사용하여 사용자의 자연어 질문을 Neo4j Cypher 쿼리로 변환하고,
로그 분석 시스템에서 복잡한 그래프 쿼리를 쉽게 실행할 수 있게 합니다.
"""

import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

# 환경 변수 로드 (프로젝트 루트의 .env 파일)
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

# Cypher 검증기 (선택적)
try:
    import sys
    # utilities 디렉토리를 import 경로에 추가
    utilities_path = Path(__file__).parent.parent / 'utilities'
    if str(utilities_path) not in sys.path:
        sys.path.insert(0, str(utilities_path))
    from cypher_validator import create_validator_from_neo4j_schema, validate_and_fix_query
    VALIDATOR_AVAILABLE = True
except ImportError:
    VALIDATOR_AVAILABLE = False

try:
    from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import PromptTemplate
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    Neo4jGraph = None
    GraphCypherQAChain = None
    ChatOpenAI = None
    PromptTemplate = None


class Text2CypherQuery:
    """
    자연어 질의를 Cypher 쿼리로 변환하고 실행하는 클래스
    """

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        openai_api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0
    ):
        """
        Text2Cypher 초기화

        Args:
            uri: Neo4j URI
            username: Neo4j 사용자명
            password: Neo4j 비밀번호
            openai_api_key: OpenAI API 키 (None이면 환경 변수에서 읽음)
            model: 사용할 OpenAI 모델
            temperature: LLM temperature 설정
        """
        if not LANGCHAIN_AVAILABLE:
            raise ImportError(
                "LangChain dependencies not available. "
                "Install with: pip install langchain-neo4j langchain-openai"
            )

        # OpenAI API 키 설정
        if openai_api_key:
            os.environ["OPENAI_API_KEY"] = openai_api_key
        elif not os.getenv("OPENAI_API_KEY"):
            raise ValueError("OpenAI API key must be provided or set in environment variables")

        # Neo4j 그래프 연결
        self.graph = Neo4jGraph(
            url=uri,
            username=username,
            password=password,
            enhanced_schema=True
        )

        # LLM 초기화
        self.llm = ChatOpenAI(model=model, temperature=temperature)

        # Cypher 생성 프롬프트 정의
        self.cypher_prompt = self._create_cypher_prompt()

        # QA 프롬프트 정의
        self.qa_prompt = self._create_qa_prompt()

        # GraphCypherQAChain 초기화
        self.chain = None
        self._initialize_chain()

    def _create_cypher_prompt(self) -> PromptTemplate:
        """로그 분석에 특화된 Cypher 생성 프롬프트 생성"""
        template = """Task: Generate Cypher statement to query a log analysis graph database.

Instructions:
- Use only the provided node labels, relationship types, and properties in the schema.
- Do not use any relationship types or properties not specified in the schema.
- Focus on extracting meaningful insights from log data.
- Use datetime() function for timestamp comparisons.

Schema:
{schema}

Note:
- Provide only the Cypher statement.
- Do not include explanations or apologies.
- Generate precise, relevant Cypher queries.

Examples:
# 특정 서버의 에러 로그 찾기
MATCH (event:LogEvent)-[:FROM_SERVER]->(srv:Server {{name: 'server1'}})
MATCH (event)-[:HAS_LEVEL]->(level:LogLevel {{level: 'ERROR'}})
RETURN event.timestamp, event.message, srv.name
ORDER BY event.timestamp DESC
LIMIT 10

# 특정 데이터베이스의 로그 클래스 분포
MATCH (event:LogEvent)-[:BELONGS_TO]->(db:Database {{name: 'neo4j'}})
MATCH (event)-[:LOGGED_BY]->(lc:LogClass)
RETURN lc.class_name, COUNT(event) AS count
ORDER BY count DESC

# 시간 범위 내 로그 검색
MATCH (event:LogEvent)
WHERE event.timestamp >= datetime('2025-01-01T00:00:00')
  AND event.timestamp <= datetime('2025-01-31T23:59:59')
MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
RETURN event.timestamp, level.level, event.message
ORDER BY event.timestamp DESC

# 연속된 로그 이벤트 추적
MATCH path = (event1:LogEvent)-[:NEXT*1..5]->(event2:LogEvent)
WHERE event1.id = 'start_event_id'
MATCH (event:LogEvent)
WHERE event IN nodes(path)
OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
RETURN event.timestamp, level.level, event.message
ORDER BY event.timestamp

# 로그 레벨별 통계
MATCH (event:LogEvent)-[:HAS_LEVEL]->(level:LogLevel)
RETURN level.level, COUNT(event) AS count
ORDER BY count DESC

# 서버별 에러 발생 빈도
MATCH (event:LogEvent)-[:FROM_SERVER]->(srv:Server)
MATCH (event)-[:HAS_LEVEL]->(level:LogLevel {{level: 'ERROR'}})
RETURN srv.name, COUNT(event) AS error_count
ORDER BY error_count DESC

The question is:
{question}"""

        return PromptTemplate(
            input_variables=["schema", "question"],
            template=template
        )

    def _create_qa_prompt(self) -> PromptTemplate:
        """로그 분석 결과를 설명하는 QA 프롬프트 생성"""
        template = """
당신은 로그 분석 전문가로, 시스템 로그 데이터에 대한 명확하고 간결한 정보를 한국어로 제공합니다.

[질문]
{question}

[검색 결과]
{context}

# 응답 가이드라인:
- 검색 결과에서 핵심 정보를 요약하세요
- 로그 데이터에 대한 명확하고 객관적인 분석을 제공하세요
- 전문적이고 유익한 톤을 사용하세요
- 로그 패턴, 에러 빈도, 시스템 상태 등 중요한 인사이트를 강조하세요
- 맥락이 불충분한 경우 더 많은 정보가 필요하다고 명확히 언급하세요
- 추측이나 개인적인 해석은 피하세요

# 응답 형식:
- 간략한 발견 요약으로 시작하세요
- 여러 로그가 발견된 경우 간결한 개요를 제공하세요
- 가독성을 위해 글머리 기호나 짧은 단락을 사용하세요
- 타임스탬프, 로그 레벨, 서버명, 데이터베이스명 등 관련 정보를 포함하세요
- 시스템 문제나 패턴이 발견되면 명확히 지적하세요

# 예시 응답 구조:
"분석 결과, [주요 발견 요약]

주요 특징:
- [첫 번째 중요 인사이트]
- [두 번째 중요 인사이트]

추가 정보: [필요한 경우 추가 설명]"
"""

        return PromptTemplate(
            input_variables=["question", "context"],
            template=template
        )

    def _initialize_chain(self):
        """GraphCypherQAChain 초기화"""
        self.chain = GraphCypherQAChain.from_llm(
            cypher_llm=self.llm,
            qa_llm=self.llm,
            graph=self.graph,
            allow_dangerous_requests=True,
            verbose=True,
            cypher_prompt=self.cypher_prompt,
            qa_prompt=self.qa_prompt,
            return_intermediate_steps=False,
            return_direct=False,
            top_k=10
        )

    def query(
        self,
        question: str,
        return_intermediate_steps: bool = False,
        return_direct: bool = False,
        top_k: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        자연어 질문을 Cypher 쿼리로 변환하고 실행

        Args:
            question: 자연어 질문
            return_intermediate_steps: 중간 단계(생성된 Cypher 쿼리 등) 반환 여부
            return_direct: Cypher 실행 결과를 직접 반환 (LLM 답변 생성 생략)
            top_k: 반환할 최대 결과 수

        Returns:
            질의 결과 딕셔너리
        """
        # Chain 재초기화 (옵션이 변경된 경우)
        if (self.chain.return_intermediate_steps != return_intermediate_steps or
            self.chain.return_direct != return_direct or
            (top_k is not None and self.chain.top_k != top_k)):

            self.chain = GraphCypherQAChain.from_llm(
                cypher_llm=self.llm,
                qa_llm=self.llm,
                graph=self.graph,
                allow_dangerous_requests=True,
                verbose=True,
                cypher_prompt=self.cypher_prompt,
                qa_prompt=self.qa_prompt,
                return_intermediate_steps=return_intermediate_steps,
                return_direct=return_direct,
                top_k=top_k if top_k else 10
            )

        # 질의 실행 (GraphCypherQAChain은 기본적으로 'query' 키를 사용)
        result = self.chain.invoke({"query": question})
        return result

    def query_cypher_only(self, question: str) -> str:
        """
        자연어 질문을 Cypher 쿼리로만 변환 (실행하지 않음)

        Args:
            question: 자연어 질문

        Returns:
            생성된 Cypher 쿼리 문자열
        """
        result = self.query(question, return_intermediate_steps=True)
        if 'intermediate_steps' in result:
            for step in result['intermediate_steps']:
                if 'query' in step:
                    return step['query']
        return ""

    def refresh_schema(self):
        """Neo4j 스키마 새로고침"""
        self.graph.refresh_schema()
        print("[OK] Schema refreshed")
        print(self.graph.schema)


def main():
    """Text2Cypher 사용 예제"""
    import argparse

    parser = argparse.ArgumentParser(description='Text2Cypher - Natural Language to Cypher Query')
    parser.add_argument('--neo4j-uri', help='Neo4j URI (default: from .env or bolt://localhost:7687)')
    parser.add_argument('--neo4j-username', help='Neo4j username (default: from .env or neo4j)')
    parser.add_argument('--neo4j-password', help='Neo4j password (default: from .env)')
    parser.add_argument('--openai-api-key', help='OpenAI API key (or set OPENAI_API_KEY env var)')
    parser.add_argument('--model', default='gpt-4o-mini', help='OpenAI model to use')
    parser.add_argument('--question', '-q', help='Question to ask')
    parser.add_argument('--show-schema', action='store_true', help='Show database schema')
    parser.add_argument('--cypher-only', action='store_true', help='Generate Cypher query only (no execution)')

    args = parser.parse_args()

    # 환경 변수에서 Neo4j 설정 읽기
    neo4j_uri = args.neo4j_uri or os.getenv('NEO4J_URI') or 'bolt://localhost:7687'
    neo4j_username = args.neo4j_username or os.getenv('NEO4J_USERNAME') or 'neo4j'
    neo4j_password = args.neo4j_password or os.getenv('NEO4J_PASSWORD')

    if not neo4j_password:
        print("[ERROR] Neo4j password is required. Set NEO4J_PASSWORD in .env file or use --neo4j-password")
        return

    # Text2Cypher 초기화
    print("[Step 1] Initializing Text2Cypher...")
    t2c = Text2CypherQuery(
        uri=neo4j_uri,
        username=neo4j_username,
        password=neo4j_password,
        openai_api_key=args.openai_api_key,
        model=args.model
    )
    print("[OK] Text2Cypher initialized")

    # 스키마 표시
    if args.show_schema:
        print("\n[Database Schema]")
        t2c.refresh_schema()
        return

    # 질문 처리
    if args.question:
        print(f"\n[Question] {args.question}")

        if args.cypher_only:
            print("\n[Generated Cypher Query]")
            cypher = t2c.query_cypher_only(args.question)
            print(cypher)
        else:
            print("\n[Processing...]")
            result = t2c.query(args.question, return_intermediate_steps=True)

            print("\n[Result]")
            for key, value in result.items():
                print(f"{key}: {value}")
    else:
        # 대화형 모드
        print("\n=== Text2Cypher Interactive Mode ===")
        print("Type 'exit' to quit, 'schema' to show schema")

        while True:
            try:
                question = input("\nYour question: ").strip()

                if not question:
                    continue

                if question.lower() == 'exit':
                    print("Goodbye!")
                    break

                if question.lower() == 'schema':
                    t2c.refresh_schema()
                    continue

                result = t2c.query(question)
                print(f"\nAnswer: {result.get('result', 'No result')}")

            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")


if __name__ == "__main__":
    main()
