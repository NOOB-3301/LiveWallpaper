# Version 8 (Blood) against version 7.1.0 (Rust and Swift)

Measured on 31 December 2026 on an Apple M5 MacBook on AC power, with the numbers shown in the trailer.

## Playing a scene

Both renderers play the same eight Workshop scenes into a 2560 x 1664 layer at 30 fps, one at a time, in alternating order. Processor time (share of one core) and memory footprint come from macOS for each process over 3 to 4 seconds after loading. Each figure is the mean of two runs.

| Scene | CPU, Rust | CPU, Blood | Memory, Rust | Memory, Blood | GPU per frame, Rust | GPU per frame, Blood |
|---|---|---|---|---|---|---|
| Reze | 17.8% | 14.4% | 259 MB | 272 MB | 7.0 ms | 19.8 ms |
| Alone | 22.3% | 20.4% | 340 MB | 226 MB | 7.2 ms | 8.5 ms |
| Lonely Cat | 16.4% | 11.2% | 304 MB | 291 MB | 12.5 ms | 12.6 ms |
| Angel Mail | 32.3% | 20.6% | 291 MB | 234 MB | 12.6 ms | 11.4 ms |
| Blue Archive | 16.2% | 12.1% | 286 MB | 269 MB | 9.2 ms | 8.2 ms |
| Red Warbler | 22.5% | 16.3% | 480 MB | 477 MB | 16.1 ms | 15.4 ms |
| Citrus | 9.7% | 7.5% | 138 MB | 149 MB | 2.4 ms | 4.8 ms |
| Yor | 11.3% | 9.0% | 214 MB | 215 MB | 6.9 ms | 6.7 ms |
| **Mean** | **18.6%** | **13.9%** | 289 MB | 267 MB | 9.2 ms | 10.9 ms |

- **Processor:** Blood was lower in all 16 pairs. The two rounds came out 22% and 28% lower. The trailer shows the two means.
- **Memory:** about the same. Some scenes use more, some less.
- **GPU:** not a win. Blood is higher on average, mostly in Reze. The two versions do not draw identical pictures (version 8 fixed several scenes), and GPU time also moves with the GPU's clock speed.

This is the renderer on its own, not the whole background service. The machine was in normal use, so expect a few points of noise.

## App size and dependencies

| | 7.1.0 | 8.0.0 |
|---|---|---|
| Files in `PaperFlow.app` | 25,253,771 bytes | 5,183,329 bytes |
| Third-party crates in `Cargo.lock` | 131 | 0 |

Version 8 still uses Blood's own packages (`ui`, `lz4`, `pty` and what they need) and macOS frameworks.

## Run it again

Build the Rust player from the `v7.1.0` tag (`cargo build --release --example bench` in `SceneRenderer/`) and the Blood one with `blood build pf.tools.main` in `src/`, then `python3 scripts/compare-rust.py RUST_BENCH BLOOD_TOOLS SCENE.pkg...`.
