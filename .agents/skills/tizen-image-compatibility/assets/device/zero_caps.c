/* Freestanding Linux launch boundary. No interpreter, libc or pre-drop exec.
 * Build only for the independently verified target ABI; never run target ELF
 * on the analysis host. This program grants no privilege and fails closed.
 */
typedef unsigned long word;
struct cap_header { unsigned version; int pid; };
struct cap_data { unsigned effective, permitted, inheritable; };
#if defined(__arm__)
#define NR_READ 3
#define NR_WRITE 4
#define NR_OPEN 5
#define NR_CLOSE 6
#define NR_EXECVE 11
#define NR_EXIT 1
#define NR_PRCTL 172
#define NR_CAPGET 184
#define NR_CAPSET 185
static long call(long n, word a, word b, word c, word d, word e) {
    register word r0 __asm__("r0")=a, r1 __asm__("r1")=b, r2 __asm__("r2")=c;
    register word r3 __asm__("r3")=d, r4 __asm__("r4")=e, r7 __asm__("r7")=n;
    __asm__ volatile("svc 0" : "+r"(r0) : "r"(r1),"r"(r2),"r"(r3),"r"(r4),"r"(r7) : "memory","cc");
    return (long)r0;
}
__asm__(".globl _start\n.type _start,%function\n_start:\nmov r0,sp\nbic sp,sp,#7\nb launch_main\n");
#elif defined(__x86_64__)
#define NR_READ 0
#define NR_WRITE 1
#define NR_OPEN 2
#define NR_CLOSE 3
#define NR_EXECVE 59
#define NR_EXIT 60
#define NR_PRCTL 157
#define NR_CAPGET 125
#define NR_CAPSET 126
static long call(long n, word a, word b, word c, word d, word e) {
    register word r10 __asm__("r10")=d, r8 __asm__("r8")=e; long out;
    __asm__ volatile("syscall" : "=a"(out) : "a"(n),"D"(a),"S"(b),"d"(c),"r"(r10),"r"(r8) : "rcx","r11","memory");
    return out;
}
__asm__(".globl _start\n.type _start,@function\n_start:\nmov %rsp,%rdi\nandq $-16,%rsp\ncall launch_main\n");
#else
#error Unsupported build ABI: supply an independently verified static launcher.
#endif

static word length(const char *p) { word n=0; while(p[n])n++; return n; }
static int equal(const char *a,const char *b) { while(*a&&*a==*b){a++;b++;} return *a==*b; }
__attribute__((noreturn)) static void fail(void) {
    const char *s="ZERO_CAPS_LAUNCH_FAILED\n";
    call(NR_WRITE,2,(word)s,length(s),0,0); call(NR_EXIT,126,0,0,0,0); for(;;){}
}
__attribute__((noreturn,used,visibility("hidden"))) void launch_main(word *stack) {
    word argc=stack[0]; char **argv=(char **)(stack+1);
    struct cap_header h; volatile struct cap_data data[2]; unsigned i;
    /* PR_SET_NO_NEW_PRIVS, PR_CAP_AMBIENT/CLEAR_ALL, capset V3. */
    if(call(NR_PRCTL,38,1,0,0,0)!=0 || call(NR_PRCTL,47,4,0,0,0)!=0)fail();
    h.version=0x20080522U; h.pid=0;
    for(i=0;i<2;i++){data[i].effective=0;data[i].permitted=0;data[i].inheritable=0;}
    if(call(NR_CAPSET,(word)&h,(word)data,0,0,0)!=0 || call(NR_CAPGET,(word)&h,(word)data,0,0,0)!=0)fail();
    for(i=0;i<2;i++)if(data[i].effective||data[i].permitted||data[i].inheritable)fail();
    if(call(NR_PRCTL,39,0,0,0,0)!=1)fail();
    if(argc==2 && equal(argv[1],"--status")) {
        char buf[4096]; long n,fd=call(NR_OPEN,(word)"/proc/self/status",0,0,0,0);
        if(fd<0)fail();
        while((n=call(NR_READ,fd,(word)buf,sizeof(buf),0,0))>0) {
            long off=0;
            while(off<n){long k=call(NR_WRITE,1,(word)(buf+off),n-off,0,0);if(k<=0)fail();off+=k;}
        }
        if(n<0)fail();call(NR_CLOSE,fd,0,0,0,0);call(NR_EXIT,0,0,0,0,0);for(;;){}
    }
    if(argc>=3 && equal(argv[1],"--exec") && argv[2][0]=='/') {
        char *env[]={"PATH=/usr/bin:/bin:/usr/sbin:/sbin","LC_ALL=C",(char *)0};
        call(NR_EXECVE,(word)argv[2],(word)(argv+2),(word)env,0,0);
    }
    fail();
}
