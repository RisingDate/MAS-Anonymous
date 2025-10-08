"""
Actor_0928 模块：包含基于新属性参数的大模型Agent
支持动态属性变化、Agent间通信和环境信息获取
"""

from .USAgent import USAgent
from .USSRAgent import USSRAgent
from .CommunicationManager import CommunicationManager

__all__ = ['USAgent', 'USSRAgent', 'CommunicationManager']

