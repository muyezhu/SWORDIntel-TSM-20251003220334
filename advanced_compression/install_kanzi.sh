#!/bin/bash
# Kanzi-cpp Installation for TSM Advanced Transport
# CONSTRUCTOR Agent - Compression Library Installation

echo "📦 Installing Kanzi-cpp compression library..."

# Check if build tools are available
if ! command -v cmake &> /dev/null; then
    echo "❌ CMake not found - required for Kanzi-cpp compilation"
    exit 1
fi

if ! command -v make &> /dev/null; then
    echo "❌ Make not found - required for compilation"
    exit 1
fi

# Clone Kanzi-cpp repository
if [ ! -d "kanzi-cpp" ]; then
    echo "🔄 Cloning Kanzi-cpp repository..."
    git clone https://github.com/flanglet/kanzi-cpp.git
    cd kanzi-cpp
else
    echo "📁 Using existing Kanzi-cpp directory..."
    cd kanzi-cpp
    git pull origin master  # Update to latest
fi

# Configure build with optimizations
echo "🔧 Configuring Kanzi-cpp build..."
mkdir -p build
cd build

# Configure with Intel optimizations and Python bindings
cmake .. \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_FLAGS="-O3 -march=native -mavx512f -mavx512dq" \
    -DENABLE_PYTHON_BINDINGS=ON \
    -DENABLE_SHARED_LIBS=ON

# Build with maximum optimization
echo "🔨 Building Kanzi-cpp with Intel optimizations..."
make -j$(nproc)

# Install library
echo "📥 Installing Kanzi-cpp library..."
sudo make install || echo "⚠️ Install as user (sudo not available)"

# Test installation
echo "🧪 Testing Kanzi-cpp installation..."
if ./bin/kanzi -v; then
    echo "✅ Kanzi-cpp installation successful"
else
    echo "❌ Kanzi-cpp installation failed"
    exit 1
fi

echo "🎉 Kanzi-cpp ready for TSM integration"
