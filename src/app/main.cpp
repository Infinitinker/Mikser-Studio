// The program mikser-studio: it reads its options, chooses its instance and, so far, ends there. On
// Windows it is a window program in every build; its answers go to the standard streams as
// docs/architecture.md's "Processes" describes. Exit codes: 0, 1 for an error that stops the start, 2
// for an option error.
#include "core/Instance.h"
#include "platform/StandardStreams.h"

#include <QtCore/QCoreApplication>
#include <QtCore/QProcessEnvironment>
#include <QtCore/QString>
#include <QtCore/QStringList>

#include <optional>
#include <string_view>

namespace core = mikserstudio::core;
namespace platform = mikserstudio::platform;

namespace {

constexpr int startError = 1;
constexpr int optionError = 2;

// The options the program takes so far: only --help, of the first Options table in
// docs/architecture.md. Each other option of that table joins here with its code.
constexpr std::string_view help = "Usage: mikser-studio [option]\n"
                                  "\n"
                                  "Options:\n"
                                  "  --help  Lists the options and what each does, then ends.\n";

void write(platform::Stream stream, const QString& text)
{
    platform::writeToStream(stream, text.toUtf8().toStdString());
}

std::optional<QString> instanceVariable()
{
    const QProcessEnvironment environment = QProcessEnvironment::systemEnvironment();
    const QString name = QStringLiteral("MIKSERSTUDIO_INSTANCE");
    if (!environment.contains(name)) {
        return std::nullopt;
    }
    return environment.value(name);
}

}  // namespace

int main(int argc, char** argv)
{
    const QCoreApplication application(argc, argv);
    const QStringList arguments = QCoreApplication::arguments().mid(1);
    for (const QString& argument : arguments) {
        if (argument != u"--help") {
            write(platform::Stream::Error,
                  QStringLiteral("“%1” is not an option. Run \"mikser-studio --help\" to see the options.\n")
                      .arg(argument));
            return optionError;
        }
    }
    if (!arguments.isEmpty()) {
        platform::writeToStream(platform::Stream::Output, help);
        return 0;
    }

    const auto instance = core::chooseInstance(core::thisBuild, instanceVariable());
    if (!instance) {
        platform::reportStartError(QStringLiteral("%1\n").arg(instance.error()).toUtf8().toStdString());
        return startError;
    }
    return 0;
}
