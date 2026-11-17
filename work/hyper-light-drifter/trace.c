extern void *assign(void *,void *);
extern int logprint(int,const char*,const char*,...);
__attribute__((section(".text.entry"))) void *trace(void *dst,void *src) {
 void *r=assign(dst,src);
 if (((int*)dst)[3]==0 && *(double*)dst==270.0) *(double*)dst=360.0;
 logprint(4,"HLD4X3","initial HView_0: raw=%llx type=%d",*(unsigned long long*)dst,((int*)dst)[3]);
 return r;
}
