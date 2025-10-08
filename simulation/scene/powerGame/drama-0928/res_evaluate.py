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
import re
from datetime import datetime
from typing import Dict, List, Any, Tuple
import warnings
import openai
import time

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
    使用GPT-5-mini API将文本翻译为中文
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
            client = openai.OpenAI(
                base_url=BASE_URL,
                api_key=API_KEY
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
            
        except Exception as e:
            print(f"翻译请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
                continue
    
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


def load_experiment_data(enable_translation=True):
    """加载实验数据，并检测翻译英文内容"""
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
    day_files = glob.glob(os.path.join(logs_dir, 'day_*_record.json'))
    day_files.sort(key=lambda x: int(os.path.basename(x).split('_')[1]))

    experiment_data = {}

    for file_path in day_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            day = data.get('day', 0)
            
            # 处理演讲数据
            speeches = data.get('speeches', {})
            processed_speeches = {}
            
            for agent, speech_content in speeches.items():
                if speech_content and isinstance(speech_content, str):
                    # 检测并翻译非中文内容
                    translated_speech = translate_agent_content(speech_content, enable_translation)
                    processed_speeches[agent] = translated_speech
                else:
                    processed_speeches[agent] = speech_content
            
            # 处理通信数据
            communications = data.get('communications', [])
            processed_communications = []
            
            for comm in communications:
                processed_comm = comm.copy()  # 创建副本避免修改原始数据
                
                # 翻译消息内容
                if 'message' in comm and comm['message']:
                    translated_message = translate_agent_content(comm['message'], enable_translation)
                    processed_comm['message'] = translated_message
                
                # 翻译回复内容
                if 'response' in comm and comm['response']:
                    if isinstance(comm['response'], str):
                        translated_response = translate_agent_content(comm['response'], enable_translation)
                        processed_comm['response'] = translated_response
                    elif isinstance(comm['response'], dict):
                        # 如果response是字典，递归处理其中的字符串值
                        for key, value in comm['response'].items():
                            if isinstance(value, str):
                                translated_value = translate_agent_content(value, enable_translation)
                                processed_comm['response'][key] = translated_value
                
                processed_communications.append(processed_comm)
            
            experiment_data[day] = {
                'date': data.get('date', ''),
                'speeches': processed_speeches,
                'communications': processed_communications
            }
            
            print(f"已处理文件: {os.path.basename(file_path)} (Day {day})")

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
        print("跳过Sentence-BERT评估，仅使用GPT-5-mini评估")
        return {}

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
    
    # 检查API配置
    if not API_KEY or API_KEY == "your-api-key":
        print("警告: 未配置有效的API Key，跳过GPT评估")
        return {}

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
                content = response.choices[0].message.content.strip()
                # 尝试提取数字
                try:
                    us_score = int(content)
                    if us_score < 0 or us_score > 100:
                        us_score = 50  # 默认分数
                except ValueError:
                    # 如果无法解析为整数，尝试提取数字
                    numbers = re.findall(r'\d+', content)
                    if numbers:
                        us_score = int(numbers[0])
                        if us_score > 100:
                            us_score = 50
                    else:
                        us_score = 50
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
                content = response.choices[0].message.content.strip()
                # 尝试提取数字
                try:
                    ussr_score = int(content)
                    if ussr_score < 0 or ussr_score > 100:
                        ussr_score = 50  # 默认分数
                except ValueError:
                    # 如果无法解析为整数，尝试提取数字
                    numbers = re.findall(r'\d+', content)
                    if numbers:
                        ussr_score = int(numbers[0])
                        if ussr_score > 100:
                            ussr_score = 50
                    else:
                        ussr_score = 50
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
    
    # 创建输出目录
    output_dir = os.path.join(os.path.dirname(__file__), 'res_evaluation')
    os.makedirs(output_dir, exist_ok=True)
    
    report_filename = os.path.join(output_dir, 'decision_similarity_evaluation.md')

    try:
        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write(report_content)
        print(f"评估报告已保存到 {report_filename}")
        return report_filename
    except Exception as e:
        print(f"保存评估报告时出错: {e}")
        return None


def main():
    """主函数"""
    print("开始加载实验数据...")
    print("注意: 将自动检测并翻译英文内容为中文")
    experiment_data = load_experiment_data(enable_translation=True)
    print(f"加载了 {len(experiment_data)} 天的实验数据")

    # Sentence-BERT评估
    print("\n开始Sentence-BERT相似度评估...")
    sentence_bert_results = sentence_bert_evaluation(experiment_data)
    if sentence_bert_results:
        print(f"Sentence-BERT评估完成，评估了 {len(sentence_bert_results)} 天的数据")
    else:
        print("跳过Sentence-BERT评估，继续使用GPT-5-mini评估")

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
