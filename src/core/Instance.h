// The instance: which of Mikser Studio, Mikser Studio Dev and Mikser Studio E2E this process is, chosen
// at start from the kind of build and the environment variable MIKSERSTUDIO_INSTANCE, with each
// instance's app identifier and folder name. docs/architecture.md, "Files and data", has the table.
#pragma once

#include <QtCore/QString>

#include <expected>
#include <optional>

namespace mikserstudio::core {

// Whether this build is a release build, the one that makes the installed app: the CMake option
// MIKSERSTUDIO_INSTALLED_APP, which only the release's build sets.
extern const bool releaseBuild;

struct Instance {
    QString appIdentifier;  // io.github.infinitinker.mikserstudio.dev
    QString folderName;  // The data folders' name: Mikser Studio Dev
    bool operator==(const Instance&) const = default;
};

// The instance a process runs as. A release build is always Mikser Studio; a build from source is
// Mikser Studio Dev, or Mikser Studio E2E when MIKSERSTUDIO_INSTANCE is e2e. The variable's value, if
// it is set, is passed in. Any other value, or any value in a release build, is refused, with a message
// that says what happened and what to do.
std::expected<Instance, QString> chooseInstance(bool isReleaseBuild, const std::optional<QString>& instanceVariable);

}  // namespace mikserstudio::core
