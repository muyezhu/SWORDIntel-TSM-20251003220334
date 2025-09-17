use criterion::{black_box, criterion_group, criterion_main, Criterion, BenchmarkId, Throughput};
use tsm_rust_transport::crypto::{QuantumResistantCrypto, CryptoAlgorithm};
use tokio::runtime::Runtime;

fn benchmark_encryption_algorithms(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let crypto = rt.block_on(async {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("benchmark_password", b"benchmark_salt_16").await.unwrap();
        crypto
    });

    let test_data_sizes = vec![1024, 8192, 65536, 524288, 1048576]; // 1KB to 1MB

    let mut group = c.benchmark_group("encryption_performance");

    for &size in &test_data_sizes {
        let data = generate_test_data(size);

        group.throughput(Throughput::Bytes(size as u64));
        group.bench_with_input(
            BenchmarkId::new("encrypt", size),
            &data,
            |b, data| {
                b.to_async(&rt).iter(|| async {
                    let encrypted = crypto.encrypt(black_box(data)).await.unwrap();
                    black_box(encrypted)
                })
            },
        );

        // Benchmark decryption
        let encrypted = rt.block_on(crypto.encrypt(&data)).unwrap();
        group.bench_with_input(
            BenchmarkId::new("decrypt", size),
            &encrypted,
            |b, encrypted| {
                b.to_async(&rt).iter(|| async {
                    let decrypted = crypto.decrypt(black_box(encrypted)).await.unwrap();
                    black_box(decrypted)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_post_quantum_operations(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let crypto = rt.block_on(async {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("benchmark_password", b"benchmark_salt_16").await.unwrap();
        crypto
    });

    let mut group = c.benchmark_group("post_quantum_crypto");

    // Benchmark key exchange
    group.bench_function("pq_key_exchange", |b| {
        b.to_async(&rt).iter(|| async {
            let peer_public_key = vec![0x42u8; 32];
            let shared_secret = crypto.pq_key_exchange(black_box(&peer_public_key)).await.unwrap();
            black_box(shared_secret)
        })
    });

    // Benchmark signing
    let test_message = b"This is a test message for post-quantum digital signatures.";
    group.bench_function("pq_sign", |b| {
        b.to_async(&rt).iter(|| async {
            let signature = crypto.pq_sign(black_box(test_message)).await.unwrap();
            black_box(signature)
        })
    });

    // Benchmark verification
    let signature = rt.block_on(crypto.pq_sign(test_message)).unwrap();
    let public_key = vec![0x42u8; 32];
    group.bench_function("pq_verify", |b| {
        b.to_async(&rt).iter(|| async {
            let is_valid = crypto.pq_verify(
                black_box(test_message),
                black_box(&signature),
                black_box(&public_key)
            ).await.unwrap();
            black_box(is_valid)
        })
    });

    group.finish();
}

fn benchmark_crypto_algorithms_comparison(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let crypto = rt.block_on(async {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("benchmark_password", b"benchmark_salt_16").await.unwrap();
        crypto
    });

    let test_data = generate_test_data(65536); // 64KB test data

    let mut group = c.benchmark_group("crypto_algorithm_comparison");

    // Test different encryption approaches based on data size
    let data_sizes = vec![512, 8192, 65536, 524288]; // Small to large

    for &size in &data_sizes {
        let data = &test_data[..size];

        group.bench_with_input(
            BenchmarkId::new("encrypt_optimized", size),
            &data,
            |b, data| {
                b.to_async(&rt).iter(|| async {
                    // This will automatically select optimal algorithm based on size
                    let encrypted = crypto.encrypt(black_box(data)).await.unwrap();
                    black_box(encrypted)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_concurrent_encryption(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let crypto = rt.block_on(async {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("benchmark_password", b"benchmark_salt_16").await.unwrap();
        std::sync::Arc::new(crypto)
    });

    let mut group = c.benchmark_group("concurrent_encryption");

    let concurrent_operations = vec![1, 2, 4, 8, 16];
    let test_data = generate_test_data(8192); // 8KB per operation

    for &concurrency in &concurrent_operations {
        group.bench_with_input(
            BenchmarkId::new("concurrent_encrypt", concurrency),
            &concurrency,
            |b, &concurrency| {
                b.to_async(&rt).iter(|| async {
                    let futures: Vec<_> = (0..concurrency)
                        .map(|_| {
                            let crypto = crypto.clone();
                            let data = test_data.clone();
                            async move {
                                crypto.encrypt(&data).await.unwrap()
                            }
                        })
                        .collect();

                    let results = futures_util::future::join_all(futures).await;
                    black_box(results)
                })
            },
        );
    }

    group.finish();
}

fn benchmark_crypto_memory_usage(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();

    let mut group = c.benchmark_group("crypto_memory_benchmarks");

    // Benchmark initialization overhead
    group.bench_function("crypto_initialization", |b| {
        b.to_async(&rt).iter(|| async {
            let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
            crypto.initialize_with_password("test_password", b"test_salt_bytes16").await.unwrap();
            black_box(crypto)
        })
    });

    // Benchmark large buffer encryption (memory stress test)
    let crypto = rt.block_on(async {
        let crypto = QuantumResistantCrypto::new_with_hardware_acceleration().unwrap();
        crypto.initialize_with_password("benchmark_password", b"benchmark_salt_16").await.unwrap();
        crypto
    });

    let large_data = generate_test_data(10 * 1024 * 1024); // 10MB
    group.throughput(Throughput::Bytes(large_data.len() as u64));
    group.bench_function("large_buffer_encrypt", |b| {
        b.to_async(&rt).iter(|| async {
            let encrypted = crypto.encrypt(black_box(&large_data)).await.unwrap();
            black_box(encrypted)
        })
    });

    group.finish();
}

fn generate_test_data(size: usize) -> Vec<u8> {
    use rand::{Rng, SeedableRng};
    use rand_chacha::ChaCha20Rng;

    let mut rng = ChaCha20Rng::seed_from_u64(42);
    (0..size).map(|_| rng.gen()).collect()
}

criterion_group!(
    crypto_benches,
    benchmark_encryption_algorithms,
    benchmark_post_quantum_operations,
    benchmark_crypto_algorithms_comparison,
    benchmark_concurrent_encryption,
    benchmark_crypto_memory_usage
);
criterion_main!(crypto_benches);