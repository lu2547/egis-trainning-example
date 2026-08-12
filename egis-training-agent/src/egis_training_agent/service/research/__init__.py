"""Research 模块：Goal-based Research Loop（复刻 gpt research_agent）。

llama-index 混合检索（EkRetriever）+ 四工具循环：planning 确定性调度 /
collect 原子认领并行取证 / evaluate 逐子目标评分 gap 回流 / finalize 汇总。
"""

from .retriever import EkRetriever
from .tools import create_research_tools

__all__ = ["EkRetriever", "create_research_tools"]
