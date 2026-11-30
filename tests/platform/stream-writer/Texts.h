// The texts stream-writer writes, which the platform tests read back: non-ASCII, so they show that the
// bytes pass as UTF-8.
#pragma once

#include <string_view>

namespace mikserstudio::platform::tests {

constexpr std::string_view outputText = "Output: “e2e” – 42% ✓\n";
constexpr std::string_view errorText = "Error: the file “Überspielung.mp4” could not be read.\n";

}  // namespace mikserstudio::platform::tests
