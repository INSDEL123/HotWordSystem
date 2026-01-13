import subprocess
import os
import jieba # 引入分词库，模拟真实环境
import re

# ==========================================
# 1. 路径配置
# ==========================================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
BIN_DIR = os.path.join(PROJECT_ROOT, "bin")
BINARY_PATH = os.path.join(BIN_DIR, "hotword_core.exe")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
SENSITIVE_DB_PATH = os.path.join(DATA_DIR, "sensitive.txt")

# ==========================================
# 2. 测试数据 
# ==========================================

# Case 1: 分词与统计测试
# 我们输入自然句子，脚本会自动调用 jieba 分词后发给 C++
DATA_SEGMENTATION = [
    "[00:00:01] 我爱北京天安门",          # 分词: 我 爱 北京 天安门
    "[00:00:02] 天安门上太阳升",          # 分词: 天安门 上 太阳 升
    "[00:00:03] 你爱北京的烤鸭",          # 分词: 我 爱 北京 的 烤鸭
    "[ACTION] QUERY K=2"
]
# 预期：北京(2), 天安门(2)
EXPECTED_SEG = ["北京 2", "天安门 2"]

# Case 2: 歧义分词测试 
# 测试 jieba 能否正确处理，而不是切成单字
DATA_NLP = [
    "[00:00:01] 南京市长江大桥",          # 正确: 南京市/长江大桥 (或 南京市/长江/大桥)
    "[ACTION] QUERY K=5"
]
# 预期：不应该出现 "市长"、"江大桥" 这种错误组合
EXPECTED_NLP = ["南京市 1", "长江大桥 1"]

# Case 3: 敏感词过滤 (混合自然语言)
SENSITIVE_LIST = ["笨蛋", "坏蛋"]
DATA_SENSITIVE = [
    "[00:00:01] 你真是个小天才",
    "[00:00:02] 你个笨蛋别说话", 
    "[ACTION] QUERY K=5"
]
# 预期：过滤掉"笨蛋"，统计"天才"
EXPECTED_SENSITIVE = ["天才 1", "说话 1"]
UNEXPECTED_SENSITIVE = ["笨蛋"]

# Case 4: 窗口淘汰
DATA_WINDOW = [
    "[00:00:01] 旧新闻",
    "[00:00:05] 旧新闻",
    "[00:00:15] 新新闻",
    "[ACTION] QUERY K=5"
]
EXPECTED_WINDOW = ["新闻 2"]

# ==========================================
# 3. 核心逻辑函数
# ==========================================

def setup_sensitive_words(words):
    if not os.path.exists(DATA_DIR): os.makedirs(DATA_DIR)
    with open(SENSITIVE_DB_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(words))

def preprocess_and_run(window_size, raw_inputs):
    """
    关键函数：模拟前端预处理
    1. 解析时间戳
    2. 使用 Jieba 分词
    3. 发送给 C++
    """
    processed_inputs = []
    
    for line in raw_inputs:
        # 如果是指令，直接放行
        if line.startswith("[ACTION]"):
            processed_inputs.append(line)
            continue
            
        # 如果是数据流，进行分词
        match = re.match(r'(\[\d+:\d+:\d+\])(.*)', line)
        if match:
            ts = match.group(1)
            content = match.group(2)
            # 这里调用 Jieba 分词
            words = jieba.lcut(content)
            # 过滤单字和标点 (模拟 app.py 的逻辑)
            words = [w for w in words if len(w) > 1]
            # 重新拼接
            new_line = f"{ts} {' '.join(words)}"
            processed_inputs.append(new_line)
        else:
            processed_inputs.append(line)

    # 发送给 C++
    if not os.path.exists(BINARY_PATH):
        raise FileNotFoundError(f"Binary missing: {BINARY_PATH}")

    proc = subprocess.Popen(
        [BINARY_PATH, str(window_size)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        bufsize=1,
        cwd=BIN_DIR
    )
    
    try:
        input_str = "\n".join(processed_inputs) + "\n"
        stdout, _ = proc.communicate(input=input_str, timeout=5)
        return stdout
    except subprocess.TimeoutExpired:
        proc.kill()
        return ""

def assert_result(test_name, output, must_have, must_not_have=[]):
    passed = True
    print(f"Testing: {test_name} ...", end=" ")
    
    missing = []
    for item in must_have:
        if item not in output:
            passed = False
            missing.append(item)
            
    unexpected = []
    for item in must_not_have:
        if item in output:
            passed = False
            unexpected.append(item)
            
    if passed:
        print("\033[92m[PASS]\033[0m")
    else:
        print("\033[91m[FAIL]\033[0m")
        if missing: print(f"   Error: 缺少预期结果 -> {missing}")
        if unexpected: print(f"   Error: 包含敏感/过期词 -> {unexpected}")


# ==========================================
# 4. 主程序
# ==========================================

if __name__ == "__main__":
    print("=== 热词系统全链路集成测试===\n")

    # 1. 基础分词与统计
    setup_sensitive_words([])
    out1 = preprocess_and_run(600, DATA_SEGMENTATION)
    assert_result("基础分词与统计", out1, EXPECTED_SEG)

    # 2. 歧义分词测试
    out2 = preprocess_and_run(600, DATA_NLP)
    assert_result("复杂歧义句处理", out2, EXPECTED_NLP)

    # 3. 敏感词过滤
    setup_sensitive_words(SENSITIVE_LIST)
    out3 = preprocess_and_run(600, DATA_SENSITIVE)
    assert_result("敏感词过滤", out3, EXPECTED_SENSITIVE, UNEXPECTED_SENSITIVE)

    # 4. 窗口淘汰
    setup_sensitive_words([])
    out4 = preprocess_and_run(10, DATA_WINDOW)
    assert_result("滑动窗口淘汰", out4, EXPECTED_WINDOW)
    print("\n测试完成。")