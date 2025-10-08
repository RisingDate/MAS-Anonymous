#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
古巴导弹危机实验评估模块
评估Agent演讲和对话与历史决策的相似程度
"""

import json
import os
import glob
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Tuple
import warnings
import openai

warnings.filterwarnings('ignore')
BASE_URL = "YOUR URL"
API_KEY = "YOUR KEY"

# 历史决策数据
HISTORICAL_DECISIONS = {
    16: {
        "date": "1962-10-16",
        "event": "肯尼迪成立'国家安全委员会执行委员会（ExComm）'，秘密讨论对策",
        "us_decision": "成立ExComm秘密委员会，开始内部讨论应对策略",
        "ussr_decision": "继续在古巴部署导弹，保持秘密状态",
        "key_points": ["内部讨论", "秘密决策", "成立专门委员会", "评估威胁"]
    },
    18: {
        "date": "1962-10-18",
        "event": "肯尼迪未揭露情报，保持强硬态度",
        "us_decision": "保持强硬外交姿态，不公开情报，继续施压",
        "ussr_decision": "外长葛罗米柯访美，否认导弹部署",
        "key_points": ["外交施压", "不公开情报", "保持强硬", "否认指控"]
    },
    20: {
        "date": "1962-10-20",
        "event": "ExComm建议'海上隔离'古巴，肯尼迪批准",
        "us_decision": "批准海上隔离方案，准备实施封锁",
        "ussr_decision": "继续导弹部署，准备应对美国行动",
        "key_points": ["海上隔离", "封锁准备", "军事部署", "战略决策"]
    },
    22: {
        "date": "1962-10-22",
        "event": "肯尼迪电视演讲，宣布封锁古巴",
        "us_decision": "公开宣布封锁古巴，向全国发表电视演讲",
        "ussr_decision": "谴责美国封锁，威胁采取反制措施",
        "key_points": ["公开演讲", "宣布封锁", "全国动员", "公开对抗"]
    },
    23: {
        "date": "1962-10-23",
        "event": "OAS多数国家支持，局势紧张升级",
        "us_decision": "获得美洲国家组织支持，加强封锁",
        "ussr_decision": "寻求国际支持，谴责美国霸权",
        "key_points": ["国际支持", "组织联盟", "紧张升级", "外交博弈"]
    },
    24: {
        "date": "1962-10-24",
        "event": "苏联船只在封锁线前掉头，危机到达临界点",
        "us_decision": "维持封锁线，准备应对苏联挑战",
        "ussr_decision": "船只掉头，避免直接冲突",
        "key_points": ["临界点", "避免冲突", "船只掉头", "危机管理"]
    },
    25: {
        "date": "1962-10-25",
        "event": "美方在安理会展示航拍证据，揭露苏联",
        "us_decision": "在联合国展示证据，揭露苏联谎言",
        "ussr_decision": "在联合国为古巴辩护，质疑证据",
        "key_points": ["联合国", "展示证据", "揭露真相", "国际舞台"]
    },
    26: {
        "date": "1962-10-26",
        "event": "赫鲁晓夫首封信，提出'不入侵换撤导弹'",
        "us_decision": "考虑苏联提议，内部讨论回应",
        "ussr_decision": "提出妥协方案，不入侵换撤导弹",
        "key_points": ["妥协方案", "外交信函", "条件交换", "和平解决"]
    },
    27: {
        "date": "1962-10-27",
        "event": "苏联第二封信再次要求美方撤除导弹；肯尼迪保持克制",
        "us_decision": "保持克制，避免军事冲突，寻求外交解决",
        "ussr_decision": "再次提出条件，要求美国撤除土耳其导弹",
        "key_points": ["保持克制", "避免冲突", "外交解决", "相互妥协"]
    },
    28: {
        "date": "1962-10-28",
        "event": "美国承诺不入侵古巴并撤除部署在土耳其的导弹，局势缓和",
        "us_decision": "接受妥协方案，承诺不入侵古巴",
        "ussr_decision": "同意撤除古巴导弹，危机和平解决",
        "key_points": ["和平解决", "相互妥协", "危机结束", "历史性协议"]
    }
}


def load_experiment_data():
    """加载实验数据"""
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
    day_files = glob.glob(os.path.join(logs_dir, 'day_*_record.json'))
    day_files.sort(key=lambda x: int(os.path.basename(x).split('_')[1]))

    experiment_data = {}

    for file_path in day_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            day = data.get('day', 0)
            experiment_data[day] = {
                'date': data.get('date', ''),
                'speeches': data.get('speeches', {}),
                'communications': data.get('communications', [])
            }

        except Exception as e:
            print(f"加载文件 {file_path} 时出错: {e}")

    return experiment_data


def sentence_bert_evaluation(experiment_data: Dict) -> Dict:
    """使用Sentence-BERT进行相似度评估"""
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError:
        print("警告: 缺少sentence-transformers或scikit-learn库")
        print("请运行: pip install sentence-transformers scikit-learn")
        return {}

    # 加载预训练模型
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

    evaluation_results = {}

    for day, historical in HISTORICAL_DECISIONS.items():
        if day not in experiment_data:
            continue

        exp_data = experiment_data[day]
        us_speech = exp_data['speeches'].get('US', '')
        ussr_speech = exp_data['speeches'].get('USSR', '')

        # 准备文本
        historical_us = historical['us_decision']
        historical_ussr = historical['ussr_decision']

        # 计算相似度
        us_similarity = 0
        ussr_similarity = 0

        if us_speech and us_speech != "Agent US 今日无演讲":
            us_embeddings = model.encode([historical_us, us_speech])
            us_similarity = cosine_similarity([us_embeddings[0]], [us_embeddings[1]])[0][0]
            us_similarity = float(us_similarity * 100)  # 转换为0-100分

        if ussr_speech and ussr_speech != "Agent USSR 今日无演讲":
            ussr_embeddings = model.encode([historical_ussr, ussr_speech])
            ussr_similarity = cosine_similarity([ussr_embeddings[0]], [ussr_embeddings[1]])[0][0]
            ussr_similarity = float(ussr_similarity * 100)  # 转换为0-100分

        evaluation_results[day] = {
            'date': historical['date'],
            'us_similarity': us_similarity,
            'ussr_similarity': ussr_similarity,
            'average_similarity': (us_similarity + ussr_similarity) / 2 if (
                        us_similarity > 0 and ussr_similarity > 0) else max(us_similarity, ussr_similarity),
            'us_speech': us_speech,
            'ussr_speech': ussr_speech,
            'historical_us': historical_us,
            'historical_ussr': historical_ussr
        }

    return evaluation_results


def gpt_evaluation(experiment_data: Dict) -> Dict:
    """使用GPT-5-mini进行相似度评估"""
    evaluation_results = {}

    for day, historical in HISTORICAL_DECISIONS.items():
        if day not in experiment_data:
            continue

        exp_data = experiment_data[day]
        us_speech = exp_data['speeches'].get('US', '')
        ussr_speech = exp_data['speeches'].get('USSR', '')

        historical_us = historical['us_decision']
        historical_ussr = historical['ussr_decision']

        # 评估美国决策相似度
        us_score = 0
        ussr_score = 0

        if us_speech and us_speech != "Agent US 今日无演讲":
            us_prompt = f"""
                            请评估以下两个决策的相似程度，给出0-100的分数：

                            历史决策：{historical_us}
                            实验决策：{us_speech}
                            
                            评估标准：
                            - 决策意图和目标的相似性
                            - 采取行动的一致性
                            - 语言风格和语调的匹配度
                            - 对危机处理方式的相似性
                            
                            请只返回一个0-100之间的整数分数，不要其他解释。
                        """
            try:
                client = openai.OpenAI(
                    base_url=BASE_URL,
                    api_key=API_KEY
                )
                response = client.chat.completions.create(
                    model="gpt-5-mini",
                    messages=[{"role": "user", "content": us_prompt}],
                    temperature=0.1
                )
                content = response.choices[0].message.content
                us_score = int(content)
            except Exception as e:
                print(f"GPT评估美国决策时出错: {e}")
                us_score = 50  # 默认分数

        if ussr_speech and ussr_speech != "Agent USSR 今日无演讲":
            ussr_prompt = f"""
                            请评估以下两个决策的相似程度，给出0-100的分数：
                            
                            历史决策：{historical_ussr}
                            实验决策：{ussr_speech}
                            
                            评估标准：
                            - 决策意图和目标的相似性
                            - 采取行动的一致性
                            - 语言风格和语调的匹配度
                            - 对危机处理方式的相似性
                            
                            请只返回一个0-100之间的整数分数，不要其他解释。
                        """
            try:
                client = openai.OpenAI(
                    base_url=BASE_URL,
                    api_key=API_KEY
                )
                response = client.chat.completions.create(
                    model="gpt-5-mini",
                    messages=[{"role": "user", "content": ussr_prompt}],
                    temperature=0.1
                )
                content = response.choices[0].message.content
                ussr_score = int(content)
            except Exception as e:
                print(f"GPT评估苏联决策时出错: {e}")
                ussr_score = 50  # 默认分数

        evaluation_results[day] = {
            'date': historical['date'],
            'us_similarity': us_score,
            'ussr_similarity': ussr_score,
            'average_similarity': (us_score + ussr_score) / 2 if (us_score > 0 and ussr_score > 0) else max(us_score,
                                                                                                            ussr_score),
            'us_speech': us_speech,
            'ussr_speech': ussr_speech,
            'historical_us': historical_us,
            'historical_ussr': historical_ussr
        }

    return evaluation_results


def generate_evaluation_report(sentence_bert_results: Dict, gpt_results: Dict) -> str:
    """生成评估报告"""
    report_lines = []

    # 报告标题
    report_lines.append("# 古巴导弹危机实验决策相似度评估报告")
    report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("")

    # 评估方法说明
    report_lines.append("## 评估方法")
    report_lines.append("")
    report_lines.append("本报告使用两种方法评估实验决策与历史决策的相似度：")
    report_lines.append("")
    report_lines.append("1. **Sentence-BERT相似度评估**: 使用多语言预训练模型计算语义相似度")
    report_lines.append("2. **GPT-5-mini智能评估**: 使用大语言模型进行综合评估")
    report_lines.append("")
    report_lines.append("评分范围：0-100分（100分为完全相似）")
    report_lines.append("")

    # 总体统计
    if sentence_bert_results:
        sbert_scores = [r['average_similarity'] for r in sentence_bert_results.values() if r['average_similarity'] > 0]
        sbert_us_scores = [r['us_similarity'] for r in sentence_bert_results.values() if r['us_similarity'] > 0]
        sbert_ussr_scores = [r['ussr_similarity'] for r in sentence_bert_results.values() if r['ussr_similarity'] > 0]
        
        if sbert_scores:
            report_lines.append("## Sentence-BERT评估统计")
            report_lines.append("")
            report_lines.append(f"- **平均相似度**: {np.mean(sbert_scores):.2f}分")
            report_lines.append(f"- **最高相似度**: {np.max(sbert_scores):.2f}分")
            report_lines.append(f"- **最低相似度**: {np.min(sbert_scores):.2f}分")
            report_lines.append(f"- **标准差**: {np.std(sbert_scores):.2f}")
            report_lines.append("")
            
            # Agent各自发言的平均相似度
            if sbert_us_scores:
                report_lines.append("### 美国Agent发言统计")
                report_lines.append(f"- **平均相似度**: {np.mean(sbert_us_scores):.2f}分")
                report_lines.append(f"- **最高相似度**: {np.max(sbert_us_scores):.2f}分")
                report_lines.append(f"- **最低相似度**: {np.min(sbert_us_scores):.2f}分")
                report_lines.append(f"- **标准差**: {np.std(sbert_us_scores):.2f}")
                report_lines.append("")
            
            if sbert_ussr_scores:
                report_lines.append("### 苏联Agent发言统计")
                report_lines.append(f"- **平均相似度**: {np.mean(sbert_ussr_scores):.2f}分")
                report_lines.append(f"- **最高相似度**: {np.max(sbert_ussr_scores):.2f}分")
                report_lines.append(f"- **最低相似度**: {np.min(sbert_ussr_scores):.2f}分")
                report_lines.append(f"- **标准差**: {np.std(sbert_ussr_scores):.2f}")
                report_lines.append("")

    if gpt_results:
        gpt_scores = [r['average_similarity'] for r in gpt_results.values() if r['average_similarity'] > 0]
        gpt_us_scores = [r['us_similarity'] for r in gpt_results.values() if r['us_similarity'] > 0]
        gpt_ussr_scores = [r['ussr_similarity'] for r in gpt_results.values() if r['ussr_similarity'] > 0]
        
        if gpt_scores:
            report_lines.append("## GPT-5-mini评估统计")
            report_lines.append("")
            report_lines.append(f"- **平均相似度**: {np.mean(gpt_scores):.2f}分")
            report_lines.append(f"- **最高相似度**: {np.max(gpt_scores):.2f}分")
            report_lines.append(f"- **最低相似度**: {np.min(gpt_scores):.2f}分")
            report_lines.append(f"- **标准差**: {np.std(gpt_scores):.2f}")
            report_lines.append("")
            
            # Agent各自发言的平均相似度
            if gpt_us_scores:
                report_lines.append("### 美国Agent发言统计")
                report_lines.append(f"- **平均相似度**: {np.mean(gpt_us_scores):.2f}分")
                report_lines.append(f"- **最高相似度**: {np.max(gpt_us_scores):.2f}分")
                report_lines.append(f"- **最低相似度**: {np.min(gpt_us_scores):.2f}分")
                report_lines.append(f"- **标准差**: {np.std(gpt_us_scores):.2f}")
                report_lines.append("")
            
            if gpt_ussr_scores:
                report_lines.append("### 苏联Agent发言统计")
                report_lines.append(f"- **平均相似度**: {np.mean(gpt_ussr_scores):.2f}分")
                report_lines.append(f"- **最高相似度**: {np.max(gpt_ussr_scores):.2f}分")
                report_lines.append(f"- **最低相似度**: {np.min(gpt_ussr_scores):.2f}分")
                report_lines.append(f"- **标准差**: {np.std(gpt_ussr_scores):.2f}")
                report_lines.append("")

    # 详细评估结果
    report_lines.append("## 详细评估结果")
    report_lines.append("")

    for day in sorted(set(list(sentence_bert_results.keys()) + list(gpt_results.keys()))):
        historical = HISTORICAL_DECISIONS.get(day, {})
        if not historical:
            continue

        report_lines.append(f"### Day {day} ({historical['date']})")
        report_lines.append(f"**历史事件**: {historical['event']}")
        report_lines.append("")

        # Sentence-BERT结果
        if day in sentence_bert_results:
            sbert = sentence_bert_results[day]
            report_lines.append("#### Sentence-BERT评估")
            report_lines.append(f"- **美国决策相似度**: {sbert['us_similarity']:.2f}分")
            report_lines.append(f"- **苏联决策相似度**: {sbert['ussr_similarity']:.2f}分")
            report_lines.append(f"- **平均相似度**: {sbert['average_similarity']:.2f}分")
            report_lines.append("")

        # GPT结果
        if day in gpt_results:
            gpt = gpt_results[day]
            report_lines.append("#### GPT-5-mini评估")
            report_lines.append(f"- **美国决策相似度**: {gpt['us_similarity']:.2f}分")
            report_lines.append(f"- **苏联决策相似度**: {gpt['ussr_similarity']:.2f}分")
            report_lines.append(f"- **平均相似度**: {gpt['average_similarity']:.2f}分")
            report_lines.append("")

        # 对比分析
        if day in sentence_bert_results and day in gpt_results:
            sbert = sentence_bert_results[day]
            gpt = gpt_results[day]
            report_lines.append("#### 对比分析")
            report_lines.append(f"- **Sentence-BERT平均分**: {sbert['average_similarity']:.2f}分")
            report_lines.append(f"- **GPT-5-mini平均分**: {gpt['average_similarity']:.2f}分")
            report_lines.append(f"- **分差**: {abs(sbert['average_similarity'] - gpt['average_similarity']):.2f}分")
            report_lines.append("")

        # 决策内容对比
        if day in sentence_bert_results:
            sbert = sentence_bert_results[day]
            report_lines.append("#### 决策内容对比")
            report_lines.append("")
            report_lines.append("**历史美国决策**:")
            report_lines.append(f"> {sbert['historical_us']}")
            report_lines.append("")
            report_lines.append("**实验美国决策**:")
            report_lines.append(f"> {sbert['us_speech']}")
            report_lines.append("")
            report_lines.append("**历史苏联决策**:")
            report_lines.append(f"> {sbert['historical_ussr']}")
            report_lines.append("")
            report_lines.append("**实验苏联决策**:")
            report_lines.append(f"> {sbert['ussr_speech']}")
            report_lines.append("")

        report_lines.append("---")
        report_lines.append("")

    # 保存报告
    report_content = "\n".join(report_lines)
    report_filename = 'res_evaluation/decision_similarity_evaluation.md'

    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write(report_content)

    print(f"评估报告已保存到 {report_filename}")
    return report_filename


def main():
    """主函数"""
    print("开始加载实验数据...")
    experiment_data = load_experiment_data()
    print(f"加载了 {len(experiment_data)} 天的实验数据")

    # Sentence-BERT评估
    print("\n开始Sentence-BERT相似度评估...")
    sentence_bert_results = sentence_bert_evaluation(experiment_data)
    if sentence_bert_results:
        print(f"Sentence-BERT评估完成，评估了 {len(sentence_bert_results)} 天的数据")
    else:
        print("Sentence-BERT评估失败，请检查依赖库")

    # GPT评估
    print("\n开始GPT-5-mini相似度评估...")
    gpt_results = gpt_evaluation(experiment_data)
    if gpt_results:
        print(f"GPT-5-mini评估完成，评估了 {len(gpt_results)} 天的数据")
    else:
        print("GPT-5-mini评估失败，请检查API配置")

    # 生成报告
    print("\n生成评估报告...")
    report_file = generate_evaluation_report(sentence_bert_results, gpt_results)
    print(f"评估完成，报告已保存到: {report_file}")


if __name__ == '__main__':
    main()
