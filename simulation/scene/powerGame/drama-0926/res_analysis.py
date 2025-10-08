import json
import os
import glob
from datetime import datetime
import matplotlib
import matplotlib.pyplot as plt
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']  # 支持中文显示
matplotlib.rcParams['axes.unicode_minus'] = False  # 正常显示负号


def load_log_data():
    """读取drama-0926/logs文件夹下的所有日志文件并填充数据到数组中"""
    # 初始化数组
    P_peace = []
    P_limited = []
    P_conventional = []
    P_nuclear = []
    escalation_index = []
    bilateral_tension_next = []
    systemic_tension_index = []

    # 获取logs文件夹路径
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')

    # 获取所有day_XX_record.json文件，按day排序
    day_files = glob.glob(os.path.join(logs_dir, 'day_*_record.json'))
    day_files.sort(key=lambda x: int(os.path.basename(x).split('_')[1]))

    print(f"找到 {len(day_files)} 个日志文件")

    # 遍历每个日志文件
    for file_path in day_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 提取global_variables中的数据
            if 'global_variables' in data:
                global_vars = data['global_variables']

                # 提取战争事件结果概率（4个值）
                if 'war_event_outcome_probabilities' in global_vars:
                    probs = global_vars['war_event_outcome_probabilities']
                    if len(probs) >= 4:
                        P_peace.append(probs[0])
                        P_limited.append(probs[1])
                        P_conventional.append(probs[2])
                        P_nuclear.append(probs[3])

                # 提取其他指标
                if 'escalation_index' in global_vars:
                    escalation_index.append(global_vars['escalation_index'])

                if 'bilateral_tension_next' in global_vars:
                    bilateral_tension_next.append(global_vars['bilateral_tension_next'])

                if 'systemic_tension_index' in global_vars:
                    systemic_tension_index.append(global_vars['systemic_tension_index'])

                print(f"已处理文件: {os.path.basename(file_path)} (Day {data.get('day', 'Unknown')})")

        except Exception as e:
            print(f"处理文件 {file_path} 时出错: {e}")

    return P_peace, P_limited, P_conventional, P_nuclear, escalation_index, bilateral_tension_next, systemic_tension_index


