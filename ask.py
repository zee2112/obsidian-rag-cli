import os
from dotenv import load_dotenv
from openai import OpenAI
from embed import vector_search, hybrid_search
from search import chunksgrade
load_dotenv()
api_key = os.getenv('DASHSCOPE_API_KEY')
base_url = os.getenv('DASHSCOPE_BASE_URL')
model_name = os.getenv('MODEL_NAME')
client = OpenAI(api_key=api_key, base_url=base_url, timeout=30)

def expand_query(question):
    try:
        res = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system","content": "你是检索关键词扩展助手。根据用户问题，保留核心词并补充 3～5 个同义词、中英文对应词或常见简称。只输出用空格分隔的关键词，不要解释、不要标点、不要编号。"},
                {"role": "user", "content": f"问题：{question}"}
            ]
        )
        print("扩展后的检索词:", res.choices[0].message.content)
        return res.choices[0].message.content
    except Exception as e:
        print("API 关键词扩展助手调用失败:", e)
        return question

mode = input("选择检索模式 (1=关键词+扩展 / 2=向量检索/ 3=混合检索): ").strip()
question = input("请输入你的问题：").strip()
if mode=='1':
    search_query=expand_query(question).strip()
    top_results = chunksgrade('chunks.json', search_query)
elif mode=="2":
    top_results=vector_search(question)
elif mode=="3":
    top_results=hybrid_search(question)





if not top_results:
    print('“知识库中未找到相关笔记”，不调 API')
else:
    context=''
    for line in top_results:
        context+='来源路径:'+line[1]['path']+'\n标题:'+line[1]['title']+'\n内容:'+line[1]['content']+'\n---\n'
    # print(context)

    try:
        res = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system","content": " ① 只能依据提供的参考资料回答，严禁编造；② 回答末尾必须列出引用的真实文件路径；③ 如果参考资料与问题无关或依据不足，直接说“知识库未找到相关依据”；"},
                {"role": "user", "content": f"参考资料：\n{context}\n\n问题：{question}"}
            ]
        )
        print(res.choices[0].message.content)
    except Exception as e:
        print("API 调用失败:", e)
