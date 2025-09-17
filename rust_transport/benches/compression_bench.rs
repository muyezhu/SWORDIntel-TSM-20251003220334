use criterion::{black_box, criterion_group, criterion_main, Criterion, BenchmarkId, Throughput};
use tsm_rust_transport::compression::{KanziRustEngine, CompressionAlgorithm};
use tokio::runtime::Runtime;

fn benchmark_compression(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        KanziRustEngine::new_with_intel_acceleration().unwrap()
    });

    let test_data_sizes = vec![1024, 8192, 65536, 524288, 1048576]; // 1KB to 1MB
    let test_patterns = vec![
        ("random", generate_random_data),
        ("repetitive", generate_repetitive_data),
        ("text", generate_text_data),
        ("binary", generate_binary_data),
    ];

    for (pattern_name, data_generator) in test_patterns {
        let mut group = c.benchmark_group(format!("compression_{}", pattern_name));

        for &size in &test_data_sizes {
            let data = data_generator(size);

            group.throughput(Throughput::Bytes(size as u64));
            group.bench_with_input(
                BenchmarkId::new("compress", size),
                &data,
                |b, data| {
                    b.iter(|| {
                        let compressed = engine.compress(black_box(data)).unwrap();
                        black_box(compressed)
                    })
                },
            );

            // Benchmark decompression
            let compressed = engine.compress(&data).unwrap();
            group.bench_with_input(
                BenchmarkId::new("decompress", size),
                &compressed,
                |b, compressed| {
                    b.iter(|| {
                        let decompressed = engine.decompress(black_box(compressed)).unwrap();
                        black_box(decompressed)
                    })
                },
            );
        }

        group.finish();
    }

    // Benchmark parallel compression
    let mut parallel_group = c.benchmark_group("parallel_compression");
    let chunk_counts = vec![2, 4, 8, 16];

    for &chunk_count in &chunk_counts {
        let chunks: Vec<Vec<u8>> = (0..chunk_count)
            .map(|_| generate_random_data(32768)) // 32KB chunks
            .collect();

        parallel_group.bench_with_input(
            BenchmarkId::new("parallel_compress", chunk_count),
            &chunks,
            |b, chunks| {
                b.to_async(&rt).iter(|| async {
                    let mut engine = KanziRustEngine::new_with_intel_acceleration().unwrap();
                    let results = engine.compress_parallel(black_box(chunks.clone())).await.unwrap();
                    black_box(results)
                })
            },
        );
    }

    parallel_group.finish();
}

fn benchmark_algorithm_selection(c: &mut Criterion) {
    let rt = Runtime::new().unwrap();
    let engine = rt.block_on(async {
        KanziRustEngine::new_with_intel_acceleration().unwrap()
    });

    let test_data = generate_mixed_data(65536); // 64KB

    let mut group = c.benchmark_group("algorithm_benchmarks");

    rt.block_on(async {
        let algorithms = engine.benchmark_algorithms(&test_data).await.unwrap();

        for (algorithm, result) in algorithms {
            group.bench_function(
                format!("algorithm_{:?}", algorithm),
                |b| b.iter(|| {
                    // Simulate the compression result
                    black_box(&result.data)
                })
            );
        }
    });

    group.finish();
}

fn generate_random_data(size: usize) -> Vec<u8> {
    use rand::{Rng, SeedableRng};
    use rand_chacha::ChaCha20Rng;

    let mut rng = ChaCha20Rng::seed_from_u64(42); // Fixed seed for reproducibility
    (0..size).map(|_| rng.gen()).collect()
}

fn generate_repetitive_data(size: usize) -> Vec<u8> {
    let pattern = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
    let mut data = Vec::with_capacity(size);

    while data.len() < size {
        let remaining = size - data.len();
        let to_copy = remaining.min(pattern.len());
        data.extend_from_slice(&pattern[..to_copy]);
    }

    data
}

fn generate_text_data(size: usize) -> Vec<u8> {
    let text = "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. ";
    let mut data = Vec::with_capacity(size);

    while data.len() < size {
        let remaining = size - data.len();
        let to_copy = remaining.min(text.len());
        data.extend_from_slice(&text.as_bytes()[..to_copy]);
    }

    data
}

fn generate_binary_data(size: usize) -> Vec<u8> {
    let mut data = Vec::with_capacity(size);

    for i in 0..size {
        data.push((i % 256) as u8);
    }

    data
}

fn generate_mixed_data(size: usize) -> Vec<u8> {
    let quarter = size / 4;
    let mut data = Vec::with_capacity(size);

    data.extend(generate_random_data(quarter));
    data.extend(generate_repetitive_data(quarter));
    data.extend(generate_text_data(quarter));
    data.extend(generate_binary_data(size - quarter * 3));

    data
}

criterion_group!(
    compression_benches,
    benchmark_compression,
    benchmark_algorithm_selection
);
criterion_main!(compression_benches);