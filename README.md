# Thesis DeAI System

## 论文降AI处理系统

### 项目简介

Thesis DeAI System 是一个专业的论文降AI处理系统，旨在消除论文中的AI生成痕迹，使文本通过严苛的AI检测。系统采用四层审计架构，确保处理后的文本既保持学术风格，又具有自然的人类写作特征。

该系统特别适用于 MEM（工程管理硕士）论文写作，能够帮助学生在使用AI辅助写作工具后，对文本进行智能化处理，确保最终提交的论文符合学术规范和诚信要求。

Thesis DeAI System is a professional thesis AI detection mitigation system designed to eliminate AI-generated traces in academic papers, enabling text to pass rigorous AI detection. The system adopts a four-layer audit architecture to ensure that processed text maintains academic style while featuring natural human writing characteristics.

This system is particularly suitable for MEM (Master of Engineering Management) thesis writing, helping students intelligently process text after using AI-assisted writing tools, ensuring that the final submitted thesis meets academic standards and integrity requirements.

### 核心架构（四层审计架构）

1. **学术锚点保护层**：识别并保护论文中的核心学术元素，如公式、数据、引用、专业术语等，确保处理后这些元素保持不变。

2. **非线性重组引擎**：基于LLM的文本改写模块，通过精心设计的Prompt工程，制造自然的写作节奏和句子结构变化。

3. **双重审计网关**：执行语义保真度检测、长度变化检测和学术风格合规性扫描，确保改写后的文本质量。

4. **迭代优化控制器**：根据审计结果自动调整改写策略，确保最终输出达到最佳效果。

### Core Architecture (Four-Layer Audit Architecture)

1. **Academic Anchor Protection Layer**: Identifies and protects core academic elements in papers, such as formulas, data, citations, and technical terms, ensuring these elements remain unchanged after processing.

2. **Nonlinear Reconstruction Engine**: LLM-based text rewriting module that creates natural writing rhythm and sentence structure variations through carefully designed prompt engineering.

3. **Dual Audit Gateway**: Performs semantic fidelity detection, length change detection, and academic style compliance scanning to ensure the quality of rewritten text.

4. **Iterative Optimization Controller**: Automatically adjusts rewriting strategies based on audit results to ensure optimal final output.

### 主要功能

- **智能文本处理**：自动识别和处理论文中的文本内容
- **学术锚点保护**：确保公式、数据、引用等核心元素不受影响
- **自然写作风格**：通过长短句结合、句首多样化等手段模拟人类写作
- **双重质量审计**：确保改写后的文本质量和学术风格
- **并行处理**：提高处理效率，支持大型文档
- **检查点保存**：定期保存处理进度，防止意外中断

### Key Features

- **Intelligent Text Processing**: Automatically identifies and processes text content in papers
- **Academic Anchor Protection**: Ensures core elements like formulas, data, and citations are not affected
- **Natural Writing Style**: Simulates human writing through sentence length variation and diverse sentence beginnings
- **Dual Quality Audit**: Ensures the quality and academic style of rewritten text
- **Parallel Processing**: Improves efficiency and supports large documents
- **Checkpoint Saving**: Regularly saves processing progress to prevent unexpected interruptions

### 安装方法

#### 1. 克隆仓库

```bash
git clone https://github.com/yourusername/thesis-deai-system.git
cd thesis-deai-system
```

#### 2. 安装依赖

```bash
pip install -r requirements.txt

# 可选：安装 Spacy 中文模型
# python -m spacy download zh_core_web_sm
```

#### 3. 配置 API Key

复制 `.env.example` 文件为 `.env`，并填写你的 API Key：

```bash
cp .env.example .env
# 编辑 .env 文件，填写你的 API Key
```

### Installation

#### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/thesis-deai-system.git
cd thesis-deai-system
```

#### 2. Install Dependencies

```bash
pip install -r requirements.txt

# Optional: Install Spacy Chinese model
# python -m spacy download zh_core_web_sm
```

#### 3. Configure API Key

Copy the `.env.example` file to `.env` and fill in your API Key:

```bash
cp .env.example .env
# Edit .env file and fill in your API Key
```

### 使用方法

#### 基本使用

```bash
# 基本用法
python thesis_deai_v10_final.py input_file.docx

# 指定输出目录
python thesis_deai_v10_final.py input_file.docx -o output_directory

# 启用详细输出
python thesis_deai_v10_final.py input_file.docx -v

# 显示版本信息
python thesis_deai_v10_final.py --version
```

#### 使用示例

```bash
# 处理论文并保存到 output 目录
python thesis_deai_v10_final.py "[YOUR_THESIS_TITLE]_[YOUR_NAME].docx" -o output
```

### Usage

#### Basic Usage

```bash
# Basic usage
python thesis_deai_v10_final.py input_file.docx

