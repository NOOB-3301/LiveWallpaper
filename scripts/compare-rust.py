"""Plays each scene in the Rust and the Blood renderer, one at a time, and prints what macOS counted.
python3 compare-rust.py RUST_BENCH BLOOD_TOOLS SCENE.pkg...   (see docs/BENCHMARK.md)"""
import ctypes, re, subprocess, sys, time

class Timebase(ctypes.Structure): _fields_ = [("n", ctypes.c_uint32), ("d", ctypes.c_uint32)]
base = Timebase(); ctypes.CDLL(None).mach_timebase_info(ctypes.byref(base))
proc = ctypes.CDLL("/usr/lib/libproc.dylib")

def usage(pid):
    """CPU seconds and memory footprint in MB, from rusage_info_v4 (a 16-byte UUID comes first)."""
    b = (ctypes.c_uint64 * 64)()
    if proc.proc_pid_rusage(pid, 4, b) != 0: sys.exit(f"process {pid} ended early")
    return (b[2] + b[3]) * base.n / base.d / 1e9, b[9] / 1048576

rust, blood, *scenes = sys.argv[1:]
view = ["6", "30", "2560", "1664"]  # seconds, fps, size
for i, scene in enumerate(scenes):
    pair = [("rust", [rust, scene, *view]), ("blood", [blood, "play", scene, *view])]
    for name, cmd in pair if i % 2 else pair[::-1]:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(2.5); (c0, _), t0 = usage(p.pid), time.time()
        time.sleep(3); (c1, mb), t1 = usage(p.pid), time.time()
        gpu = re.search(r"gpu ([\d.]+)", p.communicate()[0])
        print(f"{scene} {name}: cpu {100 * (c1 - c0) / (t1 - t0):.1f}% memory {mb:.0f} MB gpu {float(gpu[1]) if gpu else 0:.1f} ms", flush=True)
