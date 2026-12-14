#include <chrono>
#include <fstream>
#include <iostream>
#include <vector>
#include <algorithm>
#include <omp.h>
int main(){
    constexpr int n=4096;
    std::vector<unsigned char> a(n*n),b(n*n);
    if(!std::ifstream("image.raw",std::ios::binary).read((char*)a.data(),a.size())) return 1;
    auto t=std::chrono::steady_clock::now();
    #pragma omp parallel for num_threads(4) schedule(static)
    for(int y=0;y<n;y++) for(int x=0;x<n;x++){
        int s=0;
        for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++)
            s+=a[std::clamp(y+j,0,n-1)*n+std::clamp(x+i,0,n-1)];
        b[y*n+x]=s/25;
    }
    std::cout<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count()<<" seconds\n";
    std::ofstream("cpu.raw",std::ios::binary).write((char*)b.data(),b.size());
}
