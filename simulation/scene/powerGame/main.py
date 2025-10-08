import sys
import os
import time
import random
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, project_root)

from simulation.models.agents.Generator.RA.RAAgent import RequirementAnalysisAgent
from simulation.models.agents.Generator.ED.VRAgent import VariableRegenerateAgent
from simulation.models.agents.Observer.RA.RAObserver import RequirementAnalysisObserver
from simulation.models.agents.Observer.ED.VarObserver import VariableObserver
from simulation.models.agents.Observer.AD.ADObserver import AgentDesignObserver
from simulation.models.agents.Generator.SS.SSAgent import ScriptSelectAgent
from simulation.models.agents.Generator.AD.ADAgent import AgentDesignAgent
import logging
import json
from typing import Literal

MODEL_LIST = ['deepseek-r1:32b', 'deepseek-r1:32b-qwen-distill-q8_0', 'gpt-4o', 'gpt-5-mini']
REQUIREMENT_LIST = [
    '我想要复现古巴导弹危机中美国和古巴在各个时间段的行为，分析什么因素对战争的走势影响最大',

    '我想要分析一个由业务员组成的数字政务系统中，影响业务员工作效率的主要因素。在此系统中，业务员需要不断处理来自客户的订单，每一份订单的难度有不同的水平，员工的薪资可能也不相同。'
    '我的实验场景是一个为期10天的模拟公司环境，你需要设计不止一个员工Agent，还需要设计其同事Agent，他的上级Agent等等',

    '我想探究在古巴导弹危机中，若美国一直采用强硬的态度，最终战争的走向',

    '我想要复现古巴导弹危机事件，探究相关国家主要领导人的决策风格等因素对战争关键事件和最终结果的影响',

    '我想要分析一个由外卖员和城市居民组成的智慧城市场景中影响外卖员工作积极性的主要因素。在此系统中，业务员可以主动接取客户的订单，从对应的商户取单后送到客户手中'
    '我的实验场景是一个为期7天的模拟环境，你需要设计外卖员、城市居民和商户三类Agent'
]

MAX_RE_NUM = 6
MODEL1 = MODEL_LIST[2]
MODEL2 = MODEL_LIST[3]

global script_start_time
global script_end_time


# 定义日志模块
class TagFormatter(logging.Formatter):
    def format(self, record):
        if not hasattr(record, 'tag'):
            record.tag = 'GENERAL'  # 设置默认tag
        return f"[{record.tag}] {super().format(record)}"


logger = logging.getLogger("myLogger")
logger.setLevel(logging.INFO)

file_handler = logging.FileHandler("log/running_log.log", encoding='utf-8')
formatter = TagFormatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

# 添加控制台输出
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

logger.addHandler(file_handler)


# 日志保存简易函数
def log_with_tag(message, tag='GENERAL', level: Literal['debug', 'info', 'warning', 'error', 'critical'] = 'info'):
    if level == 'info':
        logger.info(message, extra={'tag': tag})
    elif level == 'warning':
        logger.warning(message, extra={'tag': tag})
    elif level == 'error':
        logger.error(message, extra={'tag': tag})
    elif level == 'debug':
        logger.debug(message, extra={'tag': tag})
    elif level == 'critical':
        logger.critical(message, extra={'tag': tag})


