#ifndef TRIE_H
#define TRIE_H

#include <vector>
#include <string>
#include <unordered_map>

// Trie树节点
struct TrieNode {
    std::unordered_map<char, TrieNode*> children;
    bool isEnd = false;
};

class SensitiveFilter {
public:
    SensitiveFilter() {
        root = new TrieNode();
    }

    // 插入敏感词 O(L), L为词长
    void insert(const std::string& word) {
        TrieNode* node = root;
        for (char c : word) {
            if (node->children.find(c) == node->children.end()) {
                node->children[c] = new TrieNode();
            }
            node = node->children[c];
        }
        node->isEnd = true;
    }

    // 检查词是否敏感 O(L)
    bool isSensitive(const std::string& word) {
        TrieNode* node = root;
        for (char c : word) {
            if (node->children.find(c) == node->children.end()) {
                return false;
            }
            node = node->children[c];
        }
        return node->isEnd;
    }

private:
    TrieNode* root;
};

#endif