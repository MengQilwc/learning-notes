#!/usr/bin/env python3
"""
文档下载工具
============

这个脚本帮助你将项目文档打包下载，方便离线查看和分享。

使用方法:
    python download_docs.py

功能:
    1. 将所有文档打包成ZIP文件
    2. 生成文档索引
    3. 创建README文件
"""

import os
import zipfile
import shutil
from datetime import datetime
import json

def create_readme():
    """创建README文件"""
    readme_content = f"""# 量化基金策略系统文档包

## 文档列表

### 1. 需求文档.md
- **描述**: 详细的项目需求规格说明
- **内容**: 功能需求、非功能需求、技术需求等
- **适用人群**: 产品经理、项目经理、开发团队

### 2. 技术文档.md  
- **描述**: 系统架构和技术实现文档
- **内容**: 系统架构、核心算法、API设计、部署方案等
- **适用人群**: 技术团队、架构师、运维人员

### 3. 任务分解.md
- **描述**: 项目任务分解和进度规划
- **内容**: 详细任务分解、时间安排、里程碑、风险管理等
- **适用人群**: 项目经理、团队负责人

### 4. advanced_strategy.py
- **描述**: 高级量化策略实现代码
- **内容**: 多因子策略、风险管理、回测分析等
- **适用人群**: 策略开发工程师、量化研究员

### 5. 实战.py
- **描述**: 基础策略实现（原有代码）
- **内容**: 简单移动平均策略
- **适用人群**: 初学者、策略开发工程师

### 6. 回测结果文件
- **backtest_results.json**: 详细的回测性能指标
- **trade_log.csv**: 完整的交易记录
- **advanced_strategy_result.png**: 回测图表

## 快速开始

### 环境要求
```bash
pip install backtrader pandas numpy yfinance matplotlib
```

### 运行回测
```bash
python advanced_strategy.py
```

### 查看结果
- 回测图表: `advanced_strategy_result.png`
- 交易记录: `trade_log.csv`  
- 性能指标: `backtest_results.json`

## 项目结构

```
量化基金策略系统/
├── 需求文档.md          # 项目需求规格
├── 技术文档.md          # 技术架构文档  
├── 任务分解.md          # 项目管理文档
├── advanced_strategy.py # 高级策略代码
├── 实战.py             # 基础策略代码
├── xtquant.py          # 交易接口代码
├── backtest_results.json # 回测结果
├── trade_log.csv       # 交易记录
├── advanced_strategy_result.png # 回测图表
└── README.md           # 本文件
```

## 联系方式

如有问题，请联系项目团队。

---
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    
    with open('README.md', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print("✅ README.md 已创建")

def create_document_index():
    """创建文档索引"""
    docs_info = {
        "project_name": "量化基金策略系统",
        "version": "2.0",
        "created_date": datetime.now().isoformat(),
        "documents": [
            {
                "filename": "需求文档.md",
                "title": "项目需求规格说明书",
                "description": "详细的功能需求、非功能需求和技术需求",
                "type": "requirement",
                "size_kb": get_file_size("需求文档.md")
            },
            {
                "filename": "技术文档.md", 
                "title": "系统架构和技术实现文档",
                "description": "系统架构设计、核心算法、API接口等技术细节",
                "type": "technical",
                "size_kb": get_file_size("技术文档.md")
            },
            {
                "filename": "任务分解.md",
                "title": "项目任务分解和进度规划",
                "description": "详细的任务分解、时间安排和项目管理",
                "type": "management", 
                "size_kb": get_file_size("任务分解.md")
            },
            {
                "filename": "advanced_strategy.py",
                "title": "高级量化策略实现",
                "description": "包含多因子策略、风险管理、回测分析的完整代码",
                "type": "code",
                "size_kb": get_file_size("advanced_strategy.py")
            },
            {
                "filename": "实战.py",
                "title": "基础策略实现",
                "description": "简单的移动平均线交叉策略",
                "type": "code",
                "size_kb": get_file_size("实战.py")
            },
            {
                "filename": "backtest_results.json",
                "title": "回测结果数据",
                "description": "详细的回测性能指标和统计数据",
                "type": "data",
                "size_kb": get_file_size("backtest_results.json")
            },
            {
                "filename": "trade_log.csv",
                "title": "交易记录",
                "description": "完整的交易历史记录",
                "type": "data",
                "size_kb": get_file_size("trade_log.csv")
            }
        ],
        "total_files": 7,
        "estimated_read_time_minutes": 60
    }
    
    with open('document_index.json', 'w', encoding='utf-8') as f:
        json.dump(docs_info, f, indent=2, ensure_ascii=False)
    
    print("✅ 文档索引已创建")

def get_file_size(filepath):
    """获取文件大小（KB）"""
    try:
        size_bytes = os.path.getsize(filepath)
        return round(size_bytes / 1024, 2)
    except:
        return 0

def create_zip_package():
    """创建ZIP压缩包"""
    zip_filename = f"量化基金策略系统文档_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    
    files_to_zip = [
        '需求文档.md',
        '技术文档.md', 
        '任务分解.md',
        'advanced_strategy.py',
        '实战.py',
        'xtquant.py',
        'backtest_results.json',
        'trade_log.csv',
        'advanced_strategy_result.png',
        'README.md',
        'document_index.json'
    ]
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in files_to_zip:
            if os.path.exists(file_path):
                zipf.write(file_path, file_path)
                print(f"  ✓ 已添加: {file_path}")
            else:
                print(f"  ⚠️  文件不存在: {file_path}")
    
    print(f"✅ 文档包已创建: {zip_filename}")
    return zip_filename

def print_summary():
    """打印摘要信息"""
    print("\n" + "="*60)
    print("📋 量化基金策略系统文档包生成完成")
    print("="*60)
    
    print("\n📁 包含文件:")
    print("  • 需求文档.md - 项目需求规格说明")
    print("  • 技术文档.md - 系统架构和技术实现") 
    print("  • 任务分解.md - 项目管理和进度规划")
    print("  • advanced_strategy.py - 高级策略代码")
    print("  • 实战.py - 基础策略代码")
    print("  • README.md - 使用说明")
    
    print("\n🚀 快速开始:")
    print("  1. 解压文档包")
    print("  2. 阅读 README.md 了解项目结构")
    print("  3. 安装依赖: pip install backtrader pandas numpy yfinance matplotlib")
    print("  4. 运行策略: python advanced_strategy.py")
    
    print("\n📊 预期收益:")
    print("  • 完整的量化策略系统架构")
    print("  • 可直接运行的策略代码")
    print("  • 详细的项目实施计划")
    print("  • 专业的技术文档")
    
    print("\n" + "="*60)

def main():
    """主函数"""
    print("🚀 开始生成量化基金策略系统文档包...")
    print("-" * 50)
    
    # 1. 创建README
    create_readme()
    
    # 2. 创建文档索引
    create_document_index()
    
    # 3. 创建ZIP包
    zip_filename = create_zip_package()
    
    # 4. 打印摘要
    print_summary()
    
    # 5. 显示文件信息
    if os.path.exists(zip_filename):
        file_size = os.path.getsize(zip_filename) / 1024  # KB
        print(f"\n📦 文档包信息:")
        print(f"  文件名: {zip_filename}")
        print(f"  大小: {file_size:.1f} KB")
        print(f"  创建时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()