import re
from typing import Dict, List, Tuple

class AcademicContextInfuser:
    """学术语境灌注模块"""
    
    def __init__(self):
        # 学术词汇映射表
        self.academic_vocabulary = {
            # 动词映射
            '导致': ['形塑', '驱动', '促成', '引发', '塑造'],
            '用来处理': ['旨在表征并拟合', '致力于分析', '着眼于探讨', '聚焦于研究', '旨在解析'],
            '研究': ['探讨', '分析', '考察', '探究', '研究'],
            '表明': ['显示', '说明', '证实', '证明', '表明'],
            '影响': ['作用', '效应', '影响', '效果', '作用'],
            '提高': ['提升', '增强', '提高', '优化', '改善'],
            '降低': ['减少', '降低', '缓解', '减弱', '减轻'],
            '发现': ['观察到', '发现', '揭示', '证实', '确认'],
            '认为': ['提出', '认为', '主张', '指出', '强调'],
            
            # 名词映射
            '重要性': ['重要性', '显著性', '关键性', '核心价值', '本质意义'],
            '关系': ['关系', '关联', '联系', '相互作用', '影响机制'],
            '问题': ['问题', '议题', '挑战', '困境', '现象'],
            '方法': ['方法', '途径', '策略', '手段', '范式'],
            '结果': ['结果', '发现', '结论', '成果', '产出'],
            
            # 形容词映射
            '重要的': ['重要的', '关键的', '核心的', '显著的', '本质的'],
            '显著的': ['显著的', '明显的', '突出的', '重要的', '实质性的'],
            '有效的': ['有效的', '高效的', '有效的', '成功的', '有价值的'],
            '合理的': ['合理的', '科学的', '有效的', '恰当的', '适宜的'],
            '复杂的': ['复杂的', '多元的', '复杂的', '综合的', '系统的']
        }
        
        # 领域特定短语
        self.domain_phrases = {
            'ZINB': ['零膨胀负二项回归模型', 'ZINB模型', '零膨胀过程模型'],
            'ESG': ['环境、社会责任与公司治理', 'ESG表现', 'ESG指标体系'],
            'IT行业': ['信息技术行业', 'IT领域', '信息工程产业'],
            '创新': ['技术创新', '创新绩效', '创新能力', '创新产出'],
            '研发': ['研发投入', '研发强度', '研发活动', '研发能力']
        }
        
        # 客观化过滤器 - 移除主观表达
        self.subjective_expressions = [
            '我认为', '我觉得', '我相信', '我们认为', '我们觉得',
            '大家都知道', '众所周知', '显然', '很明显', '非常明显'
        ]
        
        # 学术连接词
        self.academic_connectives = [
            '值得注意的是', '需要指出的是', '必须强调的是',
            '从理论层面看', '从实证角度分析', '基于上述讨论',
            '进一步而言', '此外', '另外', '而且', '并且',
            '然而', '不过', '但', '却', '相反',
            '例如', '比如', '诸如', '如', '像'
        ]
    
    def infuse_academic_context(self, text: str) -> Tuple[str, Dict[str, List[str]]]:
        """灌注学术语境"""
        # 1. 学术词汇替换
        infused_text, vocabulary_changes = self._replace_with_academic_vocabulary(text)
        
        # 2. 客观化过滤
        infused_text, subjective_removals = self._remove_subjective_expressions(infused_text)
        
        # 3. 领域语义增强
        infused_text, domain_enhancements = self._enhance_domain_semantics(infused_text)
        
        # 4. 语法与格式校准
        infused_text = self._calibrate_grammar(infused_text)
        
        # 生成变更记录
        changes = {
            'vocabulary_changes': vocabulary_changes,
            'subjective_removals': subjective_removals,
            'domain_enhancements': domain_enhancements
        }
        
        return infused_text, changes
    
    def _replace_with_academic_vocabulary(self, text: str) -> Tuple[str, List[str]]:
        """替换为学术词汇"""
        changes = []
        infused_text = text
        
        # 按词汇长度降序排序，避免短词汇替换长词汇
        sorted_vocab = sorted(self.academic_vocabulary.items(), key=lambda x: len(x[0]), reverse=True)
        
        for original, alternatives in sorted_vocab:
            if original in infused_text:
                # 随机选择一个学术词汇
                academic_term = original
                if len(alternatives) > 1:
                    # 确保选择不同的词汇
                    academic_term = next((term for term in alternatives if term != original), original)
                
                # 替换所有出现的原始词汇
                old_text = infused_text
                infused_text = infused_text.replace(original, academic_term)
                
                if old_text != infused_text:
                    changes.append(f"{original} → {academic_term}")
        
        return infused_text, changes
    
    def _remove_subjective_expressions(self, text: str) -> Tuple[str, List[str]]:
        """移除主观表达"""
        removals = []
        filtered_text = text
        
        # 移除主观表达
        for expression in self.subjective_expressions:
            if expression in filtered_text:
                old_text = filtered_text
                filtered_text = filtered_text.replace(expression, '')
                removals.append(expression)
        
        # 移除第一人称
        first_person = ['我', '我们', '咱们', '笔者', '本文']
        for person in first_person:
            if person in filtered_text:
                # 替换为更客观的表达
                if person == '本文':
                    filtered_text = filtered_text.replace(person, '本研究')
                else:
                    filtered_text = filtered_text.replace(person, '')
                removals.append(person)
        
        return filtered_text, removals
    
    def _enhance_domain_semantics(self, text: str) -> Tuple[str, List[str]]:
        """增强领域语义"""
        enhancements = []
        enhanced_text = text
        
        # 1. 保护实证结果数字
        # 使用正则表达式识别数字和百分比
        import re
        numbers = re.findall(r'\d+(?:\.\d+)?%?', text)
        number_placeholders = []
        
        # 替换数字为占位符
        for i, number in enumerate(numbers):
            placeholder = f"{{{i}}}"
            enhanced_text = enhanced_text.replace(number, placeholder, 1)
            number_placeholders.append(number)
        
        # 2. 保护学术专有名词
        # 优先保留领域特定术语
        for domain_term, phrases in self.domain_phrases.items():
            if domain_term in enhanced_text:
                # 保留原始术语，不进行替换
                # 确保术语在文本中保持不变
                pass
        
        # 3. 恢复数字占位符
        for i, number in enumerate(number_placeholders):
            placeholder = f"{{{i}}}"
            if placeholder in enhanced_text:
                enhanced_text = enhanced_text.replace(placeholder, number)
        
        return enhanced_text, enhancements
    
    def _calibrate_grammar(self, text: str) -> str:
        """校准语法与格式"""
        # 1. 修复重复的连接词
        text = re.sub(r'(值得注意的是|需要指出的是|必须强调的是)\s*\1', r'\1', text)
        
        # 2. 修复句子开头的标点
        text = re.sub(r'^[，,；;。.]', '', text)
        
        # 3. 确保句子结尾有标点
        if text and text[-1] not in ['。', '.', '!', '！', '?', '？']:
            text += '。'
        
        # 4. 修复多余的空格
        text = re.sub(r'\s+', ' ', text)
        
        return text
    
    def _get_academic_connective(self) -> str:
        """获取学术连接词"""
        import random
        return random.choice(self.academic_connectives)

if __name__ == "__main__":
    # 测试示例
    test_text = "我认为ESG表现对IT行业创新的影响很显著，这导致了企业研发投入的增加。"
    
    infuser = AcademicContextInfuser()
    infused_text, changes = infuser.infuse_academic_context(test_text)
    
    print("原始文本:")
    print(test_text)
    print("\n学术语境灌注后:")
    print(infused_text)
    print("\n变更记录:")
    print(changes)
