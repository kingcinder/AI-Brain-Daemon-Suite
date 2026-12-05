# gpu_stress.py - bounded OpenCL stability stress for the Womb birth
# pre-flight. Runs IN MEMORY on codypc (shipped base64 via env var by
# gpu-stability-check.sh); writes nothing on the PC.
# Method: sustained compute-dense kernel launches on the RX 5700 XT
# (uint32 LCG, 512 steps/element/launch, 4M elements). Every launch's
# result is analytically verifiable; sampled elements are checked
# against the CPU-computed expectation throughout the run. Exit 0 only
# if the full duration completes with zero mismatches and zero CL
# errors. A hang/driver reset surfaces as a transport timeout on the
# caller side and is a FAIL, never a pass.
import ctypes, os, sys, time

DURATION = float(os.environ.get("WOMB_STABILITY_SECONDS", "90"))
N = 4_194_304
STEPS = 512
A = 1664525
C = 1013904223
MASK = 0xFFFFFFFF

cl = ctypes.CDLL("OpenCL.dll")
for _f in ("clCreateContext", "clCreateBuffer", "clCreateProgramWithSource", "clCreateKernel"):
    getattr(cl, _f).restype = ctypes.c_void_p
_P = ctypes.POINTER
cl.clGetPlatformIDs.argtypes = [ctypes.c_uint32, _P(ctypes.c_void_p), _P(ctypes.c_uint32)]
cl.clGetDeviceIDs.argtypes = [ctypes.c_void_p, ctypes.c_ulonglong, ctypes.c_uint32, _P(ctypes.c_void_p), _P(ctypes.c_uint32)]
cl.clGetDeviceInfo.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_void_p, _P(ctypes.c_size_t)]
cl.clCreateContext.argtypes = [ctypes.c_void_p, ctypes.c_uint32, _P(ctypes.c_void_p), ctypes.c_void_p, ctypes.c_void_p, _P(ctypes.c_int32)]
cl.clCreateCommandQueue.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulonglong, _P(ctypes.c_int32)]
cl.clCreateBuffer.argtypes = [ctypes.c_void_p, ctypes.c_ulonglong, ctypes.c_size_t, ctypes.c_void_p, _P(ctypes.c_int32)]
cl.clCreateProgramWithSource.argtypes = [ctypes.c_void_p, ctypes.c_uint32, _P(ctypes.c_char_p), _P(ctypes.c_size_t), _P(ctypes.c_int32)]
cl.clBuildProgram.argtypes = [ctypes.c_void_p, ctypes.c_uint32, _P(ctypes.c_void_p), ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p]
cl.clGetProgramBuildInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_void_p, _P(ctypes.c_size_t)]
cl.clCreateKernel.argtypes = [ctypes.c_void_p, ctypes.c_char_p, _P(ctypes.c_int32)]
cl.clSetKernelArg.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_void_p]
cl.clEnqueueNDRangeKernel.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, _P(ctypes.c_size_t), _P(ctypes.c_size_t), ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
cl.clEnqueueReadBuffer.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
cl.clFinish.argtypes = [ctypes.c_void_p]
cl.clReleaseMemObject.argtypes = [ctypes.c_void_p]

def err(rc, what):
    if rc != 0:
        print(f"STABILITY_FAIL cl_error rc={rc} at {what}", flush=True)
        sys.exit(1)

# platforms
nplat = ctypes.c_uint32(0)
err(cl.clGetPlatformIDs(0, None, ctypes.byref(nplat)), "platform count")
plats = (ctypes.c_void_p * nplat.value)()
err(cl.clGetPlatformIDs(nplat.value, plats, None), "platform ids")

def dev_name(dev):
    sz = ctypes.c_size_t(0)
    cl.clGetDeviceInfo(dev, 0x102B, 0, None, ctypes.byref(sz))  # CL_DEVICE_NAME
    buf = ctypes.create_string_buffer(sz.value)
    cl.clGetDeviceInfo(dev, 0x102B, sz.value, buf, None)
    return buf.value.decode(errors="replace")

target = None
for p in plats:
    ndev = ctypes.c_uint32(0)
    if cl.clGetDeviceIDs(p, 0x4, 0, None, ctypes.byref(ndev)) != 0 or ndev.value == 0:  # GPU
        continue
    devs = (ctypes.c_void_p * ndev.value)()
    cl.clGetDeviceIDs(p, 0x4, ndev.value, devs, None)
    for d in devs:
        nm = dev_name(d)
        print("DEVICE", nm, flush=True)
        if "5700" in nm or "gfx1010" in nm:
            target = d
