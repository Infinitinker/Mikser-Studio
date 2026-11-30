// The standard streams. On Windows: the handles the program inherits, else the console of the program
// that started it, else nowhere, and a message box for an error that stops the start with nowhere to
// write it. On Linux: the standard streams as they are, which a program started from a terminal, a
// script or an MCP client always has.
#include "platform/StandardStreams.h"

#ifdef _WIN32
#include <windows.h>

#include <string>
#else
#include <unistd.h>

#include <cerrno>
#endif

#include <cstddef>
#include <string_view>

namespace mikserstudio::platform {

#ifdef _WIN32

namespace {

std::wstring toWide(std::string_view text)
{
    if (text.empty()) {
        return {};
    }
    const int length = static_cast<int>(text.size());
    const int size = MultiByteToWideChar(CP_UTF8, 0, text.data(), length, nullptr, 0);
    std::wstring wide(static_cast<std::size_t>(size), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, text.data(), length, wide.data(), size);
    return wide;
}

// A console takes UTF-16, whatever its code page; a pipe or a file takes the UTF-8 bytes as they are.
bool writeToHandle(HANDLE handle, std::string_view text)
{
    DWORD mode = 0;
    if (GetConsoleMode(handle, &mode) != 0) {
        const std::wstring wide = toWide(text);
        DWORD written = 0;
        return WriteConsoleW(handle, wide.data(), static_cast<DWORD>(wide.size()), &written, nullptr) != 0;
    }
    while (!text.empty()) {
        DWORD written = 0;
        if (WriteFile(handle, text.data(), static_cast<DWORD>(text.size()), &written, nullptr) == 0) {
            return false;
        }
        text.remove_prefix(written);
    }
    return true;
}

// The handle the program inherited for the stream, such as an MCP client's pipe, or none. A window
// program started from a console without redirection has none.
HANDLE inheritedHandle(Stream stream)
{
    HANDLE handle = GetStdHandle(stream == Stream::Output ? STD_OUTPUT_HANDLE : STD_ERROR_HANDLE);
    if (handle == nullptr || handle == INVALID_HANDLE_VALUE || GetFileType(handle) == FILE_TYPE_UNKNOWN) {
        return nullptr;
    }
    return handle;
}

// Writes to the console of the program that started this one, if it has one, and leaves it at once, so
// a Ctrl+C typed there no longer reaches this program.
bool writeToParentConsole(std::string_view text)
{
    if (AttachConsole(ATTACH_PARENT_PROCESS) == 0) {
        return false;
    }
    HANDLE console = CreateFileW(L"CONOUT$", GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr,
                                 OPEN_EXISTING, 0, nullptr);
    bool written = false;
    if (console != INVALID_HANDLE_VALUE) {
        written = writeToHandle(console, text);
        CloseHandle(console);
    }
    FreeConsole();
    return written;
}

}  // namespace

bool writeToStream(Stream stream, std::string_view text)
{
    if (HANDLE handle = inheritedHandle(stream)) {
        return writeToHandle(handle, text);
    }
    return writeToParentConsole(text);
}

void reportStartError(std::string_view text)
{
    if (!writeToStream(Stream::Error, text)) {
        MessageBoxW(nullptr, toWide(text).c_str(), L"Mikser Studio", MB_OK | MB_ICONERROR);
    }
}

#else

bool writeToStream(Stream stream, std::string_view text)
{
    const int descriptor = stream == Stream::Output ? STDOUT_FILENO : STDERR_FILENO;
    while (!text.empty()) {
        const ssize_t written = ::write(descriptor, text.data(), text.size());
        if (written < 0) {
            if (errno == EINTR) {
                continue;
            }
            return false;
        }
        text.remove_prefix(static_cast<std::size_t>(written));
    }
    return true;
}

void reportStartError(std::string_view text)
{
    writeToStream(Stream::Error, text);
}

#endif

}  // namespace mikserstudio::platform