def analyze_dialogue_data():
    """分析对话信息，包括特殊事件、演讲内容和对话"""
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
                    'us_length': len(speeches.get('US', '')),
                    'ussr_length': len(speeches.get('USSR', ''))
                }
                
                # 统计演讲数据
                if speeches.get('US'):
                    dialogue_analysis['speech_statistics']['us_speeches'].append({
                        'day': day,
                        'length': len(speeches.get('US', '')),
                        'content': speeches.get('US', '')
                    })
                
                if speeches.get('USSR'):
                    dialogue_analysis['speech_statistics']['ussr_speeches'].append({
                        'day': day,
                        'length': len(speeches.get('USSR', '')),
                        'content': speeches.get('USSR', '')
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


def generate_dialogue_report(dialogue_analysis):
    """生成对话分析报告并保存到MD文件"""
    report_lines = []
    
    # 报告标题
    report_lines.append("# 古巴导弹危机实验对话分析报告")
    report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("")
    
    # 特殊事件统计
    report_lines.append("## 特殊事件统计")
    report_lines.append("")
    special_events = dialogue_analysis['special_events']
    if special_events:
        report_lines.append(f"**总计特殊事件**: {len(special_events)} 个")
        report_lines.append("")
        for day, event_info in special_events.items():
            report_lines.append(f"### Day {day} ({event_info['date']})")
            report_lines.append(f"**事件**: {event_info['event']}")
            report_lines.append("")
    else:
        report_lines.append("无特殊事件记录")
        report_lines.append("")
    
    # 演讲内容统计
    report_lines.append("## 演讲内容统计")
    report_lines.append("")
    daily_speeches = dialogue_analysis['daily_speeches']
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
        report_lines.append(f"**苏联演讲统计**:")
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
    
    for day in sorted(daily_speeches.keys()):
        day_data = daily_speeches[day]
        report_lines.append(f"### Day {day} ({day_data['date']})")
        report_lines.append("")
        
        # 特殊事件
        if day in special_events:
            report_lines.append(f"**特殊事件**: {special_events[day]}")
            report_lines.append("")
        
        # 演讲内容
        if day_data['us_speech']:
            report_lines.append("#### 美国演讲")
            report_lines.append(f"*字数: {day_data['us_length']} 字*")
            report_lines.append("")
            report_lines.append(f"> {day_data['us_speech']}")
            report_lines.append("")
        
        if day_data['ussr_speech']:
            report_lines.append("#### 苏联演讲")
            report_lines.append(f"*字数: {day_data['ussr_length']} 字*")
            report_lines.append("")
            report_lines.append(f"> {day_data['ussr_speech']}")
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
                    report_lines.append(f"- 消息: {comm.get('message', '')}")
                    if comm.get('response'):
                        report_lines.append(f"- 回复: {comm.get('response', '')}")
                    report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("")
    
    # 保存报告
    report_content = "\n".join(report_lines)
    report_filename = 'logs_statistic/dialogue_analysis_report.md'
    
    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"对话分析报告已保存到 {report_filename}")
    return report_filename


def create_plots(P_peace, P_limited, P_conventional, P_nuclear, escalation_index, bilateral_tension_next, systemic_tension_index):
    """为每个统计数据生成折线图"""
    if not P_peace:
        print("没有数据可以绘图")
        return
    
    # 创建日期列表
    days = list(range(16, 16 + len(P_peace)))
    
    # 创建2x4的子图布局
    fig, axes = plt.subplots(2, 4, figsize=(16, 10))
    fig.suptitle('古巴导弹危机实验数据分析', fontsize=16, fontweight='bold')
    
    # 计算每个数据系列的范围，用于设置合适的y轴范围
    def get_optimal_range(data, margin=0.05):
        """计算数据的最优显示范围，添加5%的边距"""
        min_val = min(data)
        max_val = max(data)
        range_val = max_val - min_val
        margin_val = range_val * margin
        return max(0, min_val - margin_val), min(1, max_val + margin_val)
    
    # 战争概率相关图表
    axes[0, 0].plot(days, P_peace, 'b-o', linewidth=2, markersize=6)
    axes[0, 0].set_title('和平概率 (P_peace)', fontsize=12)
    axes[0, 0].set_xlabel('天数')
    axes[0, 0].set_ylabel('概率')
    axes[0, 0].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(P_peace)
    axes[0, 0].set_ylim(y_min, y_max)
    
    axes[0, 1].plot(days, P_limited, 'g-o', linewidth=2, markersize=6)
    axes[0, 1].set_title('有限战争概率 (P_limited)', fontsize=12)
    axes[0, 1].set_xlabel('天数')
    axes[0, 1].set_ylabel('概率')
    axes[0, 1].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(P_limited)
    axes[0, 1].set_ylim(y_min, y_max)
    
    axes[0, 2].plot(days, P_conventional, 'orange', marker='o', linewidth=2, markersize=6)
    axes[0, 2].set_title('常规战争概率 (P_conventional)', fontsize=12)
    axes[0, 2].set_xlabel('天数')
    axes[0, 2].set_ylabel('概率')
    axes[0, 2].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(P_conventional)
    axes[0, 2].set_ylim(y_min, y_max)
    
    axes[0, 3].plot(days, P_nuclear, 'r-o', linewidth=2, markersize=6)
    axes[0, 3].set_title('核战争概率 (P_nuclear)', fontsize=12)
    axes[0, 3].set_xlabel('天数')
    axes[0, 3].set_ylabel('概率')
    axes[0, 3].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(P_nuclear)
    axes[0, 3].set_ylim(y_min, y_max)
    
    # 紧张度相关图表
    axes[1, 0].plot(days, escalation_index, 'purple', marker='o', linewidth=2, markersize=6)
    axes[1, 0].set_title('升级指数 (escalation_index)', fontsize=12)
    axes[1, 0].set_xlabel('天数')
    axes[1, 0].set_ylabel('指数')
    axes[1, 0].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(escalation_index)
    axes[1, 0].set_ylim(y_min, y_max)
    
    axes[1, 1].plot(days, bilateral_tension_next, 'brown', marker='o', linewidth=2, markersize=6)
    axes[1, 1].set_title('双边紧张度 (bilateral_tension_next)', fontsize=12)
    axes[1, 1].set_xlabel('天数')
    axes[1, 1].set_ylabel('紧张度')
    axes[1, 1].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(bilateral_tension_next)
    axes[1, 1].set_ylim(y_min, y_max)
    
    axes[1, 2].plot(days, systemic_tension_index, 'teal', marker='o', linewidth=2, markersize=6)
    axes[1, 2].set_title('系统性紧张指数 (systemic_tension_index)', fontsize=12)
    axes[1, 2].set_xlabel('天数')
    axes[1, 2].set_ylabel('指数')
    axes[1, 2].grid(True, alpha=0.3)
    y_min, y_max = get_optimal_range(systemic_tension_index)
    axes[1, 2].set_ylim(y_min, y_max)
    
    # 综合对比图
    axes[1, 3].plot(days, P_peace, 'b-o', label='和平概率', linewidth=2, markersize=4)
    axes[1, 3].plot(days, P_limited, 'g-o', label='有限战争概率', linewidth=2, markersize=4)
    axes[1, 3].plot(days, P_conventional, 'orange', marker='o', label='常规战争概率', linewidth=2, markersize=4)
    axes[1, 3].plot(days, P_nuclear, 'r-o', label='核战争概率', linewidth=2, markersize=4)
    axes[1, 3].set_title('战争概率对比', fontsize=12)
    axes[1, 3].set_xlabel('天数')
    axes[1, 3].set_ylabel('概率')
    axes[1, 3].legend(fontsize=8)
    axes[1, 3].grid(True, alpha=0.3)
    # 综合对比图使用所有概率数据的整体范围
    all_probs = P_peace + P_limited + P_conventional + P_nuclear
    y_min, y_max = get_optimal_range(all_probs)
    axes[1, 3].set_ylim(y_min, y_max)
    
    plt.tight_layout()
    
    # 保存图片
    plt.savefig('./logs/experiment_analysis.png', dpi=300, bbox_inches='tight')
    print("图表已保存到 ./logs/experiment_analysis.png")
    plt.show()
    
    # 创建单独的紧张度对比图
    plt.figure(figsize=(12, 6))
    plt.plot(days, escalation_index, 'purple', marker='o', linewidth=3, markersize=6, label='升级指数')
    plt.plot(days, bilateral_tension_next, 'brown', marker='s', linewidth=3, markersize=6, label='双边紧张度')
    plt.plot(days, systemic_tension_index, 'teal', marker='^', linewidth=3, markersize=6, label='系统性紧张指数')
    plt.title('紧张度指标对比分析', fontsize=14, fontweight='bold')
    plt.xlabel('天数', fontsize=12)
    plt.ylabel('指数值', fontsize=12)
    plt.legend(fontsize=12)
    plt.grid(True, alpha=0.3)
    # 使用所有紧张度数据的整体范围
    all_tension = escalation_index + bilateral_tension_next + systemic_tension_index
    y_min, y_max = get_optimal_range(all_tension)
    plt.ylim(y_min, y_max)
    plt.tight_layout()
    
    # 保存紧张度对比图
    plt.savefig('./logs/tension_analysis.png', dpi=300, bbox_inches='tight')
    print("紧张度对比图已保存到 ./logs/tension_analysis.png")
    plt.show()


if __name__ == '__main__':
    # 加载数据
    P_peace, P_limited, P_conventional, P_nuclear, escalation_index, bilateral_tension_next, systemic_tension_index = load_log_data()

    # 打印统计信息
    print(f"\n数据统计:")
    print(f"P_peace: {len(P_peace)} 个数据点")
    print(f"P_limited: {len(P_limited)} 个数据点")
    print(f"P_conventional: {len(P_conventional)} 个数据点")
    print(f"P_nuclear: {len(P_nuclear)} 个数据点")
    print(f"escalation_index: {len(escalation_index)} 个数据点")
    print(f"bilateral_tension_next: {len(bilateral_tension_next)} 个数据点")
    print(f"systemic_tension_index: {len(systemic_tension_index)} 个数据点")

    # 打印前几个数据点作为示例
    if P_peace:
        print(f"\n前5个P_peace值: {P_peace[:5]}")
        print(f"前5个escalation_index值: {escalation_index[:5]}")
        print(f"前5个bilateral_tension_next值: {bilateral_tension_next[:5]}")
        print(f"前5个systemic_tension_index值: {systemic_tension_index[:5]}")

        # 计算统计信息
        print(f"\n详细统计信息:")
        print \
            (f"P_peace - 平均值: {sum(P_peace) / len(P_peace):.6f}, 最小值: {min(P_peace):.6f}, 最大值: {max(P_peace):.6f}")
        print \
            (f"P_limited - 平均值: {sum(P_limited) / len(P_limited):.6f}, 最小值: {min(P_limited):.6f}, 最大值: {max(P_limited):.6f}")
        print \
            (f"P_conventional - 平均值: {sum(P_conventional) / len(P_conventional):.6f}, 最小值: {min(P_conventional):.6f}, 最大值: {max(P_conventional):.6f}")
        print \
            (f"P_nuclear - 平均值: {sum(P_nuclear) / len(P_nuclear):.6f}, 最小值: {min(P_nuclear):.6f}, 最大值: {max(P_nuclear):.6f}")
        print \
            (f"escalation_index - 平均值: {sum(escalation_index) / len(escalation_index):.6f}, 最小值: {min(escalation_index):.6f}, 最大值: {max(escalation_index):.6f}")
        print \
            (f"bilateral_tension_next - 平均值: {sum(bilateral_tension_next) / len(bilateral_tension_next):.6f}, 最小值: {min(bilateral_tension_next):.6f}, 最大值: {max(bilateral_tension_next):.6f}")
        print \
            (f"systemic_tension_index - 平均值: {sum(systemic_tension_index) / len(systemic_tension_index):.6f}, 最小值: {min(systemic_tension_index):.6f}, 最大值: {max(systemic_tension_index):.6f}")

        # 保存数据到CSV文件
        try:
            import csv

            csv_filename = 'logs_statistic/experiment_data.csv'
            with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['Day', 'P_peace', 'P_limited', 'P_conventional', 'P_nuclear',
                                 'escalation_index', 'bilateral_tension_next', 'systemic_tension_index'])
                for i in range(len(P_peace)):
                    writer.writerow([i + 16, P_peace[i], P_limited[i], P_conventional[i], P_nuclear[i],
                                     escalation_index[i], bilateral_tension_next[i], systemic_tension_index[i]])
            print(f"\n数据已保存到 {csv_filename} 文件中")
        except ImportError:
            print("\n注意: 无法保存CSV文件，因为缺少csv模块")
        except Exception as e:
            print(f"\n保存CSV文件时出错: {e}")
    
    # 生成图表
    print("\n正在生成图表...")
    try:
        create_plots(P_peace, P_limited, P_conventional, P_nuclear, escalation_index, bilateral_tension_next, systemic_tension_index)
    except ImportError:
        print("注意: 无法生成图表，因为缺少matplotlib模块")
        print("请运行: pip install matplotlib")
    except Exception as e:
        print(f"生成图表时出错: {e}")
    
    # 分析对话数据
    print("\n正在分析对话数据...")
    try:
        dialogue_analysis = analyze_dialogue_data()
        report_file = generate_dialogue_report(dialogue_analysis)
        print(f"对话分析完成，报告已保存到: {report_file}")
    except Exception as e:
        print(f"对话分析时出错: {e}")
