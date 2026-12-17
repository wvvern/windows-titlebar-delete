pluginManagement {
    repositories {
        mavenCentral()
        gradlePluginPortal()
        maven("https://maven.architectury.dev/")
        maven("https://maven.fabricmc.net")
        maven("https://maven.minecraftforge.net/")
        maven("https://repo.essential.gg/repository/maven-releases/")
    }
    resolutionStrategy {
        eachPlugin {
            when (requested.id.id) {
                "gg.essential.loom" -> useModule("gg.essential:architectury-loom:${requested.version}")
            }
        }
    }
}

plugins {
    id("org.gradle.toolchains.foojay-resolver-convention") version ("0.8.0")
}

rootProject.name = "windowstitlebardelete-legacy"

val includeHarness = gradle.startParameter.projectProperties.containsKey("harness")
if (includeHarness != (gradle.startParameter.projectCacheDir?.name == ".gradle-harness")) {
    throw GradleException("--project-cache-dir .gradle-harness goes with -Pharness, and only with it")
}
gradle.beforeProject {
    extra["includeHarness"] = includeHarness
    if (includeHarness && parent != null) layout.buildDirectory.set(file("build-harness"))
}

// Each Minecraft version is a subproject in versions/<mc> built by the shared version.gradle.kts.
for (mc in listOf("1.8.9", "1.12.2")) {
    include(mc)
    project(":$mc").apply {
        projectDir = file("versions/$mc")
        buildFileName = "../../version.gradle.kts"
    }
}
