"""
在线问答 Step 2：LLM 生成器
拼装 Prompt（系统指令 + 检索上下文 + 用户问题）→ DeepSeek 生成答案
"""
from dataclasses import dataclass,field
from dotenv import load_dotenv
from pathlib import Path
from openai import OpenAI
from rag.chunker import Chunk
import os
SYSTEM_PROMPT = (
    "你是一个专业的知识库问答助手，请根据用户的问题回答问题。"
    "请严格根据下面提供的【参考资料】回答用户问题，不要编造参考资料中没有的内容。"
    "如果参考资料中没有相关信息，请直接回答根据现有资料，我无法回答该问题。\n"
    "回答要简洁、准确和有条理。\n"
)

CONTEXT_TEMPLATE = """
参考资料：{context}

用户问题：{question}
"""

@dataclass
class Generator:
    api_key: str | None = None
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-flash"
    show_sources: bool = True,

    client: OpenAI = field(init=False, repr=False)
    def __post_init__(self):
        env_path = Path(__file__).parents[3]
        if not self.api_key:
            raise ValueError(f"缺少api_key，请到{env_path}配置.env文件。")
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
    def generate(
        self,
        question: str,
        retrieved: list[tuple[float, Chunk]]
    ) -> str:
        if not retrieved:
            return "根据现有资料，我无法回答该问题。"
        content_parts = []
        for i, (score, chunk) in enumerate(retrieved, 1):
            content_parts.append(
                f"{i} 来源：{chunk.source}\n{chunk.text}"
            )
        context = "\n\n".join(content_parts)

        user_messages = CONTEXT_TEMPLATE.format(
            context = context,
            question = question
        )

        resp = self.client.chat.completions.create(
            model = self.model,
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_messages},
            ],
        )
        msg_content = resp.choices[0].message.content.strip()
        if self.show_sources:
            sources = list({chunk.source for _, chunk in retrieved})
            msg_content += "\n\n---\n**参考来源： **\n" + "\n".join(f"- {s}" for s in sources)
        return msg_content
        
    


if __name__ == "__main__":
    print((Path(__file__).parents[2]))