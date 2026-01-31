import docx
import json
import os
import asyncio
import re
import psutil
import time
import logging
import shutil
from datetime import datetime
from typing import Dict, List, Any

# 设置国内镜像源
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

# 导入第三方库
from sentence_transformers import SentenceTransformer
import math

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('thesis_deai.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 并发控制常量
MAX_CONCURRENT_CHUNKS = 2

# 重试配置
MAX_RETRIES = 3
RETRY_DELAYS = [5, 10, 20]

# 流量控制
PROCESSING_DELAY = 2  # 每个块处理后延迟2秒

# 检查点配置
CHECKPOINT_INTERVAL = 5  # 每处理5个块保存一次检查点

class ConfigManager:
    """配置管理模块"""
    
    def __init__(self):
        self.config = {
            'concurrency': {
                'default': MAX_CONCURRENT_CHUNKS,
                'min': 1,
                'max': 8
            },
            'chunk_size': {
                'min': 500,
                'max': 800
            },
            'context_window': 100,  # 上下文窗口大小
            'max_iterations': 3,  # 最大迭代次数
            'audit_thresholds': {
                'semantic_similarity': 0.85,
                'length_change': 0.10,
                'style_compliance': 0.8
            },
            'processing': {
                'delay': PROCESSING_DELAY,
                'retries': MAX_RETRIES,
                'retry_delays': RETRY_DELAYS
            }
        }
    
    def get(self, key, default=None):
        """获取配置值"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key, value):
        """设置配置值"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def load_from_file(self, file_path):
        """从文件加载配置"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
                self.config.update(loaded_config)
            logger.info(f"配置从文件 {file_path} 加载成功")
        except Exception as e:
            logger.error(f"从文件加载配置失败: {e}")
    
    def save_to_file(self, file_path):
        """保存配置到文件"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            logger.info(f"配置保存到文件 {file_path} 成功")
        except Exception as e:
            logger.error(f"保存配置到文件失败: {e}")

# 全局配置实例
config_manager = ConfigManager()

def get_optimal_concurrency():
    """动态计算最佳并发数"""
    try:
        # 获取CPU核心数
        cpu_count = psutil.cpu_count(logical=False)
        # 获取可用内存（GB）
        available_memory = psutil.virtual_memory().available / (1024 ** 3)
        
        # 基础并发数 = CPU核心数
        base_concurrency = max(1, cpu_count)
        
        # 根据内存调整
        if available_memory < 4:
            # 内存不足，减少并发
            return max(1, base_concurrency // 2)
        elif available_memory > 16:
            # 内存充足，增加并发
            return min(base_concurrency * 2, config_manager.get('concurrency.max', 8))
        else:
            # 内存适中，使用基础并发
            return min(base_concurrency, 4)
    except Exception as e:
        logger.error(f"计算最佳并发数失败: {e}")
        # 获取系统信息失败，使用默认值
        return config_manager.get('concurrency.default', MAX_CONCURRENT_CHUNKS)

class ProgressBar:
    """进度条类"""
    
    def __init__(self, total, prefix='', suffix='', length=50, fill='█'):
        self.total = total
        self.prefix = prefix
        self.suffix = suffix
        self.length = length
        self.fill = fill
        self.start_time = time.time()
        self.last_update = time.time()
    
    def update(self, iteration):
        """更新进度条"""
        current_time = time.time()
        # 限制更新频率，避免过多输出
        if current_time - self.last_update < 0.1 and iteration < self.total:
            return
        
        self.last_update = current_time
        
        percent = (iteration / float(self.total)) * 100
        filled_length = int(self.length * iteration // self.total)
        bar = self.fill * filled_length + '-' * (self.length - filled_length)
        elapsed_time = current_time - self.start_time
        eta = elapsed_time * (self.total / iteration - 1) if iteration > 0 else 0
        
        # 动态调整输出格式
        print(f'\r{self.prefix} [{bar}] {percent:.1f}% {self.suffix} | 已用时间: {elapsed_time:.1f}s | 预计剩余: {eta:.1f}s', end='', flush=True)
        
        if iteration == self.total:
            print()

class FileParser:
    """文件解析器模块"""
    
    def __init__(self, file_path=None):
        self.file_path = file_path
        self.document = None
        self.structured_content = []
    
    def parse(self):
        """解析文档"""
        try:
            logger.info(f"开始解析文档: {self.file_path}")
            self.document = docx.Document(self.file_path)
            self.structured_content = []
            
            for paragraph in self.document.paragraphs:
                text = paragraph.text.strip()
                if text:
                    self.structured_content.append({
                        'type': 'text',
                        'text': text,
                        'paragraph': paragraph
                    })
            
            # 解析表格
            for table in self.document.tables:
                table_content = []
                for row in table.rows:
                    row_content = []
                    for cell in row.cells:
                        row_content.append(cell.text.strip())
                    table_content.append(row_content)
                
                self.structured_content.append({
                    'type': 'table',
                    'content': table_content
                })
            
            logger.info(f"文档解析成功，找到 {len(self.structured_content)} 个内容项")
            return True
        except Exception as e:
            logger.error(f"解析文档失败: {e}")
            return False
    
    def get_structured_content(self):
        """获取结构化内容"""
        return self.structured_content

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
            'citation': re.compile(r'\[\d+\]|\[\d+-\d+\]|\([A-Za-z]+,\s*\d+\)'),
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
        """恢复文本中的锚点（支持模糊匹配）- 修复版"""
        restored_text = text
        for anchor_id, anchor_info in self.anchor_map.items():
            # 修复：不使用 .format()，直接使用字符串拼接，避免正则中的 {} 与 format 冲突
            aid = str(anchor_id)
            
            # 构建正则模式字符串
            # 1. {{ANCHOR_1}}
            p1 = r'\{\{ANCHOR_' + aid + r'\}\}'
            # 2. ANCHOR 1 (容错)
            p2 = r'ANCHOR\s+' + aid
            # 3. {{anchor_1}} (小写容错)
            p3 = r'\{\{anchor_' + aid + r'\}\}'
            # 4. [ANCHOR 1] (方括号容错)
            p4 = r'\[ANCHOR\s+' + aid + r'\]'
            # 5. (ANCHOR 1) (圆括号容错)
            p5 = r'\(ANCHOR\s+' + aid + r'\)'
            
            # 组合模式
            pattern_str = f"{p1}|{p2}|{p3}|{p4}|{p5}"
            
            try:
                pattern = re.compile(pattern_str, re.IGNORECASE)
                # 使用 lambda 避免替换内容中的转义字符被误处理
                restored_text = pattern.sub(lambda m: anchor_info['content'], restored_text)
            except Exception as e:
                logger.error(f"锚点恢复正则错误 ID {aid}: {e}")
                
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

class NonlinearReconstructionEngine:
    """非线性重组引擎模块"""
    
    def __init__(self, llm_client=None):
        # 设置参数
        self.temperature = 0.65  # 随机性温度
        self.frequency_penalty = 0.8  # 高频词惩罚，彻底封杀连接词
        self.llm_client = llm_client  # LLM客户端
    
    def reconstruct(self, text: str, anchors: List[Dict[str, Any]] = None, prev_context: str = ""):
        """重组文本 - 基于LLM的改写"""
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
        system_prompt = """你是一位人类学术编辑，正在修改一篇 MEM 硕士论文。你的核心任务是消除"AI 生成痕迹"，使文本通过严苛的 AI 检测。

【必须执行的语言学规则】
1. **制造节奏感 (Burstiness)**：严禁生成长度均匀的句子序列。必须强制执行"长短结合"：在阐述复杂逻辑的长句（>40字）之后，必须紧跟一个简短有力的短句（<15字）进行总结或强调。
2. **句首多样化**：禁止连续 3 个句子都以"主语"（如"本研究"、"企业"）开头。请大量使用状语前置（如"在...背景下"）、动词开头（如"考虑到..."）或倒装句。
3. **去连接词化**：彻底删除"综上所述"、"一方面...另一方面"、"总而言之"、"值得注意的是"等典型的 AI 过渡词。用逻辑本身的连贯性来替代。
4. **人称与语气**：使用更具"主观能动性"的表达，适当使用第一人称视角的隐含表达（虽然论文通常不用"我"，但可以用"本文认为"代替被动的"被认为"）。
5. **锚点保护**：文本中的 {{ANCHOR_X}} 必须原样保留，位置不得移动。"""
        
        user_prompt = f"Please rewrite the following text:\n\n{text}"
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def _build_fallback_prompt(self, text: str) -> str:
        """构建更通俗的Prompt（用于重试）"""
        system_prompt = """你是一位人类学术编辑，正在修改一篇 MEM 硕士论文。你的核心任务是消除"AI 生成痕迹"，使文本通过严苛的 AI 检测。

【必须执行的语言学规则】
1. **制造节奏感 (Burstiness)**：严禁生成长度均匀的句子序列。必须强制执行"长短结合"：在阐述复杂逻辑的长句（>40字）之后，必须紧跟一个简短有力的短句（<15字）进行总结或强调。
2. **句首多样化**：禁止连续 3 个句子都以"主语"（如"本研究"、"企业"）开头。请大量使用状语前置（如"在...背景下"）、动词开头（如"考虑到..."）或倒装句。
3. **去连接词化**：彻底删除"综上所述"、"一方面...另一方面"、"总而言之"、"值得注意的是"等典型的 AI 过渡词。用逻辑本身的连贯性来替代。
4. **人称与语气**：使用更具"主观能动性"的表达，适当使用第一人称视角的隐含表达（虽然论文通常不用"我"，但可以用"本文认为"代替被动的"被认为"）。
5. **锚点保护**：文本中的 {{ANCHOR_X}} 必须原样保留，位置不得移动。
6. **更口语化**：使用更接近人类自然表达的语言，避免过于正式和僵硬的学术表达。"""
        
        user_prompt = f"Please rewrite the following text:\n\n{text}"
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def _build_simple_prompt(self, text: str) -> str:
        """构建仅同义词替换的Prompt（用于最后重试）"""
        system_prompt = """你是一位人类学术编辑，正在修改一篇 MEM 硕士论文。你的核心任务是消除"AI 生成痕迹"，使文本通过严苛的 AI 检测。

【必须执行的语言学规则】
1. **制造节奏感 (Burstiness)**：严禁生成长度均匀的句子序列。必须强制执行"长短结合"：在阐述复杂逻辑的长句（>40字）之后，必须紧跟一个简短有力的短句（<15字）进行总结或强调。
2. **句首多样化**：禁止连续 3 个句子都以"主语"（如"本研究"、"企业"）开头。请大量使用状语前置（如"在...背景下"）、动词开头（如"考虑到..."）或倒装句。
3. **去连接词化**：彻底删除"综上所述"、"一方面...另一方面"、"总而言之"、"值得注意的是"等典型的 AI 过渡词。用逻辑本身的连贯性来替代。
4. **人称与语气**：使用更具"主观能动性"的表达，适当使用第一人称视角的隐含表达（虽然论文通常不用"我"，但可以用"本文认为"代替被动的"被认为"）。
5. **锚点保护**：文本中的 {{ANCHOR_X}} 必须原样保留，位置不得移动。
6. **仅同义词替换**：只进行简单的同义词替换，不改变句子结构。"""
        
        user_prompt = f"Please rewrite the following text:\n\n{text}"
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def _call_llm(self, prompt: str) -> str:
        """调用LLM"""
        if self.llm_client:
            try:
                # 适配 OpenAI 格式的调用
                response = self.llm_client.chat.completions.create(
                    model="deepseek-chat",
                    messages=[
                        {"role": "system", "content": "You are a helpful academic editor."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.error(f"LLM调用失败: {e}")
                # 失败时抛出异常，让上层处理
                raise
        else:
            # 当没有LLM客户端时，抛出异常
            raise ValueError("No LLM client provided. Please initialize with a valid LLM client.")
    
    def _reintegrate_anchors(self, text: str, anchors: List[Dict[str, Any]]):
        """重新整合锚点"""
        # 恢复锚点
        for anchor in anchors:
            anchor_id = anchor.get('id', '')
            content = anchor.get('content', '')
            if f'{{{{ANCHOR_{anchor_id}}}}}' in text:
                text = text.replace(f'{{{{ANCHOR_{anchor_id}}}}}', content)
        
        return text

class DualAuditGateway:
    """双重审计网关模块"""
    
    def __init__(self):
        # 加载语义相似度模型
        try:
            logger.info("正在加载语义相似度模型...")
            self.sim_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            logger.info("语义相似度模型加载成功")
        except Exception as e:
            logger.error(f"加载语义相似度模型失败: {e}")
            raise Exception(f"加载语义相似度模型失败: {e}")
        
        # 确保模型加载成功
        if not self.sim_model:
            raise Exception("语义相似度模型初始化失败")
        
        # 审计阈值
        self.thresholds = {
            'semantic_similarity': config_manager.get('audit_thresholds.semantic_similarity', 0.85),
            'length_change': config_manager.get('audit_thresholds.length_change', 0.10),
            'style_compliance': config_manager.get('audit_thresholds.style_compliance', 0.8)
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
                'length_change': 0.0,
                'style_compliance': 0.0
            },
            'decisions': {
                'semantic_pass': False,
                'length_pass': False,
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
        
        # 2. 长度变化检测
        length_change = self._calculate_length_change(original_text, processed_text)
        audit_result['metrics']['length_change'] = length_change
        audit_result['decisions']['length_pass'] = abs(length_change) <= self.thresholds['length_change']
        
        if not audit_result['decisions']['length_pass']:
            audit_result['errors'].append(f"长度变化过大: {length_change:.3f} > {self.thresholds['length_change']}")
            audit_result['suggestions'].append("建议：保持改写后文本长度与原文相近")
        
        # 3. 学术风格合规性扫描
        style_score = self._scan_academic_style(processed_text)
        audit_result['metrics']['style_compliance'] = style_score
        audit_result['decisions']['style_pass'] = style_score >= self.thresholds['style_compliance']
        
        if not audit_result['decisions']['style_pass']:
            audit_result['errors'].append(f"学术风格不合规: {style_score:.3f} < {self.thresholds['style_compliance']}")
            audit_result['suggestions'].append("建议：移除口语化表达，增加学术词汇使用")
        
        # 4. 锚点完整性检查
        anchor_check = self._check_anchor_integrity(processed_text, anchors)
        if not anchor_check['pass']:
            audit_result['errors'].extend(anchor_check['errors'])
            audit_result['suggestions'].extend(anchor_check['suggestions'])
        
        # 5. 总体决策
        audit_result['decisions']['overall_pass'] = all([
            audit_result['decisions']['semantic_pass'],
            audit_result['decisions']['length_pass'],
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
            logger.error(f"计算语义相似度失败: {e}")
            raise Exception(f"计算语义相似度失败: {e}")
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(a * a for a in vec2))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def _calculate_length_change(self, original_text: str, processed_text: str) -> float:
        """计算长度变化率"""
        original_length = len(original_text)
        processed_length = len(processed_text)
        
        if original_length == 0:
            return 0.0
        
        return (processed_length - original_length) / original_length
    
    def _scan_academic_style(self, text: str) -> float:
        """扫描学术风格合规性"""
        # 计算违规词数量（优化：单次遍历文本）
        violation_count = 0
        for word in self.academic_sensitive_words:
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

class IterativeOptimizationController:
    """迭代优化控制器模块"""
    
    def __init__(self, engine, auditor):
        self.engine = engine
        self.auditor = auditor
    
    def optimize(self, original_text, anchors=None, prev_context=""):
        """执行迭代优化"""
        if anchors is None:
            anchors = []
        
        iteration_history = {
            'iterations': [],
            'final_decision': False,
            'final_text': original_text
        }
        
        # 第一次尝试：标准重写
        logger.info("第一次尝试：标准重写")
        try:
            rewritten_text = self.engine.reconstruct(original_text, anchors, prev_context)
            audit_result = self.auditor.audit(original_text, rewritten_text, anchors)
            
            iteration_history['iterations'].append({
                'attempt': 1,
                'text': rewritten_text,
                'audit_result': audit_result
            })
            
            if audit_result['decisions']['overall_pass']:
                iteration_history['final_decision'] = True
                iteration_history['final_text'] = rewritten_text
                return iteration_history
        except Exception as e:
            logger.error(f"第一次尝试失败: {e}")
        
        # 第二次尝试：更通俗、更人性化的句式
        logger.info("第二次尝试：更通俗、更人性化的句式")
        try:
            # 临时修改engine的prompt构建方法
            original_build_prompt = self.engine._build_prompt
            
            def enhanced_build_prompt(text):
                return self.engine._build_fallback_prompt(text)
            
            self.engine._build_prompt = enhanced_build_prompt
            rewritten_text = self.engine.reconstruct(original_text, anchors, prev_context)
            audit_result = self.auditor.audit(original_text, rewritten_text, anchors)
            
            iteration_history['iterations'].append({
                'attempt': 2,
                'text': rewritten_text,
                'audit_result': audit_result
            })
            
            if audit_result['decisions']['overall_pass']:
                iteration_history['final_decision'] = True
                iteration_history['final_text'] = rewritten_text
                # 恢复原始方法
                self.engine._build_prompt = original_build_prompt
                return iteration_history
        except Exception as e:
            logger.error(f"第二次尝试失败: {e}")
        finally:
            # 确保恢复原始方法
            if hasattr(self.engine, '_build_prompt'):
                self.engine._build_prompt = getattr(self.engine, '_build_prompt', self.engine._build_prompt)
        
        # 第三次尝试：仅同义词替换
        logger.info("第三次尝试：仅同义词替换")
        try:
            # 临时修改engine的prompt构建方法
            original_build_prompt = self.engine._build_prompt
            
            def simple_build_prompt(text):
                return self.engine._build_simple_prompt(text)
            
            self.engine._build_prompt = simple_build_prompt
            rewritten_text = self.engine.reconstruct(original_text, anchors, prev_context)
            audit_result = self.auditor.audit(original_text, rewritten_text, anchors)
            
            iteration_history['iterations'].append({
                'attempt': 3,
                'text': rewritten_text,
                'audit_result': audit_result
            })
            
            if audit_result['decisions']['overall_pass']:
                iteration_history['final_decision'] = True
                iteration_history['final_text'] = rewritten_text
            else:
                # 三次尝试均失败，回退到原文
                logger.warning("三次尝试均失败，回退到原文")
                iteration_history['final_decision'] = False
                iteration_history['final_text'] = original_text
        except Exception as e:
            logger.error(f"第三次尝试失败: {e}")
            # 失败时回退到原文
            iteration_history['final_decision'] = False
            iteration_history['final_text'] = original_text
        finally:
            # 确保恢复原始方法
            if hasattr(self.engine, '_build_prompt'):
                self.engine._build_prompt = getattr(self.engine, '_build_prompt', self.engine._build_prompt)
        
        return iteration_history

class ThesisDeAISystem:
    """论文降AI处理系统"""
    
    def __init__(self, llm_client=None):
        # 初始化LLM客户端
        self.llm_client = llm_client
        
        # 初始化各个模块
        self.parser = FileParser(None)
        self.protector = ThesisAnchorProtector()
        self.reconstructor = NonlinearReconstructionEngine(llm_client=self.llm_client)
        self.auditor = DualAuditGateway()
        self.optimizer = IterativeOptimizationController(self.reconstructor, self.auditor)
        
        # 动态计算最佳并发数
        self.max_concurrent_chunks = get_optimal_concurrency()
        logger.info(f"动态计算的最佳并发数: {self.max_concurrent_chunks}")
        
        # 配置参数
        self.config = {
            'chunk_size': {'min': config_manager.get('chunk_size.min', 500), 'max': config_manager.get('chunk_size.max', 800)},
            'context_window': config_manager.get('context_window', 100),
            'max_iterations': config_manager.get('max_iterations', 3),
            'parallel_workers': self.max_concurrent_chunks
        }
        
        # 处理结果
        self.processing_results = {
            'original_file': '',
            'processed_file': '',
            'comparison_file': '',
            'audit_log': '',
            'start_time': None,
            'end_time': None,
            'total_chunks': 0,
            'processed_chunks': 0,
            'failed_chunks': 0,
            'skipped_chunks': 0,
            'unchanged_chunks': 0,
            'chunks': []
        }
    
    async def process_thesis(self, input_file: str, output_dir: str = '.') -> Dict[str, Any]:
        """处理论文"""
        # 初始化处理结果
        self.processing_results['original_file'] = input_file
        self.processing_results['start_time'] = datetime.now().isoformat()
        
        try:
            # 1. 复制源文件到输出文件（副本修改模式）
            base_name = os.path.basename(input_file)
            name_without_ext = os.path.splitext(base_name)[0]
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = os.path.join(output_dir, f"{name_without_ext}_v10_output_{timestamp}.docx")
            
            # 确保输出目录存在
            os.makedirs(output_dir, exist_ok=True)
            
            # 复制文件
            logger.info(f"正在复制源文件到输出文件: {output_file}")
            shutil.copy(input_file, output_file)
            
            # 2. 解析论文（使用输出文件）
            logger.info(f"正在解析论文: {output_file}")
            self.parser = FileParser(output_file)
            if not self.parser.parse():
                return {
                    'status': 'error',
                    'message': '论文解析失败'
                }
            
            structured_content = self.parser.get_structured_content()
            
            # 3. 分割成原子块
            logger.info("正在分割论文为原子块")
            all_chunks = self._split_into_chunks(structured_content)
            self.processing_results['total_chunks'] = len(all_chunks)
            logger.info(f"共分割为 {len(all_chunks)} 个原子块")
            
            # 4. 处理完整文档的所有块
            chunks_to_process = all_chunks  # 处理所有块
            logger.info(f"处理完整文档，共 {len(chunks_to_process)} 个块")
            
            # 5. 并行处理每个原子块
            logger.info("正在并行处理原子块")
            
            # 筛选需要处理的块
            unchanged_chunks = []
            chunks_to_process_filtered = []
            
            for i, chunk in enumerate(chunks_to_process):
                # 检查是否需要跳过
                if chunk['type'] == 'text':
                    original_text = chunk['text']
                    if self._should_skip_chunk(original_text):
                        logger.info(f"智能跳过块 {i}")
                        unchanged_chunks.append({
                            'id': chunk['id'],
                            'type': 'text',
                            'original_text': original_text,
                            'processed_text': original_text,
                            'status': 'skipped',
                            'audit_result': None,
                            'paragraph': chunk.get('paragraph')
                        })
                        continue
                
                chunks_to_process_filtered.append(chunk)
            
            # 只处理非跳过的块
            logger.info(f"实际处理 {len(chunks_to_process_filtered)} 个块")
            
            processed_chunks = []
            if chunks_to_process_filtered:
                # 创建进度条
                progress_bar = ProgressBar(len(chunks_to_process_filtered), prefix='处理进度:', suffix='完成')
                
                # 处理块并更新进度条
                processed_chunks = await self._process_chunks_parallel(chunks_to_process_filtered, progress_bar, output_file)
                # 将跳过的块添加回处理结果
                processed_chunks.extend(unchanged_chunks)
            else:
                processed_chunks = unchanged_chunks
            
            # 6. 保存最终结果
            logger.info("正在保存最终结果")
            self._save_document(output_file)
            
            # 7. 生成审计日志
            logger.info("正在生成审计日志")
            audit_log = self._generate_audit_log(processed_chunks)
            
            # 更新处理结果
            self.processing_results.update({
                'end_time': datetime.now().isoformat(),
                'processed_chunks': len([c for c in processed_chunks if c['status'] == 'success']),
                'failed_chunks': len([c for c in processed_chunks if c['status'] == 'failed']),
                'skipped_chunks': len([c for c in processed_chunks if c['status'] == 'skipped']),
                'unchanged_chunks': len([c for c in processed_chunks if c['status'] == 'unchanged']),
                'chunks': processed_chunks,
                'processed_file': output_file,
                'audit_log': audit_log
            })
            
            return {
                'status': 'success',
                'message': '论文降AI处理完成',
                'results': self.processing_results
            }
            
        except Exception as e:
            logger.error(f'处理过程中出现错误: {str(e)}')
            return {
                'status': 'error',
                'message': f'处理过程中出现错误: {str(e)}'
            }
    
    def _split_into_chunks(self, structured_content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """将论文分割成原子块"""
        chunks = []
        chunk_id = 0
        
        for item in structured_content:
            # 跳过表格和其他非文本内容
            if item.get('type') == 'table':
                # 表格作为单独的块
                chunks.append({
                    'id': f'chunk_{chunk_id}',
                    'type': 'table',
                    'content': item,
                    'length': 0,
                    'index': len(chunks)
                })
                chunk_id += 1
                continue
            
            # 处理文本段落（只按段落处理，不进行二次切分）
            text = item.get('text', '')
            text_length = len(text)
            
            # 将每个段落作为一个块
            chunks.append({
                'id': f'chunk_{chunk_id}',
                'type': 'text',
                'text': text,
                'length': text_length,
                'index': len(chunks),
                'paragraph': item.get('paragraph')
            })
            chunk_id += 1
        
        return chunks
    
    async def _process_chunks_parallel(self, chunks: List[Dict[str, Any]], progress_bar=None, output_file=None) -> List[Dict[str, Any]]:
        """并行处理原子块"""
        # 限制并发数为2
        semaphore = asyncio.Semaphore(2)
        
        processed_chunks = []
        processed_count = 0
        total_chunks = len(chunks)
        
        async def process_chunk(chunk, prev_context):
            nonlocal processed_count
            async with semaphore:
                logger.info(f"开始处理块: {chunk['id']}")
                result = await self._process_single_chunk(chunk, prev_context)
                logger.info(f"完成处理块: {chunk['id']}，状态: {result['status']}")
                # 添加处理延迟，避免API调用过快
                await asyncio.sleep(config_manager.get('processing.delay', PROCESSING_DELAY))
                
                # 更新进度条
                nonlocal processed_count
                processed_count += 1
                if progress_bar:
                    progress_bar.update(processed_count)
                
                # 每处理5个块保存一次检查点
                if processed_count % CHECKPOINT_INTERVAL == 0:
                    logger.info(f"处理完 {processed_count} 个块，保存检查点")
                    self._save_document(output_file)
                    # 保存检查点文件
                    checkpoint_file = os.path.join(os.path.dirname(output_file), f"checkpoint_{processed_count}.docx")
                    shutil.copy(output_file, checkpoint_file)
                    logger.info(f"检查点保存成功: {checkpoint_file}")
                
                return result
        
        # 准备所有任务
        tasks = []
        prev_context = ""
        
        logger.info(f"准备处理 {total_chunks} 个块")
        
        for i, chunk in enumerate(chunks):
            # 为每个块创建一个任务
            task = process_chunk(chunk, prev_context)
            tasks.append(task)
            
            # 更新前上下文（这里使用原始文本作为上下文，因为并行处理无法获取实时的处理结果）
            if chunk['type'] == 'text':
                original_text = chunk['text']
                if original_text:
                    prev_context = original_text[-self.config['context_window']:] if len(original_text) > self.config['context_window'] else original_text
        
        # 并发处理所有块
        logger.info(f"开始并发处理 {len(tasks)} 个块")
        processed_chunks = await asyncio.gather(*tasks)
        logger.info(f"所有块处理完成")
        
        return processed_chunks
    
    async def _process_single_chunk(self, chunk: Dict[str, Any], prev_context: str) -> Dict[str, Any]:
        """处理单个原子块（带指数退避重试）"""
        if chunk['type'] == 'table':
            # 表格直接保留
            return {
                'id': chunk['id'],
                'type': 'table',
                'original_content': chunk['content'],
                'processed_content': chunk['content'],
                'status': 'success',
                'audit_result': None
            }
        
        # 处理文本块
        original_text = chunk['text']
        chunk_id = chunk['id']
        paragraph = chunk.get('paragraph')
        
        # 指数退避重试
        max_retries = config_manager.get('processing.retries', MAX_RETRIES)
        retry_delays = config_manager.get('processing.retry_delays', RETRY_DELAYS)
        
        for retry in range(max_retries):
            try:
                # 1. 保护锚点
                self.protector.clear_anchors()
                protected_result = self.protector.protect_anchors(original_text)
                protected_text = protected_result['protected_text']
                anchors = protected_result['anchors']
                
                # 类型检查：确保protected_text是字符串
                if not isinstance(protected_text, str):
                    raise TypeError(f"protected_text must be string, got {type(protected_text)}")
                
                # 2. 使用迭代优化控制器进行改写
                optimization_result = self.optimizer.optimize(protected_text, anchors, prev_context)
                final_text = optimization_result['final_text']
                
                # 3. 恢复锚点
                final_text = self.protector.restore_anchors(final_text)
                
                # 4. 强制清理残留的占位符
                final_text = re.sub(r'\[\{\d+\}\]', '', final_text)
                final_text = re.sub(r'\{\d+\}', '', final_text)
                
                # 5. 最终审计
                audit_result = self.auditor.audit(original_text, final_text, anchors)
                
                # 6. 检查是否通过审计
                if audit_result['decisions']['overall_pass'] or optimization_result['final_decision']:
                    # 7. 原地修改Run对象的text属性（副本修改模式）
                    if paragraph:
                        # 清空所有run的文本
                        for run in paragraph.runs:
                            run.text = ''
                        # 在第一个run中设置新文本
                        if paragraph.runs:
                            paragraph.runs[0].text = final_text
                        else:
                            # 如果没有run，添加一个新run
                            paragraph.add_run(final_text)
                    
                    return {
                        'id': chunk_id,
                        'type': 'text',
                        'original_text': original_text,
                        'processed_text': final_text,
                        'status': 'success',
                        'audit_result': audit_result,
                        'anchors': anchors,
                        'iteration_history': optimization_result,
                        'paragraph': paragraph
                    }
                else:
                    # 若不通过，则直接原样保留原句
                    logger.warning(f"审计失败，直接保留原句: 块 {chunk_id}")
                    return {
                        'id': chunk_id,
                        'type': 'text',
                        'original_text': original_text,
                        'processed_text': original_text,
                        'status': 'unchanged',
                        'audit_result': None,
                        'paragraph': paragraph
                    }
                
            except Exception as e:
                error_msg = str(e)
                logger.error(f"处理块 {chunk_id} 时出错 ({retry+1}/{max_retries}): {error_msg}")
                
                # 检查是否是API错误
                if any(code in error_msg for code in ['429', '500', 'timeout', 'ConnectionError']):
                    if retry < max_retries - 1:
                        delay = retry_delays[min(retry, len(retry_delays)-1)]
                        logger.info(f"指数退避: 等待 {delay} 秒后重试")
                        await asyncio.sleep(delay)
                        continue
                    else:
                        logger.error(f"达到最大重试次数，块 {chunk_id} 处理失败")
                
                # 非API错误或达到最大重试次数
                # 直接保留原句
                if retry == max_retries - 1:
                    logger.warning(f"执行保底降级: 块 {chunk_id}")
                    return {
                        'id': chunk_id,
                        'type': 'text',
                        'original_text': original_text,
                        'processed_text': original_text,
                        'status': 'unchanged',
                        'audit_result': None,
                        'paragraph': paragraph
                    }
                
                # 继续重试
                continue
        
        # 理论上不会到达这里
        return {
            'id': chunk_id,
            'type': 'text',
            'original_text': original_text,
            'processed_text': original_text,
            'status': 'unchanged',
            'audit_result': None,
            'paragraph': paragraph
        }
    
    def _should_skip_chunk(self, text: str) -> bool:
        """预检查：判断是否应该跳过该块"""
        # 1. 元数据保护：文本包含 ['目录', '声明', '致谢', '参考文献', 'Abstract']
        metadata_keywords = ['目录', '声明', '致谢', '参考文献', 'Abstract']
        for keyword in metadata_keywords:
            if keyword in text:
                return True
        
        # 2. 英文保护：文本中英文字符占比超过 50%
        if len(text) > 0:
            english_chars = len(re.findall(r'[a-zA-Z]', text))
            english_ratio = english_chars / len(text)
            if english_ratio > 0.5:
                return True
        
        # 3. 短文本保护：字数 < 40 且无句号（通常是标题或图名）
        if len(text) < 40 and text and not text.strip()[-1] in '。！？.!?':
            return True
        
        # 4. 引用保护：文本包含超过 2 个 [12] 或 [1-3] 格式的引用标注
        citations = re.findall(r'\[\d+\]|\[\d+-\d+\]', text)
        if len(citations) > 2:
            return True
        
        return False
    
    def _save_document(self, output_file):
        """保存文档"""
        try:
            if self.parser.document:
                self.parser.document.save(output_file)
                logger.info(f"文档保存成功: {output_file}")
        except Exception as e:
            logger.error(f"保存文档失败: {e}")
    
    def _generate_audit_log(self, processed_chunks: List[Dict[str, Any]]) -> str:
        """生成审计日志"""
        log_content = f"# 论文降AI处理审计日志\n"
        log_content += f"生成时间: {datetime.now().isoformat()}\n\n"
        
        # 统计信息
        success_count = len([c for c in processed_chunks if c['status'] == 'success'])
        failed_count = len([c for c in processed_chunks if c['status'] == 'failed'])
        skipped_count = len([c for c in processed_chunks if c['status'] == 'skipped'])
        unchanged_count = len([c for c in processed_chunks if c['status'] == 'unchanged'])
        
        log_content += f"## 处理统计\n"
        log_content += f"成功处理: {success_count} 块\n"
        log_content += f"处理失败: {failed_count} 块\n"
        log_content += f"跳过处理: {skipped_count} 块\n"
        log_content += f"保持不变: {unchanged_count} 块\n"
        log_content += f"总块数: {len(processed_chunks)} 块\n\n"
        
        # 详细信息
        log_content += "## 详细处理结果\n"
        for chunk in processed_chunks:
            if chunk['type'] == 'text':
                log_content += f"### 块 {chunk['id']}\n"
                log_content += f"状态: {chunk['status']}\n"
                if chunk.get('audit_result'):
                    audit = chunk['audit_result']
                    log_content += f"语义相似度: {audit['metrics']['semantic_similarity']:.3f}\n"
                    log_content += f"长度变化: {audit['metrics']['length_change']:.3f}\n"
                    log_content += f"学术风格: {audit['metrics']['style_compliance']:.3f}\n"
                    if audit['errors']:
                        log_content += f"错误: {', '.join(audit['errors'])}\n"
                log_content += "\n"
        
        return log_content

def initialize_llm_client():
    """初始化LLM客户端"""
    try:
        # 尝试导入openai和dotenv
        import openai
        from dotenv import load_dotenv
        
        # 加载环境变量
        load_dotenv()
        
        # 从环境变量读取API密钥
        api_key = None
        
        # 尝试不同的API Key名称
        key_names = ['DEEPSEEK_API_KEY', 'DS_KEY_1', 'QWEN_API_KEY', 'OPENAI_API_KEY', 'API_KEY']
        
        for key_name in key_names:
            key = os.getenv(key_name)
            if key:
                api_key = key
                logger.info(f"找到{key_name} API Key")
                break
        
        if not api_key:
            logger.error("未找到API Key，请在.env文件中设置DEEPSEEK_API_KEY或其他API Key")
            return None
        
        # 配置客户端
        client = openai.OpenAI(api_key=api_key, base_url="https://api.deepseek.com/v1")
        logger.info("LLM客户端初始化成功")
        return client
    except Exception as e:
        logger.error(f"初始化LLM客户端失败: {e}")
        return None

if __name__ == "__main__":
    import argparse
    import sys
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='论文降AI处理系统 - 消除论文中的AI生成痕迹')
    
    # 必需参数
    parser.add_argument('input_file', help='输入的论文文件路径 (.docx)')
    
    # 可选参数
    parser.add_argument('-o', '--output_dir', default='.', help='输出目录路径 (默认: 当前目录)')
    parser.add_argument('-v', '--verbose', action='store_true', help='启用详细输出')
    parser.add_argument('--version', action='store_true', help='显示版本信息')
    
    # 解析参数
    args = parser.parse_args()
    
    # 显示版本信息
    if args.version:
        print("论文降AI处理系统 v10_final")
        print("优化重点: 副本修改模式、人类写作节奏、代码精简、断点续传")
        sys.exit(0)
    
    # 检查输入文件
    input_file = args.input_file
    if not os.path.exists(input_file):
        logger.error(f"输入文件不存在: {input_file}")
        sys.exit(1)
    
    if not input_file.endswith('.docx'):
        logger.error(f"只支持 .docx 文件格式: {input_file}")
        sys.exit(1)
    
    # 初始化LLM客户端
    llm_client = initialize_llm_client()
    if not llm_client:
        logger.error("无法初始化LLM客户端，处理终止")
        logger.error("请确保在.env文件中正确设置了API Key")
        sys.exit(1)
    
    # 初始化系统
    logger.info("论文降AI处理系统启动")
    logger.info("版本: v10_final")
    logger.info("优化重点: 副本修改模式、人类写作节奏、代码精简、断点续传")
    logger.info(f"开始处理文件: {input_file}")
    logger.info(f"输出目录: {args.output_dir}")
    
    # 创建系统实例
    system = ThesisDeAISystem(llm_client=llm_client)
    
    # 执行处理
    import asyncio
    result = asyncio.run(system.process_thesis(input_file, args.output_dir))
    
    # 输出结果
    if result['status'] == 'success':
        logger.info("论文降AI处理完成")
        logger.info(f"处理后的文件: {result['results']['processed_file']}")
        logger.info(f"处理了 {result['results']['processed_chunks']} 个块")
        logger.info(f"跳过了 {result['results']['skipped_chunks']} 个块")
        logger.info(f"保持不变 {result['results']['unchanged_chunks']} 个块")
        if args.verbose:
            logger.info(f"审计日志: {result['results']['audit_log']}")
    else:
        logger.error(f"处理失败: {result['message']}")
    
    logger.info("系统处理完成")
