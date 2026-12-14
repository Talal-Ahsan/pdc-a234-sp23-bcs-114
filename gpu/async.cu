extern "C" __global__ void band_blur(const unsigned char* a, unsigned char* b, int offset) {
    __shared__ int horizontal[12][128];
    int tx=threadIdx.x, ty=threadIdx.y;
    int x=blockIdx.x*128+4*tx, y=blockIdx.y*8+offset;
    for(int j=ty;j<12;j+=8){
        const unsigned char* row=a+max(0,min(4095,y+j-2))*4096;
        uchar4 v=*(const uchar4*)(row+x);
        int left=row[max(0,x-1)], right=row[min(4095,x+4)];
        int middle=v.x+v.y+v.z+v.w;
        horizontal[j][tx]=middle-v.w+left+row[max(0,x-2)];
        horizontal[j][tx+32]=middle+left;
        horizontal[j][tx+64]=middle+right;
        horizontal[j][tx+96]=middle-v.x+right+row[min(4095,x+5)];
    }
    __syncthreads();
    uchar4 result;
    #pragma unroll
    for(int i=0;i<4;i++){
        int sum=0;
        #pragma unroll
        for(int j=0;j<5;j++) sum+=horizontal[ty+j][tx+32*i];
        ((unsigned char*)&result)[i]=sum/25;
    }
    *(uchar4*)(b+(y+ty)*4096+x)=result;
}
