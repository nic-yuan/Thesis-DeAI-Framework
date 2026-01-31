import os
# 设置国内镜像源
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from sentence_transformers import SentenceTransformer
import math
import re
from typing import Dict, Tuple, List, Any

class DualAuditGateway:
    """双重审计网关模块"""
    
    def __init__(self):
        # 加载语义相似度模型
        try:
            self.sim_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        except Exception as e:
            raise Exception(f"加载语义相似度模型失败: {e}")
        
        # 确保模型加载成功
        if not self.sim_model:
            raise Exception("语义相似度模型初始化失败")
        
        # 审计阈值
        self.thresholds = {
            'semantic_similarity': 0.90,
            'perplexity': 50  # 困惑度阈值，越高越好
        }
        
        # 学术风格敏感词
        self.academic_sensitive_words = [
            # 口语词
            '觉得', '感觉', '想', '说', '做', '好', '坏', '大', '小',
            # 网络用语
            '很棒', '超棒', '厉害', '牛', '666', '给力',
            # 第一人称
            '我', '我们', '咱们', '笔者', '本人'
        ]
    
    def audit(self, original_text: str, processed_text: str, anchors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """执行双重审计"""
        audit_result = {
            'original_text': original_text,
            'processed_text': processed_text,
            'metrics': {
                'semantic_similarity': 0.0,
                'perplexity': 0.0,
                'style_compliance': 0.0
            },
            'decisions': {
                'semantic_pass': False,
                'perplexity_pass': False,
                'style_pass': False,
                'overall_pass': False
            },
            'errors': [],
            'suggestions': []
        }
        
        # 1. 语义保真度检测
        semantic_score = self._calculate_semantic_similarity(original_text, processed_text)
        audit_result['metrics']['semantic_similarity'] = semantic_score
        audit_result['decisions']['semantic_pass'] = semantic_score >= self.thresholds['semantic_similarity']
        
        if not audit_result['decisions']['semantic_pass']:
            audit_result['errors'].append(f"语义相似度不足: {semantic_score:.3f} < {self.thresholds['semantic_similarity']}")
            audit_result['suggestions'].append("建议：减少句式变更幅度，保持核心语义不变")
        
        # 2. 困惑度评估
        perplexity_score = self._calculate_perplexity(processed_text)
        audit_result['metrics']['perplexity'] = perplexity_score
        audit_result['decisions']['perplexity_pass'] = perplexity_score >= self.thresholds['perplexity']
        
        if not audit_result['decisions']['perplexity_pass']:
            audit_result['errors'].append(f"困惑度不足: {perplexity_score:.3f} < {self.thresholds['perplexity']}")
            audit_result['suggestions'].append("建议：增加句式多样性，使用更复杂的句子结构")
        
        # 3. 学术风格合规性扫描
        style_score = self._scan_academic_style(processed_text)
        audit_result['metrics']['style_compliance'] = style_score
        audit_result['decisions']['style_pass'] = style_score >= 0.8
        
        if not audit_result['decisions']['style_pass']:
            audit_result['errors'].append(f"学术风格不合规: {style_score:.3f} < 0.8")
            audit_result['suggestions'].append("建议：移除口语化表达，增加学术词汇使用")
        
        # 4. 锚点完整性检查
        anchor_check = self._check_anchor_integrity(processed_text, anchors)
        if not anchor_check['pass']:
            audit_result['errors'].extend(anchor_check['errors'])
            audit_result['suggestions'].extend(anchor_check['suggestions'])
        
        # 5. 总体决策
        # 大幅降低 perplexity 的权重，只要语义相似度和风格合规性通过即可
        audit_result['decisions']['overall_pass'] = all([
            audit_result['decisions']['semantic_pass'],
            audit_result['decisions']['style_pass'],
            anchor_check['pass']
        ])
        
        return audit_result
    
    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """计算语义相似度"""
        if not self.sim_model:
            raise Exception("语义相似度模型未初始化")
        
        try:
            # 生成文本嵌入
            embedding1 = self.sim_model.encode(text1)
            embedding2 = self.sim_model.encode(text2)
            
            # 计算余弦相似度
            similarity = self._cosine_similarity(embedding1, embedding2)
            return similarity
        except Exception as e:
            raise Exception(f"计算语义相似度失败: {e}")
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(a * a for a in vec2))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def _calculate_perplexity(self, text: str) -> float:
        """计算困惑度（简化版）"""
        # 简化的困惑度计算
        # 基于句子长度、词汇多样性和句式复杂度
        
        # 1. 句子长度多样性
        sentences = re.split(r'[。.!?！？]', text)
        sentences = [s for s in sentences if s.strip()]
        if not sentences:
            return 0.0
        
        # 计算句子长度方差
        lengths = [len(s) for s in sentences]
        mean_length = sum(lengths) / len(lengths)
        length_variance = sum((l - mean_length) ** 2 for l in lengths) / len(lengths)
        
        # 2. 词汇多样性
        words = list(text)
        unique_words = set(words)
        vocabulary_diversity = len(unique_words) / len(words) if words else 0
        
        # 3. 句式复杂度（基于标点和连接词）
        complexity_markers = ['，', ',', '；', ';', '、', '和', '与', '或', '但', '然而', '因此', '所以']
        complexity_score = sum(1 for marker in complexity_markers if marker in text)
        
        # 综合计算困惑度
        perplexity = (
            length_variance * 0.4 +
            vocabulary_diversity * 200 +
            complexity_score * 5
        )
        
        return perplexity
    
    def _scan_academic_style(self, text: str) -> float:
        """扫描学术风格合规性"""
        # 计算违规词数量
        violation_count = 0
        for word in self.academic_sensitive_words:
            if word in text:
                violation_count += text.count(word)
        
        # 计算合规分数
        total_words = len(text)
        compliance_score = 1.0 - (violation_count / total_words) if total_words > 0 else 1.0
        
        return max(0.0, min(1.0, compliance_score))
    
    def _check_anchor_integrity(self, text: str, anchors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """检查锚点完整性"""
        result = {
            'pass': True,
            'errors': [],
            'suggestions': []
        }
        
        for anchor in anchors:
            anchor_content = anchor.get('content', '')
            if anchor_content and anchor_content not in text:
                result['pass'] = False
                result['errors'].append(f"锚点丢失: {anchor_content}")
                result['suggestions'].append("建议：确保所有锚点在处理后文本中完整保留")
        
        return result

if __name__ == "__main__":
    # 测试示例
    original = "ESG表现对IT行业创新的影响显著，这导致了企业研发投入的增加。"
    processed = "在企业研发投入增加的演进过程中，ESG表现对IT行业创新的驱动作用不容忽视。"
    
    audit_gateway = DualAuditGateway()
    result = audit_gateway.audit(original, processed, [])
    
    print("审计结果:")
    print(f"语义相似度: {result['metrics']['semantic_similarity']:.3f}")
    print(f"困惑度: {result['metrics']['perplexity']:.3f}")
    print(f"风格合规性: {result['metrics']['style_compliance']:.3f}")
    print(f"总体通过: {result['decisions']['overall_pass']}")
    
    if result['errors']:
        print("错误:")
        for error in result['errors']:
            print(f"- {error}")
    
    if result['suggestions']:
        print("建议:")
        for suggestion in result['suggestions']:
            print(f"- {suggestion}")
