// Tests for the standard streams, on the part that runs without a console: a program started with pipes
// for its streams, as an MCP client starts mikser-studio, writes to those pipes, as UTF-8. Writing to
// the console of the program that started it, and the message box, are tried by hand (docs/development.md).
#include "platform/stream-writer/Texts.h"

#include <QtCore/QByteArray>
#include <QtCore/QProcess>
#include <QtCore/QString>
#include <QtCore/QStringList>

#include <catch2/catch_test_macros.hpp>

using mikserstudio::platform::tests::errorText;
using mikserstudio::platform::tests::outputText;

namespace {

constexpr int timeoutMilliseconds = 30'000;

QByteArray bytes(std::string_view text)
{
    return {text.data(), static_cast<qsizetype>(text.size())};
}

}  // namespace

TEST_CASE("Text reaches the inherited standard streams as UTF-8")
{
    QProcess writer;
    writer.start(QStringLiteral(STREAM_WRITER), {});
    REQUIRE(writer.waitForFinished(timeoutMilliseconds));
    CHECK(writer.exitStatus() == QProcess::NormalExit);
    CHECK(writer.exitCode() == 0);
    CHECK(writer.readAllStandardOutput() == bytes(outputText));
    CHECK(writer.readAllStandardError() == bytes(errorText));
}

TEST_CASE("An error that stops the start goes to the inherited error stream")
{
    QProcess writer;
    writer.start(QStringLiteral(STREAM_WRITER), {QStringLiteral("start-error")});
    REQUIRE(writer.waitForFinished(timeoutMilliseconds));
    CHECK(writer.exitCode() == 0);
    CHECK(writer.readAllStandardOutput().isEmpty());
    CHECK(writer.readAllStandardError() == bytes(errorText));
}
