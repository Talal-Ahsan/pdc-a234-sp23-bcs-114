from pathlib import Path
import torch, ctypes as c, json, statistics, sys
from ctypes.util import find_library

torch.cuda.init()
gpu=torch.cuda.get_device_name()
print(gpu)
lib=Path(torch.__file__).parent/'lib'
rtc=c.CDLL(str(next(lib.glob('nvrtc64_*.dll'))) if sys.platform=='win32' else find_library('nvrtc') or 'libnvrtc.so.12')
drv=c.CDLL('nvcuda.dll' if sys.platform=='win32' else 'libcuda.so.1')
P,I,R=c.c_void_p,c.c_int,c.byref
def check(rc):
    if rc: raise RuntimeError(rc)

def compile_kernel(version,name):
    src=Path('gpu/'+version+'.cu').read_bytes()
    prog,mod,fn=P(),P(),P()
    check(rtc.nvrtcCreateProgram(R(prog),src,b'blur.cu',0,None,None))
    arch=''.join(map(str,torch.cuda.get_device_capability()))
    opts=(c.c_char_p*1)(('--gpu-architecture=sm_'+arch).encode())
    rc=rtc.nvrtcCompileProgram(prog,1,opts)
    size=c.c_size_t()
    check(rtc.nvrtcGetProgramLogSize(prog,R(size)))
    log=c.create_string_buffer(size.value)
    rtc.nvrtcGetProgramLog(prog,log)
    if log.value: print(log.value.decode())
    check(rc)
    check(rtc.nvrtcGetCUBINSize(prog,R(size)))
    cubin=c.create_string_buffer(size.value)
    check(rtc.nvrtcGetCUBIN(prog,cubin))
    check(drv.cuModuleLoadData(R(mod),cubin))
    check(drv.cuModuleGetFunction(R(fn),mod,name.encode()))
    shared=I()
    check(drv.cuFuncGetAttribute(R(shared),1,fn))
    print('cuFuncGetAttribute',name,'SHARED_SIZE_BYTES =',shared.value)
    return fn

host=torch.frombuffer(bytearray(Path('image.raw').read_bytes()),dtype=torch.uint8).reshape(4096,4096).pin_memory()
out=torch.empty_like(host,pin_memory=True)
streams=[torch.cuda.Stream() for _ in range(4)]
inputs=[torch.empty_like(host,device='cuda') for _ in streams]
dst=torch.empty_like(inputs[0])
def event():
    e=torch.cuda.Event(enable_timing=True)
    e.record()
    return e

def trial(fn,n,copy):
    torch.cuda.synchronize()
    start=event()
    events=[]
    for k,s in enumerate(streams[:n]):
        s.wait_event(start)
        with torch.cuda.stream(s):
            lo,hi=k*4096//n,(k+1)*4096//n
            halo=slice(max(0,lo-2),min(4096,hi+2))
            h=event()
            if copy: check(drv.cuMemcpyHtoDAsync_v2(P(inputs[k][halo].data_ptr()),P(host[halo].data_ptr()),c.c_size_t(host[halo].numel()),P(s.cuda_stream)))
            a=event()
            args=[P(inputs[k].data_ptr()),P(dst.data_ptr()),I(lo)]
            ptrs=(P*3)(*[c.addressof(v) for v in args])
            check(drv.cuLaunchKernel(fn,128 if version=="naive" else 32,(hi-lo)//8,1,32,8,1,0,P(s.cuda_stream),ptrs,None))
            b=event()
            events.append([h,a,b])
    for k,s in enumerate(streams[:n]):
        with torch.cuda.stream(s):
            lo,hi=k*4096//n,(k+1)*4096//n
            if copy: check(drv.cuMemcpyDtoHAsync_v2(P(out[lo:hi].data_ptr()),P(dst[lo:hi].data_ptr()),c.c_size_t(out[lo:hi].numel()),P(s.cuda_stream)))
            events[k].append(event())
    for s in streams[:n]: torch.cuda.current_stream().wait_stream(s)
    stop=event()
    stop.synchronize()
    return start.elapsed_time(stop),[tuple(start.elapsed_time(e) for e in row) for row in events]

reference=Path('cpu.raw').read_bytes() if Path('cpu.raw').exists() else None
for version,name,n in [('naive','naive',1),('optimized','tiled',1),('async','band_blur',4)]:
    fn=compile_kernel(version,name)
    for _ in range(5): trial(fn,n,True)
    samples=sorted(trial(fn,n,False)[0] for _ in range(31))
    ms=samples[15]
    if version=='naive': baseline=ms
    result=dict(roll='SP23-BCS-114',version=version,image_size='4096x4096',gpu=gpu,kernel_ms=ms,speedup_vs_naive=baseline/ms)
    elapsed,trace=sorted(trial(fn,n,True) for _ in range(15))[7]
    if n==4:
        result['async_ms']=elapsed
        print('CUDA events in ms, H2D start / kernel start / end / D2H end')
        for k,row in enumerate(trace): print('stream',k,*[round(v,4) for v in row])
    data=out.numpy().tobytes()
    if reference is None: reference=data
    assert data==reference
    folder=Path('gpu')/version
    folder.mkdir(exist_ok=True)
    (folder/'kernel_metrics.json').write_text(json.dumps(result,indent=2))
    print(version,round(ms,5),'ms compute,',round(elapsed,5),'ms with copies, verified')




