import re
from typing import List, Dict, Any

class NonlinearReconstructionEngine:
    """非线性重组引擎模块"""
    
    def __init__(self, llm_client=None):
        # 设置参数
        self.temperature = 0.65  # 随机性温度
        self.frequency_penalty = 0.8  # 高频词惩罚，彻底封杀连接词
        self.llm_client = llm_client  # LLM客户端
    
    def reconstruct(self, text: str, anchors: List[Dict[str, Any]] = None, prev_context: str = ""):
        """重组文本 - 仅作为LLM的调用接口"""
        if anchors is None:
            anchors = []
        
        # 构建Prompt
        prompt = self._build_prompt(text)
        
        # 调用LLM获取改写结果
        rewritten_text = self._call_llm(prompt)
        
        # 恢复锚点
        final_text = self._reintegrate_anchors(rewritten_text, anchors)
        
        # 强制清理残留的占位符
        final_text = re.sub(r'\[\{\d+\}\]', '', final_text)
        final_text = re.sub(r'\{\d+\}', '', final_text)
        
        return final_text
    
    def _build_prompt(self, text: str) -> str:
        """构建Prompt"""
        system_prompt = """You are a professional academic editor. Your task is to rewrite the text to reduce AI detection traces while keeping the original meaning unchanged.

Strict Rules:
1. Use synonym replacement and syntax restructuring (active <-> passive voice).
2. FORBIDDEN PHRASES: Do NOT add 'Notably', 'It is worth noting', 'Furthermore', 'In addition', 'significantly'.
3. Length Constraint: Keep the rewritten text length within ±10% of the original.
4. Language Integrity: If the input is English (Abstract), output English ONLY. Do not translate or add Chinese characters."""
        
        user_prompt = f"Please rewrite the following text:\n\n{text}"
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def _call_llm(self, prompt: str) -> str:
        """调用LLM"""
        if self.llm_client:
            # 使用提供的LLM客户端
            response = self.llm_client.generate(prompt, temperature=self.temperature)
            return response
        else:
            # 当没有LLM客户端时，直接返回原文
            # 注意：实际使用时应该提供LLM客户端
            return prompt.split("\n\n")[-1].replace("Please rewrite the following text:\n\n", "")
    
    def _reintegrate_anchors(self, text: str, anchors: List[Dict[str, Any]]):
        """重新整合锚点"""
        # 恢复锚点
        for anchor in anchors:
            anchor_id = anchor.get('id', '')
            content = anchor.get('content', '')
            if f'{{{{ANCHOR_{anchor_id}}}}}' in text:
                text = text.replace(f'{{{{ANCHOR_{anchor_id}}}}}', content)
        
        return text

if __name__ == "__main__":
    # 测试示例
    test_text = "ESG表现对IT行业创新具有显著影响，数字化转型在其中发挥调节作用。"
    test_anchors = []
    
    engine = NonlinearReconstructionEngine()
    result = engine.reconstruct(test_text, test_anchors)
    print("重组结果:")
    print(result)
