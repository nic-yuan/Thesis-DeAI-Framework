from typing import Dict, List, Any, Tuple
import json
from datetime import datetime

class IterativeOptimizationController:
    """迭代优化控制器模块"""
    
    def __init__(self, max_iterations: int = 3):
        # 最大迭代次数
        self.max_iterations = max_iterations
        
        # 迭代历史记录
        self.iteration_history = {}
        
        # 负面提示词库
        self.negative_prompts = {
            'semantic_loss': ['语义偏离', '核心观点改变', '关键信息丢失', '逻辑断层'],
            'ai_detection': ['句式单一', '表达生硬', '逻辑过于线性', '词汇重复率高'],
            'style_issues': ['口语化表达', '学术性不足', '专业术语使用不当', '句式简单']
        }
    
    def optimize(self, text_id: str, original_text: str, processed_text: str, audit_result: Dict[str, Any], 
                 protector, deconstructor, reconstructor, infuser, auditor) -> Dict[str, Any]:
        """执行优化过程"""
        # 初始化迭代历史
        if text_id not in self.iteration_history:
            self.iteration_history[text_id] = {
                'original_text': original_text,
                'iterations': [],
                'current_iteration': 0,
                'status': 'pending',
                'final_result': None
            }
        
        # 检查是否达到最大迭代次数
        current_iter = self.iteration_history[text_id]['current_iteration']
        if current_iter >= self.max_iterations:
            return {
                'status': 'failed',
                'message': f'达到最大迭代次数 {self.max_iterations}，优化失败',
                'final_text': processed_text,
                'audit_result': audit_result
            }
        
        # 分析失败原因
        failure_reasons = self._analyze_failure(audit_result)
        
        # 生成优化策略
        optimization_strategy = self._generate_optimization_strategy(failure_reasons, current_iter)
        
        # 执行回炉重造
        new_processed_text, anchors = self._reprocess_text(
            original_text, 
            processed_text, 
            failure_reasons, 
            optimization_strategy,
            protector, 
            deconstructor, 
            reconstructor, 
            infuser
        )
        
        # 重新审计
        new_audit_result = auditor.audit(original_text, new_processed_text, anchors)
        
        # 更新迭代历史
        self._update_iteration_history(text_id, {
            'iteration': current_iter + 1,
            'processed_text': new_processed_text,
            'audit_result': new_audit_result,
            'failure_reasons': failure_reasons,
            'optimization_strategy': optimization_strategy
        })
        
        # 检查是否成功
        if new_audit_result['decisions']['overall_pass']:
            self.iteration_history[text_id]['status'] = 'success'
            self.iteration_history[text_id]['final_result'] = {
                'text': new_processed_text,
                'audit_result': new_audit_result,
                'iterations': current_iter + 1
            }
            return {
                'status': 'success',
                'message': f'优化成功，共迭代 {current_iter + 1} 次',
                'final_text': new_processed_text,
                'audit_result': new_audit_result
            }
        else:
            # 继续迭代
            self.iteration_history[text_id]['current_iteration'] = current_iter + 1
            return self.optimize(
                text_id, 
                original_text, 
                new_processed_text, 
                new_audit_result,
                protector, 
                deconstructor, 
                reconstructor, 
                infuser, 
                auditor
            )
    
    def _analyze_failure(self, audit_result: Dict[str, Any]) -> List[str]:
        """分析失败原因"""
        failure_reasons = []
        
        if not audit_result['decisions']['semantic_pass']:
            failure_reasons.append('semantic_loss')
        
        if not audit_result['decisions']['perplexity_pass']:
            failure_reasons.append('ai_detection')
        
        if not audit_result['decisions']['style_pass']:
            failure_reasons.append('style_issues')
        
        return failure_reasons
    
    def _generate_optimization_strategy(self, failure_reasons: List[str], current_iter: int) -> Dict[str, Any]:
        """生成优化策略"""
        strategy = {
            'focus_areas': failure_reasons,
            'parameters': {
                'temperature': 0.7 + (current_iter * 0.1),  # 逐步增加随机性
                'frequency_penalty': 0.1 + (current_iter * 0.1),  # 逐步增加惩罚
                'presence_penalty': 0.1 + (current_iter * 0.1)
            },
            'negative_prompts': [],
            'instructions': []
        }
        
        # 生成负面提示词
        for reason in failure_reasons:
            if reason in self.negative_prompts:
                strategy['negative_prompts'].extend(self.negative_prompts[reason])
        
        # 生成具体指令
        if 'semantic_loss' in failure_reasons:
            strategy['instructions'].append('严格保持核心语义不变，仅调整表达方式')
            strategy['instructions'].append('确保所有关键概念和逻辑关系得到保留')
        
        if 'ai_detection' in failure_reasons:
            strategy['instructions'].append('增加句式多样性，避免单一表达方式')
            strategy['instructions'].append('使用更复杂的句式结构和连接词')
            strategy['instructions'].append('调整句子长度，增加长短句搭配')
        
        if 'style_issues' in failure_reasons:
            strategy['instructions'].append('增加学术词汇使用，提高专业度')
            strategy['instructions'].append('移除口语化表达，使用正式学术语言')
            strategy['instructions'].append('确保专业术语使用准确')
        
        return strategy
    
    def _reprocess_text(self, original_text: str, processed_text: str, 
                        failure_reasons: List[str], strategy: Dict[str, Any],
                        protector, deconstructor, reconstructor, infuser) -> Tuple[str, List[Dict[str, Any]]]:
        """重新处理文本"""
        # 1. 重新保护锚点
        protector.clear_anchors()
        protected_result = protector.protect_anchors(original_text)
        protected_text = protected_result['protected_text']
        anchors = protected_result['anchors']
        
        # 2. 重新解构语义
        semantic_graph = deconstructor.deconstruct(protected_text, anchors)
        
        # 3. 根据失败原因调整重组策略
        # 对于语义损失，减少重组幅度
        if 'semantic_loss' in failure_reasons:
            # 保持核心命题不变
            for node in semantic_graph.get('structure', []):
                if node.get('importance') == 'main':
                    node['preserve'] = True
        
        # 4. 重新重组
        prev_context = processed_text[-100:] if len(processed_text) > 100 else processed_text
        new_reconstructed = reconstructor.reconstruct(semantic_graph, anchors, prev_context)
        
        # 5. 重新灌注学术语境
        if 'style_issues' in failure_reasons:
            # 增加学术词汇使用
            new_processed, _ = infuser.infuse_academic_context(new_reconstructed)
        else:
            new_processed = new_reconstructed
        
        # 6. 恢复锚点
        new_processed = protector.restore_anchors(new_processed)
        
        return new_processed, anchors
    
    def _update_iteration_history(self, text_id: str, iteration_data: Dict[str, Any]):
        """更新迭代历史"""
        self.iteration_history[text_id]['iterations'].append(iteration_data)
        self.iteration_history[text_id]['current_iteration'] = iteration_data['iteration']
    
    def get_iteration_history(self, text_id: str) -> Dict[str, Any]:
        """获取迭代历史"""
        return self.iteration_history.get(text_id, {})
    
    def get_full_history(self) -> Dict[str, Any]:
        """获取完整历史"""
        return self.iteration_history
    
    def generate_optimization_report(self, text_id: str) -> Dict[str, Any]:
        """生成优化报告"""
        history = self.get_iteration_history(text_id)
        if not history:
            return {
                'error': 'No iteration history found for this text'
            }
        
        report = {
            'text_id': text_id,
            'original_text': history.get('original_text', ''),
            'final_text': history.get('final_result', {}).get('text', ''),
            'status': history.get('status', 'unknown'),
            'total_iterations': len(history.get('iterations', [])),
            'max_iterations': self.max_iterations,
            'iteration_details': [],
            'audit_summary': {
                'initial': None,
                'final': None
            }
        }
        
        # 填充迭代详情
        for i, iteration in enumerate(history.get('iterations', [])):
            report['iteration_details'].append({
                'iteration': i + 1,
                'failure_reasons': iteration.get('failure_reasons', []),
                'optimization_strategy': iteration.get('optimization_strategy', {}),
                'audit_result': iteration.get('audit_result', {}).get('metrics', {})
            })
        
        # 填充审计摘要
        if history.get('iterations', []):
            report['audit_summary']['initial'] = history['iterations'][0]['audit_result'].get('metrics', {})
            report['audit_summary']['final'] = history['iterations'][-1]['audit_result'].get('metrics', {})
        
        return report

if __name__ == "__main__":
    # 测试示例
    print("IterativeOptimizationController 模块测试")
    print("该模块用于处理审计失败的文本，执行回炉重造")
