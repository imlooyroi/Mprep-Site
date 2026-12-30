"""Linux worker limits. Load only trusted runtime libraries before sealing the process."""
import ctypes as c
import errno
import os
import resource
import sys


def restrict():
    # Enforce the filter on all existing threads, including JavaScriptCore helpers.
    if sys.platform != 'linux':
        raise RuntimeError('Use Linux or Ubuntu in WSL2 for automatic checks.')
    lib = c.CDLL('libseccomp.so.2', use_errno=True)
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_attr_set.argtypes = [c.c_void_p,c.c_int,c.c_uint32]
    lib.seccomp_rule_add.argtypes = [c.c_void_p,c.c_uint32,c.c_int,c.c_uint]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_release.argtypes = [c.c_void_p]
    # Default to EPERM. There is no open, socket, process creation or execution.
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError('Cannot initialize libseccomp.')
    try:
        if lib.seccomp_attr_set(ctx, 4, 1):  # SCMP_FLTATR_CTL_TSYNC
            raise RuntimeError('Thread synchronisation unavailable.')
        names = ('read write writev close fstat lseek brk mmap mmap2 mremap munmap mprotect '
                 'madvise futex futex_time64 futex_waitv clock_gettime clock_gettime64 '
                 'clock_nanosleep nanosleep gettimeofday getpid gettid getrandom '
                 'sched_yield sigaltstack rt_sigaction rt_sigprocmask rt_sigreturn '
                 'exit exit_group restart_syscall')
        for name in names.split():
            nr = lib.seccomp_syscall_resolve_name(name.encode())
            if nr >= 0 and lib.seccomp_rule_add(ctx,0x7fff0000,nr,0):
                raise RuntimeError('Cannot apply worker limits.')
        with open('/proc/self/statm') as f:
            size = int(f.read().split()[0])*os.sysconf('SC_PAGE_SIZE')
        for limit, value in ((resource.RLIMIT_AS,size+160*1024*1024),
                             (resource.RLIMIT_CPU,4), (resource.RLIMIT_CORE,0),
                             (resource.RLIMIT_FSIZE,0)):
            _,hard = resource.getrlimit(limit)
            cap = value if hard < 0 else min(value,hard)
            resource.setrlimit(limit,(cap,cap))
        if lib.seccomp_load(ctx):
            raise RuntimeError('Cannot load seccomp filter. Automatic execution disabled.')
    finally:
        lib.seccomp_release(ctx)


class JavaScript:
    """A fresh JavaScriptCore context with no host functions, DOM or Node bindings."""
    def __init__(self):
        os.environ['JSC_useJIT']='false'
        for name in ('libjavascriptcoregtk-4.1.so.0','libjavascriptcoregtk-4.0.so.18',
                     'libjavascriptcoregtk-6.0.so.1'):
            try:
                self.lib=c.CDLL(name)
                break
            except OSError:
                continue
        else:
            raise RuntimeError('Install JavaScriptCore in Ubuntu with sudo apt install libjavascriptcoregtk-4.1-0')
        ptr=c.c_void_p
        def bind(name, result, *args):
            fn=getattr(self.lib,name)
            fn.restype=result
            fn.argtypes=list(args)
            return fn
        self.context=bind('JSGlobalContextCreate',ptr,ptr)(None)
        self.string=bind('JSStringCreateWithUTF8CString',ptr,c.c_char_p)
        self.evaluate=bind('JSEvaluateScript',ptr,ptr,ptr,ptr,ptr,c.c_int,c.POINTER(ptr))
        self.as_string=bind('JSValueToStringCopy',ptr,ptr,ptr,c.POINTER(ptr))
        self.to_utf8=bind('JSStringGetUTF8CString',c.c_size_t,ptr,c.c_char_p,c.c_size_t)
        self.release=bind('JSStringRelease',None,ptr)
        self.run('1+1')

    def run(self,source):
        code=self.string(source.encode('utf8'))
        fault=c.c_void_p()
        try:
            value=self.evaluate(self.context,code,None,None,1,c.byref(fault))
        finally:
            self.release(code)
        value=fault.value or value
        if not value:
            raise ValueError('JavaScript evaluation failed.')
        handle=self.as_string(self.context,value,None)
        if not handle:
            raise ValueError('Invalid JavaScript result.')
        buffer=c.create_string_buffer(65536)
        self.to_utf8(handle,buffer,len(buffer))
        self.release(handle)
        text=buffer.value.decode('utf8')
        if fault.value:
            raise ValueError(text[:240])
        return text
