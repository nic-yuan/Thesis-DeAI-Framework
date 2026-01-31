import docx
import json
import os
import re
from datetime import datetime

class FileParser:
    """文件解析与预处理模块"""
    
    def __init__(self, input_file):
        self.input_file = input_file
        self.document = None
        self.structured_content = []
        self.index_mapping = {}
        self.paragraph_map = {}  # 段落对象映射
    
    def parse(self):
        """解析.docx文件"""
        try:
            self.document = docx.Document(self.input_file)
            self._extract_content()
            self._create_index_mapping()
            return True
        except Exception as e:
            print(f"解析文件时出错: {e}")
            return False
    
    def _extract_content(self):
        """提取文档内容"""
        current_section = ""
        current_level = 0
        
        for i, paragraph in enumerate(self.document.paragraphs):
            # 跳过空段落
            if not paragraph.text.strip():
                continue
            
            # 提取段落样式
            style_name = paragraph.style.name
            text = paragraph.text
            
            # 识别标题层级
            if style_name.startswith('Heading'):
                # 提取标题级别
                level = int(style_name.split(' ')[1]) if len(style_name.split(' ')) > 1 else 1
                current_section = text
                current_level = level
            
            # 检查是否包含交叉引用
            has_cross_refs = self._has_cross_references(text)
            
            # 保存段落信息
            para_id = f'para_{i}'
            self.structured_content.append({
                'id': para_id,
                'text': text,
                'style': style_name,
                'section': current_section,
                'level': current_level,
                'index': i,
                'has_cross_refs': has_cross_refs
            })
            
            # 保存段落对象映射
            self.paragraph_map[para_id] = paragraph
        
        # 提取表格
        for i, table in enumerate(self.document.tables):
            table_content = []
            for row in table.rows:
                row_content = []
                for cell in row.cells:
                    row_content.append(cell.text)
                table_content.append(row_content)
            
            table_id = f'table_{i}'
            self.structured_content.append({
                'id': table_id,
                'type': 'table',
                'content': table_content,
                'index': len(self.structured_content)
            })
            
            # 保存表格对象映射
            self.paragraph_map[table_id] = table
    
    def _has_cross_references(self, text):
        """检查文本是否包含交叉引用"""
        # 匹配表X-X、图X-X和参考文献标注[X]
        cross_ref_patterns = [
            r'表\s*\d+-\d+',
            r'图\s*\d+-\d+',
            r'\[\d+\]'
        ]
        
        for pattern in cross_ref_patterns:
            if re.search(pattern, text):
                return True
        return False
    
    def _create_index_mapping(self):
        """创建索引映射"""
        for item in self.structured_content:
            self.index_mapping[item['id']] = item
    
    def get_structured_content(self):
        """获取结构化内容"""
        return self.structured_content
    
    def get_index_mapping(self):
        """获取索引映射"""
        return self.index_mapping
    
    def get_paragraph_map(self):
        """获取段落对象映射"""
        return self.paragraph_map
    
    def save_parsed_content(self, output_file):
        """保存解析后的内容"""
        output_data = {
            'file_name': os.path.basename(self.input_file),
            'parse_time': datetime.now().isoformat(),
            'content_count': len(self.structured_content),
            'structured_content': self.structured_content,
            'index_mapping': self.index_mapping
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"解析结果已保存至: {output_file}")
    
    def replace_paragraph_text(self, para_id, new_text):
        """原子级替换段落文本，保持格式"""
        if para_id not in self.paragraph_map:
            raise ValueError(f"段落ID {para_id} 不存在")
        
        paragraph = self.paragraph_map[para_id]
        
        # 检查是否包含交叉引用
        if self._has_cross_references(paragraph.text):
            raise ValueError(f"段落 {para_id} 包含交叉引用，禁止修改")
        
        # 清空所有runs
        for run in paragraph.runs:
            run.text = ''
        
        # 如果没有runs，创建一个新的
        if not paragraph.runs:
            paragraph.add_run(new_text)
        else:
            # 使用第一个run的格式
            paragraph.runs[0].text = new_text
        
        return True
    
    def is_exempt_object(self, item_id):
        """检查是否为豁免对象"""
        if item_id in self.index_mapping:
            item = self.index_mapping[item_id]
            return item.get('type') in ['table', 'picture', 'shape', 'equation']
        return False
    
    def save_document(self, output_file):
        """保存文档"""
        try:
            self.document.save(output_file)
            print(f"文档已保存至: {output_file}")
            return True
        except Exception as e:
            print(f"保存文档时出错: {e}")
            return False

if __name__ == "__main__":
    input_file = "【论文初稿】[YOUR_THESIS_TITLE]_[YOUR_NAME].docx"
    parser = FileParser(input_file)
    
    if parser.parse():
        parser.save_parsed_content('parsed_content.json')
        print(f"成功解析文件: {input_file}")
        print(f"提取到 {len(parser.get_structured_content())} 个内容单元")
    else:
        print("解析失败")
