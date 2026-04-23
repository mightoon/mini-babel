from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import json
import re
from typing import Dict, Any, Optional
import logging
from dotenv import load_dotenv
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 加载环境变量 - 强制从当前目录加载
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path, override=True)

import os

app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')

# 应用根路径（用于子路径部署）
app.config['APPLICATION_ROOT'] = os.getenv('APPLICATION_ROOT', '/')

# 配置
class Config:
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    MODEL = os.getenv('MODEL', 'gpt-3.5-turbo')
    API_ENDPOINT = 'https://api.deepseek.com/chat/completions'

app.config.from_object(Config)

def detect_language(text: str) -> str:
    """
    检测输入文本的语言
    
    Args:
        text: 输入文本
        
    Returns:
        'chinese', 'english', 或 'unknown'
    """
    if not text or not text.strip():
        return 'unknown'
    
    # 移除空白字符
    text = text.strip()
    
    # 检测中文字符
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
    chinese_count = len(chinese_chars)
    
    # 检测英文字母
    english_chars = re.findall(r'[a-zA-Z]', text)
    english_count = len(english_chars)
    
    # 其他字符
    other_chars = re.findall(r'[^\u4e00-\u9fffa-zA-Z\s]', text)
    other_count = len(other_chars)
    
    # 简单的决策逻辑
    if chinese_count > english_count:
        return 'chinese'
    elif english_count > chinese_count:
        return 'english'
    elif chinese_count == 0 and english_count == 0:
        return 'unknown'
    else:
        # 混合语言，根据第一个字符判断
        first_char = text[0]
        if re.match(r'[\u4e00-\u9fff]', first_char):
            return 'chinese'
        else:
            return 'english'

def build_translation_prompt(text: str, source_lang: str) -> str:
    """
    构建翻译提示词
    
    Args:
        text: 要翻译的文本
        source_lang: 源语言 ('chinese' 或 'english')
        
    Returns:
        构建好的提示词
    """
    target_lang = '英文' if source_lang == 'chinese' else '中文'
    source_lang_name = '中文' if source_lang == 'chinese' else '英文'
    
    return f"""请将以下{source_lang_name}文本翻译成{target_lang}，并严格按照指定格式返回结果。

原文：{text}

请提供：
1. 主要翻译（简略，多个释义用逗号分隔）：例如输入"book"，输出"书，预定"
2. 2个例句（每个例句包含原文和翻译）

请严格按照以下JSON格式返回，不要包含其他内容：
{{
  "translation": "简略翻译结果",
  "examples": [
    {{
      "original": "第一个例句原文",
      "translated": "第一个例句翻译"
    }},
    {{
      "original": "第二个例句原文",
      "translated": "第二个例句翻译"
    }}
  ]
}}"""

async def call_openai_api(prompt: str) -> str:
    """
    调用OpenAI API进行翻译
    
    Args:
        prompt: 提示词
        
    Returns:
        API响应内容
    """
    import aiohttp
    import asyncio
    
    api_key = app.config['OPENAI_API_KEY']
    endpoint = app.config['API_ENDPOINT']
    model = app.config['MODEL']
    
    if not api_key or api_key == 'your-api-key-here':
        raise ValueError("未配置OpenAI API密钥，请设置OPENAI_API_KEY环境变量")
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}'
    }
    
    payload = {
        'model': model,
        'messages': [
            {
                'role': 'system',
                'content': '你是一个专业的翻译助手，请严格按照用户要求的格式返回JSON数据。'
            },
            {
                'role': 'user',
                'content': prompt
            }
        ],
        'temperature': 0.3,
        'max_tokens': 500
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                endpoint,
                headers=headers,
                json=payload,
                timeout=30
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"API请求失败: {response.status} - {error_text}")
                
                data = await response.json()
                return data['choices'][0]['message']['content']
    except Exception as e:
        logger.error(f"调用OpenAI API失败: {e}")
        raise