# Specify output directory
python thesis_deai_v10_final.py input_file.docx -o output_directory

# Enable verbose output
python thesis_deai_v10_final.py input_file.docx -v

# Show version information
python thesis_deai_v10_final.py --version
```

#### Usage Example

```bash
# Process thesis and save to output directory
python thesis_deai_v10_final.py "[YOUR_THESIS_TITLE]_[YOUR_NAME].docx" -o output
```

### 项目结构

```
thesis-deai-system/
├── thesis_deai_v10_final.py  # 主程序
├── src/                      # 备用代码模块
│   ├── academic_context_infuser.py
│   ├── dual_audit_gateway.py
│   ├── env_check.py
│   ├── file_parser.py
│   ├── iterative_optimization_controller.py
│   ├── nonlinear_reconstruction_engine.py
│   ├── semantic_logic_deconstructor.py
│   ├── thesis_anchor_protector.py
│   └── src_modules_documentation.md
├── .gitignore                # Git忽略文件
├── .env.example              # 环境变量示例
├── requirements.txt          # 依赖包列表
└── README.md                 # 项目文档
```

### Project Structure

```
thesis-deai-system/
├── thesis_deai_v10_final.py  # Main program
├── src/                      # Backup code modules
│   ├── academic_context_infuser.py
│   ├── dual_audit_gateway.py
│   ├── env_check.py
│   ├── file_parser.py
│   ├── iterative_optimization_controller.py
│   ├── nonlinear_reconstruction_engine.py
│   ├── semantic_logic_deconstructor.py
│   ├── thesis_anchor_protector.py
│   └── src_modules_documentation.md
├── .gitignore                # Git ignore file
├── .env.example              # Environment variable example
├── requirements.txt          # Dependency list
└── README.md                 # Project documentation
```

### 处理流程

1. **文档解析**：解析输入的.docx文件，提取结构化内容
2. **锚点保护**：识别并保护学术锚点
3. **文本重组**：通过LLM对文本进行改写
4. **质量审计**：执行双重审计确保改写质量
5. **迭代优化**：根据审计结果调整改写策略
6. **结果保存**：保存处理后的文档和审计日志

### Processing Flow

1. **Document Parsing**: Parses the input .docx file and extracts structured content
2. **Anchor Protection**: Identifies and protects academic anchors
3. **Text Reconstruction**: Rewrites text through LLM
4. **Quality Audit**: Performs dual audit to ensure rewriting quality
5. **Iterative Optimization**: Adjusts rewriting strategies based on audit results
6. **Result Saving**: Saves processed document and audit log

### 注意事项

- **API Key**：系统需要有效的API Key才能运行，推荐使用DeepSeek API
- **处理时间**：大型文档可能需要较长的处理时间，请耐心等待
- **输出文件**：系统会在输出目录生成带有时间戳的处理后文件
- **检查点**：系统会定期保存检查点，防止意外中断

### Notes

- **API Key**: The system requires a valid API Key to run, DeepSeek API is recommended
- **Processing Time**: Large documents may require longer processing time, please be patient
- **Output Files**: The system generates timestamped processed files in the output directory
- **Checkpoints**: The system regularly saves checkpoints to prevent unexpected interruptions

### 学术诚信声明

1. **核心原则**：本系统的设计初衷是辅助学术写作，消除AI生成痕迹，而非用于规避学术审查或进行学术不端行为。

2. **使用规范**：
   - 用户应确保使用本系统时遵守所在机构的学术规范和相关法律法规
   - 对于使用AI生成的内容，应按照学术规范进行适当标注
   - 本系统仅作为写作辅助工具，最终论文内容的学术责任由作者本人承担

3. **免责声明**：本系统开发者不对用户使用本系统产生的任何后果负责，包括但不限于学术处罚、法律责任等。

4. **API使用**：用户应遵守API提供商的使用条款和限制，合理使用API资源。

### Academic Integrity Statement

1. **Core Principle**: This system is designed to assist academic writing and eliminate AI-generated traces, not to evade academic review or engage in academic misconduct.

2. **Usage Guidelines**:
   - Users should ensure compliance with academic norms of their institutions and relevant laws and regulations when using this system
   - AI-generated content should be properly cited according to academic standards
   - This system is only an auxiliary writing tool, and the academic responsibility for the final thesis content lies with the author

3. **Disclaimer**: The system developers are not responsible for any consequences arising from users' use of this system, including but not limited to academic penalties and legal liabilities.

4. **API Usage**: Users should comply with the terms of service and limitations of API providers, and use API resources reasonably.

### 联系方式

如有问题或建议，欢迎联系我们：

- GitHub: https://github.com/yourusername/thesis-deai-system

### Contact

For questions or suggestions, please contact us:

- GitHub: https://github.com/yourusername/thesis-deai-system

---

© 2024 Thesis DeAI System. All rights reserved.