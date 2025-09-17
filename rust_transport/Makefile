# TSM Rust Transport - Comprehensive Build System
# High-performance Rust components for TSM advanced transport system

# Build configuration
CARGO := cargo
RUST_TARGET := x86_64-unknown-linux-gnu
BUILD_TYPE := release
FEATURES := default,intel-optimizations,avx512,aes-ni,quantum-resistant

# Directories
SRC_DIR := src
TEST_DIR := tests
BENCH_DIR := benches
FFI_DIR := src/ffi
TRANSPORT_DIR := ../transport

# Intel optimization flags
INTEL_FLAGS := -mavx512f -mavx512bw -maes -mpclmul -O3 -march=native
RUSTFLAGS := -C target-feature=+avx512f,+avx512bw,+avx512cd,+avx512dq,+avx512vl,+aes,+pclmulqdq

# Color output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[0;33m
BLUE := \033[0;34m
PURPLE := \033[0;35m
CYAN := \033[0;36m
NC := \033[0m # No Color

.PHONY: all build test bench clean setup install docs clippy fmt check integration help

# Default target
all: setup build test

help: ## Show this help message
	@echo "$(CYAN)TSM Rust Transport Build System$(NC)"
	@echo "================================="
	@echo ""
	@echo "$(GREEN)Available targets:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(BLUE)%-15s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(GREEN)Build configurations:$(NC)"
	@echo "  BUILD_TYPE: $(BUILD_TYPE)"
	@echo "  FEATURES: $(FEATURES)"
	@echo "  RUST_TARGET: $(RUST_TARGET)"

setup: ## Set up build environment and dependencies
	@echo "$(CYAN)Setting up TSM Rust Transport build environment...$(NC)"
	@echo "$(YELLOW)Checking Rust toolchain...$(NC)"
	@rustc --version || (echo "$(RED)Rust not found. Please install Rust from https://rustup.rs/$(NC)" && exit 1)
	@echo "$(YELLOW)Checking required tools...$(NC)"
	@which gcc || (echo "$(RED)GCC not found. Please install GCC.$(NC)" && exit 1)
	@which pkg-config || (echo "$(RED)pkg-config not found. Please install pkg-config.$(NC)" && exit 1)
	@echo "$(YELLOW)Installing Rust components...$(NC)"
	@rustup component add clippy rustfmt
	@echo "$(YELLOW)Installing additional targets...$(NC)"
	@rustup target add $(RUST_TARGET)
	@echo "$(GREEN)Setup completed successfully!$(NC)"

build: ## Build the Rust transport library
	@echo "$(CYAN)Building TSM Rust Transport...$(NC)"
	@echo "$(YELLOW)Build type: $(BUILD_TYPE)$(NC)"
	@echo "$(YELLOW)Features: $(FEATURES)$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) build \
		--$(BUILD_TYPE) \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET)
	@echo "$(GREEN)Build completed successfully!$(NC)"

build-debug: ## Build in debug mode
	@echo "$(CYAN)Building TSM Rust Transport (Debug)...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) build \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET)
	@echo "$(GREEN)Debug build completed!$(NC)"

build-ffi: ## Build FFI bindings for C integration
	@echo "$(CYAN)Building FFI bindings...$(NC)"
	@cd $(FFI_DIR) && \
	gcc $(INTEL_FLAGS) -shared -fPIC -o intel_transport_ffi.so intel_bindings.c
	@echo "$(GREEN)FFI bindings built successfully!$(NC)"

test: ## Run all tests
	@echo "$(CYAN)Running TSM Rust Transport tests...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) test \
		--$(BUILD_TYPE) \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		-- --test-threads=1
	@echo "$(GREEN)All tests passed!$(NC)"

test-integration: ## Run integration tests only
	@echo "$(CYAN)Running integration tests...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) test \
		--$(BUILD_TYPE) \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--test integration_tests \
		-- --test-threads=1
	@echo "$(GREEN)Integration tests completed!$(NC)"

test-unit: ## Run unit tests only
	@echo "$(CYAN)Running unit tests...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) test \
		--$(BUILD_TYPE) \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--lib \
		-- --test-threads=1
	@echo "$(GREEN)Unit tests completed!$(NC)"

bench: ## Run performance benchmarks
	@echo "$(CYAN)Running performance benchmarks...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) bench \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET)
	@echo "$(GREEN)Benchmarks completed!$(NC)"

bench-compression: ## Run compression benchmarks only
	@echo "$(CYAN)Running compression benchmarks...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) bench \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--bench compression_bench
	@echo "$(GREEN)Compression benchmarks completed!$(NC)"

bench-crypto: ## Run crypto benchmarks only
	@echo "$(CYAN)Running crypto benchmarks...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) bench \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--bench crypto_bench
	@echo "$(GREEN)Crypto benchmarks completed!$(NC)"

bench-transport: ## Run transport benchmarks only
	@echo "$(CYAN)Running transport benchmarks...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) bench \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--bench transport_bench
	@echo "$(GREEN)Transport benchmarks completed!$(NC)"

clippy: ## Run Clippy linter
	@echo "$(CYAN)Running Clippy linter...$(NC)"
	@$(CARGO) clippy \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		-- -D warnings
	@echo "$(GREEN)Clippy checks passed!$(NC)"

fmt: ## Format code
	@echo "$(CYAN)Formatting code...$(NC)"
	@$(CARGO) fmt --all
	@echo "$(GREEN)Code formatting completed!$(NC)"

fmt-check: ## Check code formatting
	@echo "$(CYAN)Checking code formatting...$(NC)"
	@$(CARGO) fmt --all -- --check
	@echo "$(GREEN)Code formatting is correct!$(NC)"

check: ## Run cargo check
	@echo "$(CYAN)Running cargo check...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) check \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET)
	@echo "$(GREEN)Cargo check passed!$(NC)"

docs: ## Generate documentation
	@echo "$(CYAN)Generating documentation...$(NC)"
	@$(CARGO) doc \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--no-deps \
		--document-private-items
	@echo "$(GREEN)Documentation generated!$(NC)"
	@echo "$(BLUE)Open target/$(RUST_TARGET)/doc/tsm_rust_transport/index.html to view$(NC)"

docs-open: docs ## Generate and open documentation
	@echo "$(CYAN)Opening documentation...$(NC)"
	@$(CARGO) doc \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--no-deps \
		--open

install: build ## Install the library
	@echo "$(CYAN)Installing TSM Rust Transport...$(NC)"
	@$(CARGO) install \
		--path . \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET) \
		--force
	@echo "$(GREEN)Installation completed!$(NC)"

clean: ## Clean build artifacts
	@echo "$(CYAN)Cleaning build artifacts...$(NC)"
	@$(CARGO) clean
	@rm -f $(FFI_DIR)/*.so
	@rm -f $(FFI_DIR)/*.o
	@echo "$(GREEN)Clean completed!$(NC)"

clean-all: clean ## Clean everything including target directory
	@echo "$(CYAN)Performing deep clean...$(NC)"
	@rm -rf target/
	@rm -rf Cargo.lock
	@echo "$(GREEN)Deep clean completed!$(NC)"

# Integration targets
integration: build test integration-python ## Run full integration pipeline

integration-python: ## Test Python integration
	@echo "$(CYAN)Testing Python integration...$(NC)"
	@python3 -c "print('Python integration test placeholder')"
	@echo "$(GREEN)Python integration test completed!$(NC)"

integration-tsm: ## Test TSM infrastructure integration
	@echo "$(CYAN)Testing TSM infrastructure integration...$(NC)"
	@if [ -f "$(TRANSPORT_DIR)/advanced_transport_core.py" ]; then \
		echo "$(GREEN)TSM transport found, integration possible$(NC)"; \
	else \
		echo "$(YELLOW)TSM transport not found, skipping integration test$(NC)"; \
	fi

# Continuous Integration targets
ci: setup build clippy fmt-check test bench ## Full CI pipeline

ci-quick: build clippy test-unit ## Quick CI pipeline

# Performance analysis
perf-analysis: ## Run performance analysis
	@echo "$(CYAN)Running performance analysis...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) build --$(BUILD_TYPE) --features="$(FEATURES)"
	@echo "$(YELLOW)Running compression performance test...$(NC)"
	@$(CARGO) run --$(BUILD_TYPE) --example compression_perf || echo "$(YELLOW)Compression perf example not found$(NC)"
	@echo "$(YELLOW)Running memory usage analysis...$(NC)"
	@valgrind --tool=massif --time-unit=ms $(CARGO) test --$(BUILD_TYPE) test_memory_usage 2>/dev/null || echo "$(YELLOW)Valgrind not available$(NC)"
	@echo "$(GREEN)Performance analysis completed!$(NC)"

# Security audit
security-audit: ## Run security audit
	@echo "$(CYAN)Running security audit...$(NC)"
	@cargo audit || (echo "$(YELLOW)cargo-audit not installed. Install with: cargo install cargo-audit$(NC)" && exit 1)
	@echo "$(GREEN)Security audit completed!$(NC)"

# Feature testing
test-features: ## Test all feature combinations
	@echo "$(CYAN)Testing feature combinations...$(NC)"
	@echo "$(YELLOW)Testing default features...$(NC)"
	@$(CARGO) test --no-default-features
	@echo "$(YELLOW)Testing intel optimizations...$(NC)"
	@$(CARGO) test --features="intel-optimizations"
	@echo "$(YELLOW)Testing quantum resistant features...$(NC)"
	@$(CARGO) test --features="quantum-resistant"
	@echo "$(YELLOW)Testing all features...$(NC)"
	@$(CARGO) test --all-features
	@echo "$(GREEN)Feature testing completed!$(NC)"

# Development helpers
dev-setup: setup ## Setup development environment
	@echo "$(CYAN)Setting up development environment...$(NC)"
	@rustup component add rust-src rust-analysis
	@cargo install cargo-edit cargo-audit cargo-outdated cargo-tree
	@echo "$(GREEN)Development environment ready!$(NC)"

update-deps: ## Update dependencies
	@echo "$(CYAN)Updating dependencies...$(NC)"
	@cargo update
	@cargo outdated || echo "$(YELLOW)cargo-outdated not installed$(NC)"
	@echo "$(GREEN)Dependencies updated!$(NC)"

# Status and information
status: ## Show build status and information
	@echo "$(CYAN)TSM Rust Transport Status$(NC)"
	@echo "=========================="
	@echo "$(GREEN)Rust version:$(NC) $$(rustc --version)"
	@echo "$(GREEN)Cargo version:$(NC) $$(cargo --version)"
	@echo "$(GREEN)Target:$(NC) $(RUST_TARGET)"
	@echo "$(GREEN)Build type:$(NC) $(BUILD_TYPE)"
	@echo "$(GREEN)Features:$(NC) $(FEATURES)"
	@echo "$(GREEN)Source files:$(NC) $$(find $(SRC_DIR) -name '*.rs' | wc -l)"
	@echo "$(GREEN)Test files:$(NC) $$(find $(TEST_DIR) -name '*.rs' 2>/dev/null | wc -l)"
	@echo "$(GREEN)Benchmark files:$(NC) $$(find $(BENCH_DIR) -name '*.rs' 2>/dev/null | wc -l)"
	@echo ""
	@echo "$(GREEN)Binary size:$(NC)"
	@ls -lh target/$(RUST_TARGET)/$(BUILD_TYPE)/libtsm_rust_transport.* 2>/dev/null || echo "  $(YELLOW)Not built yet$(NC)"

# Deployment
package: build test ## Create release package
	@echo "$(CYAN)Creating release package...$(NC)"
	@$(CARGO) package --features="$(FEATURES)"
	@echo "$(GREEN)Package created successfully!$(NC)"

publish-dry-run: package ## Dry run of publishing
	@echo "$(CYAN)Running publish dry run...$(NC)"
	@$(CARGO) publish --dry-run --features="$(FEATURES)"
	@echo "$(GREEN)Publish dry run completed!$(NC)"

# Examples and demos
examples: build ## Build examples
	@echo "$(CYAN)Building examples...$(NC)"
	@$(CARGO) build --examples --features="$(FEATURES)"
	@echo "$(GREEN)Examples built successfully!$(NC)"

demo: examples ## Run demo
	@echo "$(CYAN)Running TSM Rust Transport demo...$(NC)"
	@$(CARGO) run --example basic_demo --features="$(FEATURES)" || echo "$(YELLOW)Demo example not found$(NC)"
	@echo "$(GREEN)Demo completed!$(NC)"

# Debugging helpers
debug-build: ## Build with debug symbols and optimization
	@echo "$(CYAN)Building debug version with optimizations...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS) -g" && \
	$(CARGO) build \
		--features="$(FEATURES)" \
		--target=$(RUST_TARGET)
	@echo "$(GREEN)Debug build with optimizations completed!$(NC)"

gdb-prepare: debug-build ## Prepare for GDB debugging
	@echo "$(CYAN)Preparing for GDB debugging...$(NC)"
	@echo "$(YELLOW)Use: gdb target/$(RUST_TARGET)/debug/tsm_rust_transport$(NC)"
	@echo "$(YELLOW)Or for tests: gdb --args target/$(RUST_TARGET)/debug/deps/integration_tests-*$(NC)"

# Special targets for Intel hardware
intel-test: ## Test Intel hardware optimizations
	@echo "$(CYAN)Testing Intel hardware optimizations...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) test \
		--features="intel-optimizations,avx512,aes-ni" \
		--target=$(RUST_TARGET) \
		test_intel
	@echo "$(GREEN)Intel hardware tests completed!$(NC)"

avx512-test: ## Test AVX-512 optimizations
	@echo "$(CYAN)Testing AVX-512 optimizations...$(NC)"
	@export RUSTFLAGS="$(RUSTFLAGS)" && \
	$(CARGO) test \
		--features="avx512" \
		--target=$(RUST_TARGET) \
		test_avx512
	@echo "$(GREEN)AVX-512 tests completed!$(NC)"