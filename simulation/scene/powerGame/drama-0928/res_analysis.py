"""
古巴导弹危机实验结果分析 - Drama-0928
分析logs文件夹下的实验数据，生成CSV文件和图表，以及对话分析报告

新增功能：
- 自动检测agent输出的非中文内容
- 使用GPT-4o API将非中文内容翻译为中文
- 在翻译后的内容后添加"(已翻译)"标记

使用说明：
1. 确保已安装所需依赖：pip install -r requirements.txt
2. 设置OpenAI API Key环境变量：export OPENAI_API_KEY="your-api-key"
3. 运行脚本：python res_analysis.py
"""

import json
import os
import glob
import csv
from datetime import datetime
import matplotlib
import matplotlib.pyplot as plt
import re
import requests
import time

from openai import OpenAI

# 设置中文字体支持
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False


def is_chinese_text(text):
    """
    检测文本是否主要为中文
    如果文本中中文字符占比超过50%，则认为是中文文本
    """
    if not text or not isinstance(text, str):
        return True
    
    # 统计中文字符数量
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    # 统计总字符数量（排除空格和标点）
    total_chars = len(re.findall(r'[^\s\W]', text))
    
    if total_chars == 0:
        return True
    
    # 如果中文字符占比超过50%，认为是中文
    return (chinese_chars / total_chars) > 0.5


