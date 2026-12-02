"""
最简单的 RAG 演示入口
运行方式：
    python main.py              # 交互式问答
    python main.py --rebuild    # 强制重建索引后再问答
    python main.py --stream     # 流式输出
"""

import os
os.environ.setdefault("HF_HUB_CACHE", r"D:\projects\agent-practice\02-RAG\.hf_cache")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import argparse
from dotenv import load_dotenv
from rag.pipline import RAGPipeline
from pathlib import Path
DEMO_QUESTIONS = [
    "员工工作满3年可以享受多少天年假？",
    "报销金额超过5000元需要谁审批？",
    "智能客服系统的最低内存要求是多少？",
    "绩效考核D级会有什么后果？",
]

def main():
    
    # ── 初始化 Pipeline ──
    BASE = Path(__file__).parent
    rag = RAGPipeline(
        index_path=BASE/"index",
        top_k=5,
        use_mmr=True,
        stream=False,
    )
    # ── 离线：构建/加载索引 ──
    rag.build_index(doc_dir=BASE/"docs", force_rebuild=False)
    # ── 在线：问答 ──
    if True:
        print("\n" + "=" * 60)
        print("  RAG 演示模式 - 预设问题")
        print("=" * 60)
        for q in DEMO_QUESTIONS:
            answer = rag.ask(q)
            print(f"\n答案：\n{answer}")
            print("-" * 60)
    else:
        print("\n" + "=" * 60)
        print("  RAG 交互问答（输入 'quit' 退出）")
        print("=" * 60)
        while True:
            try:
                question = input("\n请输入问题：").strip()
            except (EOFError, KeyboardInterrupt):
                break

            if not question or question.lower() in ("quit", "exit", "q"):
                print("再见！")
                break

            answer = rag.ask(question)
            print(f"\n【答案】\n{answer}")
    


if __name__ == "__main__":
    main()