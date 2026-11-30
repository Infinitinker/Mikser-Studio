// Tests for the instance: every row of docs/architecture.md's instances table, and both refusals, in a
// release build and in a build from source.
#include "core/Instance.h"

#include <catch2/catch_test_macros.hpp>

#include <optional>

using mikserstudio::core::Build;
using mikserstudio::core::chooseInstance;
using mikserstudio::core::Instance;

namespace {

const std::optional<QString> unset;

}  // namespace

TEST_CASE("A release build is Mikser Studio")
{
    const auto instance = chooseInstance(Build::Release, unset);
    REQUIRE(instance.has_value());
    CHECK(*instance == Instance{.appIdentifier = QStringLiteral("io.github.infinitinker.mikserstudio"),
                                .folderName = QStringLiteral("Mikser Studio")});
}

TEST_CASE("A build from source is Mikser Studio Dev")
{
    const auto instance = chooseInstance(Build::FromSource, unset);
    REQUIRE(instance.has_value());
    CHECK(*instance == Instance{.appIdentifier = QStringLiteral("io.github.infinitinker.mikserstudio.dev"),
                                .folderName = QStringLiteral("Mikser Studio Dev")});
}

TEST_CASE("MIKSERSTUDIO_INSTANCE=e2e in a build from source is Mikser Studio E2E")
{
    const auto instance = chooseInstance(Build::FromSource, QStringLiteral("e2e"));
    REQUIRE(instance.has_value());
    CHECK(*instance == Instance{.appIdentifier = QStringLiteral("io.github.infinitinker.mikserstudio.e2e"),
                                .folderName = QStringLiteral("Mikser Studio E2E")});
}

TEST_CASE("A build from source refuses any other value of MIKSERSTUDIO_INSTANCE")
{
    for (const auto& value : {QStringLiteral("bad"), QStringLiteral("E2E"), QStringLiteral("dev"), QString()}) {
        const auto instance = chooseInstance(Build::FromSource, value);
        REQUIRE_FALSE(instance.has_value());
        CHECK(instance.error() ==
              QStringLiteral("The environment variable MIKSERSTUDIO_INSTANCE cannot be “%1”: its only value is "
                             "\"e2e\". Set it to \"e2e\" or remove it, then start Mikser Studio again.")
                  .arg(value));
    }
}

TEST_CASE("A release build refuses MIKSERSTUDIO_INSTANCE, e2e too")
{
    for (const auto& value : {QStringLiteral("e2e"), QStringLiteral("bad")}) {
        const auto instance = chooseInstance(Build::Release, value);
        REQUIRE_FALSE(instance.has_value());
        CHECK(instance.error() ==
              QStringLiteral("The installed Mikser Studio cannot run as another instance: MIKSERSTUDIO_INSTANCE is "
                             "only for builds from source. Remove the environment variable, then start Mikser Studio "
                             "again."));
    }
}

TEST_CASE("The build's own answer follows MIKSERSTUDIO_INSTALLED_APP")
{
    CHECK(mikserstudio::core::thisBuild == (MIKSERSTUDIO_INSTALLED_APP == 1 ? Build::Release : Build::FromSource));
}
