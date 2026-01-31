#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
环境验证脚本 - 测试论文降AI系统的核心依赖
"""

import os
import sys
from dotenv import load_dotenv


def test_spacy():
    """测试 Spacy 中文模型加载"""
    print("\n=== 测试 Spacy ===")
    try:
        import spacy
        nlp = spacy.load("zh_core_web_sm")
        print("✅ [PASS] Spacy zh_core_web_sm 模型加载成功")
        # 测试基本功能
        doc = nlp("这是一个测试句子，用于验证 Spacy 模型是否正常工作。")
        print(f"   分词结果: {[token.text for token in doc[:5]]}")
        return True
    except Exception as e:
        print(f"❌ [FAIL] Spacy 测试失败: {e}")
        return False


def test_sentence_transformers():
    """测试 Sentence-Transformers 模型初始化"""
    print("\n=== 测试 Sentence-Transformers ===")
    try:
        from sentence_transformers import SentenceTransformer
        # 使用最小化模型进行测试
        model = SentenceTransformer("all-MiniLM-L6-v2")
        print("✅ [PASS] Sentence-Transformers 模型初始化成功")
        # 测试基本嵌入功能
        embeddings = model.encode(["测试句子"])
        print(f"   嵌入向量维度: {embeddings.shape}")
        return True
    except Exception as e:
        print(f"❌ [FAIL] Sentence-Transformers 测试失败: {e}")
        return False


def test_api_connectivity():
    """测试 API 连接性（检查 .env 文件）"""
    print("\n=== 测试 API Connectivity ===")
    try:
        # 加载 .env 文件
        load_dotenv()
        # 检查 API 密钥是否存在
        api_keys = ["OPENAI_API_KEY", "API_KEY", "TOKEN"]
        found_keys = []
        for key in api_keys:
            if os.getenv(key):
                found_keys.append(key)
        
        if found_keys:
            print(f"✅ [PASS] 找到 API 密钥: {found_keys}")
        else:
            print("⚠️ [WARN] 未找到 API 密钥，某些功能可能受限")
        return True
    except Exception as e:
        print(f"❌ [FAIL] API 连接性测试失败: {e}")
        return False


def test_docx():
    """测试 Docx 文件读写"""
    print("\n=== 测试 Docx ===")
    try:
        from docx import Document
        # 检查目标文件是否存在
        target_file = "【论文初稿】[YOUR_THESIS_TITLE]_[YOUR_NAME].docx"
        if os.path.exists(target_file):
            doc = Document(target_file)
            paragraphs = list(doc.paragraphs)
            print(f"✅ [PASS] Docx 文件读取成功")
            print(f"   文档段落数: {len(paragraphs)}")
            if paragraphs:
                print(f"   第一段内容: {paragraphs[0].text[:100]}...")
            return True
        else:
            print(f"⚠️ [WARN] 目标文件不存在: {target_file}")
            print("   检查当前目录文件:")
            for file in os.listdir('.'):
                if file.endswith('.docx'):
                    print(f"     - {file}")
            return False
    except Exception as e:
        print(f"❌ [FAIL] Docx 测试失败: {e}")
        return False


def main():
    """主函数"""
    print("🚀 开始环境验证...")
    print(f"Python 版本: {sys.version}")
    print(f"当前目录: {os.getcwd()}")
    
    # 运行所有测试
    tests = [
        test_spacy,
        test_sentence_transformers,
        test_api_connectivity,
        test_docx
    ]
    
    results = []
    for test in tests:
        results.append(test())
    
    # 汇总结果
    print("\n=== 验证结果汇总 ===")
    passed = sum(results)
    total = len(results)
    print(f"通过: {passed}/{total}")
    
    if passed == total:
        print("🎉 所有测试通过！环境已准备就绪")
        return True
    else:
        print("⚠️ 部分测试失败，请检查上述错误信息")
        return False


if __name__ == "__main__":
    main()
