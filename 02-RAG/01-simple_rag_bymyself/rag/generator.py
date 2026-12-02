from dataclasses import dataclass, field
from openai import OpenAI
from rag.chunker import Chunk
SYSTEM_PROMPT = (
    "你是一个智能体问答助手,请根据已有的参考资料回答用户问题"
    "当根据现有文献无法回答用户时,请回答'根据现有参考资料,我无法回答该问题。'"
    "要求回答简洁明了,回答语言和用户问题一致"
)
CONTEXT_PROMPT = """
问题：{question}
参考资料：{context}
"""

@dataclass
class Generator:
    _client: OpenAI = field(repr=False, init=False, compare=False)
    llm_model: str = "deepseek-flash"
    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str | None = None
    verbose: bool = True

    def __post_init__(self):
        if not self.llm_api_key:
            raise(ValueError("缺少llm_api_key"))
        self._client = OpenAI(
            api_key=self.llm_api_key,
            base_url=self.llm_base_url
        )
    def generator(self, chunks: list[Chunk], question: str) -> str:
        context = "\n\n".join(chunk.content for chunk in chunks)
        user_prompt = CONTEXT_PROMPT.format(question=question, context=context)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]
        msg_content = self._client.chat.completions.create(
            model=self.llm_model,
            messages=messages
        ).choices[0].message.content.strip()
        if self.verbose:
            msg_content += "检索来源：\n\n"
            msg_content += "\n\n".join([chunk.source for chunk in chunks])
        return msg_content
        
