"""
Gradio Web UI for Unified Search

터미널 대신 웹 브라우저에서 사용할 수 있는 챗봇 인터페이스
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import gradio as gr

# Windows 콘솔 인코딩 문제 해결
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# 프로젝트 루트를 import 경로에 추가
sys.path.insert(0, str(Path(__file__).parent))

# 환경 변수 로드
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

from core.unified_search import UnifiedSearch


class GradioSearchApp:
    """Gradio 웹 인터페이스"""

    def __init__(self):
        """앱 초기화"""
        self.unified_search = None
        self.chat_history = []

    def initialize_search(self):
        """UnifiedSearch 초기화 (lazy loading)"""
        if self.unified_search is None:
            print("Initializing Unified Search...")
            self.unified_search = UnifiedSearch(
                neo4j_uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
                neo4j_username=os.getenv('NEO4J_USERNAME', 'neo4j'),
                neo4j_password=os.getenv('NEO4J_PASSWORD'),
                openai_api_key=os.getenv('OPENAI_API_KEY'),
                verbose=False  # Gradio에서는 verbose 끄기
            )
            print("Unified Search initialized!")

    def chat(self, message, history, method_choice, progress=None):
        """
        챗봇 응답 생성

        Args:
            message: 사용자 메시지
            history: 대화 이력
            method_choice: 검색 방법 선택

        Returns:
            응답 텍스트
        """
        if not message.strip():
            return "질문을 입력해주세요."

        # 진행률 표시 객체가 없으면 더미 객체 생성
        if progress is None:
            class DummyProgress:
                def __call__(self, *args, **kwargs): pass
            progress = DummyProgress()

        try:
            # UnifiedSearch 초기화
            progress(0.1, desc="시스템 초기화 중...")
            self.initialize_search()

            # 방법 매핑
            method_map = {
                "🎯 자동 선택 (Auto)": "auto",
                "🔍 Text2Cypher (정확한 검색)": "text2cypher",
                "🧠 GraphRAG (의미 검색)": "graphrag",
                "✨ HybridGraphRAG (최고 품질)": "hybrid",
                "🗄️ ChromaRAG (간단한 벡터 검색)": "chroma"
            }
            method = method_map.get(method_choice, "auto")

            # 검색 실행
            progress(0.3, desc=f"검색 실행 중 ({method})...")
            
            # UnifiedSearch 내부에서 진행 상황을 알 수 없으므로, 
            # 여기서는 단계별로 메시지만 업데이트합니다.
            if method == "auto":
                progress(0.4, desc="질문 의도 분석 중...")
            elif method == "text2cypher":
                progress(0.4, desc="Cypher 쿼리 생성 중...")
            elif method == "graphrag":
                progress(0.4, desc="벡터 검색 및 그래프 탐색 중...")
            elif method == "hybrid":
                progress(0.4, desc="하이브리드 검색 수행 중 (시간이 소요될 수 있습니다)...")
            
            result = self.unified_search.search(message, method=method)
            
            progress(0.8, desc="답변 생성 중...")

            # 응답 포맷팅
            response = self._format_response(result)
            
            progress(1.0, desc="완료!")
            return response

        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            return f"❌ 에러 발생: {str(e)}\n\n```\n{error_detail}\n```"

    def _format_response(self, result):
        """검색 결과를 Gradio에 맞게 포맷팅"""
        method = result['method']
        answer = result['answer']

        # 방법 이모지 및 설명
        method_info = {
            'text2cypher': ('🔍', 'Text2Cypher', '정확한 Cypher 쿼리'),
            'graphrag': ('🧠', 'GraphRAG', '의미 검색 + 컨텍스트'),
            'hybrid': ('✨', 'HybridGraphRAG', 'Text2Cypher + GraphRAG 통합'),
            'chroma': ('🗄️', 'ChromaRAG', 'ChromaDB 벡터 검색')
        }

        emoji, name, desc = method_info.get(method, ('🔎', method.upper(), ''))

        response = f"{emoji} **사용된 방법**: {name}\n"
        response += f"_{desc}_\n\n"
        response += "---\n\n"
        response += f"**답변**:\n\n{answer}\n\n"

        # Text2Cypher 또는 Hybrid인 경우 Cypher 쿼리 추가
        if result.get('cypher_query'):
            response += "---\n\n"
            response += "**생성된 Cypher 쿼리**:\n\n"
            response += f"```cypher\n{result['cypher_query']}\n```\n\n"

        # Hybrid인 경우 Cypher 필터 추가
        if result.get('cypher_filter'):
            response += "---\n\n"
            response += "**Cypher 필터**:\n\n"
            response += f"```cypher\n{result['cypher_filter']}\n```\n\n"

        return response

    def compare_methods(self, message):
        """
        여러 방법 비교

        Args:
            message: 사용자 질문

        Returns:
            비교 결과
        """
        if not message.strip():
            return "질문을 입력해주세요."

        try:
            self.initialize_search()

            response = "## 검색 방법 비교\n\n"
            response += f"**질문**: {message}\n\n"
            response += "---\n\n"

            methods = [
                ("text2cypher", "🔍 Text2Cypher"),
                ("graphrag", "🧠 GraphRAG"),
                ("hybrid", "✨ HybridGraphRAG"),
                ("chroma", "🗄️ ChromaRAG")
            ]

            for method_key, method_name in methods:
                try:
                    result = self.unified_search.search(message, method=method_key)

                    response += f"### {method_name}\n\n"
                    response += f"{result['answer']}\n\n"

                    if result.get('cypher_query'):
                        response += "**Cypher 쿼리**:\n"
                        response += f"```cypher\n{result['cypher_query']}\n```\n\n"

                    if result.get('cypher_filter'):
                        response += "**Cypher 필터**:\n"
                        response += f"```cypher\n{result['cypher_filter']}\n```\n\n"

                    response += "---\n\n"

                except Exception as e:
                    response += f"### {method_name}\n\n"
                    response += f"❌ 에러: {str(e)}\n\n"
                    response += "---\n\n"

            return response

        except Exception as e:
            return f"❌ 에러 발생: {str(e)}"


def create_gradio_interface():
    """Gradio 인터페이스 생성"""

    app = GradioSearchApp()

    # 커스텀 CSS
    custom_css = """
    .gradio-container {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    .chat-message {
        font-size: 16px;
    }
    """

    with gr.Blocks(css=custom_css, title="Neo4j 로그 분석 시스템", theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            """
            # 🔎 Neo4j 로그 분석 시스템 (GraphRAG)

            자연어로 질문하면 자동으로 최적의 검색 방법을 선택합니다.

            **5가지 검색 방법**:
            - 🔍 **Text2Cypher**: 정확한 조건 검색 (날짜, 서버명, 통계, 집계)
            - 🧠 **GraphRAG**: 의미 기반 검색 + 원인 분석 (패턴, 컨텍스트)
            - ✨ **HybridGraphRAG**: Text2Cypher + GraphRAG 통합 (최고 품질)
            - 🗄️ **ChromaRAG**: ChromaDB 간단한 벡터 검색 (Neo4j 불필요)
            - 🎯 **자동 선택**: 질문을 분석하여 최적의 방법 자동 선택
            """
        )

        with gr.Tab("💬 챗봇"):
            with gr.Row():
                with gr.Column(scale=3):
                    chatbot = gr.Chatbot(
                        label="대화",
                        height=500,
                        show_copy_button=True,
                        avatar_images=(None, "🤖")
                    )

                    with gr.Row():
                        msg = gr.Textbox(
                            label="질문 입력",
                            placeholder="예: DB01에서 20251105에 connect 에러가 발생한 내용",
                            lines=2,
                            scale=4
                        )
                        submit = gr.Button("전송", variant="primary", scale=1)

                with gr.Column(scale=1):
                    method_choice = gr.Radio(
                        choices=[
                            "🎯 자동 선택 (Auto)",
                            "🔍 Text2Cypher (정확한 검색)",
                            "🧠 GraphRAG (의미 검색)",
                            "✨ HybridGraphRAG (최고 품질)",
                            "🗄️ ChromaRAG (간단한 벡터 검색)"
                        ],
                        value="🎯 자동 선택 (Auto)",
                        label="검색 방법",
                        info="자동 선택을 추천합니다"
                    )

                    gr.Markdown(
                        """
                        ### 📝 예제 질문

                        **Text2Cypher**:
                        - DB01에서 2025-11-05에 에러 개수
                        - server1의 로그 레벨별 분포
                        - 각 데이터베이스별 에러 통계

                        **GraphRAG**:
                        - Raft 합의 에러가 왜 발생했나요?
                        - connection timeout 패턴 분석
                        - 메모리 부족 문제 조사

                        **HybridGraphRAG** ✨:
                        - DB01에서 20251105 connection error 원인
                        - server1의 최근 ERROR 패턴 분석

                        **ChromaRAG** 🗄️:
                        - connection error 관련 로그 검색
                        - timeout 문제 분석
                        - 에러 패턴 찾기
                        """
                    )

            clear = gr.Button("대화 초기화")

            def respond(message, history, method, progress=gr.Progress()):
                """챗봇 응답"""
                bot_message = app.chat(message, history, method, progress)
                history.append((message, bot_message))
                return "", history

            msg.submit(respond, [msg, chatbot, method_choice], [msg, chatbot])
            submit.click(respond, [msg, chatbot, method_choice], [msg, chatbot])
            clear.click(lambda: [], None, chatbot, queue=False)

        with gr.Tab("⚖️ 비교"):
            gr.Markdown(
                """
                ## 검색 방법 비교

                동일한 질문에 대해 세 가지 방법(Text2Cypher, GraphRAG, HybridGraphRAG)의 결과를 비교합니다.
                """
            )

            with gr.Row():
                compare_input = gr.Textbox(
                    label="질문",
                    placeholder="예: connection error 분석",
                    lines=2
                )
                compare_btn = gr.Button("비교 실행", variant="primary")

            compare_output = gr.Markdown(label="비교 결과")

            compare_btn.click(
                app.compare_methods,
                inputs=compare_input,
                outputs=compare_output
            )

        with gr.Tab("ℹ️ 도움말"):
            gr.Markdown(
                """
                ## 사용 가이드

                ### 🔍 Text2Cypher
                **언제 사용하나요?**
                - 정확한 조건으로 검색할 때
                - 개수, 통계, 분포 등 집계 쿼리
                - 특정 날짜, 서버, 데이터베이스 지정

                **예제**:
                - "DB01에서 2025-11-05에 ERROR 로그 개수"
                - "server1의 로그 레벨별 분포"
                - "각 데이터베이스별 에러 통계"

                **장점**: 정확한 필터링, 빠른 집계
                **단점**: 의미 검색 불가능

                ---

                ### 🧠 GraphRAG
                **언제 사용하나요?**
                - 의미적으로 유사한 로그 검색
                - 에러 원인 분석 ("왜 발생했나요?")
                - 패턴 분석 ("반복되는 문제")
                - 이전/이후 컨텍스트가 중요한 경우

                **예제**:
                - "connection 문제가 왜 발생했나요?"
                - "timeout 에러 패턴 분석"
                - "메모리 부족 문제 조사"

                **장점**: 의미 검색, 컨텍스트 확장, 원인 분석
                **단점**: 정확한 조건 지정 어려움

                ---

                ### ✨ HybridGraphRAG (NEW!)
                **언제 사용하나요?**
                - 정확한 조건 + 의미 분석이 모두 필요한 경우
                - 특정 서버/날짜의 에러를 깊이 분석해야 하는 경우
                - 최고의 정확도가 필요한 경우

                **예제**:
                - "DB01에서 20251105에 발생한 connection error의 원인 분석"
                - "server1의 최근 ERROR 로그 패턴을 분석해줘"
                - "2025-11-05 14:00~15:00 사이 Raft 에러가 왜 발생했나요?"

                **장점**: 최고의 정확도와 컨텍스트
                **단점**: 가장 높은 비용, 가장 느린 응답

                **작동 방식**:
                1. Text2Cypher가 질문에서 Cypher 필터 자동 추출
                2. GraphRAG가 필터링된 로그에서 의미 검색
                3. 그래프 컨텍스트 확장 (이전/이후 로그)
                4. LLM이 모든 컨텍스트 기반 답변 생성

                ---

                ### 🎯 자동 선택
                질문을 분석하여 자동으로 최적의 방법을 선택합니다 (추천).

                **선택 기준**:
                - 날짜, 서버명, DB명 → Text2Cypher
                - 개수, 통계, 분포 → Text2Cypher
                - 왜, 원인, 패턴 → GraphRAG
                - 분석, 조사, 확인 → GraphRAG

                ---

                ## 비교표

                | 특징 | Text2Cypher | GraphRAG | HybridGraphRAG |
                |------|-------------|----------|----------------|
                | 벡터 검색 | ❌ | ✅ | ✅ |
                | 정확한 필터 | ✅ | ❌ | ✅ |
                | 의미 분석 | ❌ | ✅ | ✅ |
                | 컨텍스트 확장 | 수동 | ✅ | ✅ |
                | LLM 비용 | 중간 | 높음 | 매우 높음 |
                | 응답 속도 | 중간 | 느림 | 가장 느림 |
                | 정확도 | 높음 | 높음 | 최고 |

                ---

                ## 시스템 요구사항

                - ✅ Neo4j 데이터베이스 실행 중
                - ✅ OpenAI API 키 설정 (.env 파일)
                - ✅ ChromaDB 임베딩 데이터 존재
                - ✅ Neo4j Vector Index 생성 완료

                ## 문제 해결

                **에러가 발생하면**:
                1. 터미널 로그 확인
                2. Neo4j 연결 확인 (http://localhost:7474)
                3. .env 파일의 설정 확인
                4. `python core/setup_vector_index.py` 실행 확인
                """
            )

        with gr.Tab("⚙️ 설정"):
            gr.Markdown(
                """
                ## 시스템 설정

                현재 설정은 `.env` 파일에서 관리됩니다.
                """
            )

            with gr.Row():
                with gr.Column():
                    gr.Markdown(
                        f"""
                        ### Neo4j 설정
                        - **URI**: {os.getenv('NEO4J_URI', 'bolt://localhost:7687')}
                        - **Username**: {os.getenv('NEO4J_USERNAME', 'neo4j')}
                        - **Password**: {'✓ 설정됨' if os.getenv('NEO4J_PASSWORD') else '✗ 미설정'}
                        """
                    )

                with gr.Column():
                    gr.Markdown(
                        f"""
                        ### OpenAI 설정
                        - **API Key**: {'✓ 설정됨' if os.getenv('OPENAI_API_KEY') else '✗ 미설정'}
                        - **LLM 모델**: gpt-4o-mini
                        - **임베딩**: sentence-transformers/all-MiniLM-L6-v2 (384차원)
                        """
                    )

            gr.Markdown(
                """
                ### 검색 방법별 설정

                **Text2Cypher**:
                - LLM: gpt-4o-mini (Cypher 생성)
                - 데이터베이스: Neo4j

                **GraphRAG**:
                - LLM: gpt-4o-mini (답변 생성)
                - 임베딩: all-MiniLM-L6-v2
                - 벡터 인덱스: Neo4j Vector Index (384차원)

                **HybridGraphRAG**:
                - Text2Cypher + GraphRAG 결합
                - 가장 높은 리소스 사용
                """
            )

    return demo


def main():
    """Gradio 앱 실행"""
    print("=" * 80)
    print("Neo4j 로그 분석 시스템 - Gradio Web UI")
    print("=" * 80)
    print()
    print("🚀 5가지 검색 방법 지원:")
    print("  🔍 Text2Cypher - 정확한 조건 검색")
    print("  🧠 GraphRAG - 의미 검색 + 분석")
    print("  ✨ HybridGraphRAG - Text2Cypher + GraphRAG 통합 (NEW!)")
    print("  🗄️ ChromaRAG - 간단한 벡터 검색 (Neo4j 불필요)")
    print("  🎯 자동 선택 - 최적의 방법 자동 선택")
    print()
    print("웹 브라우저가 자동으로 열립니다...")
    print("수동으로 열려면: http://localhost:7860")
    print()
    print("종료하려면 Ctrl+C를 누르세요.")
    print("=" * 80)

    # Gradio 인터페이스 생성 및 실행
    demo = create_gradio_interface()
    demo.launch(
        server_name="0.0.0.0",  # 외부 접속 허용
        server_port=7860,
        share=False,  # True로 설정하면 공개 URL 생성
        show_error=True
    )


if __name__ == "__main__":
    main()
