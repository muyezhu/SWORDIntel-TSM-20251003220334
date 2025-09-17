#!/bin/bash
# Intel Hardware Acceleration Configuration
# INTEL-HARDWARE Agent - Maximum Performance Optimization

echo "⚡ Configuring Intel hardware acceleration for TSM..."

# Check Intel hardware capabilities
echo "🔍 Detecting Intel hardware capabilities..."

# Check for AVX-512 support
if grep -q avx512 /proc/cpuinfo; then
    echo "✅ AVX-512 support detected"
    export TSM_AVX512_ENABLED=1
else
    echo "⚠️ AVX-512 not available - using AVX2 fallback"
    export TSM_AVX512_ENABLED=0
fi

# Check for AES-NI support
if grep -q aes /proc/cpuinfo; then
    echo "✅ AES-NI support detected"
    export TSM_AESNI_ENABLED=1
else
    echo "⚠️ AES-NI not available - using software crypto"
    export TSM_AESNI_ENABLED=0
fi

# Configure CPU performance mode
echo "🖥️ Configuring CPU performance mode..."
if [ -f /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor ]; then
    echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > /dev/null || echo "⚠️ Cannot set performance mode"
fi

# Configure memory optimization
echo "💾 Configuring memory optimization..."
export TSM_MEMORY_OPTIMIZATION=1
export TSM_LARGE_PAGES=1

# Configure threading for 500 sessions
echo "🧵 Configuring threading for 500-session architecture..."
CORES=$(nproc)
export TSM_WORKER_THREADS=$((CORES - 2))  # Reserve 2 cores for system
export TSM_COMPRESSION_THREADS=$((CORES / 2))

echo "📊 Intel hardware configuration:"
echo "  AVX-512: $TSM_AVX512_ENABLED"
echo "  AES-NI: $TSM_AESNI_ENABLED"
echo "  Worker Threads: $TSM_WORKER_THREADS"
echo "  Compression Threads: $TSM_COMPRESSION_THREADS"

echo "✅ Intel hardware acceleration configured"
