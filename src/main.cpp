#include <iostream>
#include <string>
#include <vector>
#include <fstream> 
#include "HotWordEngine.h"

long long parseTime(const std::string& timeStr) {
    int h, m, s;
    if (sscanf(timeStr.c_str(), "[%d:%d:%d]", &h, &m, &s) == 3) {
        return h * 3600 + m * 60 + s;
    }
    return 0;
}

// 从文件加载敏感词
void loadSensitiveWordsFromFile(HotWordEngine& engine, const std::string& filepath) {
    std::ifstream infile(filepath);
    if (!infile.is_open()) return;
    
    std::string word;
    std::vector<std::string> words;
    // 假设文件里每行一个敏感词，或者空格分隔
    while (infile >> word) {
        if (!word.empty()) words.push_back(word);
    }
    engine.loadSensitiveWords(words);
}

int main(int argc, char* argv[]) {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    int windowSize = 600;
    if (argc > 1) windowSize = std::stoi(argv[1]);

    HotWordEngine engine(windowSize);

    // sensitive.txt 在 ../data/ 下
    loadSensitiveWordsFromFile(engine, "../data/sensitive.txt");

    std::string line;
    while (std::getline(std::cin, line)) {
        if (line.empty()) continue;
        if (!line.empty() && line.back() == '\r') line.pop_back();

        if (line.find("[ACTION] QUERY K=") != std::string::npos) {
            int k = 10;
            try { k = std::stoi(line.substr(line.find("K=") + 2)); } catch(...) {}
            
            auto topK = engine.getTopK(k);
            std::cout << "---TOPK_START---" << std::endl;
            for (const auto& item : topK) {
                std::cout << item.first << " " << item.second << std::endl;
            }
            std::cout << "---TOPK_END---" << std::endl;
            
        } else if (line.find("[") == 0) {
            size_t endBracket = line.find("]");
            if (endBracket == std::string::npos) continue;
            
            long long ts = parseTime(line.substr(0, endBracket + 1));
            std::string content = line.substr(endBracket + 1);
            engine.processStreamData(ts, content);
        }
    }
    return 0;
}