import os
import hashlib
import json
from dotenv import load_dotenv

def scan_md_files(vault_dir):
    """
    递归扫描指定目录，收集所有 .md 文件的完整路径。
    会自动跳过所有以 '.' 开头的隐藏目录（如 .git、.obsidian、.agents）。
    :param vault_dir: 要扫描的根目录路径
    :return: .md 文件完整路径组成的列表
    """
    # 放在循环外面，确保整个扫描过程只初始化一次，不会每进一个子文件夹就被清空
    mdlist = []
    for root, dirs, files in os.walk(vault_dir):
        # os.walk 往下递归前会看 dirs 列表；不能边遍历 dirs 边 remove（会漏删），所以先记下来再统一删
        removefile = []
        for dir in dirs:
            if dir[0] == '.':
                removefile.append(dir)
        for r in removefile:
            dirs.remove(r)

        # 只挑结尾是 .md 的文件，并把目录路径和文件名拼成完整路径
        for f in files:
            if f[-3::] == '.md':
                mdlist.append(root + '\\' + f)
    return mdlist


def hash_files(mdlist):
    """
    计算每个文件的 SHA-256 内容指纹（内容改一个字，指纹就会完全不同）。
    :param mdlist: .md 文件路径列表
    :return: 字典 {文件路径: 64位十六进制哈希值}
    """
    mdhash = dict()
    for i in mdlist:
        # 用二进制模式 'rb' 读取：hashlib.sha256 只接收字节流，且能避免中文编码报错
        # with 语句会在读完后自动关闭文件
        with (open(i, 'rb') as f):
            mdhash[i] = hashlib.sha256(f.read()).hexdigest()
    return mdhash


def saveJson(name, file):
    """
    把哈希字典保存成本地 JSON 账本，供下次运行时做增量对比。
    :param name: 文件名（不含 .json 后缀）
    :param file: 要保存的字典数据
    """
    # 'w' 模式：文件不存在会自动创建，已存在会覆盖重写
    # ensure_ascii=False 让中文路径正常显示；indent=2 让排版带缩进方便阅读
    with open(name + '.json', 'w', encoding='utf-8') as f:
        json.dump(file, f, ensure_ascii=False, indent=2)


def compareJson(new_hash, state_file='newjson.json'):
    """
    读取上一次保存的 JSON 账本，与本次最新哈希对比，找出新增、修改、删除的笔记。
    :param new_hash: 本次扫描算出的最新哈希字典
    :return: 包含 added / modified / deleted 三个路径列表的字典
    """
    added = []
    modified = []
    deleted = []
    # 首次运行时账本文件还不存在，先判断存在性防止报 FileNotFoundError
    if os.path.exists(state_file):
        with open(state_file, 'r', encoding='utf-8') as f:
            # json.load 直接把 JSON 文件还原成 Python 字典（不要用 f.read()）
            old_hash = json.load(f)
    else:
        old_hash = {}

    # 第一趟：遍历新账本，找出“新增”和“修改”
    for path in new_hash:
        if path not in old_hash:
            added.append(path)
        else:
            if new_hash[path] != old_hash[path]:
                modified.append(path)

    # 第二趟：遍历旧账本，只找“已删除”（新扫描里找不到的）
    for path in old_hash:
        if path not in new_hash:
            deleted.append(path)

    # print('增加的为', added, "\n修改的为", modified, "\n删除的为", deleted)
    return {'added': added, 'modified': modified, 'deleted': deleted}


def readmd(path):
    current_title = "正文"
    current_lines = []
    file_chunks = []
    tags=[]
    date=''
    doc_title="正文"
    try:
        with open(path,'r',encoding='utf-8') as f:
            text=f.read()
        texttitle, textcontext=parse_frontmatter(text)
        in_tags = False
        for line in texttitle:
            if line.startswith('tags:'):
                in_tags=True
            elif in_tags and line.strip().startswith('- '):
                tags.append(line.strip()[2:].strip())
            elif line.startswith('date:') or line.startswith('更新日期:') or line.startswith('更新时间:'):
                date = line[5:].strip()
                in_tags = False
        for line in textcontext:
            if line.startswith('# '):
                doc_title = line[2:].strip()
            elif line.startswith('## '):
                body="\n".join(current_lines).strip()
                if body:
                    file_chunks.append({'path': path, 'date': date, 'tags': tags, 'title':f"{doc_title} > {current_title}", 'content': body})
                    current_lines=[]
                current_title=line[3:].strip()
            else:
                current_lines.append(line)
        body="\n".join(current_lines).strip()
        if body:
            file_chunks.append({'path': path, 'date': date, 'tags': tags, 'title':f"{doc_title} > {current_title}", 'content': body})
    except UnicodeDecodeError:
        print('编码异常，跳过:', path)
        return []
    return file_chunks

def parse_frontmatter(text):
    end_idx=None
    lines=text.splitlines()
    if lines and lines[0].strip() == '---':
        for i in range(1, len(lines)):
            if lines[i].strip() == '---':
                end_idx=i
                break
    if end_idx is None:
        return [], lines
    texttitle=lines[1:end_idx]
    textcontext=lines[end_idx + 1:]
    return texttitle,textcontext

def chunks(mdlist):
    all_chunks = []
    for path in mdlist:

        all_chunks.extend(readmd(path))
    # print(all_chunks)
    saveJson('chunks', all_chunks)

if __name__ == "__main__":
    load_dotenv()
    file=os.getenv('VAULT_DIR')
    # 执行顺序很关键：1. 扫目录算新哈希 -> 2. 先和旧账本对比 -> 3. 最后再把新哈希覆盖存盘
    mdl=scan_md_files(file)
    hf = hash_files(mdl)
    compareJson(hf)
    saveJson('newjson', hf)
    chunks(mdl)
