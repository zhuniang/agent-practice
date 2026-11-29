import os
os.environ.setdefault("HF_HUB_CACHE", r"D:\projects\agent-practice\02-RAG\.hf_cache")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from rag.pipeline import RAGPipeline
from pathlib import Path
DEMO_QUESTIONS = [
    "员工工作满3年可以享受多少天年假？",
    "报销金额超过5000元需要谁审批？",
    "智能客服系统的最低内存要求是多少？",
    "绩效考核D级会有什么后果？",
]

def main():

    BASE = Path(__file__).parent
    ragpipeline = RAGPipeline(
        index_path=str(BASE / "index"),
        top_k=5,
        use_mmr=True,
    )
    if not ragpipeline.vectorstore.load():
        ragpipeline.build_index(dir_path=BASE / "docs")
        ragpipeline.vectorstore.save()
    for q in DEMO_QUESTIONS:
        print("="*60)
        print(f"User >> {q}")
        print("="*60)
        resp = ragpipeline.ask(question=q)
        print("="*60)
        print(f"Anwser >> {resp}")
        print("="*60)


if __name__ == "__main__":
    main()
