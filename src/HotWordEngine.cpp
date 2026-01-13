#include "HotWordEngine.h"
#include <sstream>

HotWordEngine::HotWordEngine(int windowSizeSeconds) : windowSize(windowSizeSeconds), currentTime(0) {}

void HotWordEngine::loadSensitiveWords(const std::vector<std::string>& words) {
    for (const auto& w : words) {
        filter.insert(w);
    }
}

void HotWordEngine::_evictOutdatedData() {
    // 窗口左边界 = 当前最新时间 - 窗口大小
    long long leftBound = currentTime - windowSize;
    
    while (!windowQueue.empty() && windowQueue.front().timestamp < leftBound) {
        std::string wordToRemove = windowQueue.front().word;
        windowQueue.pop_front();
        
        if (counter.find(wordToRemove) != counter.end()) {
            counter[wordToRemove]--;
            if (counter[wordToRemove] <= 0) {
                counter.erase(wordToRemove);
            }
        }
    }
}

void HotWordEngine::processStreamData(long long timestamp, const std::string& content) {
    // 更新当前系统时间（水位线机制）
    if (timestamp > currentTime) {
        currentTime = timestamp;
    }

    // --- 高级功能：迟到数据处理 ---
    // 如果数据时间戳早于当前窗口左边界，视为过期/迟到数据，直接丢弃，不计入统计
    long long leftBound = currentTime - windowSize;
    if (timestamp < leftBound) {
        return; 
    }

    std::stringstream ss(content);
    std::string word;
    while (ss >> word) {
        // --- 高级功能：敏感词过滤 ---
        if (filter.isSensitive(word)) {
            continue; 
        }
        counter[word]++;
        windowQueue.push_back({timestamp, word});
    }
    _evictOutdatedData();
}

std::vector<std::pair<std::string, int>> HotWordEngine::getTopK(int k) {
    auto comp = [](const std::pair<std::string, int>& a, const std::pair<std::string, int>& b) {
        return a.second > b.second; 
    };
    std::priority_queue<std::pair<std::string, int>, std::vector<std::pair<std::string, int>>, decltype(comp)> minHeap(comp);

    for (auto const& [word, count] : counter) {
        minHeap.push({word, count});
        if (minHeap.size() > k) {
            minHeap.pop();
        }
    }

    std::vector<std::pair<std::string, int>> result;
    while (!minHeap.empty()) {
        result.push_back(minHeap.top());
        minHeap.pop();
    }
    std::reverse(result.begin(), result.end());
    return result;
}