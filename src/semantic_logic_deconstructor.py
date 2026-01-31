import spacy
import re
import json

class SemanticLogicDeconstructor:
    """语义逻辑解构模块"""
    
    def __init__(self):
        # 加载中文模型
        try:
            self.nlp = spacy.load('zh_core_web_sm')
        except Exception as e:
            print(f"加载spacy模型失败: {e}")
            print("请运行: python -m spacy download zh_core_web_sm")
            self.nlp = None
        
        # 定义逻辑关系标记词
        self.logic_markers = {
            'causality': ['因为', '由于', '因此', '所以', '导致', '使得', '造成'],
            'contrast': ['但是', '然而', '不过', '却', '虽然', '尽管'],
            'progression': ['此外', '另外', '而且', '并且', '加之'],
            'exemplification': ['例如', '比如', '诸如', '如', '像']
        }
    
    def deconstruct(self, text, anchors=None):
        """解构文本的语义逻辑"""
        if not self.nlp:
            return self._fallback_deconstruct(text, anchors)
        
        doc = self.nlp(text)
        
        # 1. 提取命题
        propositions = self._extract_propositions(doc)
        
        # 2. 识别逻辑关系
        logic_relations = self._identify_logic_relations(doc, propositions)
        
        # 3. 构建语义逻辑图谱
        semantic_graph = self._build_semantic_graph(propositions, logic_relations)
        
        # 4. 识别主命题与辅助论据
        self._identify_main_propositions(semantic_graph)
        
        # 5. 确保锚点与逻辑耦合
        if anchors:
            self._ensure_anchor_coupling(semantic_graph, anchors, text)
        
        return semantic_graph
    
    def _extract_propositions(self, doc):
        """提取命题"""
        propositions = []
        current_proposition = []
        
        for token in doc:
            # 遇到句号、逗号等标点，分割命题
            if token.is_punct and token.text in ['.', '。', ',', '，', ';', '；']:
                if current_proposition:
                    prop_text = ''.join([t.text for t in current_proposition]).strip()
                    if prop_text:
                        propositions.append({
                            'text': prop_text,
                            'start': current_proposition[0].i,
                            'end': current_proposition[-1].i
                        })
                    current_proposition = []
            else:
                current_proposition.append(token)
        
        # 处理最后一个命题
        if current_proposition:
            prop_text = ''.join([t.text for t in current_proposition]).strip()
            if prop_text:
                propositions.append({
                    'text': prop_text,
                    'start': current_proposition[0].i,
                    'end': current_proposition[-1].i
                })
        
        return propositions
    
    def _identify_logic_relations(self, doc, propositions):
        """识别逻辑关系"""
        relations = []
        text = doc.text
        
        for i, proposition in enumerate(propositions):
            if i == 0:
                continue
            
            # 检查当前命题与前一个命题之间的逻辑关系
            prev_prop = propositions[i-1]
            between_text = text[prev_prop['end']:proposition['start']]
            
            for relation_type, markers in self.logic_markers.items():
                for marker in markers:
                    if marker in between_text:
                        relations.append({
                            'from': i-1,
                            'to': i,
                            'type': relation_type,
                            'marker': marker
                        })
                        break
        
        return relations
    
    def _build_semantic_graph(self, propositions, relations):
        """构建语义逻辑图谱"""
        graph = {
            'propositions': propositions,
            'relations': relations,
            'structure': []
        }
        
        # 构建结构层次
        for i, proposition in enumerate(propositions):
            node = {
                'id': i,
                'text': proposition['text'],
                'type': 'proposition',
                'relations': []
            }
            
            # 查找与当前命题相关的关系
            for relation in relations:
                if relation['from'] == i or relation['to'] == i:
                    node['relations'].append(relation)
            
            graph['structure'].append(node)
        
        return graph
    
    def _identify_main_propositions(self, graph):
        """识别主命题与辅助论据"""
        # 简单规则：长度较长的命题更可能是主命题
        max_length = max(len(p['text']) for p in graph['propositions'])
        
        for i, proposition in enumerate(graph['propositions']):
            if len(proposition['text']) >= max_length * 0.8:
                graph['structure'][i]['importance'] = 'main'
            else:
                graph['structure'][i]['importance'] = 'supporting'
    
    def _ensure_anchor_coupling(self, graph, anchors, text):
        """确保锚点与逻辑耦合"""
        for anchor in anchors:
            anchor_content = anchor['content']
            if anchor_content in text:
                # 找到包含锚点的命题
                for i, proposition in enumerate(graph['propositions']):
                    if anchor_content in proposition['text']:
                        graph['structure'][i]['anchors'] = graph['structure'][i].get('anchors', []) + [anchor]
                        break
    
    def _fallback_deconstruct(self, text, anchors):
        """备用解构方法（当spacy模型不可用时）"""
        # 简单按标点分割
        propositions = []
        parts = re.split(r'[。；;]', text)
        
        for i, part in enumerate(parts):
            part = part.strip()
            if part:
                propositions.append({
                    'text': part,
                    'start': 0,
                    'end': len(part)
                })
        
        # 构建简单的语义图谱
        graph = {
            'propositions': propositions,
            'relations': [],
            'structure': []
        }
        
        for i, proposition in enumerate(propositions):
            graph['structure'].append({
                'id': i,
                'text': proposition['text'],
                'type': 'proposition',
                'relations': [],
                'importance': 'main' if i == 0 else 'supporting'
            })
        
        return graph
    
    def visualize_graph(self, graph):
        """可视化语义逻辑图谱"""
        visualization = {
            'nodes': [],
            'edges': []
        }
        
        for node in graph['structure']:
            visualization['nodes'].append({
                'id': node['id'],
                'label': node['text'],
                'importance': node.get('importance', 'supporting')
            })
        
        for relation in graph['relations']:
            visualization['edges'].append({
                'from': relation['from'],
                'to': relation['to'],
                'label': relation['type'],
                'marker': relation.get('marker', '')
            })
        
        return visualization

if __name__ == "__main__":
    # 测试示例
    test_text = "由于IT行业研发强度高，因此ESG表现对创新的影响更显著。此外，数字化转型也会调节这一关系。"
    
    deconstructor = SemanticLogicDeconstructor()
    graph = deconstructor.deconstruct(test_text)
    
    print("语义逻辑图谱:")
    print(json.dumps(graph, ensure_ascii=False, indent=2))
    
    print("\n可视化结果:")
    visualization = deconstructor.visualize_graph(graph)
    print(json.dumps(visualization, ensure_ascii=False, indent=2))
