fn main() {
    // Configure Intel hardware acceleration
    if cfg!(feature = "intel-optimizations") {
        // Enable Intel-specific compiler flags
        if cfg!(feature = "avx512") {
            println!("cargo:rustc-env=RUSTFLAGS=-C target-feature=+avx512f,+avx512bw,+avx512cd,+avx512dq,+avx512vl");
        }

        if cfg!(feature = "aes-ni") {
            println!("cargo:rustc-env=RUSTFLAGS=-C target-feature=+aes,+pclmulqdq");
        }
    }

    // Build C FFI bindings for Intel optimizations
    let mut builder = cc::Build::new();

    builder
        .file("src/ffi/intel_bindings.c")
        .flag("-O3")
        .compile("intel_transport_ffi");

    println!("cargo:rerun-if-changed=src/ffi/intel_bindings.c");
}