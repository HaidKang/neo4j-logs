"""
Vector Embedding Module for Log Messages
비구조화된 로그 메시지를 벡터 임베딩으로 변환하여 의미 기반 검색을 지원
"""

from typing import List, Dict, Optional, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from log_parser import LogEntry
import json
import pickle
from pathlib import Path


class LogEmbedder:
    """
    로그 메시지를 벡터 임베딩으로 변환하는 클래스

    사용하는 모델:
    - sentence-transformers/all-MiniLM-L6-v2: 경량 모델 (384차원)
    - sentence-transformers/all-mpnet-base-v2: 고성능 모델 (768차원)
    """

    def __init__(self, model_name: str = 'sentence-transformers/all-MiniLM-L6-v2'):
        """
        임베딩 모델 초기화

        Args:
            model_name: 사용할 sentence-transformer 모델 이름
        """
        print(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        print(f"Model loaded. Embedding dimension: {self.embedding_dim}")

    def embed_message(self, message: str) -> np.ndarray:
        """
        단일 메시지를 벡터 임베딩으로 변환

        Args:
            message: 로그 메시지

        Returns:
            벡터 임베딩 (numpy array)
        """
        return self.model.encode(message, convert_to_numpy=True)

    def embed_messages(self, messages: List[str], batch_size: int = 32) -> np.ndarray:
        """
        여러 메시지를 배치로 벡터 임베딩으로 변환

        Args:
            messages: 로그 메시지 리스트
            batch_size: 배치 크기

        Returns:
            벡터 임베딩 배열 (numpy array)
        """
        return self.model.encode(
            messages,
            batch_size=batch_size,
            convert_to_numpy=True,
            show_progress_bar=True
        )

    def embed_log_entries(self, entries: List[LogEntry]) -> List[Tuple[str, np.ndarray]]:
        """
        LogEntry 리스트를 벡터 임베딩으로 변환

        Args:
            entries: LogEntry 객체 리스트

        Returns:
            (log_id, embedding) 튜플 리스트
        """
        messages = [entry.message for entry in entries]
        embeddings = self.embed_messages(messages)

        results = []
        for i, (entry, embedding) in enumerate(zip(entries, embeddings)):
            log_id = f"{entry.timestamp}_{i}" if entry.timestamp else f"no_timestamp_{i}"
            results.append((log_id, embedding))

        return results

    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        두 임베딩 간의 코사인 유사도 계산

        Args:
            embedding1: 첫 번째 임베딩
            embedding2: 두 번째 임베딩

        Returns:
            코사인 유사도 (-1 ~ 1)
        """
        return np.dot(embedding1, embedding2) / (
            np.linalg.norm(embedding1) * np.linalg.norm(embedding2)
        )

    def find_similar_messages(
        self,
        query_embedding: np.ndarray,
        embeddings: List[np.ndarray],
        top_k: int = 5
    ) -> List[Tuple[int, float]]:
        """
        쿼리와 유사한 메시지 찾기

        Args:
            query_embedding: 쿼리 임베딩
            embeddings: 비교할 임베딩 리스트
            top_k: 반환할 상위 결과 개수

        Returns:
            (인덱스, 유사도 점수) 튜플 리스트
        """
        similarities = []
        for i, emb in enumerate(embeddings):
            sim = self.compute_similarity(query_embedding, emb)
            similarities.append((i, sim))

        # 유사도 내림차순 정렬
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]


class VectorStore:
    """
    벡터 임베딩을 저장하고 검색하는 클래스

    저장 포맷:
    - embeddings.npy: numpy 배열 (N x D)
    - metadata.json: 메타데이터 (log_id, message, timestamp 등)
    """

    def __init__(self, storage_dir: str = "./vector_storage"):
        """
        벡터 저장소 초기화

        Args:
            storage_dir: 벡터 임베딩 저장 디렉토리
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self.embeddings_file = self.storage_dir / "embeddings.npy"
        self.metadata_file = self.storage_dir / "metadata.json"

        self.embeddings: Optional[np.ndarray] = None
        self.metadata: List[Dict] = []

        # 기존 데이터 로드
        self.load()

    def add_embeddings(
        self,
        entries: List[LogEntry],
        embeddings: np.ndarray
    ):
        """
        임베딩과 메타데이터 추가

        Args:
            entries: LogEntry 객체 리스트
            embeddings: 임베딩 배열
        """
        if self.embeddings is None:
            self.embeddings = embeddings
        else:
            self.embeddings = np.vstack([self.embeddings, embeddings])

        for i, entry in enumerate(entries):
            metadata = {
                'index': len(self.metadata),
                'timestamp': entry.timestamp.isoformat() if entry.timestamp else None,
                'log_level': entry.log_level,
                'log_class': entry.log_class,
                'database': entry.database,
                'database_id': entry.database_id,
                'message': entry.message,
                'is_structured': entry.is_structured
            }
            self.metadata.append(metadata)

    def save(self):
        """임베딩과 메타데이터를 파일에 저장"""
        if self.embeddings is not None:
            np.save(self.embeddings_file, self.embeddings)
            print(f"Saved {len(self.embeddings)} embeddings to {self.embeddings_file}")

        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)
            print(f"Saved {len(self.metadata)} metadata entries to {self.metadata_file}")

    def load(self):
        """파일에서 임베딩과 메타데이터 로드"""
        if self.embeddings_file.exists():
            self.embeddings = np.load(self.embeddings_file)
            print(f"Loaded {len(self.embeddings)} embeddings from {self.embeddings_file}")

        if self.metadata_file.exists():
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            print(f"Loaded {len(self.metadata)} metadata entries from {self.metadata_file}")

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        유사한 로그 메시지 검색

        Args:
            query_embedding: 쿼리 임베딩
            top_k: 반환할 상위 결과 개수
            filters: 필터 조건 (log_level, database 등)

        Returns:
            검색 결과 리스트 (메타데이터 + 유사도)
        """
        if self.embeddings is None or len(self.embeddings) == 0:
            return []

        # 필터링
        valid_indices = list(range(len(self.metadata)))
        if filters:
            valid_indices = []
            for i, meta in enumerate(self.metadata):
                match = True
                for key, value in filters.items():
                    if meta.get(key) != value:
                        match = False
                        break
                if match:
                    valid_indices.append(i)

        if not valid_indices:
            return []

        # 유사도 계산
        similarities = []
        for idx in valid_indices:
            emb = self.embeddings[idx]
            sim = np.dot(query_embedding, emb) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(emb)
            )
            similarities.append((idx, sim))

        # 정렬 및 상위 k개 반환
        similarities.sort(key=lambda x: x[1], reverse=True)
        results = []
        for idx, sim in similarities[:top_k]:
            result = self.metadata[idx].copy()
            result['similarity'] = float(sim)
            results.append(result)

        return results

    def get_statistics(self) -> Dict:
        """벡터 저장소 통계 정보"""
        return {
            'total_embeddings': len(self.embeddings) if self.embeddings is not None else 0,
            'embedding_dimension': self.embeddings.shape[1] if self.embeddings is not None else 0,
            'total_metadata': len(self.metadata),
            'storage_size_mb': self.embeddings_file.stat().st_size / (1024 * 1024) if self.embeddings_file.exists() else 0
        }


def main():
    """테스트용 메인 함수"""
    from log_parser import Neo4jLogParser

    # 로그 파싱
    print("Parsing log file...")
    parser = Neo4jLogParser()
    entries = parser.parse_file("logs/debug_20251019_DB01.log")
    print(f"Parsed {len(entries)} log entries")

    # 임베딩 생성
    print("\nGenerating embeddings...")
    embedder = LogEmbedder()

    # 샘플로 처음 100개만 처리
    sample_entries = entries[:100]
    embeddings = embedder.embed_messages([e.message for e in sample_entries])

    # 벡터 저장소에 저장
    print("\nSaving to vector store...")
    store = VectorStore("./vector_storage")
    store.add_embeddings(sample_entries, embeddings)
    store.save()

    # 통계 출력
    stats = store.get_statistics()
    print("\n=== Vector Store Statistics ===")
    print(f"Total Embeddings: {stats['total_embeddings']}")
    print(f"Embedding Dimension: {stats['embedding_dimension']}")
    print(f"Storage Size: {stats['storage_size_mb']:.2f} MB")

    # 검색 테스트
    print("\n=== Semantic Search Test ===")
    query = "Raft log pruning"
    query_embedding = embedder.embed_message(query)

    results = store.search(query_embedding, top_k=5)
    print(f"\nQuery: '{query}'")
    print(f"Found {len(results)} results:")
    for i, result in enumerate(results):
        print(f"\n{i+1}. Similarity: {result['similarity']:.4f}")
        print(f"   Level: {result['log_level']}")
        print(f"   Database: {result['database']}")
        print(f"   Message: {result['message'][:100]}...")


if __name__ == '__main__':
    main()
