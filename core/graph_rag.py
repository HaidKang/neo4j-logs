"""
GraphRAG 모듈 - 그래프 기반 RAG (Retrieval Augmented Generation)

이 모듈은 Neo4j 그래프 데이터베이스와 벡터 검색을 결합하여
로그 분석에 대한 컨텍스트를 유지하면서 정확한 답변을 생성합니다.
"""

import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dotenv import load_dotenv

# 환경 변수 로드 (현재 파일 위치의 .env 파일)
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

try:
    from langchain_neo4j import Neo4jGraph, Neo4jVector
    from langchain_openai import ChatOpenAI
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.runnables import RunnableLambda, RunnablePassthrough
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    Neo4jGraph = None
    Neo4jVector = None
    ChatOpenAI = None
    HuggingFaceEmbeddings = None


class LogGraphRAG:
    """
    로그 분석을 위한 GraphRAG 클래스

    벡터 검색으로 관련 로그를 찾고, 그래프 경로를 통해
    연관된 정보(서버, 데이터베이스, 연속 로그 등)를 확장하여
    더 풍부한 컨텍스트를 제공합니다.
    """

    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        openai_api_key: Optional[str] = None,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        llm_model: str = "gpt-4o-mini",
        vector_index_name: str = "log_message_embeddings",
        temperature: float = 0.0
    ):
        """
        GraphRAG 초기화

        Args:
            uri: Neo4j URI
            username: Neo4j 사용자명
            password: Neo4j 비밀번호
            openai_api_key: OpenAI API 키 (LLM용)
            embedding_model: 임베딩 모델명 (기본: Sentence Transformer)
            llm_model: LLM 모델명
            vector_index_name: 벡터 인덱스 이름
            temperature: LLM temperature
        """
        if not LANGCHAIN_AVAILABLE:
            raise ImportError(
                "LangChain dependencies not available. "
                "Install with: pip install langchain-neo4j langchain-openai langchain-huggingface"
            )

        # OpenAI API 키 설정 (LLM용)
        if openai_api_key:
            os.environ["OPENAI_API_KEY"] = openai_api_key
        elif not os.getenv("OPENAI_API_KEY"):
            raise ValueError("OpenAI API key must be provided or set in environment variables")

        self.uri = uri
        self.username = username
        self.password = password
        self.vector_index_name = vector_index_name

        # Neo4j 그래프 연결
        self.graph = Neo4jGraph(
            url=uri,
            username=username,
            password=password,
            enhanced_schema=True
        )

        # 임베딩 모델 초기화 (Sentence Transformer - ChromaDB와 동일)
        print(f"[INFO] Loading embedding model: {embedding_model}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        print("[OK] Embedding model loaded (384 dimensions)")

        # LLM 초기화
        self.llm = ChatOpenAI(model=llm_model, temperature=temperature)

        # 벡터 저장소 (나중에 초기화)
        self.vector_store = None

        # RAG 체인
        self.rag_chain = None

    def initialize_vector_store(self, text_node_property: str = "message"):
        """
        벡터 저장소 초기화

        Args:
            text_node_property: 텍스트를 가져올 노드 속성 (기본: message)
        """
        try:
            self.vector_store = Neo4jVector.from_existing_index(
                self.embeddings,
                url=self.uri,
                username=self.username,
                password=self.password,
                index_name=self.vector_index_name,
                text_node_property=text_node_property
            )
            print(f"[OK] Vector store initialized with index: {self.vector_index_name}")
        except Exception as e:
            print(f"[WARN] Failed to initialize vector store: {e}")
            print(f"[INFO] Please create vector index in Neo4j:")
            print(f"       CREATE VECTOR INDEX {self.vector_index_name} IF NOT EXISTS")
            print(f"       FOR (e:LogEvent) ON (e.embedding)")
            print(f"       OPTIONS {{indexConfig: {{`vector.dimensions`: 384, `vector.similarity_function`: 'cosine'}}}}")
            raise

    def _get_filtered_log_ids(self, cypher_query: str) -> List[str]:
        """
        Cypher 쿼리로 로그 ID 필터링

        Args:
            cypher_query: 로그를 필터링할 Cypher 쿼리 (반드시 event.id를 반환해야 함)

        Returns:
            필터링된 로그 ID 리스트
        """
        # Cypher 쿼리에 RETURN event.id 추가 (없는 경우)
        if 'RETURN' not in cypher_query.upper():
            cypher_query += "\nRETURN event.id AS id"

        results = self.graph.query(cypher_query)
        return [r.get('id') for r in results if r.get('id')]

    def search_logs(
        self,
        query: str,
        k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        cypher_filter: Optional[str] = None
    ) -> List[Tuple[Any, float]]:
        """
        벡터 검색으로 유사한 로그 찾기

        Args:
            query: 검색 쿼리
            k: 반환할 결과 수
            filters: 메타데이터 필터 (예: {'log_level': 'ERROR'})
            cypher_filter: Cypher 쿼리로 사전 필터링 (예: "MATCH (event:LogEvent)-[:HAS_LEVEL]->(l {level: 'ERROR'})")

        Returns:
            (문서, 유사도 점수) 튜플 리스트
        """
        if not self.vector_store:
            raise RuntimeError("Vector store not initialized. Call initialize_vector_store() first.")

        # Cypher 필터링 적용
        if cypher_filter:
            candidate_ids = self._get_filtered_log_ids(cypher_filter)
            if not candidate_ids:
                return []

            # 메타데이터 필터에 ID 조건 추가
            if filters is None:
                filters = {}
            filters['id'] = {'$in': candidate_ids}

        # 벡터 검색 실행
        if filters:
            results = self.vector_store.similarity_search_with_score(
                query, k=k, filter=filters
            )
        else:
            results = self.vector_store.similarity_search_with_score(query, k=k)

        return results

    def expand_with_graph_context(
        self,
        log_ids: List[str],
        include_server: bool = True,
        include_database: bool = True,
        include_next_logs: int = 3,
        include_prev_logs: int = 2
    ) -> List[Dict[str, Any]]:
        """
        그래프 경로를 통해 로그 컨텍스트 확장

        Args:
            log_ids: 로그 ID 리스트
            include_server: 서버 정보 포함 여부
            include_database: 데이터베이스 정보 포함 여부
            include_next_logs: 이후 로그 개수
            include_prev_logs: 이전 로그 개수

        Returns:
            확장된 로그 정보 리스트
        """
        if not log_ids:
            return []

        # Cypher 쿼리 구성
        query = """
        MATCH (event:LogEvent)
        WHERE event.id IN $log_ids

        // 로그 레벨 정보
        OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)

        // 로그 클래스 정보
        OPTIONAL MATCH (event)-[:LOGGED_BY]->(lc:LogClass)
        """

        # 서버 정보 추가
        if include_server:
            query += """
        OPTIONAL MATCH (event)-[:FROM_SERVER]->(srv:Server)
        """

        # 데이터베이스 정보 추가
        if include_database:
            query += """
        OPTIONAL MATCH (event)-[:BELONGS_TO]->(db:Database)
        """

        # 이후 로그 추가
        if include_next_logs > 0:
            query += f"""
        OPTIONAL MATCH path_next = (event)-[:NEXT*1..{include_next_logs}]->(next:LogEvent)
        OPTIONAL MATCH (next)-[:HAS_LEVEL]->(next_level:LogLevel)
        """

        # 이전 로그 추가
        if include_prev_logs > 0:
            query += f"""
        OPTIONAL MATCH path_prev = (prev:LogEvent)-[:NEXT*1..{include_prev_logs}]->(event)
        OPTIONAL MATCH (prev)-[:HAS_LEVEL]->(prev_level:LogLevel)
        """

        # 결과 반환
        query += """
        RETURN
            event.id AS log_id,
            event.timestamp AS timestamp,
            event.message AS message,
            event.server AS server_name,
            level.level AS log_level,
            lc.class_name AS log_class,
        """

        if include_server:
            query += "srv.name AS server, "

        if include_database:
            query += "db.name AS database, "

        if include_next_logs > 0:
            query += """
            collect(DISTINCT {
                timestamp: next.timestamp,
                message: next.message,
                level: next_level.level
            }) AS next_logs,
            """

        if include_prev_logs > 0:
            query += """
            collect(DISTINCT {
                timestamp: prev.timestamp,
                message: prev.message,
                level: prev_level.level
            }) AS prev_logs,
            """

        # 마지막 쉼표 제거를 위해 ORDER BY 추가
        query += """
            event.timestamp AS sort_timestamp
        ORDER BY event.timestamp DESC
        """

        results = self.graph.query(query, params={"log_ids": log_ids})
        return results

    def format_log_context(self, logs: List[Dict[str, Any]]) -> str:
        """
        로그 정보를 LLM에 전달할 형식으로 포맷팅

        Args:
            logs: 로그 정보 리스트

        Returns:
            포맷팅된 문자열
        """
        formatted_parts = []

        for log in logs:
            log_info = []
            log_info.append(f"[{log.get('timestamp', 'N/A')}]")

            if log.get('log_level'):
                log_info.append(f"[{log['log_level']}]")

            if log.get('server') or log.get('server_name'):
                server = log.get('server') or log.get('server_name')
                log_info.append(f"[Server: {server}]")

            if log.get('database'):
                log_info.append(f"[DB: {log['database']}]")

            if log.get('log_class'):
                log_info.append(f"[{log['log_class']}]")

            log_info.append(log.get('message', ''))

            formatted_parts.append(" ".join(log_info))

            # 이전 로그 추가
            if log.get('prev_logs'):
                for prev in log['prev_logs']:
                    if prev.get('timestamp'):
                        prev_info = f"  [이전] [{prev['timestamp']}] [{prev.get('level', 'N/A')}] {prev.get('message', '')}"
                        formatted_parts.append(prev_info)

            # 이후 로그 추가
            if log.get('next_logs'):
                for next_log in log['next_logs']:
                    if next_log.get('timestamp'):
                        next_info = f"  [이후] [{next_log['timestamp']}] [{next_log.get('level', 'N/A')}] {next_log.get('message', '')}"
                        formatted_parts.append(next_info)

            formatted_parts.append("-" * 80)

        return "\n".join(formatted_parts)

    def create_rag_chain(self, k: int = 5, expand_context: bool = True, cypher_filter: Optional[str] = None):
        """
        RAG 체인 생성

        Args:
            k: 검색할 로그 수
            expand_context: 그래프 컨텍스트 확장 여부
            cypher_filter: Cypher 쿼리로 사전 필터링 (선택)
        """
        if not self.vector_store:
            raise RuntimeError("Vector store not initialized. Call initialize_vector_store() first.")

        # Cypher 필터 저장 (나중에 retriever에서 사용)
        self._cypher_filter = cypher_filter

        # Retriever 함수 정의
        def retrieve_and_expand(query: str) -> str:
            # 벡터 검색 (Cypher 필터 적용)
            results = self.search_logs(query, k=k, cypher_filter=self._cypher_filter)

            if not results:
                return "검색 결과가 없습니다."

            # 로그 ID 추출
            log_ids = []
            for doc, score in results:
                if hasattr(doc, 'metadata') and 'id' in doc.metadata:
                    log_ids.append(doc.metadata['id'])

            if not log_ids:
                return "로그 ID를 찾을 수 없습니다."

            # 컨텍스트 확장
            if expand_context:
                expanded_logs = self.expand_with_graph_context(
                    log_ids,
                    include_next_logs=3,
                    include_prev_logs=2
                )
            else:
                # 기본 로그 정보만
                expanded_logs = []
                for doc, score in results:
                    log_info = {
                        'timestamp': doc.metadata.get('timestamp', 'N/A'),
                        'message': doc.page_content,
                        'log_level': doc.metadata.get('log_level', 'N/A'),
                        'server': doc.metadata.get('server', 'N/A'),
                        'database': doc.metadata.get('database', 'N/A'),
                        'log_class': doc.metadata.get('log_class', 'N/A'),
                    }
                    expanded_logs.append(log_info)

            # 포맷팅
            return self.format_log_context(expanded_logs)

        # 프롬프트 템플릿
        template = """당신은 시스템 로그 분석 전문가입니다. 주어진 로그 정보를 바탕으로 질문에 답변하세요.

[로그 정보]
{context}

[질문]
{question}

# 답변 가이드라인:
- 제공된 로그 정보만을 기반으로 답변하세요
- 로그의 시간 순서, 패턴, 에러 발생 상황을 분석하세요
- 이전/이후 로그의 컨텍스트를 고려하여 원인을 추론하세요
- 시스템 문제나 주의가 필요한 패턴을 명확히 지적하세요
- 구체적인 타임스탬프, 서버명, 로그 레벨을 언급하세요
- 추측보다는 로그에 나타난 사실을 중심으로 답변하세요

# 답변 형식:
1. 핵심 발견사항 요약
2. 로그 분석 상세 (타임스탬프, 로그 레벨, 메시지)
3. 패턴 또는 문제점 분석
4. 권장 사항 (필요한 경우)
"""

        prompt = ChatPromptTemplate.from_template(template)

        # RAG 체인 구성
        self.rag_chain = (
            {
                "context": RunnableLambda(retrieve_and_expand),
                "question": RunnablePassthrough()
            }
            | prompt
            | self.llm
            | StrOutputParser()
        )

        print("[OK] RAG chain created")

    def query(self, question: str) -> str:
        """
        RAG 체인으로 질문에 답변

        Args:
            question: 질문

        Returns:
            답변 문자열
        """
        if not self.rag_chain:
            raise RuntimeError("RAG chain not created. Call create_rag_chain() first.")

        answer = self.rag_chain.invoke(question)
        return answer


def main():
    """GraphRAG 사용 예제"""
    import argparse

    parser = argparse.ArgumentParser(description='GraphRAG - Graph-based RAG for Log Analysis')
    parser.add_argument('--neo4j-uri', help='Neo4j URI (default: from .env or bolt://localhost:7687)')
    parser.add_argument('--neo4j-username', help='Neo4j username (default: from .env or neo4j)')
    parser.add_argument('--neo4j-password', help='Neo4j password (default: from .env)')
    parser.add_argument('--openai-api-key', help='OpenAI API key (or set OPENAI_API_KEY env var)')
    parser.add_argument('--vector-index', default='log_message_embeddings', help='Vector index name')
    parser.add_argument('--llm-model', default='gpt-4o-mini', help='LLM model')
    parser.add_argument('--embedding-model', default='sentence-transformers/all-MiniLM-L6-v2', help='Embedding model (384 dimensions)')
    parser.add_argument('--question', '-q', help='Question to ask')
    parser.add_argument('--top-k', type=int, default=5, help='Number of logs to retrieve')
    parser.add_argument('--no-expand', action='store_true', help='Do not expand graph context')

    args = parser.parse_args()

    # 환경 변수에서 Neo4j 설정 읽기
    neo4j_uri = args.neo4j_uri or os.getenv('NEO4J_URI') or 'bolt://localhost:7687'
    neo4j_username = args.neo4j_username or os.getenv('NEO4J_USERNAME') or 'neo4j'
    neo4j_password = args.neo4j_password or os.getenv('NEO4J_PASSWORD')

    if not neo4j_password:
        print("[ERROR] Neo4j password is required. Set NEO4J_PASSWORD in .env file or use --neo4j-password")
        return

    # GraphRAG 초기화
    print("[Step 1] Initializing GraphRAG...")
    graph_rag = LogGraphRAG(
        uri=neo4j_uri,
        username=neo4j_username,
        password=neo4j_password,
        openai_api_key=args.openai_api_key,
        embedding_model=args.embedding_model,
        llm_model=args.llm_model,
        vector_index_name=args.vector_index
    )
    print("[OK] GraphRAG initialized")

    # 벡터 저장소 초기화
    print("\n[Step 2] Initializing vector store...")
    try:
        graph_rag.initialize_vector_store()
    except Exception as e:
        print(f"[FAIL] {e}")
        return

    # RAG 체인 생성
    print("\n[Step 3] Creating RAG chain...")
    graph_rag.create_rag_chain(k=args.top_k, expand_context=not args.no_expand)

    # 질문 처리
    if args.question:
        print(f"\n[Question] {args.question}")
        print("\n[Processing...]")

        answer = graph_rag.query(args.question)

        print("\n[Answer]")
        print(answer)
    else:
        # 대화형 모드
        print("\n=== GraphRAG Interactive Mode ===")
        print("Type 'exit' to quit")

        while True:
            try:
                question = input("\nYour question: ").strip()

                if not question:
                    continue

                if question.lower() == 'exit':
                    print("Goodbye!")
                    break

                answer = graph_rag.query(question)
                print(f"\nAnswer:\n{answer}")

            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")


if __name__ == "__main__":
    main()
