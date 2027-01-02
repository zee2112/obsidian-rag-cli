import hashlib
import json

import dotenv
import os
from openai import OpenAI
import math

from indexer import saveJson
from search import chunksgrade

dotenv.load_dotenv()
api_key = os.getenv('DASHSCOPE_API_KEY')
base_url = os.getenv('DASHSCOPE_BASE_URL')
EMBEDDING_MODEL=os.getenv('EMBEDDING_MODEL')
client = OpenAI(api_key=api_key, base_url=base_url, timeout=30)

def cosine_similarity(vec_a, vec_b):
    dot = 0
    norm_a = 0
    norm_b = 0
    denominator = 0
    for x,y in zip(vec_a,vec_b):
        dot += x*y
        norm_a+=x*x
        norm_b+=y*y
    denominator+=math.sqrt(norm_a)*math.sqrt(norm_b)
    if denominator == 0: return 0.0
    cosine=dot/denominator
    return cosine

def embed_texts(texts, batch_size=10):
    all_vectors={}
    for i in range(0,len(texts),batch_size):
        text_hash=[]
        batch = texts[i: i + batch_size]
        embed_text = []
        for chunk in batch:
            text_hash.append(chunk[0])
            embed_text.append(chunk[1])
        try:
            res = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=embed_text
            )
            sorted_data = sorted(res.data, key=lambda x: x.index)
            for item in sorted_data:
                all_vectors[text_hash[item.index]]=item.embedding
        except Exception as e:
            print("API 调用失败:", e)
    print(f"已完成 {len(all_vectors)}/{len(texts)}")
    return all_vectors

def build_embeddings(chunks_file='chunks.json', cache_file='embeddings.json'):
    add_embed_texts=[]
    with open(chunks_file,'r',encoding='utf-8') as f:
        chunks_data=json.load(f)
        if os.path.exists(cache_file):
            with open(cache_file,'r',encoding='utf-8') as m:
                em=json.load(m)
        else:
            em={}
        for chunk in chunks_data:
            embed_text = f"{chunk['title']}\n{chunk['content']}"
            text_hash=hashlib.sha256(embed_text.encode('utf-8')).hexdigest()
            if text_hash not in em:
                add_embed_texts.append([text_hash,embed_text])
    if add_embed_texts:
        print(f"需要新增向量化 {len(add_embed_texts)} 条")
        em.update(embed_texts(add_embed_texts))
        saveJson("embeddings",em)

def vector_search(query, chunks_file='chunks.json', cache_file='embeddings.json', top_k=3, min_score=0.38):
    results=[]
    try:
        res = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=query
        )
        q_vec = res.data[0].embedding
    except Exception as e:
        print("API 调用失败:", e)
        return []
    with open(chunks_file, 'r', encoding='utf-8') as f:
        chunks_data = json.load(f)
        if os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8') as m:
                em = json.load(m)
        else:
            em = {}
        for chunk in chunks_data:
            embed_text = f"{chunk['title']}\n{chunk['content']}"
            text_hash=hashlib.sha256(embed_text.encode('utf-8')).hexdigest()
            c_vec=em.get(text_hash)
            if not c_vec: continue
            score=cosine_similarity(q_vec,c_vec)
            if score >= min_score:
                results.append([score, chunk])
    results.sort(key=lambda item: item[0], reverse=True)
    top_results = results[:top_k]
    return top_results

def hybrid_search(query, top_k=3, k=60):#query 问题
    keyword_top_results = chunksgrade('chunks.json', query,top_k=10)
    vector_top_results=vector_search(query,top_k=10)
    all_rank={}
    chunk={}
    results=[]
    for rank, item in enumerate(keyword_top_results, start=1):
        c=item[1]
        key = f"{c['path']}\n{c['title']}"
        chunk[key] = c  # item 是 [旧分数, chunk字典]
        all_rank[key] = all_rank.get(key, 0) + 1 / (rank + k)
    for rank, item in enumerate(vector_top_results, start=1):
        c = item[1]
        key = f"{c['path']}\n{c['title']}"
        chunk[key] = item[1]
        all_rank[key] =all_rank.get(key, 0) + 1 / (rank + k)
    for item,score in all_rank.items():
        results.append([score,chunk[item]])
    results.sort(key=lambda x: x[0], reverse=True)
    top_results = results[:top_k]
    return top_results

if __name__=='__main__':
    build_embeddings()