// Tests for the program mikser-studio, started with pipes for its streams as an MCP client starts it:
// --help, an option error and a refused instance, with what each writes and its exit code.
#include <QtCore/QByteArray>
#include <QtCore/QProcess>
#include <QtCore/QProcessEnvironment>
#include <QtCore/QString>
#include <QtCore/QStringList>

#include <catch2/catch_test_macros.hpp>

namespace {

constexpr int timeoutMilliseconds = 30'000;

struct Run {
    int exitCode;
    QByteArray output;
    QByteArray error;
};

Run run(const QStringList& arguments, const QString& instanceVariable = {})
{
    QProcess program;
    QProcessEnvironment environment = QProcessEnvironment::systemEnvironment();
    environment.remove(QStringLiteral("MIKSERSTUDIO_INSTANCE"));
    if (!instanceVariable.isEmpty()) {
        environment.insert(QStringLiteral("MIKSERSTUDIO_INSTANCE"), instanceVariable);
    }
    program.setProcessEnvironment(environment);
    program.start(QStringLiteral(MIKSER_STUDIO), arguments);
    REQUIRE(program.waitForFinished(timeoutMilliseconds));
    REQUIRE(program.exitStatus() == QProcess::NormalExit);
    return {
        .exitCode = program.exitCode(),
        .output = program.readAllStandardOutput(),
        .error = program.readAllStandardError(),
    };
}

}  // namespace

TEST_CASE("--help lists the options on the standard output")
{
    const Run help = run({QStringLiteral("--help")});
    CHECK(help.exitCode == 0);
    CHECK(help.output ==
          "Usage: mikser-studio [option]\n\nOptions:\n  --help  Lists the options and what each does, then ends.\n");
    CHECK(help.error.isEmpty());
}

TEST_CASE("An option it does not know is an option error, with exit code 2")
{
    const Run unknown = run({QStringLiteral("--help"), QStringLiteral("--hepl")});
    CHECK(unknown.exitCode == 2);
    CHECK(unknown.output.isEmpty());
    CHECK(QString::fromUtf8(unknown.error) ==
          QStringLiteral("“--hepl” is not an option. Run \"mikser-studio --help\" to see the options.\n"));
}

TEST_CASE("A refused instance stops the start, with exit code 1")
{
    const Run refused = run({}, QStringLiteral("bad"));
    CHECK(refused.exitCode == 1);
    CHECK(refused.output.isEmpty());
    CHECK(QString::fromUtf8(refused.error) ==
          QStringLiteral("The environment variable MIKSERSTUDIO_INSTANCE cannot be “bad”: its only value is \"e2e\". "
                         "Set it to \"e2e\" or remove it, then start Mikser Studio again.\n"));
}

TEST_CASE("With no option and an accepted instance it ends with 0, writing nothing")
{
    for (const QString& instanceVariable : {QString(), QStringLiteral("e2e")}) {
        const Run started = run({}, instanceVariable);
        CHECK(started.exitCode == 0);
        CHECK(started.output.isEmpty());
        CHECK(started.error.isEmpty());
    }
}
