import json


def  tokenize(text):
    text = text.lower()
    lines=text.split()
    word= set()
    for line in lines:
        if not line.isascii():
            if len(line) < 2:
                word.add(line)
            else:
                for i in range(len(line) - 1):
                    word.add(line[i:i + 2])
        else:
            word.add(line)
    # print(lines)
    # print(word)
    return word

def chunksgrade(chunks,text):
    word=tokenize(text)
    results = []
    with open(chunks, 'r', encoding='utf-8') as f:
        m = json.load(f)
    for chunk in m:
        score = 0
        for kw in word:
            if kw in chunk["title"].lower():
                score+=3
            if kw in " ".join(chunk['tags']).lower():
                score+=3
            if kw in chunk["content"].lower():
                score+=1
        if score>0:
            results.append([score,chunk])
    results.sort(key=lambda item:item[0],reverse=True)
    # for i in results:
    #     print(i)
    top_k = 3
    top_results = results[:top_k]
    # for i in top_results:
    #     print(i)
    return top_results


if __name__ == "__main__":
    chunksgrade('chunks.json','ai')