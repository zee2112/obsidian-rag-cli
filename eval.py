import json
import os
from embed import vector_search, hybrid_search
from search import chunksgrade


def run_eval(name, search_fn):
    with open("eval_cases.json", 'r', encoding='utf-8') as f:
        eva = json.load(f)
        hit1 = 0
        hit3 = 0
        reject_ok  = 0
        for case in eva:
            q = case["query"]
            top3=search_fn(q)
            expected = case["expected_files"]
            hit_files = []

            for item in top3:
                full_path = item[1]['path']  # D:\Obsidian\...\00-开始这里.md
                filename = os.path.basename(full_path)  # 自动截出文件名 '00-开始这里.md'
                hit_files.append(filename)
            if expected:
                if hit_files and hit_files[0] in expected:
                    hit1 += 1
                for fname in hit_files:
                    if fname in expected:
                        hit3 += 1
                        break  # 命中一个就算对，立刻 break 防止同一题加两次分
            else:
                if len(top3) == 0:
                    reject_ok += 1
                else:
                    print("  未命中:", q, hit_files)
        print(name,hit1,hit3,reject_ok)


if __name__=="__main__":
    run_eval("纯关键词 (V0.1)", lambda q: chunksgrade('chunks.json', q, top_k=3))
    run_eval("纯向量   (V0.2)", lambda q: vector_search(q, top_k=3))
    run_eval("RRF混合  (V0.2)", lambda q: hybrid_search(q, top_k=3))