def get_mock_translation(text: str, source_lang: str) -> Dict[str, Any]:
    """
    获取模拟翻译数据（用于测试或无API密钥时）

    Args:
        text: 要翻译的文本
        source_lang: 源语言

    Returns:
        翻译结果字典
    """
    is_chinese = source_lang == 'chinese'
    text_lower = text.lower().strip()

    # 常见单词的翻译
    mock_data = {
        'chinese': {
            '书': {
                'translation': 'book, reserve',
                'examples': [
                    {'original': '我正在读一本有趣的书。', 'translated': 'I am reading an interesting book.'},
                    {'original': '我需要预定一张桌子。', 'translated': 'I need to book a table.'}
                ]
            },
            '苹果': {
                'translation': 'apple, Apple Inc.',
                'examples': [
                    {'original': '这个苹果很甜。', 'translated': 'This apple is very sweet.'},
                    {'original': '苹果公司发布了新产品。', 'translated': 'Apple Inc. released new products.'}
                ]
            },
            '时间': {
                'translation': 'time, hour',
                'examples': [
                    {'original': '现在是什么时间？', 'translated': 'What time is it now?'},
                    {'original': '我没有时间了。', 'translated': "I don't have time."}
                ]
            },
            '运行': {
                'translation': 'run, operate',
                'examples': [
                    {'original': '这个程序运行得很慢。', 'translated': 'This program runs very slowly.'},
                    {'original': '机器需要电力来运行。', 'translated': 'The machine needs electricity to operate.'}
                ]
            },
            '你好': {
                'translation': 'hello, hi',
                'examples': [
                    {'original': '你好，很高兴见到你。', 'translated': 'Hello, nice to meet you.'},
                    {'original': '你好，请问需要帮助吗？', 'translated': 'Hi, do you need any help?'}
                ]
            },
            '谢谢': {
                'translation': 'thank you, thanks',
                'examples': [
                    {'original': '谢谢你的帮助。', 'translated': 'Thank you for your help.'},
                    {'original': '非常感谢！', 'translated': 'Thanks a lot!'}
                ]
            },
            '喜欢': {
                'translation': 'like, love, enjoy',
                'examples': [
                    {'original': '我喜欢听音乐。', 'translated': 'I like listening to music.'},
                    {'original': '她喜欢这本书。', 'translated': 'She loves this book.'}
                ]
            },
            '工作': {
                'translation': 'work, job',
                'examples': [
                    {'original': '我有一份好工作。', 'translated': 'I have a good job.'},
                    {'original': '他正在努力工作。', 'translated': 'He is working hard.'}
                ]
            },
            '学习': {
                'translation': 'study, learn',
                'examples': [
                    {'original': '我要学习英语。', 'translated': 'I want to learn English.'},
                    {'original': '她在图书馆学习。', 'translated': 'She is studying in the library.'}
                ]
            },
            '朋友': {
                'translation': 'friend',
                'examples': [
                    {'original': '他是我的好朋友。', 'translated': 'He is my good friend.'},
                    {'original': '我和朋友们一起去公园。', 'translated': 'I go to the park with my friends.'}
                ]
            }
        },
        'english': {
            'book': {
                'translation': '书，预定',
                'examples': [
                    {'original': "I'm reading a fascinating book about history.", 'translated': '我正在读一本关于历史的迷人书籍。'},
                    {'original': 'You should book your tickets in advance.', 'translated': '你应该提前预定你的票。'}
                ]
            },
            'apple': {
                'translation': '苹果，苹果公司',
                'examples': [
                    {'original': 'I ate an apple for breakfast.', 'translated': '我早餐吃了一个苹果。'},
                    {'original': 'Apple is a leading technology company.', 'translated': '苹果是一家领先的科技公司。'}
                ]
            },
            'time': {
                'translation': '时间，计时',
                'examples': [
                    {'original': 'Time flies when you are having fun.', 'translated': '当你玩得开心时，时间飞逝。'},
                    {'original': 'Can you time how long it takes?', 'translated': '你能计时需要多长时间吗？'}
                ]
            },
            'run': {
                'translation': '跑，运行，经营',
                'examples': [
                    {'original': 'I run every morning to stay healthy.', 'translated': '我每天早上跑步以保持健康。'},
                    {'original': 'The software runs on multiple platforms.', 'translated': '这个软件在多个平台上运行。'}
                ]
            },
            'hello': {
                'translation': '你好，您好',
                'examples': [
                    {'original': 'Hello, how are you today?', 'translated': '你好，你今天怎么样？'},
                    {'original': 'Say hello to your parents for me.', 'translated': '代我向你父母问好。'}
                ]
            },
            'thank': {
                'translation': '感谢，谢谢',
                'examples': [
                    {'original': 'Thank you very much for your help.', 'translated': '非常感谢你的帮助。'},
                    {'original': 'I want to thank you for everything.', 'translated': '我想感谢你做的一切。'}
                ]
            },
            'like': {
                'translation': '喜欢，像',
                'examples': [
                    {'original': 'I like playing basketball.', 'translated': '我喜欢打篮球。'},
                    {'original': 'She looks like her mother.', 'translated': '她长得像她妈妈。'}
                ]
            },
            'work': {
                'translation': '工作，运作',
                'examples': [
                    {'original': 'I work at a software company.', 'translated': '我在一家软件公司工作。'},
                    {'original': 'This machine doesn\'t work.', 'translated': '这台机器不运转了。'}
                ]
            },
            'study': {
                'translation': '学习，研究',
                'examples': [
                    {'original': 'I need to study for my exam.', 'translated': '我需要为考试学习。'},
                    {'original': 'Scientists study the stars.', 'translated': '科学家研究星星。'}
                ]
            },
            'friend': {
                'translation': '朋友',
                'examples': [
                    {'original': 'He is my best friend.', 'translated': '他是我最好的朋友。'},
                    {'original': 'I met a new friend at school.', 'translated': '我在学校认识了一个新朋友。'}
                ]
            },
            'computer': {
                'translation': '电脑，计算机',
                'examples': [
                    {'original': 'I use my computer every day.', 'translated': '我每天都用电脑。'},
                    {'original': 'Computer science is interesting.', 'translated': '计算机科学很有趣。'}
                ]
            },
            'water': {
                'translation': '水，浇水',
                'examples': [
                    {'original': 'Please give me a glass of water.', 'translated': '请给我一杯水。'},
                    {'original': 'I need to water the plants.', 'translated': '我需要给植物浇水。'}
                ]
            },
            'happy': {
                'translation': '快乐的，高兴的',
                'examples': [
                    {'original': 'I am very happy today.', 'translated': '我今天很高兴。'},
                    {'original': 'Happy birthday to you!', 'translated': '祝你生日快乐！'}
                ]
            }
        }
    }

    # 查找匹配的翻译
    lang_data = mock_data.get(source_lang, {})
    for keyword, translation_data in lang_data.items():
        if source_lang == 'english':
            if keyword in text_lower or text_lower in keyword:
                return translation_data
        else:
            if keyword in text or text in keyword:
                return translation_data

    # 未匹配到预设单词时，生成基于输入的翻译
    if is_chinese:
        return {
            'translation': f'{text} (模拟翻译)',
            'examples': [
                {
                    'original': f'这是一个包含"{text}"的例句。',
                    'translated': f'This is an example sentence containing "{text}".'
                },
                {
                    'original': f'我经常使用"{text}"这个词。',
                    'translated': f'I often use the word "{text}".'
                }
            ]
        }
    else:
        return {
            'translation': f'{text} (simulated translation)',
            'examples': [
                {
                    'original': f'This is an example sentence with "{text}".',
                    'translated': f'这是一个包含"{text}"的例句。'
                },
                {
                    'original': f'I often use the word "{text}".',
                    'translated': f'我经常使用"{text}"这个词。'
                }
            ]
        }

