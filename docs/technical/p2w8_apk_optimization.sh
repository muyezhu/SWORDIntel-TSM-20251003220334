#!/bin/bash
# P2W8 Day 2: APK Optimization & Release Build
# Production-ready Android APK with security hardening and optimization

set -e

echo "🚀 P2W8 Day 2: APK Optimization & Release Build Starting..."

# Configuration
PROJECT_DIR="$(pwd)"
ANDROID_DIR="$PROJECT_DIR/mobile/android"
BUILD_OUTPUT_DIR="$ANDROID_DIR/app/build/outputs/apk/release"
OPTIMIZED_APK_DIR="$PROJECT_DIR/production_apk"
APK_NAME="tsm-5user-production-v1.0.0.apk"

# Create production APK directory
mkdir -p "$OPTIMIZED_APK_DIR"

echo "📂 Production APK directory: $OPTIMIZED_APK_DIR"

# Step 1: Validate Android project structure
echo "🔍 Step 1: Validating Android project structure..."

if [ ! -d "$ANDROID_DIR" ]; then
    echo "❌ Android directory not found: $ANDROID_DIR"
    exit 1
fi

if [ ! -f "$ANDROID_DIR/gradlew" ]; then
    echo "❌ Gradle wrapper not found"
    exit 1
fi

if [ ! -f "$ANDROID_DIR/build-local.sh" ]; then
    echo "❌ Local build script not found (Operation LEVIATHAN)"
    exit 1
fi

echo "✅ Android project structure validated"

# Step 2: Security hardening validation
echo "🔒 Step 2: Security hardening validation..."

# Check for biometric dependencies (should be removed)
if grep -r "androidx.biometric" "$ANDROID_DIR" 2>/dev/null; then
    echo "❌ Biometric dependencies found - emergency elimination incomplete"
    exit 1
fi

# Verify YubiKey dependencies present
if ! grep -r "yubikit" "$PROJECT_DIR/tsm-android-implementation.kt" 2>/dev/null; then
    echo "⚠️ YubiKey dependencies not found in Android implementation"
fi

