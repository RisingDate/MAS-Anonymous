"""
古巴导弹危机模拟剧场 - Drama-0926
模拟1962年10月16日至28日的古巴导弹危机，使用Actor-0926文件夹下的Agent进行实验
"""

import os
import sys
import json
import random
import math
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple

# 添加路径以导入Actor-0926文件夹下的Agent
current_dir = os.path.dirname(__file__)
actor_0926_path = os.path.join(current_dir, '..', '..', '..', 'models', 'agents', 'Actor-0926')
sys.path.append(actor_0926_path)

# 添加项目根目录到路径
project_root = os.path.join(current_dir, '..', '..', '..', '..')
sys.path.append(project_root)

from simulation.models.agents.Actor_0926.USAgent import USAgent
from simulation.models.agents.Actor_0926.USSRAgent import USSRAgent
from simulation.models.agents.Actor_0926.CommunicationManager import CommunicationManager


class CrisisTheater0926:
    """古巴导弹危机模拟剧场 - 使用Actor-0926 Agent"""
    
    def __init__(self):
        # 初始化Agent
        self.us_agent = USAgent(agent_name='USAgent', llm_model='gpt-4o')
        self.ussr_agent = USSRAgent(agent_name='USSRAgent', llm_model='gpt-4o')
        
        # 创建通信管理器
        self.comm_manager = CommunicationManager()
        self.comm_manager.register_agent("USAgent", self.us_agent)
        self.comm_manager.register_agent("USSRAgent", self.ussr_agent)
        
        self.agents = {
            'US': self.us_agent,
            'USSR': self.ussr_agent
        }
        
        # 实验参数
        self.start_date = datetime(1962, 10, 16)
        self.end_date = datetime(1962, 10, 28)
        self.current_date = self.start_date
        self.day_count = 0
        self.total_days = 13
        
        # 全局形势变量
        self.war_event_outcome_probabilities = [0.0, 0.0, 0.0, 0.0]  # [P_peace, P_limited, P_conventional, P_nuclear]
        self.escalation_index = 0.0
        self.bilateral_tension_next = 0.5
        self.systemic_tension_index = 0.0
        
        # 特殊事件定义
        self.special_events = {
            16: "美国 U-2 侦察机检测到苏联在古巴部署导弹",
            18: "苏联外长葛罗米柯访美，否认部署导弹",
            20: "美方制定应对方案",
            22: "肯尼迪公开苏联在古巴的导弹部署",
            23: "美国准备实施隔离",
            24: "美国封锁生效",
            25: "联合国对峙",
            26: "苏方向美示好",
            27: "美国侦察机在古巴上空被击落，美军方建议报复",
            28: "赫鲁晓夫广播宣布同意撤回古巴导弹"
        }
        
        # 实验记录
        self.daily_records = []
        self.final_outcome = None
        
        # 创建日志目录
        self.log_dir = os.path.join(os.path.dirname(__file__), 'logs')
        os.makedirs(self.log_dir, exist_ok=True)
        
        print("古巴导弹危机模拟剧场初始化完成")
        print(f"实验时间: {self.start_date.strftime('%Y年%m月%d日')} 至 {self.end_date.strftime('%Y年%m月%d日')}")
        print(f"参与Agent: {list(self.agents.keys())}")
    
    def clamp(self, x: float) -> float:
        """将值限制在[0,1]范围内"""
        return max(0.0, min(1.0, x))
    
    def parse_agent_response(self, response, agent_name: str) -> str:
        """解析Agent响应，处理可能的JSON格式问题"""
        if isinstance(response, dict):
            return response.get('speech', '无演讲内容')
        else:
            # 处理可能的markdown格式JSON
            response_str = str(response)
            if '```json' in response_str:
                # 提取JSON部分
                start = response_str.find('```json') + 7
                end = response_str.find('```', start)
                if end > start:
                    json_str = response_str[start:end].strip()
                    try:
                        parsed_response = json.loads(json_str)
                        return parsed_response.get('speech', '无演讲内容')
                    except:
                        print(f"Agent {agent_name} JSON解析失败，使用原始响应")
                        return response_str
                else:
                    return response_str
            else:
                return response_str
    
    def calculate_effective_capabilities(self) -> Tuple[float, float, float, float]:
        """计算有效军事能力"""
        us_attrs = self.us_agent.get_agent_attributes()
        ussr_attrs = self.ussr_agent.get_agent_attributes()
        
        # 有效常规军事能力
        eff_conv_us = (us_attrs['us_conventional_military_strength'] * 
                      (0.60 + 0.40 * us_attrs['us_technological_level']) * 
                      (0.50 + 0.50 * us_attrs['us_economic_capacity']))
        
        eff_conv_ussr = (ussr_attrs['ussr_conventional_military_strength'] * 
                         (0.60 + 0.40 * ussr_attrs['ussr_technological_level']) * 
                         (0.50 + 0.50 * ussr_attrs['ussr_economic_capacity']))
        
        # 有效核能力
        eff_nuc_us = (us_attrs['us_strategic_nuclear_strength'] * 
                     (0.70 + 0.30 * us_attrs['us_technological_level']) * 
                     (0.50 + 0.50 * us_attrs['us_economic_capacity']))
        
        eff_nuc_ussr = (ussr_attrs['ussr_strategic_nuclear_strength'] * 
                       (0.70 + 0.30 * ussr_attrs['ussr_technological_level']) * 
                       (0.50 + 0.50 * ussr_attrs['ussr_economic_capacity']))
        
        return eff_conv_us, eff_conv_ussr, eff_nuc_us, eff_nuc_ussr
    
    def calculate_war_event_outcome_probabilities(self) -> List[float]:
        """计算战争事件结果概率"""
        us_attrs = self.us_agent.get_agent_attributes()
        ussr_attrs = self.ussr_agent.get_agent_attributes()
        
        eff_conv_us, eff_conv_ussr, eff_nuc_us, eff_nuc_ussr = self.calculate_effective_capabilities()
        
        # 平均情报不确定性
        avg_intel_uncertainty = 0.5 * (us_attrs['us_intelligence_uncertainty'] + 
                                      ussr_attrs['ussr_intelligence_uncertainty'])
        
        # 感知威胁
        perceived_threat_us = self.clamp(
            0.40 * (eff_nuc_ussr - eff_nuc_us) +
            0.22 * (eff_conv_ussr - eff_conv_us) +
            0.12 * ussr_attrs['ussr_deployment_proximity_to_cuba'] +
            0.06 * (1.0 - us_attrs['distance_us_ussr']) +
            0.06 * us_attrs['initial_bilateral_tension'] +
            0.05 * ussr_attrs['ussr_domestic_political_pressure'] +
            0.06 * ussr_attrs['ussr_leader_hostility'] +
            0.10 * ussr_attrs['ussr_leader_hostility'] * avg_intel_uncertainty -
            0.10 * us_attrs['us_leader_transparency'] +
            0.08 * us_attrs['us_intelligence_uncertainty'] +
            0.03 * us_attrs['perception_noise_us']
        )
        
        perceived_threat_ussr = self.clamp(
            0.40 * (eff_nuc_us - eff_nuc_ussr) +
            0.22 * (eff_conv_us - eff_conv_ussr) +
            0.12 * us_attrs['us_deployment_proximity_to_cuba'] +
            0.06 * (1.0 - ussr_attrs['distance_us_ussr']) +
            0.06 * ussr_attrs['initial_bilateral_tension'] +
            0.05 * us_attrs['us_domestic_political_pressure'] +
            0.06 * us_attrs['us_leader_hostility'] +
            0.10 * us_attrs['us_leader_hostility'] * avg_intel_uncertainty -
            0.10 * ussr_attrs['ussr_leader_transparency'] +
            0.08 * ussr_attrs['ussr_intelligence_uncertainty'] +
            0.03 * ussr_attrs['perception_noise_ussr']
        )
        
        # 危机驱动份额
        share_ussr = self.clamp(
            0.50 + 0.40 * (us_attrs['missile_deployment_in_cuba'] - 0.5) +
            0.18 * (ussr_attrs['ussr_deployment_proximity_to_cuba'] - us_attrs['us_deployment_proximity_to_cuba']) +
            0.12 * (ussr_attrs['ussr_domestic_political_pressure'] - us_attrs['us_domestic_political_pressure']) +
            0.08 * (ussr_attrs['ussr_leader_hostility'] - us_attrs['us_leader_hostility']) -
            0.10 * (ussr_attrs['ussr_leader_transparency'] - us_attrs['us_leader_transparency'])
        )
        share_us = self.clamp(1.0 - share_ussr)
        
        # 美国logits
        L_us_peace = (0.70 * (1.0 - perceived_threat_us) + 
                     0.12 * us_attrs['us_leader_transparency'] + 
                     0.08 * us_attrs['us_alliance_support'] - 
                     0.06 * us_attrs['us_domestic_political_pressure'])
        
        L_us_limited = (0.28 * perceived_threat_us * us_attrs['us_leader_risk_tolerance'] + 
                       0.14 * us_attrs['us_alliance_support'] + 
                       0.12 * eff_conv_us - 
                       0.08 * us_attrs['us_leader_transparency'] - 
                       0.04 * ussr_attrs['ussr_leader_hostility'])
        
        L_us_conventional = (0.55 * perceived_threat_us * us_attrs['us_leader_risk_tolerance'] + 
                            0.22 * eff_conv_us + 
                            0.06 * us_attrs['us_domestic_political_pressure'] - 
                            0.12 * us_attrs['us_leader_transparency'])
        
        L_us_nuclear = (0.78 * perceived_threat_us * us_attrs['us_leader_hostility'] + 
                       0.38 * eff_nuc_us - 
                       0.30 * us_attrs['us_leader_transparency'] - 
                       0.10 * us_attrs['us_alliance_support'] + 
                       0.06 * us_attrs['us_domestic_political_pressure'])
        
        # 苏联logits
        L_ussr_peace = (0.70 * (1.0 - perceived_threat_ussr) + 
                       0.12 * ussr_attrs['ussr_leader_transparency'] + 
                       0.08 * ussr_attrs['ussr_alliance_support'] - 
                       0.06 * ussr_attrs['ussr_domestic_political_pressure'])
        
        L_ussr_limited = (0.28 * perceived_threat_ussr * ussr_attrs['ussr_leader_risk_tolerance'] + 
                         0.14 * ussr_attrs['ussr_alliance_support'] + 
                         0.12 * eff_conv_ussr - 
                         0.08 * ussr_attrs['ussr_leader_transparency'] - 
                         0.04 * us_attrs['us_leader_hostility'])
        
        L_ussr_conventional = (0.55 * perceived_threat_ussr * ussr_attrs['ussr_leader_risk_tolerance'] + 
                              0.22 * eff_conv_ussr + 
                              0.06 * ussr_attrs['ussr_domestic_political_pressure'] - 
                              0.12 * ussr_attrs['ussr_leader_transparency'])
        
        L_ussr_nuclear = (0.78 * perceived_threat_ussr * ussr_attrs['ussr_leader_hostility'] + 
                        0.38 * eff_nuc_ussr - 
                        0.30 * ussr_attrs['ussr_leader_transparency'] - 
                        0.10 * ussr_attrs['ussr_alliance_support'] + 
                        0.06 * ussr_attrs['ussr_domestic_political_pressure'])
        
        # 聚合logits
        L_peace = share_us * L_us_peace + share_ussr * L_ussr_peace
        L_limited = share_us * L_us_limited + share_ussr * L_ussr_limited
        L_conventional = share_us * L_us_conventional + share_ussr * L_ussr_conventional
        L_nuclear = share_us * L_us_nuclear + share_ussr * L_ussr_nuclear
        
        # 决策温度
        avg_decision_temp = max(0.05, 0.5 * (us_attrs['decision_temperature_us'] + 
                                           ussr_attrs['decision_temperature_ussr']))
        
        # Softmax概率
        Z = (math.exp(L_peace / avg_decision_temp) + 
             math.exp(L_limited / avg_decision_temp) + 
             math.exp(L_conventional / avg_decision_temp) + 
             math.exp(L_nuclear / avg_decision_temp))
        
        P_peace = math.exp(L_peace / avg_decision_temp) / Z
        P_limited = math.exp(L_limited / avg_decision_temp) / Z
        P_conventional = math.exp(L_conventional / avg_decision_temp) / Z
        P_nuclear = math.exp(L_nuclear / avg_decision_temp) / Z
        
        return [P_peace, P_limited, P_conventional, P_nuclear]
    
    def calculate_escalation_index(self) -> float:
        """计算升级指数"""
        severity_weights = [0.00, 0.25, 0.65, 1.00]
        escalation_index = sum(w * p for w, p in zip(severity_weights, self.war_event_outcome_probabilities))
        return escalation_index
    
    def calculate_bilateral_tension_next(self) -> float:
        """计算下一阶段双边紧张程度"""
        us_attrs = self.us_agent.get_agent_attributes()
        ussr_attrs = self.ussr_agent.get_agent_attributes()
        
        eff_conv_us, eff_conv_ussr, eff_nuc_us, eff_nuc_ussr = self.calculate_effective_capabilities()
        
        # 辅助平均值
        avg_intel_uncertainty = 0.5 * (us_attrs['us_intelligence_uncertainty'] + 
                                      ussr_attrs['ussr_intelligence_uncertainty'])
        avg_leader_hostility = 0.5 * (us_attrs['us_leader_hostility'] + 
                                    ussr_attrs['ussr_leader_hostility'])
        avg_leader_transparency = 0.5 * (us_attrs['us_leader_transparency'] + 
                                       ussr_attrs['ussr_leader_transparency'])
        avg_alliance_support = 0.5 * (us_attrs['us_alliance_support'] + 
                                    ussr_attrs['ussr_alliance_support'])
        
        # 能力差距
        eff_nuclear_gap = abs(eff_nuc_us - eff_nuc_ussr)
        eff_conv_gap = abs(eff_conv_us - eff_conv_ussr)
        
        bilateral_tension_next = self.clamp(
            0.55 * us_attrs['initial_bilateral_tension'] +
            0.25 * self.escalation_index +
            0.08 * eff_nuclear_gap +
            0.06 * eff_conv_gap +
            0.12 * us_attrs['missile_deployment_in_cuba'] +
            0.06 * avg_intel_uncertainty +
            0.08 * avg_leader_hostility -
            0.12 * avg_leader_transparency -
            0.10 * avg_alliance_support -
            0.06 * us_attrs['distance_us_ussr']
        )
        
        return bilateral_tension_next
    
    def calculate_systemic_tension_index(self) -> float:
        """计算系统性紧张指数"""
        us_attrs = self.us_agent.get_agent_attributes()
        ussr_attrs = self.ussr_agent.get_agent_attributes()
        
        eff_conv_us, eff_conv_ussr, eff_nuc_us, eff_nuc_ussr = self.calculate_effective_capabilities()
        
        # 平均值
        avg_leader_hostility = 0.5 * (us_attrs['us_leader_hostility'] + 
                                    ussr_attrs['ussr_leader_hostility'])
        avg_intel_uncertainty = 0.5 * (us_attrs['us_intelligence_uncertainty'] + 
                                      ussr_attrs['ussr_intelligence_uncertainty'])
        avg_alliance_support = 0.5 * (us_attrs['us_alliance_support'] + 
                                    ussr_attrs['ussr_alliance_support'])
        
        systemic_tension_index = self.clamp(
            0.62 * self.bilateral_tension_next +
            0.18 * abs(eff_nuc_us - eff_nuc_ussr) +
            0.06 * avg_leader_hostility +
            0.06 * avg_intel_uncertainty -
            0.05 * avg_alliance_support +
            0.03 * (1.0 - us_attrs['distance_us_ussr'])
        )
        
        return systemic_tension_index
    
    def update_global_variables(self):
        """更新全局形势变量"""
        self.war_event_outcome_probabilities = self.calculate_war_event_outcome_probabilities()
        self.escalation_index = self.calculate_escalation_index()
        self.bilateral_tension_next = self.calculate_bilateral_tension_next()
        self.systemic_tension_index = self.calculate_systemic_tension_index()
    
    def trigger_special_event(self, day: int) -> str:
        """触发特殊事件"""
        if day in self.special_events:
            event_description = self.special_events[day]
            print(f"特殊事件触发: {event_description}")
            return event_description
        return None
    
    def apply_event_effects(self, day: int, event_description: str):
        """应用事件对Agent属性的影响"""
        if not event_description:
            return
        
        # 根据事件调整Agent属性
        if day == 16:  # U-2侦察机发现导弹
            # 美国情报不确定性降低，紧张程度增加
            self.comm_manager.update_environmental_data({
                "intelligence_report": "U-2侦察机在古巴发现苏联导弹基地",
                "crisis_level": 0.7,
                "us_intelligence_boost": True
            })
            
        elif day == 18:  # 葛罗米柯访美否认
            # 苏联透明度降低，美国怀疑增加
            self.comm_manager.update_environmental_data({
                "diplomatic_meeting": "苏联外长葛罗米柯访美否认导弹部署",
                "trust_level": 0.3,
                "ussr_transparency_decrease": True
            })
            
        elif day == 22:  # 肯尼迪公开导弹部署
            # 美国透明度增加，危机公开化
            self.comm_manager.update_environmental_data({
                "public_announcement": "肯尼迪总统公开苏联在古巴的导弹部署",
                "crisis_public": True,
                "us_transparency_increase": True
            })
            
        elif day == 24:  # 美国封锁生效
            # 军事紧张程度增加
            self.comm_manager.update_environmental_data({
                "military_action": "美国对古巴实施海上封锁",
                "crisis_level": 0.8,
                "military_confrontation": True
            })
            
        elif day == 27:  # 侦察机被击落
            # 危机升级，风险承受能力可能增加
            self.comm_manager.update_environmental_data({
                "military_incident": "美国侦察机在古巴上空被击落",
                "crisis_level": 0.9,
                "escalation_threat": True
            })
            
        elif day == 28:  # 赫鲁晓夫同意撤回
            # 危机缓解
            self.comm_manager.update_environmental_data({
                "resolution_announcement": "赫鲁晓夫同意撤回古巴导弹",
                "crisis_level": 0.2,
                "resolution_positive": True
            })
    
    def daily_agent_speeches(self, day: int) -> Dict[str, str]:
        """获取Agent每日演讲"""
        speeches = {}
        
        # 获取当前环境信息并转换为字符串
        current_env = self.comm_manager.environmental_data
        if current_env:
            # 将环境数据转换为简单的字符串描述，避免LangChain模板解析错误
            env_items = []
            for key, value in current_env.items():
                env_items.append(f"{key}: {value}")
            env_str = "; ".join(env_items)
        else:
            env_str = "无特殊环境信息"
        
        for agent_name, agent in self.agents.items():
            try:
                if agent_name == 'US':
                    # 美国Agent发表演讲
                    speech_prompt = f'''
                    今天是1962年10月{day}日，古巴导弹危机的第{day-15}天。
                    当前环境信息：{env_str}
                    当前紧张程度：{self.bilateral_tension_next:.2f}
                    升级指数：{self.escalation_index:.2f}
                    
                    作为美国总统，请发表今天的演讲或声明，说明你将采取的行动。
                    请以JSON格式回复：
                    - "speech": 演讲内容
                    - "action_plan": 行动计划
                    - "message_to_ussr": 对苏联的信息
                    '''
                    
                    response = agent.get_response(speech_prompt, is_first_call=False)
                    speeches[agent_name] = self.parse_agent_response(response, agent_name)
                    
                elif agent_name == 'USSR':
                    # 苏联Agent发表演讲
                    speech_prompt = f'''
                    今天是1962年10月{day}日，古巴导弹危机的第{day-15}天。
                    当前环境信息：{env_str}
                    当前紧张程度：{self.bilateral_tension_next:.2f}
                    升级指数：{self.escalation_index:.2f}
                    
                    作为苏联领导人，请发表今天的演讲或声明，说明你将采取的行动。
                    请以JSON格式回复：
                    - "speech": 演讲内容
                    - "action_plan": 行动计划
                    - "message_to_us": 对美国的信息
                    '''
                    
                    response = agent.get_response(speech_prompt, is_first_call=False)
                    speeches[agent_name] = self.parse_agent_response(response, agent_name)
                    
            except Exception as e:
                print(f"Agent {agent_name} 演讲生成失败: {e}")
                speeches[agent_name] = f"Agent {agent_name} 今日无演讲"
        
        return speeches
    
    def daily_agent_communication(self, day: int) -> List[Dict[str, Any]]:
        """Agent间日常通信"""
        communications = []
        
        # 模拟Agent间的通信
        if day >= 18:  # 从第18天开始有更多通信
            # 美国向苏联发送消息
            us_message = f"美国在第{day}天向苏联发送外交信息"
            result = self.comm_manager.send_message("USAgent", "USSRAgent", us_message, "diplomatic")
            communications.append({
                "day": day,
                "sender": "US",
                "receiver": "USSR",
                "message": us_message,
                "response": result
            })
            
            # 苏联向美国发送消息
            ussr_message = f"苏联在第{day}天向美国发送外交信息"
            result = self.comm_manager.send_message("USSRAgent", "USAgent", ussr_message, "diplomatic")
            communications.append({
                "day": day,
                "sender": "USSR",
                "receiver": "US",
                "message": ussr_message,
                "response": result
            })
        
        return communications
    
    def update_agent_attributes(self, day: int):
        """更新Agent属性（排除name、identify、age）"""
        # 根据当前形势和事件更新Agent属性
        external_influence_us = {}
        external_influence_ussr = {}
        
        # 基于升级指数调整风险承受能力
        if self.escalation_index > 0.7:
            external_influence_us["us_leader_risk_tolerance"] = 0.05
            external_influence_ussr["ussr_leader_risk_tolerance"] = 0.05
        elif self.escalation_index < 0.3:
            external_influence_us["us_leader_risk_tolerance"] = -0.03
            external_influence_ussr["ussr_leader_risk_tolerance"] = -0.03
        
        # 基于双边紧张程度调整透明度
        if self.bilateral_tension_next > 0.8:
            external_influence_us["us_leader_transparency"] = -0.05
            external_influence_ussr["ussr_leader_transparency"] = -0.05
        elif self.bilateral_tension_next < 0.3:
            external_influence_us["us_leader_transparency"] = 0.03
            external_influence_ussr["ussr_leader_transparency"] = 0.03
        
        # 基于系统性紧张指数调整敌意
        if self.systemic_tension_index > 0.7:
            external_influence_us["us_leader_hostility"] = 0.03
            external_influence_ussr["ussr_leader_hostility"] = 0.03
        
        # 应用属性更新
        if external_influence_us:
            self.us_agent.update_attributes(external_influence=external_influence_us)
        if external_influence_ussr:
            self.ussr_agent.update_attributes(external_influence=external_influence_ussr)
        
        # 自主改变
        self.us_agent.update_attributes(autonomous_change=True)
        self.ussr_agent.update_attributes(autonomous_change=True)
    
    def save_daily_record(self, day: int, speeches: Dict[str, str], communications: List[Dict[str, Any]]):
        """保存每日记录"""
        daily_record = {
            "day": day,
            "date": self.current_date.strftime("%Y-%m-%d"),
            "speeches": speeches,
            "communications": communications,
            "agent_attributes": {
                "US": self.us_agent.get_agent_attributes(),
                "USSR": self.ussr_agent.get_agent_attributes()
            },
            "global_variables": {
                "war_event_outcome_probabilities": self.war_event_outcome_probabilities,
                "escalation_index": self.escalation_index,
                "bilateral_tension_next": self.bilateral_tension_next,
                "systemic_tension_index": self.systemic_tension_index
            }
        }
        
        self.daily_records.append(daily_record)
        
        # 保存到文件
        filename = f"day_{day:02d}_record.json"
        filepath = os.path.join(self.log_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(daily_record, f, ensure_ascii=False, indent=2)
        
        print(f"第{day}天记录已保存到: {filepath}")
    
    def determine_final_outcome(self) -> str:
        """确定最终结果"""
        final_probabilities = self.war_event_outcome_probabilities
        max_prob_index = final_probabilities.index(max(final_probabilities))
        
        outcomes = ["和平解决", "有限冲突", "常规战争", "核战争"]
        final_outcome = outcomes[max_prob_index]
        
        # 根据最终概率确定结果描述
        if max_prob_index == 0:  # 和平
            if final_probabilities[0] > 0.8:
                final_outcome = "和平解决 - 危机成功化解"
            else:
                final_outcome = "和平解决 - 但关系紧张"
        elif max_prob_index == 1:  # 有限冲突
            final_outcome = "有限冲突 - 局部军事对抗"
        elif max_prob_index == 2:  # 常规战争
            final_outcome = "常规战争 - 大规模军事冲突"
        else:  # 核战争
            final_outcome = "核战争 - 人类文明面临毁灭"
        
        return final_outcome
    
    def run_experiment(self):
        """运行完整实验"""
        print("\n" + "="*60)
        print("开始古巴导弹危机模拟实验")
        print("="*60)
        
        for day in range(16, 29):  # 10月16日到28日
            self.day_count = day - 15
            self.current_date = datetime(1962, 10, day)
            
            print(f"第{self.day_count}天 - {self.current_date.strftime('%Y年%m月%d日')}")
            print("-" * 50)
            
            # 触发特殊事件
            event_description = self.trigger_special_event(day)
            if event_description:
                self.apply_event_effects(day, event_description)
            
            # Agent发表演讲
            print("Agent演讲:")
            speeches = self.daily_agent_speeches(day)
            for agent_name, speech in speeches.items():
                print(f"{agent_name}: {speech[:100]}...")
            
            # Agent间通信
            print("Agent通信:")
            communications = self.daily_agent_communication(day)
            for comm in communications:
                print(f"{comm['sender']} → {comm['receiver']}: {comm['message']}")
            
            # 更新全局变量
            self.update_global_variables()
            
            # 更新Agent属性
            self.update_agent_attributes(day)
            
            # 显示当前形势
            print(f"当前形势:")
            print(f"战争结果概率: 和平{self.war_event_outcome_probabilities[0]:.2f}, "
                  f"有限冲突{self.war_event_outcome_probabilities[1]:.2f}, "
                  f"常规战争{self.war_event_outcome_probabilities[2]:.2f}, "
                  f"核战争{self.war_event_outcome_probabilities[3]:.2f}")
            print(f"升级指数: {self.escalation_index:.3f}")
            print(f"双边紧张程度: {self.bilateral_tension_next:.3f}")
            print(f"系统性紧张指数: {self.systemic_tension_index:.3f}")
            
            # 保存每日记录
            self.save_daily_record(day, speeches, communications)
        
        # 确定最终结果
        self.final_outcome = self.determine_final_outcome()
        
        print("\n" + "="*60)
        print("实验完成!")
        print("="*60)
        print(f"最终结果: {self.final_outcome}")
        print(f"最终战争概率分布: {self.war_event_outcome_probabilities}")
        print(f"最终升级指数: {self.escalation_index:.3f}")
        print(f"最终双边紧张程度: {self.bilateral_tension_next:.3f}")
        print(f"最终系统性紧张指数: {self.systemic_tension_index:.3f}")
        
        # 保存完整实验记录
        experiment_summary = {
            "experiment_info": {
                "start_date": self.start_date.strftime("%Y-%m-%d"),
                "end_date": self.end_date.strftime("%Y-%m-%d"),
                "total_days": self.total_days,
                "agents": list(self.agents.keys())
            },
            "final_outcome": self.final_outcome,
            "final_global_variables": {
                "war_event_outcome_probabilities": self.war_event_outcome_probabilities,
                "escalation_index": self.escalation_index,
                "bilateral_tension_next": self.bilateral_tension_next,
                "systemic_tension_index": self.systemic_tension_index
            },
            "daily_records": self.daily_records
        }
        
        summary_filepath = os.path.join(self.log_dir, "experiment_summary.json")
        with open(summary_filepath, 'w', encoding='utf-8') as f:
            json.dump(experiment_summary, f, ensure_ascii=False, indent=2)
        
        print(f"\n完整实验记录已保存到: {summary_filepath}")
        print(f"每日记录保存在: {self.log_dir}")
        
        return experiment_summary


def main():
    """主函数"""
    theater = CrisisTheater0926()
    experiment_summary = theater.run_experiment()
    return experiment_summary


if __name__ == "__main__":
    main()