@app.route('/')
def index():
    """首页"""
    return render_template('index.html')

@app.route('/api/translate', methods=['POST'])
def translate():
    """翻译API接口 - 强制使用大模型，无模拟数据"""
    import asyncio

    try:
        data = request.get_json()

        if not data or 'text' not in data:
            return jsonify({
                'error': '请求格式错误，需要包含text字段',
                'success': False
            }), 400

        text = data['text'].strip()

        if not text:
            return jsonify({
                'error': '请输入要翻译的文本',
                'success': False
            }), 400

        # 检测语言
        source_lang = detect_language(text)

        if source_lang == 'unknown':
            return jsonify({
                'error': '无法识别输入文本的语言',
                'success': False
            }), 400

        # 检查API密钥
        if not app.config['OPENAI_API_KEY'] or app.config['OPENAI_API_KEY'] == 'your-api-key-here':
            return jsonify({
                'error': '未配置API密钥，请在.env文件中设置OPENAI_API_KEY',
                'success': False
            }), 500

        logger.info(f"翻译请求: '{text}' (语言: {source_lang})")

        # 调用大模型API
        try:
            prompt = build_translation_prompt(text, source_lang)
            ai_response = asyncio.run(call_openai_api(prompt))

            # 尝试解析JSON响应
            try:
                result = json.loads(ai_response)
            except json.JSONDecodeError:
                # API返回的不是JSON，尝试提取有用信息
                result = {
                    'translation': ai_response.strip(),
                    'examples': []
                }

            # 返回结果
            return jsonify({
                'success': True,
                'originalText': text,
                'sourceLang': source_lang,
                'translation': result.get('translation', ''),
                'examples': result.get('examples', [])
            })

        except Exception as e:
            logger.error(f"调用AI API失败: {e}")
            return jsonify({
                'error': f'大模型调用失败: {str(e)}',
                'success': False
            }), 500

    except Exception as e:
        logger.error(f"翻译处理错误: {e}")
        return jsonify({
            'error': f'翻译服务暂时不可用: {str(e)}',
            'success': False
        }), 500

