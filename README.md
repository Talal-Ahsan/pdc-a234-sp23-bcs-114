# PDC Theory Assignments 3 and 4

Talal Ahsan, SP23-BCS-114, BCS-8A. Run from the repository root using Python 3.12. Both generators are from the supplied assignment.

```
python gen_log.py SP23-BCS-114 log.txt
python gen_image.py SP23-BCS-114 image.raw
python pipeline/data_parallel.py
python pipeline/threaded.py
python pipeline/pipeline.py
python election/test_cluster.py
```

The two data runners sweep 1, 2, 4 and 8 workers. Each run updates summary.json and its mode-specific summary, appends to results.csv and checks per_ip.json against the preceding run. The three-stage implementation uses batches of 4096 records. The election harness starts five nodes on loopback ports 9000–9004, kills node 4, verifies agreement and stops the survivors. It saves before.txt and appends to election_log.txt.

## CPU and GPU

```
g++ -O3 -std=c++17 -fopenmp cloud_edge/blur.cpp -o blur
./blur
python gpu/benchmark.py
```

Use CUDA-enabled PyTorch with the NVIDIA driver and NVRTC 12. The Python harness compiles the three CUDA C++ kernels with NVRTC, launches via the driver API and uses PyTorch for buffers, events and streams. On Linux make libnvrtc.so.12 available to the loader. On Kaggle choose a T4, put the repository in the working directory and run the image generator and benchmark commands. Each version writes its own kernel_metrics.json. If cpu.raw exists every pixel is compared against it. Otherwise the naive output is the reference. Committed results use the local GeForce RTX 4060 Laptop GPU.

## MapReduce

Use PySpark 4.0.1, Java 17 and Python 3.11. Set JAVA_HOME. Run separately with port 8080 free.

```
python mapreduce/spark_job.py 1
python mapreduce/spark_job.py 2
```

The PySpark job adapts the Appendix C GET pattern and top-20 reduction. The original streaming scripts are included for comparison. Each job reads two disjoint byte ranges, uses two reduce partitions and writes metrics, worker process IDs and ranked counts under mapreduce/1 or mapreduce/2. Only eight distinct paths exist. Local mode exposes the Spark application UI on port 8080, without a standalone master.

Windows starts a Python process per map partition here. local[1] runs the two tasks serially and local[2] allows both to run concurrently. The worker ID files record all processes seen during each job. The report screenshot was taken in a separate local[2] run to keep capture overhead out of the timing.
