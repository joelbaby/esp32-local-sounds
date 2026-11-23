// SPDX-License-Identifier: MIT
#pragma once

#include <initializer_list>
#include <string_view>

namespace tone_noise {
namespace axel_f_detail {

inline char Fold(char ch) {
    if (ch >= 'A' && ch <= 'Z') return static_cast<char>(ch - 'A' + 'a');
    return ch;
}

inline bool IsWordChar(char ch) {
    ch = Fold(ch);
    return (ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') || static_cast<unsigned char>(ch) >= 128;
}

inline std::string_view NextWord(std::string_view& text) {
    while (!text.empty() && !IsWordChar(text.front())) text.remove_prefix(1);
    size_t length = 0;
    while (length < text.size() && IsWordChar(text[length])) ++length;
    auto word = text.substr(0, length);
    text.remove_prefix(length);
    return word;
}

inline bool Consume(std::string_view& text, std::string_view expected) {
    auto rest = text;
    const auto word = NextWord(rest);
    if (word.size() != expected.size()) return false;
    for (size_t i = 0; i < word.size(); ++i)
        if (Fold(word[i]) != expected[i]) return false;
    text = rest;
    return true;
}

}  // namespace axel_f_detail

// Accept a standalone name or an explicit playback request with trailing options.
inline bool IsAxelFCommand(std::string_view text) {
    using axel_f_detail::Consume;
    using axel_f_detail::NextWord;
    const bool request = Consume(text, "play") || Consume(text, "generate") || Consume(text, "start");
    if (request) Consume(text, "the");
    for (std::string_view alias : {"axel f", "axle f", "axel ef", "axle ef", "axel eff", "axle eff",
                                   "x l f", "xl f", "xlf", "ex el ef", "excel f"}) {
        auto rest = text;
        bool matched = true;
        while (!alias.empty()) {
            if (!Consume(rest, NextWord(alias))) {
                matched = false;
                break;
            }
        }
        if (matched && (request || NextWord(rest).empty())) return true;
    }
    return false;
}

}  // namespace tone_noise
