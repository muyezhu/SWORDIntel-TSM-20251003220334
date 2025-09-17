#!/bin/bash

# TSM Android Local Build Script - Operation LEVIATHAN
# Alternative to Docker build for network-restricted environments

set -e

echo "🚀 Operation LEVIATHAN - Android Local Build Starting..."

# Check if Android SDK exists
if [ ! -d "$ANDROID_HOME" ] && [ ! -d "$ANDROID_SDK_ROOT" ]; then
    echo "❌ Android SDK not found. Please install Android SDK or set ANDROID_HOME/ANDROID_SDK_ROOT"
    echo "   Download from: https://developer.android.com/studio#command-tools"
    echo "   Or use Android Studio"
    exit 1
fi

# Check if Java is available
if ! command -v java &> /dev/null; then
    echo "❌ Java not found. Please install Java 17 or later"
    echo "   On Ubuntu: sudo apt install openjdk-17-jdk"
    echo "   On macOS: brew install openjdk@17"
    exit 1
fi

echo "✅ Java version:"
java -version

# Check Gradle wrapper
if [ ! -f "./gradlew" ]; then
    echo "❌ Gradle wrapper not found. Please ensure you're in the Android project directory"
    exit 1
fi

# Make gradlew executable
chmod +x ./gradlew

echo "🔧 Building Android APK..."

# Clean and build
./gradlew clean
./gradlew assembleRelease

# Check if APK was created
APK_PATH="app/build/outputs/apk/release/app-release.apk"
if [ -f "$APK_PATH" ]; then
    echo "✅ Operation LEVIATHAN SUCCESS!"
    echo "📱 APK created at: $APK_PATH"
    echo "📊 APK size: $(du -h "$APK_PATH" | cut -f1)"
    echo ""
    echo "🎯 Next steps:"
    echo "   • Test APK on Android device"
    echo "   • Install with: adb install $APK_PATH"
    echo "   • Or transfer to device and install manually"
else
    echo "❌ Operation LEVIATHAN FAILED - APK not found"
    echo "   Check build logs above for errors"
    exit 1
fi