@app.route('/health')
def health():
    """健康检查接口"""
    return jsonify({
        'status': 'healthy',
        'service': 'translation-service',
        'timestamp': datetime.now().isoformat(),
        'api_key_configured': bool(app.config['OPENAI_API_KEY'] and
                                  app.config['OPENAI_API_KEY'] != 'your-api-key-here')
    })

@app.route('/api/detect-language', methods=['POST'])
def detect_language_api():
    """语言检测API接口"""
    try:
        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({'error': '需要text字段', 'success': False}), 400

        text = data['text'].strip()
        language = detect_language(text)

        return jsonify({
            'success': True,
            'language': language,
            'text': text
        })
    except Exception as e:
        logger.error(f"语言检测错误: {e}")
        return jsonify({'error': str(e), 'success': False}), 500

@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({'error': '请求的资源不存在', 'success': False}), 404

@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    return jsonify({'error': '服务器内部错误', 'success': False}), 500

if __name__ == '__main__':
    
    # 检查环境配置
    if not app.config['OPENAI_API_KEY'] or app.config['OPENAI_API_KEY'] == 'your-api-key-here':
        logger.warning("⚠️ 未设置OpenAI API密钥，将使用模拟数据")
        logger.info("💡 请创建 .env 文件并设置 OPENAI_API_KEY=你的密钥")
    else:
        logger.info("✅ OpenAI API密钥已配置")
    
    # 启动服务器
    logger.info("🚀 启动翻译服务...")
    logger.info("📄 访问地址: http://127.0.0.1:5001")
    logger.info("🔧 翻译接口: POST http://127.0.0.1:5001/api/translate")
    logger.info("❤️  健康检查: GET http://127.0.0.1:5001/health")
    
    app.run(debug=True, host='0.0.0.0', port=5001)