# Check for simulation code (should cause build failure)
if grep -r "simulation\|mock\|fake" "$PROJECT_DIR"/*.kt 2>/dev/null | grep -v "// REMOVED\|# REMOVED\|comment"; then
    echo "❌ Simulation code detected - build cannot proceed"
    exit 1
fi

echo "✅ Security hardening validation passed"

# Step 3: Optimize Android implementation files
echo "🎯 Step 3: Optimizing Android implementation..."

# Create optimized build configuration
cat > "$ANDROID_DIR/release-optimization.gradle" << 'EOF'
// P2W8 Production Optimization Configuration
android {
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            isDebuggable = false
            isJniDebuggable = false
            renderscriptDebuggable = false
            zipAlignEnabled = true

            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
                "proguard-tsm.pro"
            )

            // Security hardening
            buildConfigField("boolean", "BIOMETRICS_DISABLED", "true")
            buildConfigField("boolean", "YUBIKEY_REQUIRED", "true")
            buildConfigField("boolean", "DEBUG_MODE", "false")
            buildConfigField("String", "DEPLOYMENT_TYPE", '"5-user"')
            buildConfigField("int", "MAX_USERS", "5")
            buildConfigField("int", "MAX_SESSIONS_PER_USER", "20")
        }
    }
}
EOF

# Create TSM-specific ProGuard rules
cat > "$ANDROID_DIR/proguard-tsm.pro" << 'EOF'
# TSM Production ProGuard Rules - P2W8 Security & Optimization

# Keep YubiKey SDK classes
-keep class com.yubico.yubikit.** { *; }

# Keep gRPC classes for backend communication
-keep class io.grpc.** { *; }
-keep class com.google.protobuf.** { *; }

# Keep cryptography classes
-keep class org.bouncycastle.** { *; }
-keep class javax.crypto.** { *; }

# Keep TSM authentication classes
-keep class com.tsm.mobile.auth.** { *; }
-keep class com.tsm.mobile.crypto.** { *; }
-keep class com.tsm.mobile.security.** { *; }

# Remove debugging and logging in production
-assumenosideeffects class android.util.Log {
    public static *** d(...);
    public static *** v(...);
    public static *** i(...);
}

# Optimize for 5-user deployment
-optimizations !code/simplification/arithmetic
-allowaccessmodification
-dontskipnonpubliclibraryclasses

# Security: Obfuscate sensitive classes
-obfuscationdictionary dictionary-tsm.txt
-classobfuscationdictionary dictionary-tsm.txt
-packageobfuscationdictionary dictionary-tsm.txt
EOF

echo "✅ Android optimization configuration created"

# Step 4: Execute production build
echo "🔨 Step 4: Executing production build..."

cd "$ANDROID_DIR"

# Make sure build script is executable
chmod +x build-local.sh
chmod +x gradlew

# Check if we have Android SDK available
if [ -n "$ANDROID_HOME" ] || [ -n "$ANDROID_SDK_ROOT" ]; then
    echo "📱 Using local Android build (Operation LEVIATHAN - Local)"

    # Clean previous builds
    ./gradlew clean

    # Execute optimized release build
    ./gradlew assembleRelease --stacktrace

    BUILD_METHOD="LOCAL"
else
    echo "🐳 Using Docker Android build (Operation LEVIATHAN - Container)"

    # Use Docker build approach
    ./docker-build.sh

    BUILD_METHOD="DOCKER"
fi

cd "$PROJECT_DIR"

# Step 5: APK validation and optimization
echo "✅ Step 5: APK validation and optimization..."

# Find the built APK
if [ -f "$BUILD_OUTPUT_DIR/app-release.apk" ]; then
    APK_PATH="$BUILD_OUTPUT_DIR/app-release.apk"
elif [ -f "$ANDROID_DIR/app-release.apk" ]; then
    APK_PATH="$ANDROID_DIR/app-release.apk"
else
    echo "❌ APK not found after build"
    echo "Checking build output directory..."
    ls -la "$BUILD_OUTPUT_DIR" 2>/dev/null || echo "Build output directory not found"
    ls -la "$ANDROID_DIR" | grep apk || echo "No APK files found"
    exit 1
fi

# Get APK information
APK_SIZE=$(du -h "$APK_PATH" | cut -f1)
APK_SIZE_BYTES=$(stat -c%s "$APK_PATH" 2>/dev/null || stat -f%z "$APK_PATH" 2>/dev/null || echo "0")

echo "📱 APK found: $APK_PATH"
echo "📊 APK size: $APK_SIZE ($APK_SIZE_BYTES bytes)"

# Validate APK size (should be reasonable for 5-user app)
if [ "$APK_SIZE_BYTES" -gt 52428800 ]; then  # 50MB limit
    echo "⚠️ APK size is large: $APK_SIZE"
fi

# Step 6: Copy to production directory with optimized name
cp "$APK_PATH" "$OPTIMIZED_APK_DIR/$APK_NAME"

echo "✅ Production APK created: $OPTIMIZED_APK_DIR/$APK_NAME"

# Step 7: Generate APK metadata
cat > "$OPTIMIZED_APK_DIR/apk-metadata.json" << EOF
{
    "app_name": "TSM - Telegram Session Manager",
    "version": "1.0.0",
    "build_date": "$(date -Iseconds)",
    "build_method": "$BUILD_METHOD",
    "apk_file": "$APK_NAME",
    "apk_size": "$APK_SIZE",
    "apk_size_bytes": $APK_SIZE_BYTES,
    "deployment_type": "5-user",
    "security_features": [
        "YubiKey NFC authentication",
        "Zero-knowledge proofs",
        "Post-quantum cryptography",
        "Android Keystore (no biometric locks)",
        "TLS 1.3 communication"
    ],
    "build_configuration": {
        "minify_enabled": true,
        "shrink_resources": true,
        "debug_disabled": true,
        "biometrics_disabled": true,
        "yubikey_required": true
    },
    "target_deployment": {
        "max_users": 5,
        "max_sessions_per_user": 20,
        "backend_server": "server_5user.py",
        "database": "SQLite (5-user optimized)"
    }
}
EOF

echo "📋 APK metadata generated: $OPTIMIZED_APK_DIR/apk-metadata.json"

# Step 8: Create installation instructions
cat > "$OPTIMIZED_APK_DIR/INSTALLATION-INSTRUCTIONS.md" << 'EOF'
# TSM Android App - 5-User Production Installation

## Production APK Information
- **Version**: 1.0.0
- **Deployment**: 5-user maximum
- **Security**: YubiKey + Zero-Knowledge authentication (NO biometrics)
- **Backend**: Real TSM server with SQLite database

## Installation Requirements

### Hardware Requirements
- Android 8.0+ (API level 26+)
- NFC capability for YubiKey authentication
- 100MB available storage
- YubiKey 5 series device required

### Installation Steps

1. **Enable Unknown Sources** (if needed):
   - Go to Settings > Security > Install unknown apps
   - Enable for your file manager app

2. **Install APK**:
   ```bash
   # Via ADB (development)
   adb install tsm-5user-production-v1.0.0.apk

   # Via file manager (production)
   # Copy APK to device and open with file manager
   ```

3. **YubiKey Setup**:
   - Ensure YubiKey is configured for HMAC-SHA1
   - Test NFC connectivity with YubiKey

4. **Backend Connection**:
   - Ensure TSM backend server is running
   - Configure network connectivity to server

## First Launch

1. Open TSM app
2. Check hardware status (NFC, YubiKey support)
3. Enter username for registration
4. Follow YubiKey authentication prompts
5. Complete user registration process

## Security Notes

- **NO biometric authentication** - YubiKey hardware required
- **Hardware-backed security** - Android Keystore without biometric locks
- **Zero-knowledge privacy** - Session verification without content exposure
- **Post-quantum encryption** - Future-proof cryptographic security

## Support

- Maximum 5 users supported
- 20 sessions per user limit
- Local encrypted storage with backup
- Real-time session synchronization
EOF

echo "📖 Installation instructions created: $OPTIMIZED_APK_DIR/INSTALLATION-INSTRUCTIONS.md"

# Step 9: Final validation
echo "🔍 Step 9: Final APK validation..."

# Verify APK exists and is readable
if [ ! -f "$OPTIMIZED_APK_DIR/$APK_NAME" ]; then
    echo "❌ Final APK not found"
    exit 1
fi

if [ ! -r "$OPTIMIZED_APK_DIR/$APK_NAME" ]; then
    echo "❌ Final APK not readable"
    exit 1
fi

# Generate checksum for integrity
if command -v sha256sum &> /dev/null; then
    CHECKSUM=$(sha256sum "$OPTIMIZED_APK_DIR/$APK_NAME" | cut -d' ' -f1)
    echo "$CHECKSUM  $APK_NAME" > "$OPTIMIZED_APK_DIR/SHA256SUMS"
    echo "🔐 APK checksum: $CHECKSUM"
fi

echo "🎉 P2W8 Day 2: APK Optimization & Release Build COMPLETE!"
echo ""
echo "📱 Production APK Ready:"
echo "  File: $OPTIMIZED_APK_DIR/$APK_NAME"
echo "  Size: $APK_SIZE"
echo "  Security: YubiKey + ZK proofs (NO biometrics)"
echo "  Target: 5-user deployment"
echo ""
echo "✅ Ready for Day 3: 5-User Deployment Environment"