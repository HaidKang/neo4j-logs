"""
ChromaRAG - ChromaDB + LangChain Retriever + LLM

Hybrid Search에 LLM 답변 생성 기능을 추가한 간단한 RAG 구현
Neo4j Vector Index 없이 ChromaDB만으로 작동
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# 환경 변수 로드
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

import chromadb
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough


class ChromaRAG:
    """
    ChromaDB 기반의 간단한 RAG 구현

    Neo4j Vector Index 없이 ChromaDB + LangChain만 사용
    """

    def __init__(
        self,
        chroma_path: str = "./chroma_db",
        collection_name: str = "neo4j_logs",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        llm_model: str = "gpt-4o-mini",
        openai_api_key: Optional[str] = None
    ):
        """
        ChromaRAG 초기화

        Args:
            chroma_path: ChromaDB 경로
            collection_name: ChromaDB 컬렉션 이름
            embedding_model: 임베딩 모델명
            llm_model: LLM 모델명
            openai_api_key: OpenAI API 키
        """
        self.chroma_path = chroma_path
        self.collection_name = collection_name

        # 임베딩 모델 초기화
        print(f"[ChromaRAG] Initializing embedding model: {embedding_model}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

        # ChromaDB 클라이언트 초기화
        print(f"[ChromaRAG] Connecting to ChromaDB: {chroma_path}")
        self.chroma_client = chromadb.PersistentClient(path=chroma_path)

        # LangChain Chroma Vector Store
        self.vector_store = Chroma(
            client=self.chroma_client,
            collection_name=collection_name,
            embedding_function=self.embeddings
        )

        # LLM 초기화
        api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY in .env")

        print(f"[ChromaRAG] Initializing LLM: {llm_model}")
        self.llm = ChatOpenAI(
            model=llm_model,
            temperature=0,
            api_key=api_key
        )

        # RAG 체인
        self.qa_chain = None

        print("[ChromaRAG] Initialization complete!")

    def create_rag_chain(self, k: int = 5) -> None:
        """
        RAG 체인 생성 (최신 LangChain LCEL 방식)

        Args:
            k: 검색할 로그 수
        """
        # 프롬프트 템플릿
        prompt_template = """당신은 Neo4j 로그 분석 전문가입니다.
아래의 로그들을 분석하여 질문에 답변해주세요.

로그 데이터:
{context}

질문: {question}

답변 가이드:
1. 로그에서 발견된 주요 패턴이나 문제를 요약하세요
2. 에러나 경고가 있다면 원인을 추론하세요
3. 시간순으로 발생한 이벤트를 설명하세요
4. 가능한 해결 방법을 제안하세요

답변:"""

        prompt = ChatPromptTemplate.from_template(prompt_template)

        # Retriever 생성
        retriever = self.vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": k}
        )

        # 문서 포맷팅 함수
        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)

        # LCEL 체인 생성
        self.qa_chain = (
            {
                "context": retriever | format_docs,
                "question": RunnablePassthrough()
            }
            | prompt
            | self.llm
            | StrOutputParser()
        )

        self.retriever = retriever  # 소스 문서 조회용
        self.k = k

        print(f"[ChromaRAG] RAG chain created (k={k})")

    def query(self, question: str, k: int = 5) -> Dict[str, Any]:
        """
        질문에 대한 답변 생성

        Args:
            question: 질문
            k: 검색할 로그 수

        Returns:
            {
                'answer': str,           # LLM 답변
                'source_documents': [],  # 소스 문서들
                'num_sources': int       # 소스 개수
            }
        """
        # RAG 체인이 없으면 생성
        if not self.qa_chain:
            self.create_rag_chain(k=k)

        print(f"[ChromaRAG] Processing question: {question}")

        # 질문 처리 (LCEL 방식)
        answer = self.qa_chain.invoke(question)

        # 소스 문서 조회
        source_docs = self.retriever.invoke(question)

        return {
            'answer': answer,
            'source_documents': source_docs,
            'num_sources': len(source_docs)
        }

    def search_only(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        LLM 없이 벡터 검색만 수행 (기존 Hybrid Search와 동일)

        Args:
            query: 검색 쿼리
            k: 검색할 로그 수

        Returns:
            검색 결과 리스트
        """
        results = self.vector_store.similarity_search_with_score(query, k=k)

        formatted_results = []
        for doc, score in results:
            formatted_results.append({
                'content': doc.page_content,
                'metadata': doc.metadata,
                'similarity': 1 - score  # ChromaDB는 distance 반환, similarity로 변환
            })

        return formatted_results


def main():
    """ChromaRAG 사용 예제"""
    import argparse

    parser = argparse.ArgumentParser(description='ChromaRAG - ChromaDB + LangChain + LLM')
    parser.add_argument('--question', '-q', required=True, help='Question to ask')
    parser.add_argument('--top-k', type=int, default=5, help='Number of logs to retrieve')
    parser.add_argument('--search-only', action='store_true', help='Search only (no LLM)')
    parser.add_argument('--chroma-path', default='./chroma_db', help='ChromaDB path')

    args = parser.parse_args()

    print("\n" + "=" * 80)
    print("ChromaRAG - Simple RAG with ChromaDB")
    print("=" * 80)
    print(f"\nQuestion: {args.question}")
    print(f"Mode: {'Search Only' if args.search_only else 'RAG (Search + LLM)'}")
    print("=" * 80 + "\n")

    # ChromaRAG 초기화
    chroma_rag = ChromaRAG(chroma_path=args.chroma_path)

    if args.search_only:
        # 검색만
        results = chroma_rag.search_only(args.question, k=args.top_k)

        print(f"\n[Found {len(results)} results]\n")
        for i, result in enumerate(results, 1):
            print(f"{i}. Similarity: {result['similarity']:.4f}")
            print(f"   {result['content'][:200]}...")
            print(f"   Metadata: {result['metadata']}\n")
    else:
        # RAG (검색 + LLM 답변)
        result = chroma_rag.query(args.question, k=args.top_k)

        print("\n" + "-" * 80)
        print("ANSWER:")
        print("-" * 80)
        print(result['answer'])
        print("\n" + "-" * 80)
        print(f"Based on {result['num_sources']} log entries")
        print("-" * 80)


if __name__ == "__main__":
    main()
