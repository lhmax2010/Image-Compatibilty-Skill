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
#define NR_GETUID 199
#define NR_GETRESUID 209
#define NR_GETRESGID 211
#define NR_GETGROUPS 205
#define NR_SETGROUPS 206
#define NR_SETRESUID 208
#define NR_SETRESGID 210
#define NR_CHDIR 12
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
#define NR_GETUID 102
#define NR_GETRESUID 118
#define NR_GETRESGID 120
#define NR_GETGROUPS 115
#define NR_SETGROUPS 116
#define NR_SETRESUID 117
#define NR_SETRESGID 119
#define NR_CHDIR 80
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
static unsigned number(const char **p) {
    unsigned n=0, count=0;
    while(**p>='0' && **p<='9') {
        unsigned d=(unsigned)(*(*p)++-'0');
        if(n>429496729U || (n==429496729U && d>=5))fail();
        n=n*10+d;count++;
    }
    if(!count || !n)fail();return n;
}
__attribute__((noreturn,used,visibility("hidden"))) void launch_main(word *stack) {
    word argc=stack[0]; char **argv=(char **)(stack+1);
    struct cap_header h; volatile struct cap_data data[2]; unsigned i;
    unsigned u=65534,g=65534,ur,ue,us,gr,ge,gs;
    if(argc>=3 && equal(argv[1],"--identity")) {
        const char *p=argv[2];u=number(&p);if(*p++!=':')fail();g=number(&p);if(*p)fail();
        argc-=2;argv+=2;
    }
    if(call(NR_CHDIR,(word)"/",0,0,0,0)!=0)fail();
    /* Irreversible root identity drop precedes all execution and capability work. */
    if(call(NR_GETUID,0,0,0,0,0)==0) {
        if(call(NR_SETGROUPS,0,0,0,0,0)!=0)fail();
        if(call(NR_SETRESGID,g,g,g,0,0)!=0)fail();
        if(call(NR_SETRESUID,u,u,u,0,0)!=0)fail();
    }
    if(call(NR_GETRESUID,(word)&ur,(word)&ue,(word)&us,0,0)!=0 ||
       call(NR_GETRESGID,(word)&gr,(word)&ge,(word)&gs,0,0)!=0 ||
       !ur || !ue || !us || !gr || !ge || !gs ||
       call(NR_GETGROUPS,0,0,0,0,0)!=0)fail();
    if(call(NR_SETRESUID,0,0,0,0,0)>=0)fail();
    /* PR_SET_NO_NEW_PRIVS, PR_CAP_AMBIENT/CLEAR_ALL, capset V3. */
    if(call(NR_PRCTL,38,1,0,0,0)!=0 || call(NR_PRCTL,47,4,0,0,0)!=0)fail();
    h.version=0x20080522U; h.pid=0;
    for(i=0;i<2;i++){data[i].effective=0;data[i].permitted=0;data[i].inheritable=0;}
    if(call(NR_CAPSET,(word)&h,(word)data,0,0,0)!=0 || call(NR_CAPGET,(word)&h,(word)data,0,0,0)!=0)fail();
    for(i=0;i<2;i++)if(data[i].effective||data[i].permitted||data[i].inheritable)fail();
    if(call(NR_PRCTL,39,0,0,0,0)!=1)fail();
    for(i=0;i<64;i++) {
        long ambient=call(NR_PRCTL,47,1,i,0,0);
        if(ambient>0 || (ambient<0 && ambient!=-22))fail();
    }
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
