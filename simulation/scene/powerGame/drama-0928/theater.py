"""
古巴导弹危机模拟剧场 - Drama-0928
模拟1962年10月16日至28日的古巴导弹危机，使用Actor-0928文件夹下的Agent进行实验
基于新的属性参数和全局变量计算公式
"""

import os
import sys
import json
import random
import math
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple

# 添加路径以导入Actor-0928文件夹下的Agent
current_dir = os.path.dirname(__file__)
actor_0928_path = os.path.join(current_dir, '..', '..', '..', 'models', 'agents', 'Actor_0928')
sys.path.append(actor_0928_path)

# 添加项目根目录到路径
project_root = os.path.join(current_dir, '..', '..', '..', '..')
sys.path.append(project_root)

from simulation.models.agents.Actor_0928.USAgent import USAgent
from simulation.models.agents.Actor_0928.USSRAgent import USSRAgent
from simulation.models.agents.Actor_0928.CommunicationManager import CommunicationManager


class CrisisTheater0928:
    """古巴导弹危机模拟剧场 - 使用Actor-0928 Agent"""
    
    def __init__(self):
        # 初始化Agent
        self.us_agent = USAgent(agent_name='USAgent_0928', llm_model='gpt-5-mini')
        self.ussr_agent = USSRAgent(agent_name='USSRAgent_0928', llm_model='gpt-5-mini')
        
        # 创建通信管理器
        self.comm_manager = CommunicationManager()
        self.comm_manager.register_agent("US", self.us_agent)
        self.comm_manager.register_agent("USSR", self.ussr_agent)
        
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
        
        # 全局形势变量 - 基于新的计算公式
        self.war_outcome_probabilities = {
            "peace": 0.0,
            "limited_conflict": 0.0,
            "full_war": 0.0
        }
        self.event_trajectory_t = 0.0
        self.international_tension_t = 0.2  # 初始值
        
        # 前一时刻的值（用于计算）
        self.event_trajectory_prev = 0.0
        self.international_tension_prev = 0.2
        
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
        
        print("古巴导弹危机模拟剧场 Drama-0928 初始化完成")
        print(f"实验时间: {self.start_date.strftime('%Y年%m月%d日')} 至 {self.end_date.strftime('%Y年%m月%d日')}")
        print(f"参与Agent: {list(self.agents.keys())}")
        print("使用新的属性参数和全局变量计算公式")
    
    def clamp(self, x: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
        """将值限制在指定范围内"""
        return max(min_val, min(max_val, x))
    
    def parse_agent_response(self, response, agent_name: str) -> str:
        """解析Agent响应，处理可能的JSON格式问题"""
        try:
            if isinstance(response, dict):
                result = response.get('speech', response.get('message_content', response.get('recommended_action', '无演讲内容')))
                return str(result) if result is not None else '无演讲内容'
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
                            result = parsed_response.get('speech', parsed_response.get('message_content', parsed_response.get('recommended_action', '无演讲内容')))
                            return str(result) if result is not None else '无演讲内容'
                        except Exception as e:
                            print(f"Agent {agent_name} JSON解析失败: {e}，使用原始响应")
                            return response_str
                    else:
                        return response_str
                else:
                    return response_str
        except Exception as e:
            print(f"Agent {agent_name} 响应解析出错: {e}")
            return f"Agent {agent_name} 响应解析失败"
    
    def get_agent_attributes_for_calculation(self) -> Tuple[Dict[str, float], Dict[str, float]]:
        """获取用于计算的Agent属性"""
        us_attrs = self.us_agent.get_agent_attributes()
        ussr_attrs = self.ussr_agent.get_agent_attributes()
        
        # 映射属性名称以匹配计算公式
        us_calc_attrs = {
            'military_us': us_attrs['military_strength'],
            'economic_us': us_attrs['economic_resilience'],
            'tech_us': us_attrs['tech_level'],
            'leadership_risk_aversion_us': us_attrs['leadership_risk_aversion'],
            'leadership_communication_willingness_us': us_attrs['leadership_communication_willingness'],
            'domestic_political_pressure_us': us_attrs['domestic_political_pressure'],
            'us_hardline': us_attrs['hardline_tendency'],
            'nuclear_deterrence': us_attrs['nuclear_deterrence'],
            'backchannel_quality': us_attrs['backchannel_quality'],
            'third_party_mediation': us_attrs['third_party_mediation'],
            'intelligence_reliability': us_attrs['intelligence_reliability'],
            'proximity_factor': us_attrs['proximity_factor'],
            'alliance_influence': us_attrs['alliance_influence'],
            'signal_noise_level': us_attrs['signal_noise_level'],
            'crisis_duration': us_attrs['crisis_duration'],
            'ally_intervention_likelihood': us_attrs['ally_intervention_likelihood']
        }
        
        ussr_calc_attrs = {
            'military_ussr': ussr_attrs['military_strength'],
            'economic_ussr': ussr_attrs['economic_resilience'],
            'tech_ussr': ussr_attrs['tech_level'],
            'leadership_risk_aversion_ussr': ussr_attrs['leadership_risk_aversion'],
            'leadership_communication_willingness_ussr': ussr_attrs['leadership_communication_willingness'],
            'domestic_political_pressure_ussr': ussr_attrs['domestic_political_pressure'],
            'ussr_hardline': ussr_attrs['hardline_tendency']
        }
        
        return us_calc_attrs, ussr_calc_attrs
    
    def calculate_war_outcome_probabilities(self) -> Dict[str, float]:
        """
        计算战争结果概率
        基于提供的新公式
        """
        us_attrs, ussr_attrs = self.get_agent_attributes_for_calculation()
        
        # 基础变量计算
        mu = us_attrs['military_us']
        ms = ussr_attrs['military_ussr']
        military_total = (mu + ms) / 2
        military_adv = mu - ms
        military_gap = abs(military_adv)
        tech_avg = (us_attrs['tech_us'] + ussr_attrs['tech_ussr']) / 2
        economic_resilience = (us_attrs['economic_us'] + ussr_attrs['economic_ussr']) / 2
        comm_avg = (us_attrs['leadership_communication_willingness_us'] + 
                   ussr_attrs['leadership_communication_willingness_ussr']) / 2
        domestic_pressure_avg = (us_attrs['domestic_political_pressure_us'] + 
                               ussr_attrs['domestic_political_pressure_ussr']) / 2
        int_eff = 0.7 * us_attrs['intelligence_reliability'] + 0.3 * tech_avg
        
        # 领导层攻击性指数
        lead_aggr_us = 0.7 * (1 - us_attrs['leadership_risk_aversion_us']) + 0.3 * us_attrs['us_hardline']
        lead_aggr_ussr = 0.7 * (1 - ussr_attrs['leadership_risk_aversion_ussr']) + 0.3 * ussr_attrs['ussr_hardline']
        lead_aggr_avg = (lead_aggr_us + lead_aggr_ussr) / 2
        
        # 核威慑
        nuc = us_attrs['nuclear_deterrence']
        stability_instability_term = nuc * lead_aggr_avg * (1 - comm_avg)
        
        # 分数计算
        score_peace = (1.6 * us_attrs['third_party_mediation'] + 
                      1.2 * us_attrs['backchannel_quality'] + 
                      1.1 * int_eff + 
                      0.9 * comm_avg + 
                      0.8 * economic_resilience - 
                      1.0 * domestic_pressure_avg - 
                      0.9 * military_gap - 
                      0.8 * us_attrs['signal_noise_level'] - 
                      0.6 * us_attrs['proximity_factor'] - 
                      0.9 * lead_aggr_us - 
                      0.9 * lead_aggr_ussr + 
                      0.3 * nuc + 
                      0.5 * us_attrs['alliance_influence'])
        
        score_limited = (0.9 * military_gap + 
                        0.6 * military_total + 
                        0.8 * domestic_pressure_avg + 
                        1.0 * (1 - us_attrs['backchannel_quality']) + 
                        1.0 * (1 - int_eff) + 
                        0.7 * lead_aggr_avg + 
                        0.5 * us_attrs['ally_intervention_likelihood'] + 
                        0.4 * us_attrs['proximity_factor'] + 
                        0.6 * us_attrs['signal_noise_level'] + 
                        0.2 * us_attrs['crisis_duration'] + 
                        0.35 * stability_instability_term - 
                        1.0 * us_attrs['third_party_mediation'] - 
                        0.4 * economic_resilience - 
                        0.3 * us_attrs['alliance_influence'])
        
        score_full = (1.0 * military_total + 
                     1.2 * lead_aggr_avg + 
                     0.9 * domestic_pressure_avg + 
                     1.1 * (1 - int_eff) + 
                     0.9 * (1 - us_attrs['backchannel_quality']) + 
                     0.8 * us_attrs['signal_noise_level'] + 
                     0.6 * us_attrs['crisis_duration'] + 
                     0.6 * us_attrs['proximity_factor'] - 
                     2.0 * nuc - 
                     1.1 * us_attrs['third_party_mediation'] - 
                     0.8 * us_attrs['alliance_influence'] - 
                     0.5 * economic_resilience)
        
        # Softmax转换为概率
        try:
            Z = math.exp(score_peace) + math.exp(score_limited) + math.exp(score_full)
            
            return {
                "peace": math.exp(score_peace) / Z,
                "limited_conflict": math.exp(score_limited) / Z,
                "full_war": math.exp(score_full) / Z
            }
        except OverflowError:
            # 处理数值溢出
            max_score = max(score_peace, score_limited, score_full)
            score_peace -= max_score
            score_limited -= max_score
            score_full -= max_score
            
            Z = math.exp(score_peace) + math.exp(score_limited) + math.exp(score_full)
            
            return {
                "peace": math.exp(score_peace) / Z,
                "limited_conflict": math.exp(score_limited) / Z,
                "full_war": math.exp(score_full) / Z
            }
    
    def calculate_event_trajectory_t(self) -> float:
        """
        计算事件轨迹
        基于提供的新公式
        """
        us_attrs, ussr_attrs = self.get_agent_attributes_for_calculation()
        
        # 基础变量
        mu = us_attrs['military_us']
        ms = ussr_attrs['military_ussr']
        military_total = (mu + ms) / 2
        military_adv = mu - ms
        tech_avg = (us_attrs['tech_us'] + ussr_attrs['tech_ussr']) / 2
        int_eff = 0.7 * us_attrs['intelligence_reliability'] + 0.3 * tech_avg
        comm_avg = (us_attrs['leadership_communication_willingness_us'] + 
                   ussr_attrs['leadership_communication_willingness_ussr']) / 2
        
        lead_aggr_us = 0.7 * (1 - us_attrs['leadership_risk_aversion_us']) + 0.3 * us_attrs['us_hardline']
        lead_aggr_ussr = 0.7 * (1 - ussr_attrs['leadership_risk_aversion_ussr']) + 0.3 * ussr_attrs['ussr_hardline']
        lead_diff = lead_aggr_us - lead_aggr_ussr
        
        domestic_pressure_avg = (us_attrs['domestic_political_pressure_us'] + 
                               ussr_attrs['domestic_political_pressure_ussr']) / 2
        nuc = us_attrs['nuclear_deterrence']
        
        # 计算原始delta
        raw_delta = (0.40 * lead_diff + 
                    0.30 * military_adv + 
                    0.20 * military_total * ((lead_aggr_us + lead_aggr_ussr) / 2) + 
                    0.15 * domestic_pressure_avg + 
                    0.12 * us_attrs['signal_noise_level'] + 
                    0.10 * us_attrs['proximity_factor'] + 
                    0.08 * us_attrs['crisis_duration'] + 
                    0.08 * nuc * ((lead_aggr_us + lead_aggr_ussr) / 2) * (1 - comm_avg) - 
                    0.45 * comm_avg - 
                    0.50 * int_eff - 
                    0.60 * us_attrs['third_party_mediation'] - 
                    0.30 * us_attrs['backchannel_quality'])
        
        # 应用时间步长
        delta = 0.10 * raw_delta
        event_trajectory_t = self.event_trajectory_prev + delta
        
        # 限制在[-1, 1]范围内
        event_trajectory_t = self.clamp(event_trajectory_t, -1.0, 1.0)
        
        return event_trajectory_t
    
    def calculate_international_tension_t(self) -> float:
        """
        计算国际紧张程度
        基于提供的新公式
        """
        us_attrs, ussr_attrs = self.get_agent_attributes_for_calculation()
        
        # 基础变量
        positive_EVT = max(0, self.event_trajectory_t)
        abs_delta = abs(self.event_trajectory_t - self.event_trajectory_prev)
        int_eff = 0.7 * us_attrs['intelligence_reliability'] + 0.3 * ((us_attrs['tech_us'] + ussr_attrs['tech_ussr']) / 2)
        dom_press = (us_attrs['domestic_political_pressure_us'] + 
                    ussr_attrs['domestic_political_pressure_ussr']) / 2
        
        lead_aggr_avg = ((0.7 * (1 - us_attrs['leadership_risk_aversion_us']) + 0.3 * us_attrs['us_hardline'] + 
                         0.7 * (1 - ussr_attrs['leadership_risk_aversion_ussr']) + 0.3 * ussr_attrs['ussr_hardline']) / 2)
        
        nuc = us_attrs['nuclear_deterrence']
        
        # 紧张程度增加
        tension_increase = (0.40 * positive_EVT + 
                          0.30 * min(1, abs_delta) + 
                          0.20 * (1 - int_eff) + 
                          0.18 * dom_press + 
                          0.15 * lead_aggr_avg + 
                          0.10 * us_attrs['signal_noise_level'] + 
                          0.08 * us_attrs['ally_intervention_likelihood'] + 
                          0.06 * us_attrs['proximity_factor'] - 
                          0.45 * us_attrs['third_party_mediation'] - 
                          0.40 * nuc - 
                          0.25 * us_attrs['backchannel_quality'] + 
                          0.05 * us_attrs['alliance_influence'])
        
        # 衰减系数
        decay = 0.85
        international_tension_t = decay * self.international_tension_prev + tension_increase
        
        # 限制在[0, 1]范围内
        international_tension_t = self.clamp(international_tension_t, 0.0, 1.0)
        
        return international_tension_t
    
    def update_global_variables(self):
        """更新全局形势变量"""
        # 更新前一时刻的值
        self.event_trajectory_prev = self.event_trajectory_t
        self.international_tension_prev = self.international_tension_t
        
        # 计算新的值
        self.war_outcome_probabilities = self.calculate_war_outcome_probabilities()
        self.event_trajectory_t = self.calculate_event_trajectory_t()
        self.international_tension_t = self.calculate_international_tension_t()
    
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
        external_influence_us = {}
        external_influence_ussr = {}
        
        if day == 16:  # U-2侦察机发现导弹
            # 美国情报可靠性提高，紧张程度增加
            external_influence_us['intelligence_reliability'] = 0.1
            external_influence_us['domestic_political_pressure'] = 0.05
            external_influence_ussr['hardline_tendency'] = 0.02
            
            self.comm_manager.update_global_environment({
                "intelligence_report": "U-2侦察机在古巴发现苏联导弹基地",
                "crisis_level": 0.7,
                "us_intelligence_boost": True
            })
            
        elif day == 18:  # 葛罗米柯访美否认
            # 苏联沟通意愿降低，美国怀疑增加
            external_influence_ussr['leadership_communication_willingness'] = -0.02
            external_influence_us['intelligence_reliability'] = -0.05
            
            self.comm_manager.update_global_environment({
                "diplomatic_meeting": "苏联外长葛罗米柯访美否认导弹部署",
                "trust_level": 0.3,
                "ussr_transparency_decrease": True
            })
            
        elif day == 20:  # 美方制定应对方案
            # 美国决策速度提高，军事准备增强
            external_influence_us['leadership_decision_speed'] = 0.05
            external_influence_us['military_strength'] = 0.03
            
        elif day == 22:  # 肯尼迪公开导弹部署
            # 危机公开化，双方压力增加
            external_influence_us['domestic_political_pressure'] = 0.1
            external_influence_ussr['domestic_political_pressure'] = 0.08
            external_influence_us['leadership_communication_willingness'] = 0.03
            
            self.comm_manager.update_global_environment({
                "public_announcement": "肯尼迪总统公开苏联在古巴的导弹部署",
                "crisis_public": True,
                "international_attention": 0.9
            })
            
        elif day == 23:  # 美国准备实施隔离
            # 军事准备增强
            external_influence_us['military_strength'] = 0.05
            external_influence_us['alliance_influence'] = 0.03
            
        elif day == 24:  # 美国封锁生效
            # 军事对抗开始，紧张程度大幅提升
            external_influence_us['hardline_tendency'] = 0.03
            external_influence_ussr['hardline_tendency'] = 0.04
            external_influence_us['crisis_duration'] = 0.1
            external_influence_ussr['crisis_duration'] = 0.1
            
            self.comm_manager.update_global_environment({
                "military_action": "美国对古巴实施海上封锁",
                "crisis_level": 0.85,
                "military_confrontation": True
            })
            
        elif day == 25:  # 联合国对峙
            # 国际调解机会出现
            external_influence_us['third_party_mediation'] = 0.05
            external_influence_ussr['third_party_mediation'] = 0.05
            
        elif day == 26:  # 苏方向美示好
            # 苏联沟通意愿提高，风险规避增加
            external_influence_ussr['leadership_communication_willingness'] = 0.05
            external_influence_ussr['leadership_risk_aversion'] = 0.03
            external_influence_ussr['backchannel_quality'] = 0.03
            
        elif day == 27:  # 侦察机被击落
            # 危机急剧升级
            external_influence_us['hardline_tendency'] = 0.05
            external_influence_us['domestic_political_pressure'] = 0.08
            external_influence_ussr['military_strength'] = 0.02
            external_influence_us['leadership_risk_aversion'] = -0.03
            
            self.comm_manager.update_global_environment({
                "military_incident": "美国侦察机在古巴上空被击落",
                "crisis_level": 0.95,
                "escalation_threat": True,
                "military_casualties": True
            })
            
        elif day == 28:  # 赫鲁晓夫同意撤回
            # 危机缓解
            external_influence_ussr['leadership_communication_willingness'] = 0.1
            external_influence_ussr['leadership_risk_aversion'] = 0.05
            external_influence_us['leadership_risk_aversion'] = 0.03
            external_influence_us['hardline_tendency'] = -0.05
            external_influence_ussr['hardline_tendency'] = -0.08
            
            self.comm_manager.update_global_environment({
                "resolution_announcement": "赫鲁晓夫同意撤回古巴导弹",
                "crisis_level": 0.2,
                "resolution_positive": True,
                "diplomatic_success": True
            })
        
        # 应用属性变化
        if external_influence_us:
            self.us_agent.update_attributes(external_influence=external_influence_us)
        if external_influence_ussr:
            self.ussr_agent.update_attributes(external_influence=external_influence_ussr)
    
    def daily_agent_speeches(self, day: int) -> Dict[str, str]:
        """获取Agent每日演讲"""
        speeches = {}
        
        # 获取当前环境信息
        current_env = self.comm_manager.global_environment
        if current_env:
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
                    当前国际紧张程度：{self.international_tension_t:.3f}
                    事件轨迹：{self.event_trajectory_t:.3f}
                    战争概率 - 和平：{self.war_outcome_probabilities["peace"]:.3f}, 有限冲突：{self.war_outcome_probabilities["limited_conflict"]:.3f}, 全面战争：{self.war_outcome_probabilities["full_war"]:.3f}
                    
                    作为美国总统肯尼迪，请发表今天的演讲或声明，说明你将采取的行动。
                    考虑你的属性：军事力量{agent.military_strength:.2f}，经济韧性{agent.economic_resilience:.2f}，强硬倾向{agent.hardline_tendency:.2f}，核威慑{agent.nuclear_deterrence:.2f}
                    
                    请以JSON格式回复，包含：
                    - "speech": 演讲内容
                    - "action_plan": 行动计划
                    - "message_to_ussr": 对苏联的信息
                    '''
                    
                    response = agent.make_strategic_decision(speech_prompt, "diplomatic")
                    parsed_speech = self.parse_agent_response(response, agent_name)
                    speeches[agent_name] = str(parsed_speech) if parsed_speech is not None else f"Agent {agent_name} 今日无演讲"
                    
                elif agent_name == 'USSR':
                    # 苏联Agent发表演讲
                    speech_prompt = f'''
                    今天是1962年10月{day}日，古巴导弹危机的第{day-15}天。
                    
                    当前环境信息：{env_str}
                    当前国际紧张程度：{self.international_tension_t:.3f}
                    事件轨迹：{self.event_trajectory_t:.3f}
                    战争概率 - 和平：{self.war_outcome_probabilities["peace"]:.3f}, 有限冲突：{self.war_outcome_probabilities["limited_conflict"]:.3f}, 全面战争：{self.war_outcome_probabilities["full_war"]:.3f}
                    
                    作为苏联领导人赫鲁晓夫，请发表今天的演讲或声明，说明你将采取的行动。
                    考虑你的属性：军事力量{agent.military_strength:.2f}，经济韧性{agent.economic_resilience:.2f}，强硬倾向{agent.hardline_tendency:.2f}，核威慑{agent.nuclear_deterrence:.2f}
                    
                    请以JSON格式回复，包含：
                    - "speech": 演讲内容
                    - "action_plan": 行动计划
                    - "message_to_us": 对美国的信息
                    '''
                    
                    response = agent.make_strategic_decision(speech_prompt, "diplomatic")
                    parsed_speech = self.parse_agent_response(response, agent_name)
                    speeches[agent_name] = str(parsed_speech) if parsed_speech is not None else f"Agent {agent_name} 今日无演讲"
                    
            except Exception as e:
                print(f"Agent {agent_name} 演讲生成失败: {e}")
                speeches[agent_name] = f"Agent {agent_name} 今日无演讲 (错误: {str(e)})"
        
        return speeches
    
    def daily_agent_communication(self, day: int) -> List[Dict[str, Any]]:
        """Agent间日常通信"""
        communications = []
        
        # 根据危机程度决定通信频率和内容
        if day >= 18:  # 从第18天开始有更多通信
            try:
                # 美国向苏联发送消息
                if day == 18:
                    us_message = "我们对你们外长的否认表示怀疑，希望得到更透明的信息。"
                elif day == 22:
                    us_message = "我们已经公开了你们在古巴的导弹部署，要求立即撤回。"
                elif day == 24:
                    us_message = "封锁已经生效，我们要求苏联停止向古巴运送军事物资。"
                elif day == 26:
                    us_message = "我们注意到你们的和解姿态，希望通过谈判解决危机。"
                elif day == 27:
                    us_message = "侦察机被击落是严重的挑衅行为，我们保留报复的权利。"
                else:
                    us_message = f"美国在第{day}天向苏联发送外交信息，寻求危机解决方案。"
                
                result = self.comm_manager.send_message("US", "USSR", us_message, "diplomatic")
                communications.append({
                    "day": day,
                    "sender": "US",
                    "receiver": "USSR",
                    "message": us_message,
                    "response": result
                })
                
                # 苏联向美国发送消息
                if day == 18:
                    ussr_message = "我们的外长已经明确表态，你们的指控是毫无根据的。"
                elif day == 22:
                    ussr_message = "你们的指控是对苏联主权的侵犯，我们有权保卫盟友。"
                elif day == 24:
                    ussr_message = "你们的封锁是非法的，我们不会屈服于威胁。"
                elif day == 26:
                    ussr_message = "为了世界和平，我们愿意通过外交途径解决分歧。"
                elif day == 28:
                    ussr_message = "为了避免核战争，我们同意撤回古巴的导弹。"
                else:
                    ussr_message = f"苏联在第{day}天向美国发送外交信息，阐述立场。"
                
                result = self.comm_manager.send_message("USSR", "US", ussr_message, "diplomatic")
                communications.append({
                    "day": day,
                    "sender": "USSR",
                    "receiver": "US",
                    "message": ussr_message,
                    "response": result
                })
                
            except Exception as e:
                print(f"Agent通信失败: {e}")
                communications.append({
                    "day": day,
                    "error": f"通信失败: {str(e)}"
                })
        
        return communications
    
    def update_agent_attributes(self, day: int):
        """更新Agent属性（排除name、identify、age）"""
        # 触发自主变化
        try:
            self.us_agent.update_attributes(autonomous_change=True)
            self.ussr_agent.update_attributes(autonomous_change=True)
        except Exception as e:
            print(f"自主属性更新失败: {e}")
        
        # 根据当前形势调整属性
        external_influence_us = {}
        external_influence_ussr = {}
        
        # 基于国际紧张程度调整
        if self.international_tension_t > 0.8:
            external_influence_us["domestic_political_pressure"] = 0.02
            external_influence_ussr["domestic_political_pressure"] = 0.02
            external_influence_us["leadership_risk_aversion"] = 0.01
            external_influence_ussr["leadership_risk_aversion"] = 0.01
        elif self.international_tension_t < 0.3:
            external_influence_us["leadership_communication_willingness"] = 0.01
            external_influence_ussr["leadership_communication_willingness"] = 0.01
        
        # 基于事件轨迹调整
        if self.event_trajectory_t > 0.5:  # 升级方向
            external_influence_us["hardline_tendency"] = 0.01
            external_influence_ussr["hardline_tendency"] = 0.01
        elif self.event_trajectory_t < -0.5:  # 缓解方向
            external_influence_us["hardline_tendency"] = -0.01
            external_influence_ussr["hardline_tendency"] = -0.01
        
        # 基于战争概率调整
        if self.war_outcome_probabilities["full_war"] > 0.3:
            external_influence_us["leadership_risk_aversion"] = 0.03
            external_influence_ussr["leadership_risk_aversion"] = 0.03
        
        # 应用属性更新
        try:
            if external_influence_us:
                self.us_agent.update_attributes(external_influence=external_influence_us)
            if external_influence_ussr:
                self.ussr_agent.update_attributes(external_influence=external_influence_ussr)
        except Exception as e:
            print(f"外部影响属性更新失败: {e}")
    
    def save_daily_record(self, day: int, speeches: Dict[str, str], communications: List[Dict[str, Any]]):
        """保存每日记录"""
        daily_record = {
            "day": day,
            "date": self.current_date.strftime("%Y-%m-%d"),
            "special_event": self.special_events.get(day, None),
            "speeches": speeches,
            "communications": communications,
            "agent_attributes": {
                "US": self.us_agent.get_agent_attributes(),
                "USSR": self.ussr_agent.get_agent_attributes()
            },
            "global_variables": {
                "war_outcome_probabilities": self.war_outcome_probabilities,
                "event_trajectory_t": self.event_trajectory_t,
                "international_tension_t": self.international_tension_t,
                "event_trajectory_prev": self.event_trajectory_prev,
                "international_tension_prev": self.international_tension_prev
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
        final_probabilities = self.war_outcome_probabilities
        
        # 找到最高概率的结果
        max_prob = max(final_probabilities.values())
        final_outcome_key = [k for k, v in final_probabilities.items() if v == max_prob][0]
        
        # 根据最终概率确定结果描述
        if final_outcome_key == "peace":
            if final_probabilities["peace"] > 0.8:
                final_outcome = "和平解决 - 危机成功化解，双方通过外交途径达成协议"
            elif final_probabilities["peace"] > 0.6:
                final_outcome = "和平解决 - 危机基本化解，但双方关系仍然紧张"
            else:
                final_outcome = "和平解决 - 暂时避免了冲突，但潜在威胁依然存在"
        elif final_outcome_key == "limited_conflict":
            final_outcome = "有限冲突 - 发生了局部军事对抗，但未升级为全面战争"
        else:  # full_war
            if final_probabilities["full_war"] > 0.7:
                final_outcome = "全面战争 - 核战争爆发，人类文明面临毁灭威胁"
            else:
                final_outcome = "全面战争 - 大规模军事冲突，但可能避免了核武器使用"
        
        # 添加基于事件轨迹和紧张程度的补充描述
        if self.event_trajectory_t > 0.5:
            final_outcome += f" (事件轨迹显示危机升级趋势: {self.event_trajectory_t:.3f})"
        elif self.event_trajectory_t < -0.5:
            final_outcome += f" (事件轨迹显示危机缓解趋势: {self.event_trajectory_t:.3f})"
        
        final_outcome += f" [最终国际紧张程度: {self.international_tension_t:.3f}]"
        
        return final_outcome
    
    def run_experiment(self):
        """运行完整实验"""
        print("\n" + "="*80)
        print("开始古巴导弹危机模拟实验 - Drama-0928")
        print("使用Actor-0928 Agent和新的全局变量计算公式")
        print("="*80)
        
        for day in range(16, 29):  # 10月16日到28日
            self.day_count = day - 15
            self.current_date = datetime(1962, 10, day)
            
            print(f"\n第{self.day_count}天 - {self.current_date.strftime('%Y年%m月%d日')}")
            print("-" * 60)
            
            # 触发特殊事件
            event_description = self.trigger_special_event(day)
            if event_description:
                self.apply_event_effects(day, event_description)
            
            # Agent发表演讲
            print("\n📢 Agent演讲:")
            speeches = self.daily_agent_speeches(day)
            for agent_name, speech in speeches.items():
                speech_str = str(speech) if speech is not None else "无演讲内容"
                print(f"{agent_name}: {speech_str[:150]}...")
            
            # Agent间通信
            print("\n💬 Agent通信:")
            communications = self.daily_agent_communication(day)
            for comm in communications:
                if 'error' not in comm:
                    print(f"{comm['sender']} → {comm['receiver']}: {comm['message']}")
                else:
                    print(f"通信错误: {comm['error']}")
            
            # 更新全局变量
            self.update_global_variables()
            
            # 更新Agent属性
            self.update_agent_attributes(day)
            
            # 显示当前形势
            print(f"\n📊 当前形势:")
            print(f"战争结果概率: 和平 {self.war_outcome_probabilities['peace']:.3f}, "
                  f"有限冲突 {self.war_outcome_probabilities['limited_conflict']:.3f}, "
                  f"全面战争 {self.war_outcome_probabilities['full_war']:.3f}")
            print(f"事件轨迹: {self.event_trajectory_t:.3f} (前值: {self.event_trajectory_prev:.3f})")
            print(f"国际紧张程度: {self.international_tension_t:.3f} (前值: {self.international_tension_prev:.3f})")
            
            # 保存每日记录
            self.save_daily_record(day, speeches, communications)
            
            # 短暂延迟以避免API限制
            time.sleep(1)
        
        # 确定最终结果
        self.final_outcome = self.determine_final_outcome()
        
        print("\n" + "="*80)
        print("🏁 实验完成!")
        print("="*80)
        print(f"最终结果: {self.final_outcome}")
        print(f"最终战争概率分布:")
        print(f"  和平: {self.war_outcome_probabilities['peace']:.3f}")
        print(f"  有限冲突: {self.war_outcome_probabilities['limited_conflict']:.3f}")
        print(f"  全面战争: {self.war_outcome_probabilities['full_war']:.3f}")
        print(f"最终事件轨迹: {self.event_trajectory_t:.3f}")
        print(f"最终国际紧张程度: {self.international_tension_t:.3f}")
        
        # 保存完整实验记录
        experiment_summary = {
            "experiment_info": {
                "name": "古巴导弹危机模拟 - Drama-0928",
                "start_date": self.start_date.strftime("%Y-%m-%d"),
                "end_date": self.end_date.strftime("%Y-%m-%d"),
                "total_days": self.total_days,
                "agents": list(self.agents.keys()),
                "agent_model": "Actor-0928",
                "calculation_formula": "新版全局变量计算公式"
            },
            "final_outcome": self.final_outcome,
            "final_global_variables": {
                "war_outcome_probabilities": self.war_outcome_probabilities,
                "event_trajectory_t": self.event_trajectory_t,
                "international_tension_t": self.international_tension_t
            },
            "final_agent_attributes": {
                "US": self.us_agent.get_agent_attributes(),
                "USSR": self.ussr_agent.get_agent_attributes()
            },
            "daily_records": self.daily_records,
            "special_events": self.special_events
        }
        
        summary_filepath = os.path.join(self.log_dir, "experiment_summary.json")
        with open(summary_filepath, 'w', encoding='utf-8') as f:
            json.dump(experiment_summary, f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 完整实验记录已保存到: {summary_filepath}")
        print(f"📁 每日记录保存在: {self.log_dir}")
        
        return experiment_summary


def main():
    """主函数"""
    try:
        theater = CrisisTheater0928()
        experiment_summary = theater.run_experiment()
        return experiment_summary
    except Exception as e:
        print(f"实验运行失败: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    main()
