import re
from pylatexenc.latex2text import LatexNodes2Text
from pylatexenc.latexwalker import LatexWalker, LatexEnvironmentNode, LatexMacroNode

class ThesisAnchorProtector:
    """学术锚点保护模块"""
    
    def __init__(self):
        # 初始化锚点映射
        self.anchor_map = {}
        self.anchor_counter = 0
        self.anchor_list = []
        
        # 定义核心学术术语
        self.core_terms = [
            'ZINB', '零膨胀负二项回归', 'ESG 表现', 'IT 行业',
            'p值', 'z值', '回归系数', '样本量', 'AIC', 'BIC',
            '零膨胀过程', '专利产出', '研发强度', '创新绩效'
        ]
        
        # 正则表达式模式
        self.patterns = {
            # 数字和统计数据
            'number': re.compile(r'\b\d+(\.\d+)?\b'),
            # p值
            'p_value': re.compile(r'p\s*=\s*\d+(\.\d+)?'),
            # 百分比
            'percentage': re.compile(r'\d+(\.\d+)?%'),
            # 参考文献标注
            'citation': re.compile(r'\[\d+\]|\([A-Za-z]+,\s*\d+\)'),
            # LaTeX公式（行内）
            'latex_inline': re.compile(r'\$[^$]+\$'),
            # LaTeX公式（块级）
            'latex_block': re.compile(r'\\\[.*?\\\]', re.DOTALL)
        }
    
    def protect_anchors(self, text):
        """保护文本中的学术锚点"""
        # 清空之前的锚点
        self.clear_anchors()
        
        protected_text = text
        
        # 1. 保护LaTeX公式
        protected_text = self._protect_latex_formulas(protected_text)
        
        # 2. 保护核心学术术语
        protected_text = self._protect_core_terms(protected_text)
        
        # 3. 保护数据和引用
        protected_text = self._protect_data_and_citations(protected_text)
        
        return {
            'protected_text': protected_text,
            'anchors': self.get_anchor_list()
        }
    
    def _protect_latex_formulas(self, text):
        """保护LaTeX公式"""
        # 保护块级公式
        for match in self.patterns['latex_block'].finditer(text):
            formula = match.group(0)
            anchor_id = self._create_anchor(formula, 'latex_block')
            text = text.replace(formula, f'{{{{ANCHOR_{anchor_id}}}}}')
        
        # 保护行内公式
        for match in self.patterns['latex_inline'].finditer(text):
            formula = match.group(0)
            anchor_id = self._create_anchor(formula, 'latex_inline')
            text = text.replace(formula, f'{{{{ANCHOR_{anchor_id}}}}}')
        
        return text
    
    def _protect_core_terms(self, text):
        """保护核心学术术语"""
        for term in self.core_terms:
            # 使用单词边界确保精确匹配
            pattern = re.compile(r'\b' + re.escape(term) + r'\b')
            for match in pattern.finditer(text):
                term_text = match.group(0)
                anchor_id = self._create_anchor(term_text, 'core_term')
                text = text.replace(term_text, f'{{{{ANCHOR_{anchor_id}}}}}')
        return text
    
    def _protect_data_and_citations(self, text):
        """保护数据和引用"""
        # 保护p值
        for match in self.patterns['p_value'].finditer(text):
            data = match.group(0)
            anchor_id = self._create_anchor(data, 'p_value')
            text = text.replace(data, f'{{{{ANCHOR_{anchor_id}}}}}')
        
        # 保护百分比
        for match in self.patterns['percentage'].finditer(text):
            data = match.group(0)
            anchor_id = self._create_anchor(data, 'percentage')
            text = text.replace(data, f'{{{{ANCHOR_{anchor_id}}}}}')
        
        # 保护参考文献标注
        for match in self.patterns['citation'].finditer(text):
            citation = match.group(0)
            anchor_id = self._create_anchor(citation, 'citation')
            text = text.replace(citation, f'{{{{ANCHOR_{anchor_id}}}}}')
        
        # 保护其他数字
        for match in self.patterns['number'].finditer(text):
            number = match.group(0)
            # 避免重复保护
            if not any(f'{{{{ANCHOR_{i}}}}}' in number for i in range(self.anchor_counter)):
                anchor_id = self._create_anchor(number, 'number')
                text = text.replace(number, f'{{{{ANCHOR_{anchor_id}}}}}')
        
        return text
    
    def _create_anchor(self, content, anchor_type):
        """创建锚点"""
        anchor_id = self.anchor_counter
        self.anchor_map[anchor_id] = {
            'content': content,
            'type': anchor_type
        }
        self.anchor_list.append({
            'id': anchor_id,
            'content': content,
            'type': anchor_type
        })
        self.anchor_counter += 1
        return anchor_id
    
    def restore_anchors(self, text):
        """恢复文本中的锚点（支持模糊匹配）"""
        restored_text = text
        for anchor_id, anchor_info in self.anchor_map.items():
            # 使用正则表达式进行模糊匹配，支持多种格式
            import re
            # 匹配格式：{{ANCHOR_1}}、[ANCHOR 1]、{{anchor_1}}、(ANCHOR 1)
            pattern = re.compile(r'\{\{ANCHOR_{0}\}\}|ANCHOR\s+{0}|\{\{anchor_{0}\}\}|ANCHOR\s+{0}'.format(anchor_id))
            restored_text = pattern.sub(anchor_info['content'], restored_text)
        return restored_text
    
    def get_anchor_list(self):
        """获取锚点锁定清单"""
        return self.anchor_list
    
    def get_anchor_map(self):
        """获取锚点映射"""
        return self.anchor_map
    
    def clear_anchors(self):
        """清空锚点"""
        self.anchor_map = {}
        self.anchor_counter = 0
        self.anchor_list = []

if __name__ == "__main__":
    # 测试示例
    test_text = "ESG表现对IT行业创新的影响显著（p=0.001）。使用ZINB模型分析发现，样本量N=500时，回归系数为0.85。参考[1]的研究方法，我们使用公式$y = \beta_0 + \beta_1x + \epsilon$进行计算。"
    
    protector = ThesisAnchorProtector()
    protected = protector.protect_anchors(test_text)
    print("原始文本:")
    print(test_text)
    print("\n保护后:")
    print(protected)
    print("\n锚点锁定清单:")
    for anchor in protector.get_anchor_list():
        print(f"ID: {anchor['id']}, 类型: {anchor['type']}, 内容: {anchor['content']}")
    print("\n恢复后:")
    restored = protector.restore_anchors(protected)
    print(restored)
