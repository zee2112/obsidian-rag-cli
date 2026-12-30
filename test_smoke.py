from indexer import scan_md_files, hash_files, saveJson, compareJson
from search import chunksgrade
import tempfile
import os

def test_empty_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        result = scan_md_files(tmpdir)
        assert result == [], f"空目录应该返回空列表，实际得到: {result}"
    print("test_empty_dir 通过")


def test_incremental_diff():
    with tempfile.TemporaryDirectory() as tmpdir:
        a_path = os.path.join(tmpdir, 'a.md')
        with open(a_path, 'w', encoding='utf-8') as f:
            f.write('a')
        b_path = os.path.join(tmpdir, 'b.md')
        with open(b_path, 'w', encoding='utf-8') as f:
            f.write('b')
        git_dir = os.path.join(tmpdir, '.git')
        os.makedirs(git_dir)
        trap_path = os.path.join(git_dir, 'trap.md')
        with open(trap_path, 'w', encoding='utf-8') as f:
            f.write('trap')
        mdl = scan_md_files(tmpdir)
        hf = hash_files(mdl)
        state_prefix = os.path.join(tmpdir, 'state')
        state_file = state_prefix + '.json'
        diff1 = compareJson(hf, state_file=state_file)
        saveJson(state_prefix, hf)
        assert len(diff1['added']) == 2, f"应该新增2个，len(diff1['added']) == 2，实际得到: {diff1}"
        print("1轮测试通过")
        with open(a_path, 'w', encoding='utf-8') as f:
            f.write('aaaa')
        c_path = os.path.join(tmpdir, 'c.md')
        with open(c_path, 'w', encoding='utf-8') as f:
            f.write('c')
        os.remove(b_path)
        mdl2 = scan_md_files(tmpdir)
        hf2 = hash_files(mdl2)
        state_prefix = os.path.join(tmpdir, 'state')
        state_file = state_prefix + '.json'
        diff2 = compareJson(hf2, state_file=state_file)
        saveJson(state_prefix, hf2)
        assert len(diff2['added']) == 1 and len(diff2['modified']) == 1 and len(diff2['deleted']) == 1, f"应该新增2个，len(diff1['added']) == 2，实际得到: {diff1}"
        print("2轮测试通过")
    print("test_incremental_diff 通过")

def test_no_match_search():
    with tempfile.TemporaryDirectory() as tmpdir:
        fake_chunks = [
            {
                "path": "a.md",
                "date": "2026-12-30",
                "tags": ["Python"],
                "title": "Python笔记 > 目录遍历",
                "content": "使用 os.walk 递归扫描文件夹"
            }
        ]
        state_prefix = os.path.join(tmpdir, 'state')
        state_file = state_prefix + '.json'
        saveJson(state_prefix, fake_chunks)
        result=chunksgrade(state_file,'火星人xyz999')
        assert result == [], f"搜索假json应该返回[]，实际得到: {result}"
    print("test_no_match_search 通过")

if __name__=='__main__':
    test_empty_dir()
    test_incremental_diff()
    test_no_match_search()