if target is None:
    print("STABILITY_FAIL no RX 5700 XT (gfx1010) OpenCL device found", flush=True)
    sys.exit(1)
print("TARGET", dev_name(target), flush=True)

rc = ctypes.c_int32(0)
ctx = cl.clCreateContext(None, 1, ctypes.byref(ctypes.c_void_p(target)), None, None, ctypes.byref(rc))
err(rc.value, "create context")
cl.clCreateCommandQueue.restype = ctypes.c_void_p
queue = cl.clCreateCommandQueue(ctx, target, 0, ctypes.byref(rc))
err(rc.value, "create queue")

import array
host = array.array("I", ((i * 2654435761 + 12345) & MASK for i in range(N)))
hptr = (ctypes.c_uint32 * N).from_buffer(host)
buf = cl.clCreateBuffer(ctx, 1 | 32, N * 4, hptr, ctypes.byref(rc))  # READ_WRITE | COPY_HOST_PTR
err(rc.value, "create buffer")

src = b"""
__kernel void lcg(__global uint *x) {
    size_t i = get_global_id(0);
    uint v = x[i];
    for (int s = 0; s < 512; s++) { v = v * 1664525u + 1013904223u; }
    x[i] = v;
}
"""
srclen = ctypes.c_size_t(len(src))
srcptr = ctypes.c_char_p(src)
prog = cl.clCreateProgramWithSource(ctx, 1, ctypes.byref(srcptr), ctypes.byref(srclen), ctypes.byref(rc))
err(rc.value, "create program")
rcb = cl.clBuildProgram(prog, 1, ctypes.byref(ctypes.c_void_p(target)), None, None, None)
if rcb != 0:
    sz = ctypes.c_size_t(0)
    cl.clGetProgramBuildInfo(prog, target, 0x1183, 0, None, ctypes.byref(sz))
    log = ctypes.create_string_buffer(sz.value)
    cl.clGetProgramBuildInfo(prog, target, 0x1183, sz.value, log, None)
    print("BUILD LOG:", log.value.decode(errors="replace")[:2000], flush=True)
    err(rcb, "build program")
kern = cl.clCreateKernel(prog, b"lcg", ctypes.byref(rc))
err(rc.value, "create kernel")
err(cl.clSetKernelArg(kern, 0, ctypes.sizeof(ctypes.c_void_p), ctypes.byref(ctypes.c_void_p(buf))), "set arg")

samples = [0, 1, 12345, N // 2, N - 1]
# Expected sample values, advanced incrementally between checks so a
# check costs only the launches since the previous check, not all of
# them (a from-scratch recompute is O(total launches) per sample and
# would dominate the run within a minute).
expected_state = {s: (s * 2654435761 + 12345) & MASK for s in samples}
verified_launches = 0

def advance_expected(launches):
    global verified_launches
    steps = (launches - verified_launches) * STEPS
    for s in samples:
        v = expected_state[s]
        for _ in range(steps):
            v = (v * A + C) & MASK
        expected_state[s] = v
    verified_launches = launches
gws = ctypes.c_size_t(N)
lws = ctypes.c_size_t(256)
launches = 0
start = time.time()
last_check = 0.0
out = (ctypes.c_uint32 * N)()
while time.time() - start < DURATION:
    err(cl.clEnqueueNDRangeKernel(queue, kern, 1, None, ctypes.byref(gws), ctypes.byref(lws), 0, None, None), "enqueue")
    err(cl.clFinish(queue), "finish")
    launches += 1
    if time.time() - last_check >= 10 or launches == 1:
        err(cl.clEnqueueReadBuffer(queue, buf, 1, 0, N * 4, out, 0, None, None), "readback")
        advance_expected(launches)
        for s in samples:
            exp = expected_state[s]
            if out[s] != exp:
                print(f"STABILITY_FAIL mismatch idx={s} got={out[s]} want={exp} after {launches} launches", flush=True)
                sys.exit(1)
        last_check = time.time()
        print(f"PROGRESS t={time.time()-start:.0f}s launches={launches} samples_ok", flush=True)

err(cl.clEnqueueReadBuffer(queue, buf, 1, 0, N * 4, out, 0, None, None), "final readback")
advance_expected(launches)
for s in samples:
    if out[s] != expected_state[s]:
        print(f"STABILITY_FAIL final mismatch idx={s}", flush=True)
        sys.exit(1)
elapsed = time.time() - start
print(f"STABILITY_PASS device={dev_name(target)} seconds={elapsed:.0f} launches={launches} elements={N} steps_per_launch={STEPS} mismatches=0", flush=True)
sys.exit(0)