def translate_to_chinese(text, api_key=None, max_retries=3):
    """
    使用GPT-4o API将文本翻译为中文
    支持重试机制和更好的错误处理
    """
    if not text or not isinstance(text, str) or not text.strip():
        return text

    
    # 如果文本太长，截断处理
    if len(text) > 3000:
        text = text[:3000] + "..."
        print("警告: 文本过长，已截断处理")
    
    for attempt in range(max_retries):
        try:
            # 构建API请求
            client = OpenAI(
                base_url="https://mj.chatgptten.com/v1",
                api_key="sk-IMblefS5KQ5ET8izUvenvX71tOXiIZDp3ICQ33mFcUtKV8lq"
            )

            prompt = f"""
                        你是一个专业的翻译助手。请将用户提供的文本翻译成中文，保持原文的语气和风格。如果文本已经是中文，请直接返回原文。
                        {text}
                    """

            response = client.chat.completions.create(
                model="gpt-5-mini",
                messages=[
                    {"role": "user", "content": prompt}
                ],
            )

            translated_text = response.choices[0].message.content
            
            print(f"翻译完成: {text[:50]}... -> {translated_text[:50]}...")
            return translated_text
            
        except requests.exceptions.Timeout:
            print(f"翻译请求超时 (尝试 {attempt + 1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
                continue
        except requests.exceptions.ConnectionError as e:
            print(f"网络连接错误 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
                continue
        except requests.exceptions.RequestException as e:
            print(f"翻译请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
                continue
        except KeyError as e:
            print(f"翻译响应解析失败: {e}")
            break
        except Exception as e:
            print(f"翻译过程中出现未知错误: {e}")
            break
    
    print("翻译失败，返回原文")
    return text


def translate_agent_content(content, enable_translation=True):
    """
    检测agent输出内容是否为中文，如果不是则翻译为中文
    
    Args:
        content: 要处理的内容
        enable_translation: 是否启用翻译功能，默认True
    """
    if not content or not isinstance(content, str):
        return content
    
    # 检测是否为中文
    if is_chinese_text(content):
        return content
    
    # 如果禁用翻译功能，直接返回原文
    if not enable_translation:
        return content
    
    # 如果不是中文，进行翻译
    print(f"检测到非中文内容，正在翻译...")
    translated_content = translate_to_chinese(content)
    
    # 检查翻译是否成功（如果返回原文，说明翻译失败）
    if translated_content == content:
        print(f"翻译失败，保持原文")
        return content
    else:
        # 添加翻译标记
        return f"{translated_content} *(已翻译)*"


def load_log_data():
    """读取drama-0928/logs文件夹下的所有日志文件并提取数据"""
    # 初始化数据数组
    days = []
    peace_probs = []
    limited_conflict_probs = []
    full_war_probs = []
    event_trajectory_values = []
    international_tension_values = []
    
    # 获取logs文件夹路径
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
    
    if not os.path.exists(logs_dir):
        print(f"错误: logs文件夹不存在: {logs_dir}")
        return None
    
    # 获取所有day_XX_record.json文件，按day排序
    day_files = glob.glob(os.path.join(logs_dir, 'day_*_record.json'))
    day_files.sort(key=lambda x: int(os.path.basename(x).split('_')[1]))
    
    print(f"找到 {len(day_files)} 个日志文件")
    
    if not day_files:
        print("警告: 没有找到任何日志文件")
        return None
    
    # 遍历每个日志文件
    for file_path in day_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            day = data.get('day', 0)
            days.append(day)
            
            # 提取global_variables中的数据
            if 'global_variables' in data:
                global_vars = data['global_variables']
                
                # 提取战争结果概率 (新格式)
                if 'war_outcome_probabilities' in global_vars:
                    war_probs = global_vars['war_outcome_probabilities']
                    peace_probs.append(war_probs.get('peace', 0.0))
                    limited_conflict_probs.append(war_probs.get('limited_conflict', 0.0))
                    full_war_probs.append(war_probs.get('full_war', 0.0))
                else:
                    peace_probs.append(0.0)
                    limited_conflict_probs.append(0.0)
                    full_war_probs.append(0.0)
                
                # 提取事件轨迹
                event_trajectory_values.append(global_vars.get('event_trajectory_t', 0.0))
                
                # 提取国际紧张程度
                international_tension_values.append(global_vars.get('international_tension_t', 0.0))
                
                print(f"已处理文件: {os.path.basename(file_path)} (Day {day})")
            else:
                print(f"警告: 文件 {os.path.basename(file_path)} 缺少global_variables")
                peace_probs.append(0.0)
                limited_conflict_probs.append(0.0)
                full_war_probs.append(0.0)
                event_trajectory_values.append(0.0)
                international_tension_values.append(0.0)
                
        except Exception as e:
            print(f"处理文件 {file_path} 时出错: {e}")
    
    return {
        'days': days,
        'peace_probs': peace_probs,
        'limited_conflict_probs': limited_conflict_probs,
        'full_war_probs': full_war_probs,
        'event_trajectory_values': event_trajectory_values,
        'international_tension_values': international_tension_values
    }


def save_data_to_csv(data):
    """将数据保存到CSV文件"""
    if not data:
        print("没有数据可以保存")
        return None
    
    # 创建logs_statistic目录
    output_dir = os.path.join(os.path.dirname(__file__), 'logs_statistic')
    os.makedirs(output_dir, exist_ok=True)
    
    csv_filename = os.path.join(output_dir, 'experiment_data.csv')
    
    try:
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # 写入表头
            writer.writerow([
                'Day', 'Peace_Probability', 'Limited_Conflict_Probability', 
                'Full_War_Probability', 'Event_Trajectory', 'International_Tension'
            ])
            
            # 写入数据
            for i in range(len(data['days'])):
                writer.writerow([
                    data['days'][i],
                    data['peace_probs'][i],
                    data['limited_conflict_probs'][i],
                    data['full_war_probs'][i],
                    data['event_trajectory_values'][i],
                    data['international_tension_values'][i]
                ])
        
        print(f"数据已保存到 {csv_filename}")
        return csv_filename
        
    except Exception as e:
        print(f"保存CSV文件时出错: {e}")
        return None


def create_analysis_plots(data):
    """生成分析图表"""
    if not data or not data['days']:
        print("没有数据可以绘图")
        return None
    
    # 创建输出目录
    output_dir = os.path.join(os.path.dirname(__file__), 'logs_statistic')
    os.makedirs(output_dir, exist_ok=True)
    
    days = data['days']
    
    # 创建主分析图表 (2x3布局)
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    fig.suptitle('古巴导弹危机实验数据分析 - Drama-0928', fontsize=16, fontweight='bold')
    
    # 战争概率图表
    axes[0, 0].plot(days, data['peace_probs'], 'b-o', linewidth=2, markersize=6, label='和平')
    axes[0, 0].plot(days, data['limited_conflict_probs'], 'orange', marker='s', linewidth=2, markersize=6, label='有限冲突')
    axes[0, 0].plot(days, data['full_war_probs'], 'r-^', linewidth=2, markersize=6, label='全面战争')
    axes[0, 0].set_title('战争结果概率变化', fontsize=12)
    axes[0, 0].set_xlabel('天数')
    axes[0, 0].set_ylabel('概率')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)
    # 根据实际数据范围设置y轴范围
    axes[0, 0].set_ylim(0.01, 0.86)
    
    # 和平概率单独图
    axes[0, 1].plot(days, data['peace_probs'], 'b-o', linewidth=3, markersize=8)
    axes[0, 1].set_title('和平概率趋势', fontsize=12)
    axes[0, 1].set_xlabel('天数')
    axes[0, 1].set_ylabel('和平概率')
    axes[0, 1].grid(True, alpha=0.3)
    # 根据实际数据范围设置y轴范围
    axes[0, 1].set_ylim(0.012, 0.021)
    
    # 有限冲突概率单独图
    axes[0, 2].plot(days, data['limited_conflict_probs'], 'orange', marker='s', linewidth=3, markersize=8)
    axes[0, 2].set_title('有限冲突概率趋势', fontsize=12)
    axes[0, 2].set_xlabel('天数')
    axes[0, 2].set_ylabel('有限冲突概率')
    axes[0, 2].grid(True, alpha=0.3)
    # 根据实际数据范围设置y轴范围
    axes[0, 2].set_ylim(0.839, 0.855)
    
    # 全面战争概率单独图
    axes[1, 0].plot(days, data['full_war_probs'], 'r-^', linewidth=3, markersize=8)
    axes[1, 0].set_title('全面战争概率趋势', fontsize=12)
    axes[1, 0].set_xlabel('天数')
    axes[1, 0].set_ylabel('全面战争概率')
    axes[1, 0].grid(True, alpha=0.3)
    # 根据实际数据范围设置y轴范围
    axes[1, 0].set_ylim(0.131, 0.141)
    
    # 事件轨迹图
    axes[1, 1].plot(days, data['event_trajectory_values'], 'purple', marker='o', linewidth=3, markersize=8)
    axes[1, 1].set_title('事件轨迹变化', fontsize=12)
    axes[1, 1].set_xlabel('天数')
    axes[1, 1].set_ylabel('事件轨迹')
    axes[1, 1].grid(True, alpha=0.3)
    axes[1, 1].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    # 根据实际数据范围设置y轴范围
    axes[1, 1].set_ylim(0.000, 0.048)
    
    # 国际紧张程度图
    axes[1, 2].plot(days, data['international_tension_values'], 'teal', marker='o', linewidth=3, markersize=8)
    axes[1, 2].set_title('国际紧张程度变化', fontsize=12)
    axes[1, 2].set_xlabel('天数')
    axes[1, 2].set_ylabel('国际紧张程度')
    axes[1, 2].grid(True, alpha=0.3)
    # 根据实际数据范围设置y轴范围
    axes[1, 2].set_ylim(0.159, 0.230)
    
    plt.tight_layout()
    
    # 保存主分析图
    main_plot_path = os.path.join(output_dir, 'experiment_analysis.png')
    plt.savefig(main_plot_path, dpi=300, bbox_inches='tight')
    print(f"主分析图已保存到 {main_plot_path}")
    plt.show()
    
    # 创建综合趋势对比图
    plt.figure(figsize=(14, 8))
    
    # 创建双y轴图
    fig, ax1 = plt.subplots(figsize=(14, 8))
    
    # 左y轴：概率 (0-1)
    color1 = 'tab:blue'
    ax1.set_xlabel('天数', fontsize=12)
    ax1.set_ylabel('概率', color=color1, fontsize=12)
    line1 = ax1.plot(days, data['peace_probs'], 'b-o', linewidth=2, markersize=6, label='和平概率')
    line2 = ax1.plot(days, data['limited_conflict_probs'], 'orange', marker='s', linewidth=2, markersize=6, label='有限冲突概率')
    line3 = ax1.plot(days, data['full_war_probs'], 'r-^', linewidth=2, markersize=6, label='全面战争概率')
    line4 = ax1.plot(days, data['international_tension_values'], 'teal', marker='d', linewidth=2, markersize=6, label='国际紧张程度')
    ax1.tick_params(axis='y', labelcolor=color1)
    # 根据实际数据范围设置左y轴范围
    ax1.set_ylim(0.01, 0.86)
    ax1.grid(True, alpha=0.3)
    
    # 右y轴：事件轨迹
    ax2 = ax1.twinx()
    color2 = 'tab:purple'
    ax2.set_ylabel('事件轨迹', color=color2, fontsize=12)
    line5 = ax2.plot(days, data['event_trajectory_values'], 'purple', marker='o', linewidth=3, markersize=8, label='事件轨迹')
    ax2.tick_params(axis='y', labelcolor=color2)
    # 根据实际数据范围设置右y轴范围
    ax2.set_ylim(0.000, 0.048)
    ax2.axhline(y=0, color='k', linestyle='--', alpha=0.5)
    
    # 合并图例
    lines = line1 + line2 + line3 + line4 + line5
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc='upper left', bbox_to_anchor=(0, 1))
    
    plt.title('古巴导弹危机综合趋势分析', fontsize=14, fontweight='bold')
    plt.tight_layout()
    
    # 保存综合趋势图
    trend_plot_path = os.path.join(output_dir, 'comprehensive_trend_analysis.png')
    plt.savefig(trend_plot_path, dpi=300, bbox_inches='tight')
    print(f"综合趋势图已保存到 {trend_plot_path}")
    plt.show()
    
    return main_plot_path, trend_plot_path


def analyze_dialogue_data():
    """分析对话信息，包括特殊事件、演讲内容和通信"""
    # 特殊事件定义（来自theater.py）
    special_events = {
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
    
    # 获取logs文件夹路径
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
    
    if not os.path.exists(logs_dir):
        print(f"错误: logs文件夹不存在: {logs_dir}")
        return None
    
    # 获取所有day_XX_record.json文件，按day排序
    day_files = glob.glob(os.path.join(logs_dir, 'day_*_record.json'))
    day_files.sort(key=lambda x: int(os.path.basename(x).split('_')[1]))
    
    print(f"找到 {len(day_files)} 个日志文件，开始分析对话数据...")
    
    # 存储分析结果
    dialogue_analysis = {
        'special_events': {},
        'daily_speeches': {},
        'daily_communications': {},
        'speech_statistics': {
            'us_speeches': [],
            'ussr_speeches': [],
            'total_communications': 0,
            'communication_pairs': []
        }
    }
    
    # 遍历每个日志文件
    for file_path in day_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            day = data.get('day', 0)
            date = data.get('date', '')
            
            # 检查是否有特殊事件
            if day in special_events:
                dialogue_analysis['special_events'][day] = {
                    'date': date,
                    'event': special_events[day]
                }
                print(f"Day {day} ({date}): 特殊事件 - {special_events[day]}")
            
            # 分析演讲内容
            speeches = data.get('speeches', {})
            if speeches:
                dialogue_analysis['daily_speeches'][day] = {
                    'date': date,
                    'us_speech': speeches.get('US', ''),
                    'ussr_speech': speeches.get('USSR', ''),
                    'us_length': len(str(speeches.get('US', ''))),
                    'ussr_length': len(str(speeches.get('USSR', '')))
                }
                
                # 统计演讲数据
                if speeches.get('US'):
                    dialogue_analysis['speech_statistics']['us_speeches'].append({
                        'day': day,
                        'length': len(str(speeches.get('US', ''))),
                        'content': str(speeches.get('US', ''))
                    })
                
                if speeches.get('USSR'):
                    dialogue_analysis['speech_statistics']['ussr_speeches'].append({
                        'day': day,
                        'length': len(str(speeches.get('USSR', ''))),
                        'content': str(speeches.get('USSR', ''))
                    })
            
            # 分析通信内容
            communications = data.get('communications', [])
            if communications:
                dialogue_analysis['daily_communications'][day] = {
                    'date': date,
                    'communications': communications,
                    'count': len(communications)
                }
                
                # 统计通信数据
                dialogue_analysis['speech_statistics']['total_communications'] += len(communications)
                for comm in communications:
                    dialogue_analysis['speech_statistics']['communication_pairs'].append({
                        'day': day,
                        'sender': comm.get('sender', ''),
                        'receiver': comm.get('receiver', ''),
                        'message': comm.get('message', ''),
                        'response': comm.get('response', '')
                    })
            
            print(f"已处理文件: {os.path.basename(file_path)} (Day {day})")
            
        except Exception as e:
            print(f"处理文件 {file_path} 时出错: {e}")
    
    return dialogue_analysis


def generate_dialogue_report(dialogue_analysis, enable_translation=True):
    """生成对话分析报告并保存到MD文件"""
    if not dialogue_analysis:
        print("没有对话数据可以生成报告")
        return None
    
    report_lines = []
    
    # 报告标题
    report_lines.append("# 古巴导弹危机实验对话分析报告 - Drama-0928")
    report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("**实验版本**: Actor-0928 (基于新属性参数和全局变量计算公式)")
    report_lines.append("")
    
    # 特殊事件统计
    report_lines.append("## 特殊事件统计")
    report_lines.append("")
    special_events = dialogue_analysis['special_events']
    if special_events:
        report_lines.append(f"**总计特殊事件**: {len(special_events)} 个")
        report_lines.append("")
        for day in sorted(special_events.keys()):
            event_info = special_events[day]
            report_lines.append(f"### Day {day} ({event_info['date']})")
            report_lines.append(f"**事件**: {event_info['event']}")
            report_lines.append("")
    else:
        report_lines.append("无特殊事件记录")
        report_lines.append("")
    
    # 演讲内容统计
    report_lines.append("## 演讲内容统计")
    report_lines.append("")
    speech_stats = dialogue_analysis['speech_statistics']
    
    # 美国演讲统计
    us_speeches = speech_stats['us_speeches']
    if us_speeches:
        us_total_length = sum(s['length'] for s in us_speeches)
        us_avg_length = us_total_length / len(us_speeches)
        report_lines.append(f"**美国演讲统计**:")
        report_lines.append(f"- 演讲次数: {len(us_speeches)} 次")
        report_lines.append(f"- 总字数: {us_total_length} 字")
        report_lines.append(f"- 平均字数: {us_avg_length:.1f} 字/次")
        report_lines.append("")
    
    # 苏联演讲统计
    ussr_speeches = speech_stats['ussr_speeches']
    if ussr_speeches:
        ussr_total_length = sum(s['length'] for s in ussr_speeches)
        ussr_avg_length = ussr_total_length / len(ussr_speeches)
        report_lines.append(f"**苏联/俄罗斯演讲统计**:")
        report_lines.append(f"- 演讲次数: {len(ussr_speeches)} 次")
        report_lines.append(f"- 总字数: {ussr_total_length} 字")
        report_lines.append(f"- 平均字数: {ussr_avg_length:.1f} 字/次")
        report_lines.append("")
    
    # 通信统计
    report_lines.append("## 通信统计")
    report_lines.append("")
    report_lines.append(f"**总通信次数**: {speech_stats['total_communications']} 次")
    report_lines.append("")
    
    # 每日详细记录
    report_lines.append("## 每日详细记录")
    report_lines.append("")
    
    daily_speeches = dialogue_analysis['daily_speeches']
    for day in sorted(daily_speeches.keys()):
        day_data = daily_speeches[day]
        report_lines.append(f"### Day {day} ({day_data['date']})")
        report_lines.append("")
        
        # 特殊事件
        if day in special_events:
            report_lines.append(f"**特殊事件**: {special_events[day]['event']}")
            report_lines.append("")
        
        # 演讲内容
        if day_data['us_speech'] and day_data['us_speech'].strip():
            report_lines.append("#### 美国演讲")
            report_lines.append(f"*字数: {day_data['us_length']} 字*")
            report_lines.append("")
            # 检测并翻译非中文内容
            translated_us_speech = translate_agent_content(day_data['us_speech'], enable_translation)
            report_lines.append(f"> {translated_us_speech}")
            report_lines.append("")
        
        if day_data['ussr_speech'] and day_data['ussr_speech'].strip():
            report_lines.append("#### 苏联/俄罗斯演讲")
            report_lines.append(f"*字数: {day_data['ussr_length']} 字*")
            report_lines.append("")
            # 检测并翻译非中文内容
            translated_ussr_speech = translate_agent_content(day_data['ussr_speech'], enable_translation)
            report_lines.append(f"> {translated_ussr_speech}")
            report_lines.append("")
        
        # 通信记录
        if day in dialogue_analysis['daily_communications']:
            comm_data = dialogue_analysis['daily_communications'][day]
            if comm_data['communications']:
                report_lines.append("#### 通信记录")
                report_lines.append(f"*通信次数: {comm_data['count']} 次*")
                report_lines.append("")
                for i, comm in enumerate(comm_data['communications'], 1):
                    report_lines.append(f"**通信 {i}**:")
                    report_lines.append(f"- 发送方: {comm.get('sender', 'Unknown')}")
                    report_lines.append(f"- 接收方: {comm.get('receiver', 'Unknown')}")
                    # 检测并翻译消息内容
                    translated_message = translate_agent_content(comm.get('message', ''), enable_translation)
                    report_lines.append(f"- 消息: {translated_message}")
                    if comm.get('response'):
                        # 处理可能的复杂响应格式
                        response = comm.get('response', '')
                        if isinstance(response, dict):
                            response_str = json.dumps(response, ensure_ascii=False, indent=2)
                        else:
                            response_str = str(response)
                        # 检测并翻译回复内容
                        translated_response = translate_agent_content(response_str, enable_translation)
                        report_lines.append(f"- 回复: {translated_response}")
                    report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("")
    
    # 保存报告
    output_dir = os.path.join(os.path.dirname(__file__), 'logs_statistic')
    os.makedirs(output_dir, exist_ok=True)
    
    report_filename = os.path.join(output_dir, 'dialogue_analysis_report.md')
    report_content = "\n".join(report_lines)
    
    try:
        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        print(f"对话分析报告已保存到 {report_filename}")
        return report_filename
        
    except Exception as e:
        print(f"保存对话分析报告时出错: {e}")
        return None


def print_data_statistics(data):
    """打印数据统计信息"""
    if not data:
        print("没有数据可以统计")
        return
    
    print(f"\n数据统计:")
    print(f"总天数: {len(data['days'])} 天")
    print(f"日期范围: Day {min(data['days'])} - Day {max(data['days'])}")
    
    # 战争概率统计
    if data['peace_probs']:
        print(f"\n战争概率统计:")
        print(f"和平概率 - 平均: {sum(data['peace_probs'])/len(data['peace_probs']):.4f}, "
              f"最小: {min(data['peace_probs']):.4f}, 最大: {max(data['peace_probs']):.4f}")
        print(f"有限冲突概率 - 平均: {sum(data['limited_conflict_probs'])/len(data['limited_conflict_probs']):.4f}, "
              f"最小: {min(data['limited_conflict_probs']):.4f}, 最大: {max(data['limited_conflict_probs']):.4f}")
        print(f"全面战争概率 - 平均: {sum(data['full_war_probs'])/len(data['full_war_probs']):.4f}, "
              f"最小: {min(data['full_war_probs']):.4f}, 最大: {max(data['full_war_probs']):.4f}")
    
    # 事件轨迹统计
    if data['event_trajectory_values']:
        print(f"\n事件轨迹统计:")
        print(f"平均值: {sum(data['event_trajectory_values'])/len(data['event_trajectory_values']):.4f}, "
              f"最小值: {min(data['event_trajectory_values']):.4f}, 最大值: {max(data['event_trajectory_values']):.4f}")
    
    # 国际紧张程度统计
    if data['international_tension_values']:
        print(f"\n国际紧张程度统计:")
        print(f"平均值: {sum(data['international_tension_values'])/len(data['international_tension_values']):.4f}, "
              f"最小值: {min(data['international_tension_values']):.4f}, 最大值: {max(data['international_tension_values']):.4f}")
    
    # 显示前几天的数据作为示例
    print(f"\n前5天数据示例:")
    for i in range(min(5, len(data['days']))):
        print(f"Day {data['days'][i]}: 和平={data['peace_probs'][i]:.3f}, "
              f"有限冲突={data['limited_conflict_probs'][i]:.3f}, "
              f"全面战争={data['full_war_probs'][i]:.3f}, "
              f"事件轨迹={data['event_trajectory_values'][i]:.3f}, "
              f"国际紧张={data['international_tension_values'][i]:.3f}")


def main():
    """主函数"""
    print("古巴导弹危机实验结果分析 - Drama-0928")
    print("=" * 60)
    print("基于新的全局变量：war_outcome_probabilities, event_trajectory_t, international_tension_t")
    print("")
    
    # 1. 加载数据
    print("1. 正在加载实验数据...")
    data = load_log_data()
    
    if not data:
        print("错误: 无法加载数据，请检查logs文件夹是否存在且包含有效的日志文件")
        return
    
    # 2. 打印统计信息
    print_data_statistics(data)
    
    # 3. 保存数据到CSV
    print("\n2. 正在保存数据到CSV文件...")
    csv_file = save_data_to_csv(data)
    
    # 4. 生成图表
    print("\n3. 正在生成分析图表...")
    try:
        plot_files = create_analysis_plots(data)
        if plot_files:
            print(f"图表生成成功")
    except ImportError:
        print("警告: 无法生成图表，因为缺少matplotlib模块")
        print("请运行: pip install matplotlib")
    except Exception as e:
        print(f"生成图表时出错: {e}")
    
    # 5. 分析对话数据
    print("\n4. 正在分析对话数据...")
    try:
        dialogue_analysis = analyze_dialogue_data()
        if dialogue_analysis:
            # 检查是否启用翻译功能（暂时禁用以避免网络问题）
            enable_translation = True  # 暂时禁用翻译功能
            if enable_translation:
                print("✅ 将尝试翻译非中文内容")
            else:
                print("⚠️  跳过翻译功能，保持原文（避免网络超时）")
            
            report_file = generate_dialogue_report(dialogue_analysis, enable_translation)
            if report_file:
                print(f"对话分析报告生成成功")
        else:
            print("警告: 无法分析对话数据")
    except Exception as e:
        print(f"对话分析时出错: {e}")
    
    print("\n" + "=" * 60)
    print("🎉 分析完成!")
    print("生成的文件:")
    if csv_file:
        print(f"  📊 CSV数据文件: {os.path.basename(csv_file)}")
    print(f"  📈 分析图表: logs_statistic/experiment_analysis.png")
    print(f"  📈 综合趋势图: logs_statistic/comprehensive_trend_analysis.png")
    print(f"  📝 对话分析报告: logs_statistic/dialogue_analysis_report.md")
    print("")
    print("所有文件保存在 logs_statistic/ 文件夹中")


if __name__ == '__main__':
    main()
