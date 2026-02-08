"""
Vector DB Integration with Neo4j
ChromaDB를 사용한 벡터 임베딩 저장 및 Neo4j 연동
"""

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
from .log_parser import LogEntry
import json
import os
try:
    import openai
except ImportError:
    openai = None


class ChromaVectorStore:
    """
    ChromaDB를 사용한 벡터 저장소

    장점:
    - 설치 간단 (pip install chromadb)
    - 별도 서버 불필요
    - 자동 영속성 (파일 저장)
    - 메타데이터 필터링 지원
    """

    def __init__(self, persist_directory: str = "./chroma_db", embedding_provider: str = "local"):
        """
        ChromaDB 초기화

        Args:
            persist_directory: 데이터 저장 디렉토리
            embedding_provider: 임베딩 제공자 ('local' or 'openai')
        """
        print(f"Initializing ChromaDB at {persist_directory} (Provider: {embedding_provider})")
        self.embedding_provider = embedding_provider

        # ChromaDB 클라이언트 생성
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # 임베딩 모델 로드
        if self.embedding_provider == "openai":
            if not openai:
                raise ImportError("OpenAI library is not installed. Run 'pip install openai'")
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is not set")
            self.openai_client = openai.Client(api_key=api_key)
            self.openai_model = "text-embedding-3-small"
            self.embedding_dimension = 1536
            print(f"Initialized OpenAI embedding model: {self.openai_model}")
        else:
            print("Loading local embedding model (sentence-transformers)...")
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            self.embedding_dimension = self.embedding_model.get_sentence_embedding_dimension()
            print(f"Model loaded. Embedding dimension: {self.embedding_dimension}")

        # 컬렉션 생성 또는 로드
        self.collection_name = "log_messages"
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            print(f"Loaded existing collection: {self.collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Neo4j log messages embeddings"}
            )
            print(f"Created new collection: {self.collection_name}")

    def add_log_entries(
        self,
        entries: List[LogEntry],
        neo4j_ids: List[str] = None
    ):
        """
        로그 엔트리를 벡터로 변환하여 저장

        Args:
            entries: LogEntry 객체 리스트
            neo4j_ids: Neo4j에서 생성된 로그 ID 리스트 (연동용)
        """
        if not entries:
            return

        print(f"\nAdding {len(entries)} log entries to ChromaDB...")

        # 메시지 추출
        messages = [entry.message for entry in entries]

        # 임베딩 생성
        print(f"Generating embeddings using {self.embedding_provider}...")
        
        if self.embedding_provider == "openai":
            # OpenAI API는 배치 처리를 자동으로 지원하지만, 너무 큰 배치는 나눌 필요가 있음
            # 여기서는 100개씩 처리
            embeddings = []
            batch_size = 100
            for i in range(0, len(messages), batch_size):
                batch = messages[i:i + batch_size]
                response = self.openai_client.embeddings.create(
                    input=batch,
                    model=self.openai_model
                )
                # 순서대로 결과 추출
                batch_embeddings = [data.embedding for data in response.data]
                embeddings.extend(batch_embeddings)
            
            # numpy array 변환 (호환성 유지)
            import numpy as np
            embeddings = np.array(embeddings)
            
        else:
            # Local SentenceTransformer
            embeddings = self.embedding_model.encode(
                messages,
                batch_size=32,
                show_progress_bar=True,
                convert_to_numpy=True     
            )

        # 문서 ID 생성
        if neo4j_ids:
            doc_ids = neo4j_ids
        else:
            doc_ids = [f"log_{i}" for i in range(len(entries))]

        # 메타데이터 생성
        metadatas = []
        for i, entry in enumerate(entries):
            metadata = {
                'neo4j_id': neo4j_ids[i] if neo4j_ids else doc_ids[i],
                'timestamp': entry.timestamp.isoformat() if entry.timestamp else None,
                'log_level': entry.log_level or 'UNKNOWN',
                'log_class': entry.log_class or 'UNKNOWN',
                'database': entry.database or 'UNKNOWN',
                'is_structured': str(entry.is_structured)
            }
            metadatas.append(metadata)

        # ChromaDB에 추가 (배치 처리)
        print("Storing in ChromaDB...")
        batch_limit = 5000  # ChromaDB max batch size limit (usually 5461)
        total_count = len(doc_ids)
        
        for i in range(0, total_count, batch_limit):
            end = min(i + batch_limit, total_count)
            print(f"  - Inserting batch {i} to {end}...")
            
            self.collection.add(
                embeddings=embeddings[i:end].tolist(),
                documents=messages[i:end],
                metadatas=metadatas[i:end],
                ids=doc_ids[i:end]
            )
        print(f"[OK] Added {total_count} entries to ChromaDB")

    def search(
        self,
        query: str,
        n_results: int = 5,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        의미 기반 검색

        Args:
            query: 검색 쿼리
            n_results: 반환할 결과 수
            filters: 메타데이터 필터 (예: {'log_level': 'ERROR'})

        Returns:
            검색 결과 리스트
        """
        # 쿼리 임베딩 생성
        if self.embedding_provider == "openai":
            response = self.openai_client.embeddings.create(
                input=query,
                model=self.openai_model
            )
            query_embedding = response.data[0].embedding
        else:
            query_embedding = self.embedding_model.encode(query).tolist()

        # ChromaDB where 필터 생성
        where_filter = None
        if filters:
            where_filter = filters

        # 검색 실행
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter
        )

        # 결과 포맷팅
        formatted_results = []
        for i in range(len(results['ids'][0])):
            formatted_results.append({
                'id': results['ids'][0][i],
                'neo4j_id': results['metadatas'][0][i].get('neo4j_id'),
                'document': results['documents'][0][i],
                'distance': results['distances'][0][i] if 'distances' in results else None,
                'metadata': results['metadatas'][0][i]
            })

        return formatted_results

    def get_statistics(self) -> Dict:
        """벡터 저장소 통계"""
        count = self.collection.count()
        return {
            'collection_name': self.collection_name,
            'total_documents': count,
            'embedding_dimension': self.embedding_dimension
        }

    def delete_all(self):
        """모든 데이터 삭제 (테스트용)"""
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.create_collection(name=self.collection_name)
        print(f"[OK] Deleted all data from collection: {self.collection_name}")


class HybridSearch:
    """
    Neo4j + ChromaDB 하이브리드 검색

    구조화된 데이터: Neo4j (그래프 쿼리)
    비구조화된 메시지: ChromaDB (벡터 검색)
    """

    def __init__(self, neo4j_store, chroma_store):
        """
        하이브리드 검색 초기화

        Args:
            neo4j_store: Neo4jGraphStore 인스턴스
            chroma_store: ChromaVectorStore 인스턴스
        """
        self.neo4j = neo4j_store
        self.chroma = chroma_store

    def search_by_semantic_and_filter(
        self,
        query: str,
        log_level: Optional[str] = None,
        database: Optional[str] = None,
        n_results: int = 10
    ) -> List[Dict]:
        """
        의미 검색 + 구조화된 필터링

        Args:
            query: 검색 쿼리 (의미 기반)
            log_level: 로그 레벨 필터 (INFO, WARN, ERROR)
            database: 데이터베이스 필터
            n_results: 반환할 결과 수

        Returns:
            검색 결과 리스트
        """
        # Step 1: ChromaDB에서 의미 기반 검색
        filters = {}
        if log_level:
            filters['log_level'] = log_level
        if database:
            filters['database'] = database

        vector_results = self.chroma.search(
            query=query,
            n_results=n_results,
            filters=filters if filters else None
        )

        # Step 2: Neo4j에서 추가 정보 조회
        enriched_results = []
        for result in vector_results:
            neo4j_id = result['neo4j_id']

            # Neo4j에서 관련 정보 가져오기
            try:
                with self.neo4j.driver.session(database=self.neo4j.database) as session:
                    cypher_result = session.run(
                        """
                        MATCH (event:LogEvent {id: $id})
                        OPTIONAL MATCH (event)-[:LOGGED_BY]->(class:LogClass)
                        OPTIONAL MATCH (event)-[:BELONGS_TO]->(db:Database)
                        OPTIONAL MATCH (event)-[:HAS_LEVEL]->(level:LogLevel)
                        RETURN event, class.name AS class_name,
                               db.name AS db_name, level.level AS log_level
                        """,
                        id=neo4j_id
                    )

                    record = cypher_result.single()
                    if record:
                        enriched_results.append({
                            'neo4j_id': neo4j_id,
                            'message': result['document'],
                            'similarity': 1 - result['distance'] if result['distance'] else None,
                            'timestamp': result['metadata'].get('timestamp'),
                            'log_level': record['log_level'],
                            'class_name': record['class_name'],
                            'database': record['db_name'],
                            'neo4j_node': dict(record['event'])
                        })
            except Exception as e:
                # Neo4j 조회 실패 시 벡터 결과만 반환
                enriched_results.append(result)

        return enriched_results

    def find_similar_logs_in_context(
        self,
        log_id: str,
        n_results: int = 5
    ) -> List[Dict]:
        """
        특정 로그와 유사한 로그를 찾고 그래프 컨텍스트 포함

        Args:
            log_id: Neo4j 로그 ID
            n_results: 반환할 결과 수

        Returns:
            유사 로그 + 그래프 컨텍스트
        """
        # Step 1: Neo4j에서 원본 로그 가져오기
        with self.neo4j.driver.session(database=self.neo4j.database) as session:
            result = session.run(
                """
                MATCH (event:LogEvent {id: $id})
                RETURN event.message AS message
                """,
                id=log_id
            )
            record = result.single()
            if not record:
                return []

            query_message = record['message']

        # Step 2: 유사한 로그 검색
        similar_logs = self.search_by_semantic_and_filter(
            query=query_message,
            n_results=n_results + 1  # 자기 자신 제외
        )

        # 자기 자신 제외
        similar_logs = [log for log in similar_logs if log['neo4j_id'] != log_id]

        return similar_logs[:n_results]


def main():
    """테스트 및 예제"""
    from log_parser import Neo4jLogParser
    from neo4j_graph_schema import Neo4jGraphStore
    import hashlib

    print("=" * 80)
    print("Vector DB Integration Test - ChromaDB + Neo4j")
    print("=" * 80)

    # 1. 로그 파싱
    print("\n[1] Parsing log file...")
    parser = Neo4jLogParser()
    entries = parser.parse_file("logs/debug_20251019_DB01.log")
    print(f"Parsed {len(entries)} log entries")

    # 샘플 데이터 (처음 100개만)
    sample_entries = entries[:100]
    print(f"Using sample: {len(sample_entries)} entries")

    # 2. Neo4j에 저장 (ID 생성)
    print("\n[2] Generating Neo4j IDs...")
    neo4j_ids = []
    for i, entry in enumerate(sample_entries):
        id_str = f"{entry.timestamp}_{entry.log_class}_{entry.database}_{i}"
        log_id = hashlib.md5(id_str.encode()).hexdigest()
        neo4j_ids.append(log_id)

    # 3. ChromaDB에 저장
    print("\n[3] Storing in ChromaDB...")
    chroma_store = ChromaVectorStore(persist_directory="./chroma_db")
    chroma_store.add_log_entries(sample_entries, neo4j_ids)

    # 4. 통계 출력
    stats = chroma_store.get_statistics()
    print(f"\n=== ChromaDB Statistics ===")
    print(f"Collection: {stats['collection_name']}")
    print(f"Total Documents: {stats['total_documents']}")
    print(f"Embedding Dimension: {stats['embedding_dimension']}")

    # 5. 의미 검색 테스트
    print("\n[4] Testing semantic search...")
    query = "Raft log pruning"
    results = chroma_store.search(query, n_results=5)

    print(f"\nQuery: '{query}'")
    print(f"Found {len(results)} results:")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. Neo4j ID: {result['neo4j_id']}")
        print(f"   Distance: {result['distance']:.4f}")
        print(f"   Level: {result['metadata']['log_level']}")
        print(f"   Message: {result['document'][:100]}...")

    # 6. 필터링 검색 테스트
    print("\n[5] Testing filtered search...")
    results = chroma_store.search(
        query="database operation",
        n_results=5,
        filters={'log_level': 'INFO'}
    )
    print(f"\nFiltered search (INFO level only): {len(results)} results")

    print("\n" + "=" * 80)
    print("Test completed!")
    print("=" * 80)


if __name__ == '__main__':
    main()
