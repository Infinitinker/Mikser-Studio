// Chooses the instance, as docs/architecture.md's instances table says.
#include "core/Instance.h"

namespace mikserstudio::core {

const Build thisBuild = MIKSERSTUDIO_INSTALLED_APP == 1 ? Build::Release : Build::FromSource;

std::expected<Instance, QString> chooseInstance(Build build, const std::optional<QString>& instanceVariable)
{
    if (build == Build::Release) {
        if (instanceVariable) {
            return std::unexpected(
                QStringLiteral("The installed Mikser Studio cannot run as another instance: MIKSERSTUDIO_INSTANCE is "
                               "only for builds from source. Remove the environment variable, then start Mikser "
                               "Studio again."));
        }
        return Instance{
            .appIdentifier = QStringLiteral("io.github.infinitinker.mikserstudio"),
            .folderName = QStringLiteral("Mikser Studio"),
        };
    }
    if (!instanceVariable) {
        return Instance{
            .appIdentifier = QStringLiteral("io.github.infinitinker.mikserstudio.dev"),
            .folderName = QStringLiteral("Mikser Studio Dev"),
        };
    }
    if (*instanceVariable == u"e2e") {
        return Instance{
            .appIdentifier = QStringLiteral("io.github.infinitinker.mikserstudio.e2e"),
            .folderName = QStringLiteral("Mikser Studio E2E"),
        };
    }
    return std::unexpected(QStringLiteral("The environment variable MIKSERSTUDIO_INSTANCE cannot be “%1”: its only "
                                          "value is \"e2e\". Set it to \"e2e\" or remove it, then start Mikser Studio "
                                          "again.")
                               .arg(*instanceVariable));
}

}  // namespace mikserstudio::core