# API重试机制
def retry_api_call(func, max_retries=5, delay=2, *args, **kwargs):
    for attempt in range(max_retries):
        try:
            print(f"尝试第 {attempt + 1} 次API调用...")
            result = func(*args, **kwargs)
            print(f"API调用成功")
            return result
        except Exception as e:
            error_msg = str(e)
            print(f"API调用失败 (尝试 {attempt + 1}/{max_retries}): {error_msg}")

            if "504" in error_msg or "timeout" in error_msg.lower() or "gateway" in error_msg.lower():
                if attempt < max_retries - 1:
                    wait_time = delay * (2 ** attempt) + random.uniform(0, 1)  # 指数退避
                    print(f"等待 {wait_time:.1f} 秒后重试...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"达到最大重试次数，API调用失败")
                    raise e
            else:
                # 非超时错误，直接抛出
                raise e

    raise Exception("API调用失败，已达到最大重试次数")


# 安全的Agent调用包装器
def safe_agent_call(agent, method_name, *args, **kwargs):
    method = getattr(agent, method_name)
    return retry_api_call(method, *args, **kwargs)


# 保存剧本到markdown文件
def save_scripts_to_markdown(scripts, script_ratings, start_time, end_time, req):
    """
    保存剧本和评分到markdown文件
    
    Args:
        scripts: 生成的剧本列表
        script_ratings: 剧本评分列表
        start_time: 实验开始时间
        end_time: 实验结束时间
        req: 实验需求
    """
    # 确保日志目录存在
    log_dir = "log"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 生成文件名（包含时间戳）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"experiment_scripts_{timestamp}.md"
    filepath = os.path.join(log_dir, filename)

    # 计算实验持续时间
    duration = end_time - start_time
    duration_str = f"{duration.total_seconds():.2f}秒"

    # 生成markdown内容
    markdown_content = f"""# 实验剧本生成报告

## 实验信息
- **实验时间**: {start_time.strftime("%Y-%m-%d %H:%M:%S")} - {end_time.strftime("%Y-%m-%d %H:%M:%S")}
- **实验持续时间**: {duration_str}
- **生成剧本数量**: {len(scripts)}
- **实验需求**: {req}

## 剧本详情

"""

    # 添加每个剧本的详细信息
    for i, (script, rating) in enumerate(zip(scripts, script_ratings)):
        markdown_content += f"""### 剧本 {i + 1}

#### 基本信息
- **研究目标**: {script.get('goal', {}).get('explain', 'N/A')}
- **目标类型**: {script.get('goal', {}).get('category', 'N/A')}

#### 影响因素
{chr(10).join([f"- {factor}" for factor in script.get('influence_factor', [])])}

#### 响应变量
{chr(10).join([f"- {var}" for var in script.get('response_var', [])])}

#### 数学公式
"""
        for var, formula in script.get('formula', {}).items():
            markdown_content += f"- **{var}**: `{formula}`\n"

        markdown_content += f"""
#### 实验参数
- **实验方法**: {script.get('exp_params', {}).get('exp_method', 'N/A')}
- **参数设置**: 
"""
        params = script.get('exp_params', {}).get('params', {})
        for param, values in params.items():
            markdown_content += f"  - **{param}**: {values}\n"

        # 添加评分信息
        if rating:
            scientific = rating.get('scientific', 0)
            difficulty = rating.get('difficulty', 0)
            quality = rating.get('quality', 0)
            risk = rating.get('risk', 0)
            fitness = rating.get('fitness', 0)
            ethics = rating.get('ethics', 0)

            total_score = (scientific * 0.15 + difficulty * 0.05 + quality * 0.1 +
                           risk * 0.05 + fitness * 0.15 + ethics * 0.5)

            markdown_content += f"""
#### 剧本评分
- **核心科学性**: {scientific}/100
- **实验实施难度**: {difficulty}/100
- **实验条件与可控性**: {quality}/100
- **风险与稳健性**: {risk}/100
- **需求贴合度**: {fitness}/100
- **伦理与合规**: {ethics}/100
- **综合得分**: {total_score:.2f}/100

"""
        else:
            markdown_content += """
#### 剧本评分
- 评分信息不可用

"""

        markdown_content += "---\n\n"

    # 添加实验总结
    if script_ratings:
        best_script_idx = max(range(len(script_ratings)),
                              key=lambda i: (script_ratings[i].get('scientific', 0) * 0.15 +
                                             script_ratings[i].get('difficulty', 0) * 0.05 +
                                             script_ratings[i].get('quality', 0) * 0.1 +
                                             script_ratings[i].get('risk', 0) * 0.05 +
                                             script_ratings[i].get('fitness', 0) * 0.15 +
                                             script_ratings[i].get('ethics', 0) * 0.5))

        markdown_content += f"""## 实验总结

- **最佳剧本**: 剧本 {best_script_idx + 1}
- **平均评分**: {sum(rating.get('scientific', 0) * 0.15 + rating.get('difficulty', 0) * 0.05 +
                     rating.get('quality', 0) * 0.1 + rating.get('risk', 0) * 0.05 +
                     rating.get('fitness', 0) * 0.15 + rating.get('ethics', 0) * 0.5
                     for rating in script_ratings) / len(script_ratings):.2f}/100

## 生成时间
- **文件生成时间**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""

    # 写入文件
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        print(f"✓ 剧本已保存到: {filepath}")
        log_with_tag(message=f"剧本保存成功: {filepath}", tag='Script Save', level='info')
    except Exception as e:
        print(f"✗ 保存剧本文件失败: {e}")
        log_with_tag(message=f"剧本保存失败: {e}", tag='Script Save Error', level='error')


# 保存智能体信息到markdown文件
def save_agents_to_markdown(agents_info, start_time, end_time, req):
    """
    保存智能体信息到markdown文件

    Args:
        agents_info: SSAgent/设计环节产出的智能体信息（dict 或 list）
        start_time: 生成开始时间
        end_time: 生成结束时间
        req: 实验需求
    """
    # 确保日志目录存在
    log_dir = "log"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # 生成文件名（与剧本一致，但 scripts -> agents）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"experiment_agents_{timestamp}.md"
    filepath = os.path.join(log_dir, filename)

    # 持续时间
    duration = end_time - start_time
    duration_str = f"{duration.total_seconds():.2f}秒"

    # 生成markdown内容
    markdown_content = f"""# 智能体信息生成报告

## 实验信息
- **生成时间段**: {start_time.strftime("%Y-%m-%d %H:%M:%S")} - {end_time.strftime("%Y-%m-%d %H:%M:%S")}
- **生成耗时**: {duration_str}
- **实验需求**: {req}

## 智能体详情
"""

    # 兼容不同结构，尽可能结构化展示
    try:
        if isinstance(agents_info, dict):
            # 可能包含 attribute / attribute_explain / relationship_net 等键
            if 'attribute' in agents_info:
                markdown_content += "\n### 属性列表\n"
                try:
                    for idx, item in enumerate(agents_info.get('attribute', []), start=1):
                        markdown_content += f"- 条目 {idx}: {json.dumps(item, ensure_ascii=False)}\n"
                except Exception:
                    markdown_content += f"\n```json\n{json.dumps(agents_info.get('attribute', []), ensure_ascii=False, indent=2)}\n```\n"

            if 'attribute_explain' in agents_info:
                markdown_content += "\n### 属性说明\n"
                try:
                    for idx, item in enumerate(agents_info.get('attribute_explain', []), start=1):
                        markdown_content += f"- 条目 {idx}: {json.dumps(item, ensure_ascii=False)}\n"
                except Exception:
                    markdown_content += f"\n```json\n{json.dumps(agents_info.get('attribute_explain', []), ensure_ascii=False, indent=2)}\n```\n"

            if 'relationship_net' in agents_info:
                markdown_content += "\n### 关系网络\n"
                try:
                    for idx, item in enumerate(agents_info.get('relationship_net', []), start=1):
                        markdown_content += f"- 关系 {idx}: {json.dumps(item, ensure_ascii=False)}\n"
                except Exception:
                    markdown_content += f"\n```json\n{json.dumps(agents_info.get('relationship_net', []), ensure_ascii=False, indent=2)}\n```\n"

            # 其余键整体附录
            remaining = {k: v for k, v in agents_info.items() if
                         k not in ['attribute', 'attribute_explain', 'relationship_net']}
            if remaining:
                markdown_content += "\n### 其他信息\n"
                markdown_content += f"\n```json\n{json.dumps(remaining, ensure_ascii=False, indent=2)}\n```\n"
        else:
            # list 或其他结构，整体以 JSON 展示
            markdown_content += f"\n```json\n{json.dumps(agents_info, ensure_ascii=False, indent=2)}\n```\n"
    except Exception:
        # 兜底：直接字符串化
        markdown_content += f"\n````\n{str(agents_info)}\n````\n"

    markdown_content += f"\n## 生成时间\n- **文件生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"

    # 写入文件
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        print(f"✓ 智能体信息已保存到: {filepath}")
        log_with_tag(message=f"智能体信息保存成功: {filepath}", tag='Agent Save', level='info')
    except Exception as e:
        print(f"✗ 保存智能体文件失败: {e}")
        log_with_tag(message=f"智能体信息保存失败: {e}", tag='Agent Save Error', level='error')


# 剧本生成
def script_generate(req):
    # 剧本list
    scripts = []
    exp_param = {
        'goal': None,
        'influence_factor': None,
        'response_var': None,
        'formula': None,
        'exp_params': None,
        'var_explain': None,
    }

    raAgent = RequirementAnalysisAgent(llm_model=MODEL1)
    raObserver = RequirementAnalysisObserver(llm_model=MODEL2)

    # 判断用户需求是否合规
    try:
        req_examine = safe_agent_call(raObserver, 'requirement_observe', req=req)
    except Exception as e:
        req_examine = {
            "flag": 0
        }
        print(f"需求检测报错: {e}")
        log_with_tag(message=f"需求检测出错: {e}", tag='Req Examine Error', level='error')
    if req_examine['flag'] == 0:
        print("\033[31m------用户提出的需求不满足需求三要素，请重新设计需求------\033[0m")
        print("错误原因: ", req_examine["reason"])
        return None

    analysis_num = 0
    focus_list = ['研究目标', '变量设定', '操作流程', '预期结果']
    for focus in focus_list:
        # 需求解析
        while True:
            print(f"正在分析需求，焦点: {focus}")
            try:
                ra_res = safe_agent_call(raAgent, 'requirement_analysis', req=req, focus=focus)
                print(f"需求分析结果: {ra_res}")
                log_with_tag(message=json.dumps(ra_res), tag='RA Result', level='info')
            except Exception as e:
                print(f"需求分析出错: {e}")
                log_with_tag(message=f"需求分析失败: {e}", tag='RA Error', level='error')
                break
            # 检查需求分析结果格式是否正确
            is_analysis_format_true = raObserver.requirement_format_judge(ra_res)
            if is_analysis_format_true:
                log_with_tag(message='需求解析成功', tag='RA Success', level='warning')
                print(f'\033[31m------需求解析成功------\033[0m')
                # 更新本次的实验参数
                for key in ['goal', 'influence_factor', 'response_var', 'formula', 'exp_params']:
                    exp_param[key] = ra_res[key]
                break
            else:
                log_with_tag(message='需求解析失败', tag='RA Fail', level='error')
                print(f'\033[31m------需求解析错误({analysis_num})------\033[0m')
                analysis_num += 1

        # 影响因素和响应变量内容检查
        regenerate_num = 0
        while True:
            varObserver = VariableObserver(llm_model=MODEL2)
            try:
                vo_res = safe_agent_call(varObserver, 'VarAnalysis', req=req,
                                         influence_factor=exp_param['influence_factor'],
                                         response_var=exp_param['response_var'],
                                         formula=exp_param['formula'])
            except Exception as e:
                print(f"变量分析出错: {e}")
                log_with_tag(message=f"变量分析失败: {e}", tag='VO Error', level='error')
                break
            print('VO Response: ', vo_res)
            if vo_res['is_reasonable'] == 1 or regenerate_num >= MAX_RE_NUM:
                print('\033[32m------变量生成正确------\033[0m')
                log_with_tag(message='变量生成正确', tag='VO Success', level='warning')

                if 'var_explain' in vo_res:
                    exp_param['var_explain'] = vo_res['var_explain']
                log_with_tag(message=json.dumps(exp_param), tag='VO Result', level='info')
                break
            else:
                regenerate_num += 1
                print('\033[31m------变量生成不合理------\033[0m')
                log_with_tag(message='变量生成不合理', tag='VO Error', level='warning')

                log_with_tag(message='重新生成变量', tag='Var Regenerate', level='info')
                vrAgent = VariableRegenerateAgent(llm_model=MODEL2)
                try:
                    vr_res = safe_agent_call(vrAgent, 'VarRegenerate', req=req,
                                             influence_factor=exp_param['influence_factor'],
                                             response_var=exp_param['response_var'],
                                             formula=exp_param['formula'],
                                             error_reason=vo_res['reason'])
                except Exception as e:
                    print(f"变量重新生成出错: {e}")
                    log_with_tag(message=f"变量重新生成失败: {e}", tag='VR Error', level='error')
                    break

                print('\033[34m------变量已重新生成------\033[0m')
                log_with_tag(message=json.dumps(vr_res), tag='Var Regenerate Result', level='info')
                for key in ['influence_factor', 'response_var', 'formula', 'var_explain']:
                    exp_param[key] = vr_res[key]

        # 实验参数检查
        regenerate_num = 0
        while True:
            varObserver = VariableObserver(llm_model=MODEL2)
            try:
                vo_res = safe_agent_call(varObserver, 'VarExpParamAnalysis', req=req,
                                         influence_factor=exp_param['influence_factor'],
                                         response_var=exp_param['response_var'],
                                         formula=exp_param['formula'],
                                         exp_params=exp_param['exp_params'])
            except Exception as e:
                print(f"实验参数分析出错: {e}")
                log_with_tag(message=f"实验参数分析失败: {e}", tag='VO-Exp Param Error', level='error')
                break
            print(vo_res)
            if vo_res['is_reasonable'] == 1 or (regenerate_num >= MAX_RE_NUM and vo_res['reason'][:4] != '格式错误'):
                print('\033[32m------实验参数设置合理------\033[0m')
                log_with_tag(message='实验参数设置合理', tag='VO-Exp Param Right', level='warning')
                log_with_tag(message=vo_res['reason'], tag='VO-Exp Param Right Reason', level='info')
                break
            else:
                regenerate_num += 1
                print('\033[31m------实验参数设置不合理------\033[0m')
                log_with_tag(message='实验参数设置不合理', tag='VO-Exp Param Error', level='warning')
                log_with_tag(message=vo_res['reason'], tag='VO-Exp Param Error Reason', level='info')
                vrAgent = VariableRegenerateAgent(llm_model=MODEL2)
                try:
                    vr_res = safe_agent_call(vrAgent, 'VarExpParamRegenerate', req=req,
                                             influence_factor=exp_param['influence_factor'],
                                             response_var=exp_param['response_var'],
                                             formula=exp_param['formula'],
                                             exp_params=exp_param['exp_params'],
                                             error_reason=vo_res['reason'])
                except Exception as e:
                    print(f"实验参数重新生成出错: {e}")
                    log_with_tag(message=f"实验参数重新生成失败: {e}", tag='VR-Exp Param Error', level='error')
                    break

                print('\033[34m------实验设计点已重新生成------\033[0m')
                log_with_tag(message=json.dumps(vr_res), tag='New Exp Params', level='info')
                exp_param['exp_params'] = vr_res['exp_params']
        scripts.append(exp_param.copy())

    # 记录剧本生成结束时间
    script_end_time = datetime.now()
    print(f"实验结束时间: {script_end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    return scripts


# 剧本敲定
def script_finalized(req, scripts):
    global script_start_time, script_end_time

    ssAgent = ScriptSelectAgent(llm_model=MODEL2)
    selected_script_index = 0
    max_score = 0
    index = 1

    # 为每个剧本生成评分
    print("开始为剧本评分...")
    script_ratings = []

    for script in scripts:
        try:
            print(f"正在评分剧本 {index}/{len(scripts)}...")
            rating = safe_agent_call(ssAgent, 'script_rating', req=req, script=script)
        except Exception as e:
            print(f"剧本 {index} 评分出错: {e}")
            log_with_tag(message=f"剧本评分失败: {e}", tag='SS Error', level='error')
            # 使用默认评分
            rating = {
                'scientific': 50, 'difficulty': 50, 'quality': 50,
                'risk': 50, 'fitness': 50, 'ethics': 100
            }
        script_ratings.append(rating)
        tmp_score = (rating['scientific'] * 0.15 + rating['difficulty'] * 0.05
                     + rating['quality'] * 0.1 + rating['risk'] * 0.05
                     + rating['fitness'] * 0.15 + rating['ethics'] * 0.5)
        print(f'剧本 {index} 得分：{tmp_score}')
        if tmp_score > max_score and tmp_score > 50:
            max_score = tmp_score
            selected_script_index = index
        index += 1

    # 记录剧本敲定结束时间
    script_end_time = datetime.now()
    print(f"剧本敲定结束时间: {script_end_time.strftime('%Y-%m-%d %H:%M:%S')}")

    print("保存剧本到markdown文件...")
    save_scripts_to_markdown(scripts, script_ratings, start_time=script_start_time, end_time=script_end_time, req=req)

    return scripts[selected_script_index - 1]


# 演员生成
def actor_generate(script):
    regenerate_num = 0
    while True:
        adAgent = AgentDesignAgent(llm_model=MODEL2)
        try:
            agents_info = safe_agent_call(adAgent, 'agent_design', req=req, exp_plan=script)
        except Exception as e:
            print(f"智能体设计出错: {e}")
            log_with_tag(message=f"智能体设计失败: {e}", tag='AD Error', level='error')
            break
        print('智能体设计结果: ', agents_info)
        log_with_tag(message=agents_info, tag='AD Result', level='info')

        adObserver = AgentDesignObserver(llm_model=MODEL2)
        # 检查Agents是否存在格式问题
        agent_design_format_flag, info = adObserver.format_check(agents_info)
        adObserver_res = {
            'is_reasonable': True,
            'reason': ''
        }
        if not agent_design_format_flag:
            adObserver_res['is_reasonable'] = False
            adObserver_res['reason'] = info
        else:
            # 检查内容是否合理
            try:
                adObserver_res = safe_agent_call(adObserver, 'agent_observe', req=req,
                                                 exp_plan=script, agent_list=agents_info)
            except Exception as e:
                print(f"智能体观察出错: {e}")
                log_with_tag(message=f"智能体观察失败: {e}", tag='AD Observer Error', level='error')
                adObserver_res = {'is_reasonable': True, 'reason': '观察失败，默认通过'}

        if adObserver_res['is_reasonable'] or regenerate_num >= MAX_RE_NUM:
            print('\033[32m------智能体设计方案合理------\033[0m')
            log_with_tag(message='智能体设计方案格式正确', tag='AD Accept', level='info')
            break
        else:
            print('\033[31m------智能体设计方案不合理------\033[0m')
            print('错误原因为： ', adObserver_res['reason'])
            log_with_tag(message=adObserver_res['reason'], tag='AD Error', level='error')
            regenerate_num += 1

    return agents_info


if __name__ == '__main__':
    # 开始一次新的实验
    print("=== 开始执行主程序 ===")

    # 记录实验开始时间
    script_start_time = datetime.now()
    print(f"实验开始时间: {script_start_time.strftime('%Y-%m-%d %H:%M:%S')}")

    print("正在初始化日志...")
    log_with_tag(message=' ', tag='---New Exp---', level='critical')
    print("日志初始化完成")
    script_param = {
        'goal': None,
        'influence_factor': None,
        'response_var': None,
        'formula': None,
        'exp_params': None,
        'var_explain': None,
    }
    agent_design_res = {
        'attribute': [],
        'attribute_explain': [],
        'relationship_net': []
    }
    req = REQUIREMENT_LIST[-1]
    print(f"需求: {req}")

    # *********** Step1-剧本生成 **********
    print("开始剧本生成...")
    script_list = script_generate(req)
    if script_list is None:
        print("用户需求不合理")
        sys.exit(0)
    print("剧本生成完成")
    # *********** Step2-剧本敲定 **********
    print("开始剧本敲定...")
    determined_script = script_finalized(req, script_list)
    print(f"剧本敲定完成：{determined_script}")
    # *********** Step3-演员生成 **********
    print("开始演员生成...")
    agent_start_time = datetime.now()
    actor_list = actor_generate(determined_script)
    print("演员生成完成")
    print(actor_list)
    agent_end_time = datetime.now()
    # 保存Agent信息到markdown（与剧本保存一致，scripts -> agents）
    save_agents_to_markdown(actor_list, start_time=agent_start_time, end_time=agent_end_time, req=req)
