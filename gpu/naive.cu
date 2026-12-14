extern "C" __global__ void naive(const unsigned char* a, unsigned char* b, int offset) {
    int x=blockIdx.x*32+threadIdx.x, y=blockIdx.y*8+threadIdx.y+offset;
    int sum=0;
    for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++)
        sum+=a[max(0,min(4095,y+j))*4096+max(0,min(4095,x+i))];
    b[y*4096+x]=sum/25;
}
