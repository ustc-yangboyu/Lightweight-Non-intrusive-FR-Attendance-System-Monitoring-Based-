import java.util.Properties
import java.io.FileInputStream

plugins {
    alias(libs.plugins.android.application)
}

// ---------------------------------------------------------------------------
// 从 local.properties 读取服务器配置（不入库，开发者本机自行填写）
// 默认值仅作占位，避免缺失文件时构建失败。
// ---------------------------------------------------------------------------
val localProps = Properties().apply {
    val f = rootProject.file("local.properties")
    if (f.exists()) FileInputStream(f).use { load(it) }
}
val serverHost: String = localProps.getProperty("server.host", "127.0.0.1")
val serverPort: String = localProps.getProperty("server.port", "8889")

android {
    namespace = "com.lnifras.attendance"
    compileSdk {
        version = release(36)
    }

    defaultConfig {
        applicationId = "com.lnifras.attendance"
        minSdk = 24
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"

        // 注入到 BuildConfig 中供运行时读取
        buildConfigField("String", "SERVER_HOST", "\"$serverHost\"")
        buildConfigField("int",    "SERVER_PORT", "$serverPort")
    }

    buildFeatures {
        buildConfig = true
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
}

dependencies {
    implementation(libs.appcompat)
    implementation(libs.material)
    implementation(libs.activity)
    implementation(libs.constraintlayout)
    testImplementation(libs.junit)
    androidTestImplementation(libs.ext.junit)
    androidTestImplementation(libs.espresso.core)
    implementation("io.socket:socket.io-client:1.0.1")
    implementation("com.google.code.gson:gson:2.8.5")
}
