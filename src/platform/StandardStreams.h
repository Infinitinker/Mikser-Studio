// The program's answer on its standard streams: --help, option errors and errors that stop the start.
// On Windows the program is a window program, so it writes to the standard streams it inherits, such as
// an MCP client's pipes; with none, to the console of the program that started it, which it attaches to
// and leaves once it has written; with neither, nowhere. On Linux it writes to the standard streams as
// they are. This is not the log: the app logs through its logger.
#pragma once

#include <cstdint>
#include <string_view>

namespace mikserstudio::platform {

enum class Stream : std::uint8_t { Output, Error };

// Writes UTF-8 text to the stream, and whether it reached one: false when there was nowhere to write.
bool writeToStream(Stream stream, std::string_view text);

// Writes an error that stops the start to the error stream; on Windows, with nowhere to write it, shows
// it in a message box.
void reportStartError(std::string_view text);

}  // namespace mikserstudio::platform
