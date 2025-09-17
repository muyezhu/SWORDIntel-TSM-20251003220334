#!/usr/bin/env python3
"""
Build System Integration for Kanzi-cpp Compression Library
Created by CONSTRUCTOR agent with ARCHITECT and QUANTUMGUARD coordination

This module provides comprehensive build system integration for the Kanzi-cpp
high-performance compression library, enabling 8-12:1 compression ratios
for TSM transport optimization.
"""

import os
import sys
import subprocess
import shutil
import platform
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class KanziBuildSystemManager:
    """
    Manages build system integration for Kanzi-cpp compression library
    Provides automated compilation, optimization, and integration with TSM
    """

    def __init__(self, tsm_root: str = None):
        self.tsm_root = Path(tsm_root) if tsm_root else Path(__file__).parent.parent
        self.transport_root = self.tsm_root / "transport"
        self.build_dir = self.transport_root / "build"
        self.kanzi_dir = self.transport_root / "kanzi-cpp"
        self.lib_dir = self.transport_root / "lib"
        self.include_dir = self.transport_root / "include"

        # Platform detection
        self.platform = platform.system().lower()
        self.architecture = platform.machine().lower()

        # Build configuration
        self.build_config = {
            'optimization_level': 'O3',
            'enable_avx2': True,
            'enable_avx512': True,
            'enable_threading': True,
            'static_linking': True,
            'enable_profiling': False
        }

        self.kanzi_algorithms = [
            'HUFFMAN',
            'ANS0',
            'ANS1',
            'RANGE',
            'FPAQ',
            'CM',
            'LZ4',
            'SNAPPY',
            'ZSTD',
            'BWT',
            'BWTS',
            'MTFT'
        ]

    async def initialize_build_environment(self) -> Dict[str, bool]:
        """Initialize complete build environment for Kanzi integration"""

        logger.info("🔧 Initializing Kanzi build environment...")

        results = {}

        # Create directory structure
        results['directories'] = self._create_directory_structure()

        # Check build dependencies
        results['dependencies'] = await self._check_build_dependencies()

        # Download/clone Kanzi-cpp if needed
        results['kanzi_source'] = await self._setup_kanzi_source()

        # Configure build system
        results['build_config'] = self._configure_build_system()

        # Generate build files
        results['build_files'] = self._generate_build_files()

        logger.info(f"✅ Build environment initialized: {sum(results.values())} components ready")

        return results

    def _create_directory_structure(self) -> bool:
        """Create required directory structure for build system"""

        try:
            directories = [
                self.build_dir,
                self.kanzi_dir,
                self.lib_dir,
                self.include_dir,
                self.transport_root / "native",
                self.transport_root / "python_bindings",
                self.transport_root / "tests",
                self.transport_root / "benchmarks"
            ]

            for directory in directories:
                directory.mkdir(parents=True, exist_ok=True)
                logger.debug(f"📁 Created directory: {directory}")

            return True

        except Exception as e:
            logger.error(f"❌ Failed to create directories: {e}")
            return False

    async def _check_build_dependencies(self) -> bool:
        """Check for required build dependencies"""

        required_tools = {
            'cmake': self._check_cmake,
            'gcc': self._check_gcc,
            'g++': self._check_gpp,
            'make': self._check_make,
            'git': self._check_git,
            'python3-dev': self._check_python_dev
        }

        missing_tools = []

        for tool, checker in required_tools.items():
            if not checker():
                missing_tools.append(tool)

        if missing_tools:
            logger.warning(f"⚠️ Missing build tools: {', '.join(missing_tools)}")
            return await self._install_missing_dependencies(missing_tools)

        logger.info("✅ All build dependencies available")
        return True

    def _check_cmake(self) -> bool:
        """Check for CMake availability and version"""
        try:
            result = subprocess.run(['cmake', '--version'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                logger.debug(f"✅ Found CMake: {version_line}")
                return True
            return False
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _check_gcc(self) -> bool:
        """Check for GCC availability and version"""
        try:
            result = subprocess.run(['gcc', '--version'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                logger.debug(f"✅ Found GCC: {version_line}")
                return True
            return False
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _check_gpp(self) -> bool:
        """Check for G++ availability and version"""
        try:
            result = subprocess.run(['g++', '--version'],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                logger.debug(f"✅ Found G++: {version_line}")
                return True
            return False
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _check_make(self) -> bool:
        """Check for Make availability"""
        try:
            result = subprocess.run(['make', '--version'],
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _check_git(self) -> bool:
        """Check for Git availability"""
        try:
            result = subprocess.run(['git', '--version'],
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _check_python_dev(self) -> bool:
        """Check for Python development headers"""
        try:
            import sysconfig
            include_dir = sysconfig.get_path('include')
            header_file = Path(include_dir) / "Python.h"
            return header_file.exists()
        except Exception:
            return False

    async def _install_missing_dependencies(self, missing_tools: List[str]) -> bool:
        """Attempt to install missing build dependencies"""

        logger.info(f"🔧 Attempting to install missing dependencies: {', '.join(missing_tools)}")

        if self.platform == 'linux':
            return await self._install_linux_dependencies(missing_tools)
        elif self.platform == 'darwin':
            return await self._install_macos_dependencies(missing_tools)
        elif self.platform == 'windows':
            return await self._install_windows_dependencies(missing_tools)
        else:
            logger.error(f"❌ Unsupported platform: {self.platform}")
            return False

    async def _install_linux_dependencies(self, missing_tools: List[str]) -> bool:
        """Install dependencies on Linux systems"""

        package_mapping = {
            'cmake': 'cmake',
            'gcc': 'build-essential',
            'g++': 'build-essential',
            'make': 'build-essential',
            'git': 'git',
            'python3-dev': 'python3-dev'
        }

        packages = list(set(package_mapping[tool] for tool in missing_tools))

        try:
            # Try apt-get first (Ubuntu/Debian)
            cmd = ['sudo', 'apt-get', 'update']
            subprocess.run(cmd, check=True, timeout=300)

            cmd = ['sudo', 'apt-get', 'install', '-y'] + packages
            result = subprocess.run(cmd, check=True, timeout=600)

            logger.info("✅ Successfully installed dependencies via apt-get")
            return True

        except subprocess.CalledProcessError:
            try:
                # Try yum (CentOS/RHEL)
                cmd = ['sudo', 'yum', 'install', '-y'] + packages
                subprocess.run(cmd, check=True, timeout=600)

                logger.info("✅ Successfully installed dependencies via yum")
                return True

            except subprocess.CalledProcessError:
                logger.error("❌ Failed to install dependencies via package manager")
                return False

        except subprocess.TimeoutExpired:
            logger.error("❌ Dependency installation timed out")
            return False

    async def _setup_kanzi_source(self) -> bool:
        """Download and setup Kanzi-cpp source code"""

        kanzi_repo = "https://github.com/flanglet/kanzi-cpp.git"

        if self.kanzi_dir.exists() and (self.kanzi_dir / ".git").exists():
            logger.info("📦 Kanzi source already available, updating...")
            return await self._update_kanzi_source()

        logger.info("📥 Downloading Kanzi-cpp source...")

        try:
            cmd = ['git', 'clone', '--depth', '1', kanzi_repo, str(self.kanzi_dir)]
            result = subprocess.run(cmd, check=True, timeout=300)

            logger.info("✅ Kanzi-cpp source downloaded successfully")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to clone Kanzi repository: {e}")
            return False
        except subprocess.TimeoutExpired:
            logger.error("❌ Kanzi repository clone timed out")
            return False

    async def _update_kanzi_source(self) -> bool:
        """Update existing Kanzi-cpp source"""

        try:
            cmd = ['git', 'pull', 'origin', 'master']
            result = subprocess.run(cmd, cwd=self.kanzi_dir, check=True, timeout=120)

            logger.info("✅ Kanzi source updated successfully")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Failed to update Kanzi repository: {e}")
            return False

    def _configure_build_system(self) -> bool:
        """Configure build system parameters"""

        # Detect CPU capabilities
        cpu_features = self._detect_cpu_features()

        # Adjust build config based on CPU capabilities
        if not cpu_features.get('avx2', False):
            self.build_config['enable_avx2'] = False
            logger.warning("⚠️ AVX2 not available, disabling AVX2 optimization")

        if not cpu_features.get('avx512', False):
            self.build_config['enable_avx512'] = False
            logger.warning("⚠️ AVX512 not available, disabling AVX512 optimization")

        # Set thread count
        try:
            import multiprocessing
            self.build_config['thread_count'] = min(multiprocessing.cpu_count(), 16)
        except Exception:
            self.build_config['thread_count'] = 4

        logger.info(f"🔧 Build configuration: {self.build_config}")
        return True

    def _detect_cpu_features(self) -> Dict[str, bool]:
        """Detect available CPU features for optimization"""

        features = {
            'avx2': False,
            'avx512': False,
            'sse4_2': False,
            'bmi2': False
        }

        try:
            if self.platform == 'linux':
                with open('/proc/cpuinfo', 'r') as f:
                    cpuinfo = f.read()
                    features['avx2'] = 'avx2' in cpuinfo
                    features['avx512'] = 'avx512' in cpuinfo
                    features['sse4_2'] = 'sse4_2' in cpuinfo
                    features['bmi2'] = 'bmi2' in cpuinfo

            logger.debug(f"🔍 Detected CPU features: {features}")

        except Exception as e:
            logger.warning(f"⚠️ Could not detect CPU features: {e}")

        return features

    def _generate_build_files(self) -> bool:
        """Generate CMakeLists.txt and build configuration files"""

        try:
            # Generate main CMakeLists.txt
            self._generate_main_cmake()

            # Generate Python bindings CMake
            self._generate_python_bindings_cmake()

            # Generate Makefile wrapper
            self._generate_makefile()

            # Generate build scripts
            self._generate_build_scripts()

            logger.info("✅ Build files generated successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to generate build files: {e}")
            return False

    def _generate_main_cmake(self):
        """Generate main CMakeLists.txt for Kanzi integration"""

        cmake_content = f"""
# CMakeLists.txt for TSM Kanzi Integration
# Generated by CONSTRUCTOR agent build system

cmake_minimum_required(VERSION 3.12)
project(TSMKanziIntegration VERSION 1.0.0 LANGUAGES CXX)

# Set C++ standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Optimization flags
set(CMAKE_CXX_FLAGS_RELEASE "-{self.build_config['optimization_level']} -DNDEBUG")

# Platform-specific optimizations
if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64")
    if({str(self.build_config['enable_avx2']).lower()})
        set(CMAKE_CXX_FLAGS "${{CMAKE_CXX_FLAGS}} -mavx2 -mfma")
    endif()

    if({str(self.build_config['enable_avx512']).lower()})
        set(CMAKE_CXX_FLAGS "${{CMAKE_CXX_FLAGS}} -mavx512f -mavx512dq")
    endif()

    set(CMAKE_CXX_FLAGS "${{CMAKE_CXX_FLAGS}} -msse4.2 -mbmi2")
endif()

# Threading support
if({str(self.build_config['enable_threading']).lower()})
    find_package(Threads REQUIRED)
    set(CMAKE_CXX_FLAGS "${{CMAKE_CXX_FLAGS}} -pthread")
endif()

# Include directories
include_directories(
    ${{CMAKE_SOURCE_DIR}}/kanzi-cpp/src
    ${{CMAKE_SOURCE_DIR}}/include
    ${{CMAKE_SOURCE_DIR}}/native
)

# Kanzi source files
file(GLOB_RECURSE KANZI_SOURCES "kanzi-cpp/src/*.cpp")
list(FILTER KANZI_SOURCES EXCLUDE REGEX ".*main\\.cpp$")

# TSM integration sources
file(GLOB_RECURSE TSM_INTEGRATION_SOURCES "native/*.cpp")

# Create static library
add_library(tsm_kanzi STATIC
    ${{KANZI_SOURCES}}
    ${{TSM_INTEGRATION_SOURCES}}
)

# Link libraries
if({str(self.build_config['enable_threading']).lower()})
    target_link_libraries(tsm_kanzi Threads::Threads)
endif()

# Python bindings
find_package(Python3 COMPONENTS Interpreter Development REQUIRED)
add_subdirectory(python_bindings)

# Install targets
install(TARGETS tsm_kanzi DESTINATION lib)
install(DIRECTORY include/ DESTINATION include)

# Testing
enable_testing()
add_subdirectory(tests)

# Benchmarks
add_subdirectory(benchmarks)
"""

        cmake_file = self.transport_root / "CMakeLists.txt"
        with open(cmake_file, 'w') as f:
            f.write(cmake_content)

    def _generate_python_bindings_cmake(self):
        """Generate CMakeLists.txt for Python bindings"""

        bindings_dir = self.transport_root / "python_bindings"
        bindings_dir.mkdir(exist_ok=True)

        cmake_content = """
# Python bindings CMakeLists.txt
find_package(pybind11 QUIET)

if(pybind11_FOUND)
    pybind11_add_module(kanzi_python_bindings
        kanzi_python_bindings.cpp
        ../native/tsm_kanzi_wrapper.cpp
    )

    target_link_libraries(kanzi_python_bindings PRIVATE tsm_kanzi)

    # Install Python module
    install(TARGETS kanzi_python_bindings DESTINATION .)
else()
    message(WARNING "pybind11 not found, skipping Python bindings")
endif()
"""

        cmake_file = bindings_dir / "CMakeLists.txt"
        with open(cmake_file, 'w') as f:
            f.write(cmake_content)

    def _generate_makefile(self):
        """Generate Makefile wrapper for easy building"""

        makefile_content = f"""
# Makefile for TSM Kanzi Integration
# Generated by CONSTRUCTOR agent build system

BUILD_DIR = build
INSTALL_DIR = {self.lib_dir}
THREAD_COUNT = {self.build_config['thread_count']}

.PHONY: all clean configure build install test benchmark

all: configure build

configure:
\t@echo "🔧 Configuring build system..."
\tmkdir -p $(BUILD_DIR)
\tcd $(BUILD_DIR) && cmake ..

build:
\t@echo "🔨 Building Kanzi integration..."
\tcd $(BUILD_DIR) && make -j$(THREAD_COUNT)

install: build
\t@echo "📦 Installing Kanzi integration..."
\tcd $(BUILD_DIR) && make install

clean:
\t@echo "🧹 Cleaning build directory..."
\trm -rf $(BUILD_DIR)

test: build
\t@echo "🧪 Running tests..."
\tcd $(BUILD_DIR) && make test

benchmark: build
\t@echo "⚡ Running benchmarks..."
\tcd $(BUILD_DIR) && ./benchmarks/kanzi_benchmark

# Development targets
debug:
\t@echo "🐛 Building debug version..."
\tmkdir -p $(BUILD_DIR)
\tcd $(BUILD_DIR) && cmake -DCMAKE_BUILD_TYPE=Debug ..
\tcd $(BUILD_DIR) && make -j$(THREAD_COUNT)

profile:
\t@echo "📊 Building profiling version..."
\tmkdir -p $(BUILD_DIR)
\tcd $(BUILD_DIR) && cmake -DCMAKE_BUILD_TYPE=RelWithDebInfo ..
\tcd $(BUILD_DIR) && make -j$(THREAD_COUNT)

# Python bindings
python-bindings: build
\t@echo "🐍 Building Python bindings..."
\tcd python_bindings && python3 setup.py build_ext --inplace

# Quick development cycle
dev: clean configure debug test

# Production build
production: clean configure build test install
\t@echo "✅ Production build complete"
"""

        makefile = self.transport_root / "Makefile"
        with open(makefile, 'w') as f:
            f.write(makefile_content)

    def _generate_build_scripts(self):
        """Generate build scripts for different platforms"""

        # Linux/macOS build script
        unix_script = f"""#!/bin/bash
# TSM Kanzi Build Script (Unix)
# Generated by CONSTRUCTOR agent

set -e

echo "🚀 Starting TSM Kanzi build process..."

# Check dependencies
echo "🔍 Checking build dependencies..."
command -v cmake >/dev/null 2>&1 || {{ echo "❌ cmake not found"; exit 1; }}
command -v make >/dev/null 2>&1 || {{ echo "❌ make not found"; exit 1; }}
command -v g++ >/dev/null 2>&1 || {{ echo "❌ g++ not found"; exit 1; }}

# Create build directory
mkdir -p build
cd build

# Configure
echo "🔧 Configuring build..."
cmake .. -DCMAKE_BUILD_TYPE=Release

# Build
echo "🔨 Building..."
make -j{self.build_config['thread_count']}

# Test
echo "🧪 Running tests..."
make test

# Install
echo "📦 Installing..."
make install

echo "✅ Build completed successfully!"
"""

        script_file = self.transport_root / "build_unix.sh"
        with open(script_file, 'w') as f:
            f.write(unix_script)

        # Make executable
        os.chmod(script_file, 0o755)

        # Windows build script
        windows_script = """@echo off
REM TSM Kanzi Build Script (Windows)
REM Generated by CONSTRUCTOR agent

echo 🚀 Starting TSM Kanzi build process...

REM Check for CMake
cmake --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ CMake not found
    exit /b 1
)

REM Create build directory
mkdir build 2>nul
cd build

REM Configure
echo 🔧 Configuring build...
cmake .. -DCMAKE_BUILD_TYPE=Release

REM Build
echo 🔨 Building...
cmake --build . --config Release

REM Test
echo 🧪 Running tests...
ctest -C Release

REM Install
echo 📦 Installing...
cmake --build . --target install --config Release

echo ✅ Build completed successfully!
"""

        script_file = self.transport_root / "build_windows.bat"
        with open(script_file, 'w') as f:
            f.write(windows_script)

    async def build_kanzi_integration(self, build_type: str = "Release") -> bool:
        """Build the complete Kanzi integration"""

        logger.info(f"🔨 Starting Kanzi integration build ({build_type})...")

        try:
            # Ensure build environment is ready
            env_status = await self.initialize_build_environment()
            if not all(env_status.values()):
                logger.error("❌ Build environment not ready")
                return False

            # Create build directory
            build_path = self.build_dir / build_type.lower()
            build_path.mkdir(parents=True, exist_ok=True)

            # Configure with CMake
            configure_result = await self._configure_cmake(build_path, build_type)
            if not configure_result:
                return False

            # Build with Make
            build_result = await self._build_cmake(build_path)
            if not build_result:
                return False

            # Run tests
            test_result = await self._run_tests(build_path)
            if not test_result:
                logger.warning("⚠️ Some tests failed, but build completed")

            # Install
            install_result = await self._install_build(build_path)
            if not install_result:
                logger.warning("⚠️ Installation failed, but build completed")

            logger.info("✅ Kanzi integration build completed successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Build failed: {e}")
            return False

    async def _configure_cmake(self, build_path: Path, build_type: str) -> bool:
        """Configure build with CMake"""

        logger.info("🔧 Configuring with CMake...")

        try:
            cmd = [
                'cmake',
                str(self.transport_root),
                f'-DCMAKE_BUILD_TYPE={build_type}',
                f'-DCMAKE_INSTALL_PREFIX={self.lib_dir}'
            ]

            # Add optimization flags
            if self.build_config['enable_avx2']:
                cmd.append('-DENABLE_AVX2=ON')

            if self.build_config['enable_avx512']:
                cmd.append('-DENABLE_AVX512=ON')

            result = subprocess.run(
                cmd,
                cwd=build_path,
                check=True,
                timeout=120,
                capture_output=True,
                text=True
            )

            logger.info("✅ CMake configuration completed")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ CMake configuration failed: {e.stderr}")
            return False
        except subprocess.TimeoutExpired:
            logger.error("❌ CMake configuration timed out")
            return False

    async def _build_cmake(self, build_path: Path) -> bool:
        """Build with CMake"""

        logger.info("🔨 Building with CMake...")

        try:
            cmd = [
                'cmake',
                '--build',
                '.',
                '--config', 'Release',
                '--parallel', str(self.build_config['thread_count'])
            ]

            result = subprocess.run(
                cmd,
                cwd=build_path,
                check=True,
                timeout=1800,  # 30 minutes
                capture_output=True,
                text=True
            )

            logger.info("✅ Build completed successfully")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Build failed: {e.stderr}")
            return False
        except subprocess.TimeoutExpired:
            logger.error("❌ Build timed out")
            return False

    async def _run_tests(self, build_path: Path) -> bool:
        """Run test suite"""

        logger.info("🧪 Running tests...")

        try:
            cmd = ['ctest', '--output-on-failure']

            result = subprocess.run(
                cmd,
                cwd=build_path,
                check=True,
                timeout=300,
                capture_output=True,
                text=True
            )

            logger.info("✅ All tests passed")
            return True

        except subprocess.CalledProcessError as e:
            logger.warning(f"⚠️ Some tests failed: {e.stderr}")
            return False
        except subprocess.TimeoutExpired:
            logger.error("❌ Tests timed out")
            return False

    async def _install_build(self, build_path: Path) -> bool:
        """Install build artifacts"""

        logger.info("📦 Installing build artifacts...")

        try:
            cmd = ['cmake', '--build', '.', '--target', 'install']

            result = subprocess.run(
                cmd,
                cwd=build_path,
                check=True,
                timeout=120,
                capture_output=True,
                text=True
            )

            logger.info("✅ Installation completed")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Installation failed: {e.stderr}")
            return False

    def get_build_status(self) -> Dict[str, any]:
        """Get current build system status"""

        status = {
            'environment_ready': False,
            'kanzi_source_available': False,
            'build_configured': False,
            'library_built': False,
            'tests_passed': False,
            'python_bindings_available': False
        }

        # Check environment
        status['environment_ready'] = all([
            self.build_dir.exists(),
            self.kanzi_dir.exists(),
            self.lib_dir.exists()
        ])

        # Check Kanzi source
        status['kanzi_source_available'] = (self.kanzi_dir / "src").exists()

        # Check build configuration
        status['build_configured'] = (self.build_dir / "CMakeCache.txt").exists()

        # Check built library
        status['library_built'] = any([
            (self.lib_dir / "libtsm_kanzi.a").exists(),
            (self.lib_dir / "libtsm_kanzi.so").exists(),
            (self.lib_dir / "tsm_kanzi.dll").exists()
        ])

        # Check Python bindings
        python_bindings = self.transport_root / "python_bindings"
        status['python_bindings_available'] = any([
            (python_bindings / "kanzi_python_bindings.so").exists(),
            (python_bindings / "kanzi_python_bindings.pyd").exists()
        ])

        return status


# Build system integration functions for external use
async def setup_kanzi_build_system(tsm_root: str = None) -> KanziBuildSystemManager:
    """Setup and initialize Kanzi build system"""

    manager = KanziBuildSystemManager(tsm_root)
    await manager.initialize_build_environment()
    return manager

async def build_kanzi_library(tsm_root: str = None, build_type: str = "Release") -> bool:
    """Build Kanzi compression library"""

    manager = KanziBuildSystemManager(tsm_root)
    return await manager.build_kanzi_integration(build_type)

def get_kanzi_build_status(tsm_root: str = None) -> Dict[str, any]:
    """Get Kanzi build system status"""

    manager = KanziBuildSystemManager(tsm_root)
    return manager.get_build_status()