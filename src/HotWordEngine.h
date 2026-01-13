#ifndef HOT_WORD_ENGINE_H
#define HOT_WORD_ENGINE_H

#include <iostream>
#include <string>
#include <vector>
#include <deque>
#include <unordered_map>
#include <queue>
#include <algorithm>
#include "Trie.h"

// 存储单词及其时间戳
struct WordRecord {
    long long timestamp; // 秒级时间戳
    std::string word;
};

class HotWordEngine {
public:
    HotWordEngine(int windowSizeSeconds);
    
    // 加载敏感词
    void loadSensitiveWords(const std::vector<std::string>& words);
    
    // 处理输入的一条消息
    void processStreamData(long long timestamp, const std::string& content);
    
    // 获取TopK
    std::vector<std::pair<std::string, int>> getTopK(int k);

private:
    int windowSize;
    long long currentTime;
    
    // 实时计数器 (Hash Map) - O(1) 增量更新
    std::unordered_map<std::string, int> counter;
    
    // 时间窗口管理器 (Deque) - 用于过期淘汰
    std::deque<WordRecord> windowQueue;
    
    // 敏感词过滤器
    SensitiveFilter filter;

    // 内部方法：清理过期数据
    void _evictOutdatedData();
};

#endif